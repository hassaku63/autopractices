"""Polite fetching of public sources (ADR 0003).

- Identifies itself with USER_AGENT.
- Follows robots.txt (RFC 9309) on every hop, including redirects.
- One request at a time, with a delay between requests to the same host.
- Conditional requests (ETag / Last-Modified) when the caller passes previous validators.
- Never retries 429/503 within a run, and never works around 401/403.
- Honors the TDMRep `tdm-reservation` signal (header or HTML meta) by discarding the content.
- Reads AWS documentation only through the official AWS Documentation MCP server (vendor channel, ADR 0003, #252);
  robots.txt and validators do not apply there, because the server makes the request.
- Applies the owner's site rules (ADR 0003) on every hop: GitHub only through the GitHub Docs API and
  github.blog feeds; Docker documentation only through the Markdown URLs its llms.txt lists; npm not at all; the hosts in PAUSED not at all while their terms are re-audited (#241).
"""

from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from pathlib import Path

USER_AGENT = "autopractices-fetcher/0.1 (+https://github.com/hassaku63/autopractices)"
ROBOTS_NAME = "autopractices-fetcher"
HOST_DELAY_SECONDS = 2.0
TIMEOUT_SECONDS = 20
MAX_REDIRECTS = 5
MAX_BYTES = 5_000_000


ROBOTS_REDIRECTS = 5
SITE_POLICY = "site policy (ADR 0003)"
GITHUB_HOSTS = ("github.com", "www.github.com", "gist.github.com", "api.github.com", "raw.githubusercontent.com")
GITHUB_SUFFIXES = (".github.io", ".githubusercontent.com")
NPM_HOSTS = ("docs.npmjs.com", "npmjs.com", "www.npmjs.com")
# Hosts paused while the owner re-audits their terms (#241). A host matches itself and its subdomains.
PAUSED = {
    "aws.amazon.com": "the AWS Site Terms restrict automated access; AWS documentation is read through the AWS Documentation MCP server",
    # Anthropic is read only through Claude Code's own WebFetch (#256), never by this fetcher.
    "anthropic.com": "Anthropic's terms restrict automated access; Anthropic sources are read through Claude Code (#256)",
    "claude.com": "Anthropic's terms restrict automated access; Anthropic sources are read through Claude Code (#256)",
    "claude.ai": "Anthropic's terms restrict automated access",
    "openai.com": "OpenAI's terms restrict automated extraction",
    "chatgpt.com": "OpenAI's terms restrict automated extraction",
    "learn.microsoft.com": "Microsoft's terms restrict reproduction",
    "typescriptlang.org": "Microsoft's terms restrict reproduction",
    "arxiv.org": "arXiv forbids indiscriminate automated downloads and names other channels",
    "trivy.dev": "the terms the site links restrict copying; whether they apply is unclear",
}
# AWS documentation is read through AWS's own tool, the AWS Documentation MCP server (owner decision, #252).
AWS_DOCS_HOST = "docs.aws.amazon.com"
ROOT = Path(__file__).resolve().parent.parent
AWS_DOCS_COMMAND = [str(ROOT / ".tools" / "bin" / "uv"), "run", "--locked", "--quiet", "--group", "aws-docs",
                    "python", "-I", "-m", "awslabs.aws_documentation_mcp_server.server"]
MCP_TIMEOUT_SECONDS = 90
# Feeds stay readable on these paused hosts (ADR 0003: feeds are published for machine reading).
PAUSED_EXCEPT_FEEDS = {"devblogs.microsoft.com": "Microsoft's terms restrict reproduction"}


def site_refusal(url: str) -> str | None:
    """Why the owner's site rules (ADR 0003) refuse this URL, or None."""
    parts = urllib.parse.urlsplit(url)
    host, path = (parts.hostname or "").lower(), parts.path
    if host in GITHUB_HOSTS or host.endswith(GITHUB_SUFFIXES):
        return f"{SITE_POLICY}: GitHub is read only through the GitHub Docs API and github.blog feeds"
    if host == "docs.github.com" and not (path.startswith("/api/") or path == "/llms.txt"):
        return f"{SITE_POLICY}: docs.github.com is read only through its Docs API (/api/...)"
    if host in ("github.blog", "blog.github.com") and not path.rstrip("/").endswith("/feed"):
        return f"{SITE_POLICY}: github.blog is read only through its feeds; take the text from the feed"
    if (host == "docker.com" or host.endswith(".docker.com")) and not (
            host == "docs.docker.com" and (path.endswith(".md") or path in ("/llms.txt", "/llms-full.txt"))):
        return f"{SITE_POLICY}: Docker documentation is read only through the Markdown URLs its llms.txt lists"
    for paused, why in PAUSED.items():
        if host == paused or host.endswith("." + paused):
            return f"{SITE_POLICY}: {why}; paused until the owner decides (#241)"
    if host in PAUSED_EXCEPT_FEEDS and not path.rstrip("/").endswith("/feed"):
        return f"{SITE_POLICY}: {PAUSED_EXCEPT_FEEDS[host]}; only feeds are read until the owner decides (#241)"
    if host in NPM_HOSTS and path != "/llms.txt":
        return f"{SITE_POLICY}: npm offers no path for AI readers; not fetched"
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
        self._robots: dict[str, urllib.robotparser.RobotFileParser | str] = {}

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
        parser = urllib.robotparser.RobotFileParser()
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
                parser.parse(response.read(MAX_BYTES).decode("utf-8", "replace").splitlines())
                result = parser
            elif 400 <= status < 500:
                # RFC 9309 2.3.1.3: an unavailable robots.txt allows crawling.
                parser.parse([])
                result = parser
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
        if not robots.can_fetch(ROBOTS_NAME, url):
            return False, "disallowed by robots.txt"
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
            refusal = site_refusal(current)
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
            return self._finish(url, current, status, response, redirects)
        return FetchResult(url, current, None, "error", "too many redirects", redirects=redirects)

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
        charset = response.headers.get_content_charset() or "utf-8"
        text = response.read(MAX_BYTES).decode(charset, "replace")
        if _meta_tdm_reserved(text):
            return FetchResult(url, current, status, "not-fetchable", "TDM reservation (meta tag)", redirects=redirects)
        return FetchResult(
            url, current, status, "ok", text=text,
            etag=response.headers.get("ETag"), last_modified=response.headers.get("Last-Modified"),
            redirects=redirects, content_type=response.headers.get_content_type() if response.headers.get("Content-Type") else None,
        )


def _meta_tdm_reserved(html: str) -> bool:
    head = html[:20000].lower()
    marker = 'name="tdm-reservation"'
    index = head.find(marker)
    if index == -1:
        return False
    tag_end = head.find(">", index)
    return 'content="1"' in head[index:tag_end]
