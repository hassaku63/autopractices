"""Polite fetching of public sources (ADR 0003).

- Identifies itself with USER_AGENT.
- Follows robots.txt on every hop, including redirects, with its own RFC 9309 matcher: `*` and `$` patterns,
  the longest match wins, and the query is part of the matched path (#433).
- One request at a time, with a delay between requests to the same host.
- Conditional requests (ETag / Last-Modified) when the caller passes previous validators.
- Never retries 429/503 within a run, and never works around 401/403.
- Honors the TDMRep `tdm-reservation` signal (header or HTML meta) by discarding the content.
- Honors a robots.txt `Content-Signal` of `ai-input=no` for its group (draft-romm-aipref-contentsignals, #413).
- Returns the text of a PDF (served as application/pdf), not its bytes (#421).
- Run as a command (`make fetch`), it saves the text of each URL outside the repository (#423).
- Reads AWS documentation only through the official AWS Documentation MCP server (vendor channel, ADR 0003, #252);
  robots.txt and validators do not apply there, because the server makes the request.
- Applies the owner's site ledger, `sources/sites.yaml` (ADR 0003, #241), on every hop.
- Refuses a host whose llms.txt presents terms the ledger has not recorded, until the owner checks them (#241).
"""

from __future__ import annotations

import hashlib
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# The fetcher exists only to give text to this repository's AI agents; the User-Agent says so (#413).
USER_AGENT = "autopractices-fetcher/0.1 (AI input only; +https://github.com/hassaku63/autopractices)"
ROBOTS_NAME = "autopractices-fetcher"
HOST_DELAY_SECONDS = 2.0
TIMEOUT_SECONDS = 20
MAX_REDIRECTS = 5
MAX_BYTES = 5_000_000


ROBOTS_REDIRECTS = 5
SITE_POLICY = "site policy (ADR 0003)"
# AWS documentation is read through AWS's own tool, the AWS Documentation MCP server (owner decision, #252).
AWS_DOCS_HOST = "docs.aws.amazon.com"
ROOT = Path(__file__).resolve().parent.parent
AWS_DOCS_COMMAND = [str(ROOT / ".tools" / "bin" / "uv"), "run", "--locked", "--quiet", "--group", "aws-docs",
                    "python", "-I", "-m", "awslabs.aws_documentation_mcp_server.server"]
MCP_TIMEOUT_SECONDS = 90
SITES_FILE = ROOT / "sources" / "sites.yaml"
TERMS_CHANGED = "terms presented in llms.txt changed; owner check needed (#241)"
# A preamble line that speaks about terms, licenses, or usage conditions (#241).
_TERMS_LINE = re.compile(r"\b(terms|licen[cs]es?|licensing|copyright|permitted|permission|prohibit\w*|restrict\w*"
                         r"|usage polic\w*|conditions|legal|attribution|tos)\b", re.IGNORECASE)


def load_sites(path: Path = SITES_FILE) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["sites"]


SITES = load_sites()


def site_entry(host: str, sites: list[dict] | None = None) -> dict | None:
    """The ledger entry for a host: the longest entry host that is the host or one of its parent domains."""
    matches = [s for s in (SITES if sites is None else sites) if host == s["host"] or host.endswith("." + s["host"])]
    return max(matches, key=lambda s: len(s["host"])) if matches else None


def llms_terms(text: str) -> str:
    """`none`, or the sha256 of the statements about terms in a llms.txt preamble (the text before the first H2)."""
    lines = []
    for line in text.splitlines():
        if line.startswith("## "):
            break
        if _TERMS_LINE.search(line):
            lines.append(" ".join(line.split()))
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest() if lines else "none"


def site_refusal(url: str) -> str | None:
    """Why the owner's site ledger (ADR 0003) refuses this URL, or None."""
    parts = urllib.parse.urlsplit(url)
    entry = site_entry((parts.hostname or "").lower())
    if entry is None:
        return None
    if entry["verdict"] == "refused" or not any(re.search(p, parts.path) for p in entry.get("paths", [".*"])):
        return f"{SITE_POLICY}: {entry['reason']}"
    return None


@dataclass
class FetchResult:
    url: str
    final_url: str
    status: int | None
    outcome: str  # ok | not-modified | broken | not-fetchable | error
    reason: str = ""
    text: str | None = None
    etag: str | None = None
    last_modified: str | None = None
    redirects: list[tuple[int, str]] = field(default_factory=list)
    content_type: str | None = None  # media type without parameters, such as text/html; None when unknown

    @property
    def permanently_moved(self) -> bool:
        return any(code in (301, 308) for code, _ in self.redirects) and _canonical(self.final_url) != _canonical(self.url)


def _canonical(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/") or "/", parts.query, ""))


class ChannelError(Exception):
    pass


class McpStdioClient:
    """A minimal MCP client over stdio: JSON-RPC 2.0, one message per line. Starts the server on first use."""

    def __init__(self, command: list[str], env: dict[str, str] | None = None, timeout: float = MCP_TIMEOUT_SECONDS):
        self._command, self._env, self._timeout = command, env, timeout
        self._proc: subprocess.Popen | None = None
        self._lines: queue.Queue = queue.Queue()
        self._next_id = 0

    def _start(self) -> None:
        try:
            self._proc = subprocess.Popen(self._command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          stderr=subprocess.DEVNULL, text=True, cwd=ROOT,
                                          env={**os.environ, **(self._env or {})})
        except OSError as err:
            raise ChannelError(f"could not start the MCP server: {err}") from err
        threading.Thread(target=self._read, daemon=True).start()
        self._request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                     "clientInfo": {"name": ROBOTS_NAME, "version": "0.1"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _read(self) -> None:
        assert self._proc and self._proc.stdout
        for line in self._proc.stdout:
            self._lines.put(line)
        self._lines.put(None)

    def _send(self, message: dict) -> None:
        assert self._proc and self._proc.stdin
        try:
            self._proc.stdin.write(json.dumps(message) + "\n")
            self._proc.stdin.flush()
        except OSError as err:
            raise ChannelError(f"the MCP server closed its input: {err}") from err

    def _request(self, method: str, params: dict) -> dict:
        self._next_id += 1
        wanted = self._next_id
        self._send({"jsonrpc": "2.0", "id": wanted, "method": method, "params": params})
        while True:
            try:
                line = self._lines.get(timeout=self._timeout)
            except queue.Empty:
                raise ChannelError(f"the MCP server did not answer {method} within {self._timeout:.0f} s") from None
            if line is None:
                raise ChannelError("the MCP server exited")
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if message.get("id") != wanted:
                continue  # notifications and log messages
            if "error" in message:
                raise ChannelError(str(message["error"].get("message", message["error"]))[:300])
            return message.get("result", {})

    def call_tool(self, name: str, arguments: dict) -> str:
        if self._proc is None:
            self._start()
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        text = "".join(part.get("text", "") for part in result.get("content", []) if part.get("type") == "text")
        if result.get("isError"):
            raise ChannelError(text[:300] or "the tool reported an error")
        return text

    def close(self) -> None:
        if self._proc is not None:
            self._proc.kill()
            self._proc.wait()
            for stream in (self._proc.stdin, self._proc.stdout):
                if stream:
                    stream.close()
            self._proc = None


def aws_docs_client() -> McpStdioClient:
    # The server would otherwise send a browser User-Agent; ADR 0003 requires the fetcher to identify itself.
    return McpStdioClient(AWS_DOCS_COMMAND, {"MCP_USER_AGENT": USER_AGENT, "FASTMCP_LOG_LEVEL": "ERROR"})


_AWS_SUBSTITUTED = re.compile(r"Requested (\S+); served (\S+?)\.(?:\s|<|$)")
_AWS_NOTE = re.compile(r"\A<e>[^\n]*</e>\n\n")
_AWS_HEADER = re.compile(r"\AAWS Documentation from \S+:\n\n")
_AWS_TRUNCATED = re.compile(r"\n\n<e>Content truncated\..*</e>\Z", re.S)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102
        return None


class Fetcher:
    def __init__(self, opener: urllib.request.OpenerDirector | None = None, sleep=time.sleep, clock=time.monotonic,
                 aws_docs: McpStdioClient | None = None):
        self._opener = opener or urllib.request.build_opener(_NoRedirect())
        self._aws_docs = aws_docs
        self._sleep = sleep
        self._clock = clock
        self._last_request: dict[str, float] = {}
        self._robots: dict[str, Robots | str] = {}
        self._terms_checked: set[str] = set()
        self._terms_refused: set[str] = set()

    # -- low level -------------------------------------------------------

    def _wait_for_host(self, host: str) -> None:
        last = self._last_request.get(host)
        if last is not None:
            remaining = HOST_DELAY_SECONDS - (self._clock() - last)
            if remaining > 0:
                self._sleep(remaining)
        self._last_request[host] = self._clock()

    def _open(self, url: str, headers: dict[str, str]):
        host = urllib.parse.urlsplit(url).netloc.lower()
        self._wait_for_host(host)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **headers})
        try:
            return self._opener.open(request, timeout=TIMEOUT_SECONDS)
        except urllib.error.HTTPError as err:
            return err

    def _robots_for(self, url: str):
        parts = urllib.parse.urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc.lower()}"
        if origin in self._robots:
            return self._robots[origin]
        try:
            target = origin + "/robots.txt"
            # RFC 9309 2.3.1.2: follow at least five consecutive redirects.
            for _ in range(ROBOTS_REDIRECTS + 1):
                response = self._open(target, {})
                status = getattr(response, "status", None) or response.getcode()
                location = response.headers.get("Location") if status in (301, 302, 303, 307, 308) else None
                if not location:
                    break
                target = urllib.parse.urljoin(target, location)
            if 200 <= status < 300:
                result = Robots.parse(response.read(MAX_BYTES).decode("utf-8", "replace").splitlines())
            elif 400 <= status < 500:
                # RFC 9309 2.3.1.3: an unavailable robots.txt allows crawling.
                result = Robots([], {})
            else:
                # RFC 9309 2.3.1.4: an unreachable robots.txt means complete disallow.
                result = f"robots.txt returned {status}"
        except (urllib.error.URLError, TimeoutError, OSError) as err:
            result = f"robots.txt unreachable: {err}"
        self._robots[origin] = result
        return result

    def allowed(self, url: str) -> tuple[bool, str]:
        robots = self._robots_for(url)
        if isinstance(robots, str):
            return False, robots
        if not robots.allows(url):
            return False, "disallowed by robots.txt"
        if robots.signals.get("ai-input") == "no":
            return False, "robots.txt Content-Signal ai-input=no (#413)"
        return True, ""

    # -- public ------------------------------------------------------------

    def _fetch_aws_docs(self, url: str) -> FetchResult:
        """Read a docs.aws.amazon.com page through the AWS Documentation MCP server, as Markdown."""
        if self._aws_docs is None:
            self._aws_docs = aws_docs_client()
        self._wait_for_host(AWS_DOCS_HOST)
        try:
            text = self._aws_docs.call_tool("read_documentation", {"url": url, "max_length": 999_999})
        except ChannelError as err:
            status = re.search(r"status code (\d{3})", str(err))
            if status and status.group(1) in ("404", "410"):
                return FetchResult(url, url, int(status.group(1)), "broken", f"HTTP {status.group(1)} (AWS Documentation MCP server)")
            if substituted := _AWS_SUBSTITUTED.search(str(err)):
                # A missing page is answered by another page, often the guide's index, which then cannot be read.
                return FetchResult(url, substituted.group(2), None, "broken",
                                   f"AWS Documentation MCP server served {substituted.group(2)} instead")
            return FetchResult(url, url, None, "error", f"AWS Documentation MCP server: {err}")
        if _AWS_TRUNCATED.search(text):
            return FetchResult(url, url, None, "error", "AWS Documentation MCP server: page longer than one read")
        final, redirects = url, []
        if (substituted := _AWS_SUBSTITUTED.match(text[3:])) and text.startswith("<e>"):
            final = substituted.group(2)
            redirects = [(301, final)]  # the server does not say which redirect; report it as a move
        text = _AWS_HEADER.sub("", _AWS_NOTE.sub("", text))
        return FetchResult(url, final, 200, "ok", text=text, redirects=redirects, content_type="text/markdown")

    def close(self) -> None:
        if self._aws_docs is not None:
            self._aws_docs.close()

    def fetch(self, url: str, etag: str | None = None, last_modified: str | None = None) -> FetchResult:
        if (urllib.parse.urlsplit(url).hostname or "").lower() == AWS_DOCS_HOST:
            return self._fetch_aws_docs(url)
        current = url
        redirects: list[tuple[int, str]] = []
        for _ in range(MAX_REDIRECTS + 1):
            refusal = site_refusal(current) or self._terms_refusal(current)
            if refusal:
                return FetchResult(url, current, None, "not-fetchable", refusal, redirects=redirects)
            ok, why = self.allowed(current)
            if not ok:
                return FetchResult(url, current, None, "not-fetchable", why, redirects=redirects)
            headers = {}
            if current == url and etag:
                headers["If-None-Match"] = etag
            if current == url and last_modified:
                headers["If-Modified-Since"] = last_modified
            try:
                response = self._open(current, headers)
            except (urllib.error.URLError, TimeoutError, OSError) as err:
                return FetchResult(url, current, None, "error", str(err), redirects=redirects)
            status = getattr(response, "status", None) or response.getcode()
            if status in (301, 302, 303, 307, 308):
                location = response.headers.get("Location")
                if not location:
                    return FetchResult(url, current, status, "error", "redirect without Location", redirects=redirects)
                current = urllib.parse.urljoin(current, location)
                redirects.append((status, current))
                continue
            return self._check_terms(self._finish(url, current, status, response, redirects))
        return FetchResult(url, current, None, "error", "too many redirects", redirects=redirects)

    def _terms_refusal(self, url: str) -> str | None:
        """Refuse a host whose llms.txt presents unrecorded terms. A host whose ledger entry records its llms.txt
        terms gets that llms.txt read once per run, before its first other page."""
        parts = urllib.parse.urlsplit(url)
        host = (parts.hostname or "").lower()
        entry = site_entry(host)
        if entry and "llms_txt_terms" in entry and host not in self._terms_checked and parts.path != "/llms.txt":
            self._terms_checked.add(host)
            self.fetch(f"{parts.scheme}://{parts.netloc}/llms.txt")
        return f"{SITE_POLICY}: {TERMS_CHANGED}" if host in self._terms_refused else None

    def _check_terms(self, result: FetchResult) -> FetchResult:
        parts = urllib.parse.urlsplit(result.final_url)
        if result.outcome != "ok" or parts.path != "/llms.txt":
            return result
        host = (parts.hostname or "").lower()
        self._terms_checked.add(host)
        entry = site_entry(host) or {}
        if llms_terms(result.text or "") == entry.get("llms_txt_terms", "none"):
            return result
        self._terms_refused.add(host)
        return FetchResult(result.url, result.final_url, result.status, "not-fetchable", f"{SITE_POLICY}: {TERMS_CHANGED}",
                           redirects=result.redirects)

    def _finish(self, url, current, status, response, redirects) -> FetchResult:
        if status == 304:
            return FetchResult(url, current, status, "not-modified", redirects=redirects)
        if status in (404, 410):
            return FetchResult(url, current, status, "broken", f"HTTP {status}", redirects=redirects)
        if status in (401, 403, 429, 503) or 400 <= status < 600:
            retry = response.headers.get("Retry-After") if hasattr(response, "headers") else None
            reason = f"HTTP {status}" + (f" (Retry-After: {retry})" if retry else "")
            return FetchResult(url, current, status, "not-fetchable", reason, redirects=redirects)
        if response.headers.get("tdm-reservation", "").strip() == "1":
            return FetchResult(url, current, status, "not-fetchable", "TDM reservation (tdm-reservation header)", redirects=redirects)
        content_type = response.headers.get_content_type() if response.headers.get("Content-Type") else None
        body = response.read(MAX_BYTES)
        if content_type == "application/pdf" or body.startswith(b"%PDF-"):
            text = pdf_text(body)
            if text is None:
                return FetchResult(url, current, status, "error", "PDF text could not be extracted", redirects=redirects,
                                   content_type="application/pdf")
            content_type = "application/pdf"
        else:
            text = body.decode(response.headers.get_content_charset() or "utf-8", "replace")
        if _meta_tdm_reserved(text):
            return FetchResult(url, current, status, "not-fetchable", "TDM reservation (meta tag)", redirects=redirects)
        return FetchResult(
            url, current, status, "ok", text=text,
            etag=response.headers.get("ETag"), last_modified=response.headers.get("Last-Modified"),
            redirects=redirects, content_type=content_type,
        )


def pdf_text(body: bytes) -> str | None:
    """The text of a PDF, page by page, or None when it cannot be read (truncated, encrypted, or image-only)."""
    import io

    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(io.BytesIO(body))
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except (PyPdfError, ValueError, KeyError, TypeError, OSError):
        return None
    return text or None


# RFC 3986 unreserved characters: a percent-encoded one is decoded before matching (RFC 9309 2.2.2).
_UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
_PRINTABLE_ASCII = "".join(chr(c) for c in range(0x21, 0x7F))
_PERCENT = re.compile(r"%([0-9A-Fa-f]{2})")
_PRODUCT_TOKEN = re.compile(r"[A-Za-z_-]+")


def _robots_octets(text: str, literal: str = "") -> str:
    """Text in the form RFC 9309 2.2.2 compares: octets outside printable ASCII percent-encoded, percent-encoded
    unreserved characters decoded, other escapes in upper case. Characters in `literal` are percent-encoded too, so
    that a `*` or `$` in a URL matches only an encoded pattern (RFC 9309 2.2.3)."""
    text = urllib.parse.quote(text, safe="".join(c for c in _PRINTABLE_ASCII if c not in literal))

    def decode(match: re.Match[str]) -> str:
        char = chr(int(match[1], 16))
        return char if char in _UNRESERVED else "%" + match[1].upper()

    return _PERCENT.sub(decode, text)


def _robots_match(pattern: str, target: str) -> bool:
    """Whether a robots.txt path pattern matches from the start of `target`: `*` is any sequence, a final `$` ends the
    match (RFC 9309 2.2.3). Each literal part is found leftmost in turn, without regular expressions, so a hostile
    pattern cannot make matching slow."""
    anchored = pattern.endswith("$")
    first, *rest = (pattern[:-1] if anchored else pattern).split("*")
    if not target.startswith(first):
        return False
    if not rest:
        return not anchored or len(target) == len(first)
    pos = len(first)
    for part in rest[:-1]:
        found = target.find(part, pos)
        if found < 0:
            return False
        pos = found + len(part)
    last = rest[-1]
    return target.endswith(last) and len(target) - len(last) >= pos if anchored else target.find(last, pos) >= 0


@dataclass
class Robots:
    """The robots.txt rules and Content-Signal values that apply to the fetcher (RFC 9309, #433)."""

    rules: list[tuple[int, bool, str]]  # (octets in the path pattern, allow, normalized pattern)
    signals: dict[str, str]

    @classmethod
    def parse(cls, lines: list[str]) -> Robots:
        """Groups follow RFC 9309 2.2.1: consecutive User-agent lines open a group, and rules outside a group are
        ignored. The groups naming the fetcher's product token are combined; without one, the `*` groups apply. A
        record the protocol does not define (Sitemap) does not end a group's User-agent lines (2.2.4). Content-Signal
        (draft-romm-aipref-contentsignals) belongs to its group; a later value overrides an earlier one."""
        groups: list[tuple[list[str], list[tuple[bool, str]], dict[str, str]]] = []
        in_agents = False
        for raw in lines:
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, value = (part.strip() for part in line.split(":", 1))
            key = key.lower()
            if key == "user-agent":
                if not in_agents:
                    groups.append(([], [], {}))
                token = _PRODUCT_TOKEN.match(value)
                groups[-1][0].append(token[0].lower() if token else value.lower())
                in_agents = True
            elif key in ("allow", "disallow", "content-signal"):
                in_agents = False
                if not groups:
                    continue
                if key == "content-signal":
                    for pair in value.split(","):
                        name, _, setting = pair.partition("=")
                        if setting.strip():
                            groups[-1][2][name.strip().lower()] = setting.strip().lower()
                elif value:  # an empty path matches nothing
                    groups[-1][1].append((key == "allow", value))
        chosen = [g for g in groups if ROBOTS_NAME in g[0]] or [g for g in groups if "*" in g[0]]
        rules: list[tuple[int, bool, str]] = []
        signals: dict[str, str] = {}
        for _, group_rules, group_signals in chosen:
            for allow, path in group_rules:
                octets = _robots_octets(path)
                rules.append((len(octets), allow, octets))
            signals.update(group_signals)
        return cls(rules, signals)

    def allows(self, url: str) -> bool:
        """RFC 9309 2.2.2: the most specific match (most octets) wins, `allow` on a tie; no match allows. The matched
        path includes the query, and /robots.txt is always allowed."""
        parts = urllib.parse.urlsplit(url)
        if parts.path == "/robots.txt":
            return True
        target = _robots_octets((parts.path or "/") + ("?" + parts.query if parts.query else ""), literal="*$")
        best = max(((octets, allow) for octets, allow, pattern in self.rules if _robots_match(pattern, target)),
                   default=None)
        return best is None or best[1]


def content_signals(lines: list[str]) -> dict[str, str]:
    """The Content-Signal values of the robots.txt group that applies to the fetcher (see Robots.parse)."""
    return Robots.parse(lines).signals


def _meta_tdm_reserved(html: str) -> bool:
    head = html[:20000].lower()
    marker = 'name="tdm-reservation"'
    index = head.find(marker)
    if index == -1:
        return False
    tag_end = head.find(">", index)
    return 'content="1"' in head[index:tag_end]


def main(argv: list[str] | None = None, fetcher: Fetcher | None = None) -> int:
    """Fetch URLs for a session or an agent and save their text outside the repository (#423).

    Prints one tab-separated line per URL: outcome, status, final URL, content type, text length, saved path, reason.
    """
    import argparse

    parser = argparse.ArgumentParser(description="Open sources as ADR 0003 requires; text is saved outside the repository.")
    parser.add_argument("urls", nargs="+", metavar="URL")
    parser.add_argument("--out", help="directory for the text files (default: a new temporary directory)")
    args = parser.parse_args(argv)
    out = Path(args.out).resolve() if args.out else Path(tempfile.mkdtemp(prefix="autopractices-fetch-"))
    if out == ROOT or ROOT in out.parents:
        # Fetched text is never committed (ADR 0003).
        print(f"refusing to write fetched text inside the repository: {out}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    fetcher = fetcher or Fetcher()
    try:
        for url in args.urls:
            result = fetcher.fetch(url)
            saved = ""
            if result.text is not None:
                path = out / (hashlib.sha256(url.encode()).hexdigest()[:16] + ".txt")
                path.write_text(result.text, encoding="utf-8")
                saved = str(path)
            print("\t".join([result.outcome, str(result.status or ""), result.final_url, result.content_type or "",
                             str(len(result.text or "")), saved, result.reason]))
    finally:
        fetcher.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
