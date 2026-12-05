"""Polite fetching of public sources (ADR 0003).

- Identifies itself with USER_AGENT.
- Follows robots.txt (RFC 9309) on every hop, including redirects.
- One request at a time, with a delay between requests to the same host.
- Conditional requests (ETag / Last-Modified) when the caller passes previous validators.
- Never retries 429/503 within a run, and never works around 401/403.
- Honors the TDMRep `tdm-reservation` signal (header or HTML meta) by discarding the content.
- Applies the owner's site rules (ADR 0003) on every hop: GitHub only through the GitHub Docs API and
  github.blog feeds; Docker documentation only through the Markdown URLs its llms.txt lists; npm not at all; the hosts in PAUSED not at all while their terms are re-audited (#241).
"""

from __future__ import annotations

import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field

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
    "aws.amazon.com": "the AWS Site Terms restrict automated access",
    "anthropic.com": "Anthropic's terms restrict automated access",
    "claude.com": "Anthropic's terms restrict automated access",
    "claude.ai": "Anthropic's terms restrict automated access",
    "openai.com": "OpenAI's terms restrict automated extraction",
    "chatgpt.com": "OpenAI's terms restrict automated extraction",
    "learn.microsoft.com": "Microsoft's terms restrict reproduction",
    "typescriptlang.org": "Microsoft's terms restrict reproduction",
    "arxiv.org": "arXiv forbids indiscriminate automated downloads and names other channels",
    "trivy.dev": "the terms the site links restrict copying; whether they apply is unclear",
}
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

    @property
    def permanently_moved(self) -> bool:
        return any(code in (301, 308) for code, _ in self.redirects) and _canonical(self.final_url) != _canonical(self.url)


def _canonical(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/") or "/", parts.query, ""))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102
        return None


class Fetcher:
    def __init__(self, opener: urllib.request.OpenerDirector | None = None, sleep=time.sleep, clock=time.monotonic):
        self._opener = opener or urllib.request.build_opener(_NoRedirect())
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

    def fetch(self, url: str, etag: str | None = None, last_modified: str | None = None) -> FetchResult:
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
            redirects=redirects,
        )


def _meta_tdm_reserved(html: str) -> bool:
    head = html[:20000].lower()
    marker = 'name="tdm-reservation"'
    index = head.find(marker)
    if index == -1:
        return False
    tag_end = head.find(">", index)
    return 'content="1"' in head[index:tag_end]
