"""Freshness scan and issue sync (issue #24; ADR 0001, ADR 0003, and ADR 0012).

    python scripts/freshness.py scan --report report.json [--state state.json] [--today YYYY-MM-DD]
    python scripts/freshness.py claude-code-plan --report report.json --out work.json [--event EVENT]
    python scripts/freshness.py sync --report report.json --repo OWNER/REPO [--claude-code result.json] [--run-url URL] [--dry-run]

`scan` is the only part that reaches sources on the network with the repository's fetcher. It writes findings, never page text.
Anthropic sources are read only through Claude Code's own WebFetch (ADR 0003, #256): `scan` lists them, `claude-code-plan`
writes the work for that job, and `sync` folds the job's result into the findings before it plans issues.
`sync` reads the report and opens, updates, or closes one issue per item, and one per synthesis, through the GitHub CLI.
A synthesis is stale when it is overdue or when a cited item changed (by content hash, or by date when `cited_hashes` is absent) or is no longer active; that part needs no network.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import html.parser
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from issue_title import area_of, issue_title

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synthesis as synthesis_mod  # noqa: E402
import validate  # noqa: E402
import window  # noqa: E402
from fetcher import Fetcher, FetchResult  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MARKER = "<!-- autopractices:item={id} -->"
MARKER_RE = re.compile(r"<!-- autopractices:item=([a-z0-9-]+) -->")
# A different marker keeps synthesis issues out of the weekly agent run, which picks items only (ADR 0012).
SYNTHESIS_MARKER = "<!-- autopractices:synthesis={id} -->"
SYNTHESIS_MARKER_RE = re.compile(r"<!-- autopractices:synthesis=([a-z0-9-]+) -->")
SCANNED_SYNTHESIS_STATUSES = {"draft", "active"}
MAX_NEW_ISSUES = 10
SPREAD_WEEKS = 4  # due dates fall in one of 4 weekly slots per item (ADR 0010)
SCANNED_STATUSES = {"draft", "active", "deprecated"}
ISSUE_FINDINGS = {"overdue", "broken", "moved", "quote-missing", "cited-changed", "cited-inactive"}
# Anthropic sources are read through Claude Code's WebFetch, never by the fetcher (owner decision, #252 and #256).
CLAUDE_CODE_DOMAINS = ("anthropic.com", "claude.com")
LOCATOR_WORDS = 4
# WebFetch may decline to copy a long sentence in full and return only its start. Such a passage counts when
# it is the start of the quote and covers this share of it; the rest of the quote is then not checked.
MIN_PARTIAL_SHARE = 0.6
CLAUDE_CODE_SCHEMA = ROOT / "schema" / "agent-claude-code-check.schema.json"


def claude_code_source(url: str) -> bool:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in CLAUDE_CODE_DOMAINS)


def locator(quote: str) -> str:
    """The first words of a quote. The channel job sees only these, so it cannot echo the whole quote back."""
    return " ".join(normalize(quote).split()[:LOCATOR_WORDS])

# ---------------------------------------------------------------------------
# Text normalization


class _TextExtractor(html.parser.HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


_PUNCT = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", "`": None, " ": " "})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", html.unescape(text)).translate(_PUNCT)
    return re.sub(r"\s+", " ", text).strip().lower()


HTML_TYPES = ("text/html", "application/xhtml+xml")


def is_html(raw: str, content_type: str | None = None) -> bool:
    """Whether to strip markup. The served type decides when known: Markdown and plain text are kept as they are,
    because their code examples may contain <script> or <template>, and stripping would drop everything after it.
    Without a type, guess from the text."""
    if content_type:
        return content_type in HTML_TYPES
    return "<" in raw[:2000] and bool(re.search(r"<(html|body|div|p)\b", raw[:20000], re.I))


def page_text(raw: str, content_type: str | None = None) -> str:
    if is_html(raw, content_type):
        extractor = _TextExtractor()
        extractor.feed(raw)
        raw = " ".join(extractor.parts)
    return normalize(raw)


def compact(text: str) -> str:
    """Normalized text without any whitespace. Markup adds or drops spaces around inline elements,
    so quotes are matched with whitespace removed on both sides."""
    return re.sub(r"\s+", "", normalize(text))


def quote_key(quote: str) -> str:
    return hashlib.sha256(normalize(quote).encode()).hexdigest()[:16]


# ---------------------------------------------------------------------------
# Scan


def due_date(item_id: str, verified: dt.date, interval_days: int) -> dt.date:
    """verified + interval, moved up to SPREAD_WEEKS - 1 weeks later into the item's weekly slot, so items
    verified on one day fall due in different weeks and re-verification is spread over time (ADR 0010)."""
    base = verified + dt.timedelta(days=interval_days)
    slot = int(hashlib.sha256(item_id.encode()).hexdigest()[:8], 16) % SPREAD_WEEKS
    return base + dt.timedelta(weeks=(slot - base.toordinal() // 7) % SPREAD_WEEKS)


def overdue(meta: dict, today: dt.date) -> str | None:
    due = due_date(meta["id"], dt.date.fromisoformat(meta["verified_at"]), meta["review_interval_days"])
    if today > due:
        return f"verified {meta['verified_at']}, interval {meta['review_interval_days']} days, due {due.isoformat()}"
    return None


def check_source(fetcher: Fetcher, source: dict, state: dict) -> tuple[list[tuple[str, str]], dict]:
    """Return findings for one source and its new state entry."""
    url = source["url"]
    previous = state.get(url, {})
    quotes = previous.get("quotes", {})
    key = quote_key(source["quote"]) if source.get("quote") else None
    use_validators = key is None or key in quotes
    result: FetchResult = fetcher.fetch(
        url,
        previous.get("etag") if use_validators else None,
        previous.get("last_modified") if use_validators else None,
    )
    findings: list[tuple[str, str]] = []
    entry = {"outcome": result.outcome, "final_url": result.final_url, "quotes": quotes,
             "etag": previous.get("etag"), "last_modified": previous.get("last_modified")}
    if result.outcome == "ok":
        text = re.sub(r"\s+", "", page_text(result.text or "", result.content_type))
        if key:
            quotes = {**quotes, key: compact(source["quote"]) in text}
        entry.update(quotes=quotes, etag=result.etag, last_modified=result.last_modified)
    if result.outcome == "broken":
        findings.append(("broken", f"{url} returned {result.reason}"))
    elif result.outcome in ("not-fetchable", "error"):
        findings.append(("not-fetchable", f"{url}: {result.reason}"))
    if result.permanently_moved:
        findings.append(("moved", f"{url} permanently redirects to {result.final_url}"))
    if key and result.outcome in ("ok", "not-modified") and quotes.get(key) is False:
        findings.append(("quote-missing", f"the quote was not found in the current text of {url}"))
    return findings, entry


def _github_get(path: str, token: str | None):
    request = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def pinned_change(source: dict, token: str | None) -> str | None:
    """Informational: has the pinned file changed on the default branch after the pinned commit?"""
    match = re.fullmatch(r"([\w.-]+)/([\w.-]+)@([0-9a-f]{7,40}):(.+)", source.get("pinned", ""))
    if not match:
        return None
    owner, repo, sha, path = match.groups()
    try:
        commits = _github_get(f"repos/{owner}/{repo}/commits?" + urllib.parse.urlencode({"path": path, "per_page": 1}), token)
        if not commits:
            return None
        latest = commits[0]["sha"]
        # "behind" or "identical": the latest change to the file is already contained in the pinned commit.
        status = _github_get(f"repos/{owner}/{repo}/compare/{sha}...{latest}", token)["status"]
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError):
        return None
    if status in ("behind", "identical"):
        return None
    return f"{path} changed after the pinned commit: https://github.com/{owner}/{repo}/compare/{sha[:12]}...{latest[:12]}"


def scan(root: Path, today: dt.date, fetcher: Fetcher, state: dict, token: str | None, check_pins: bool = True) -> tuple[dict, dict]:
    report: dict = {"date": today.isoformat(), "items": {}, "claude_code": []}
    new_state: dict = {}
    loader = validate.Report()
    items = validate.load_items(root, loader)
    for item in items:
        meta = item.meta
        if meta.get("status") not in SCANNED_STATUSES:
            continue
        findings: list[dict] = []
        late = overdue(meta, today)
        if late:
            findings.append({"kind": "overdue", "detail": late})
        for index, source in enumerate(meta.get("sources", []), start=1):
            if claude_code_source(source["url"]):
                report["claude_code"].append({"item": meta["id"], "source": index, "url": source["url"],
                                              "quote": source.get("quote")})
                continue
            source_findings, entry = check_source(fetcher, source, state)
            new_state[source["url"]] = entry
            for kind, detail in source_findings:
                findings.append({"kind": kind, "source": index, "detail": detail})
            if check_pins:
                info = pinned_change(source, token)
                if info:
                    findings.append({"kind": "pinned-changed", "source": index, "detail": info})
        report["items"][meta["id"]] = {"path": item.rel, "findings": findings}
    report["syntheses"] = scan_syntheses(root, today, items)
    return report, new_state


def scan_syntheses(root: Path, today: dt.date, items: list) -> dict:
    by_id = {i.meta.get("id"): i for i in items}
    out: dict = {}
    for synth in validate.load_syntheses(root, validate.Report()):
        meta = synth.meta
        if meta.get("status") not in SCANNED_SYNTHESIS_STATUSES:
            continue
        findings: list[dict] = []
        late = overdue(meta, today)
        if late:
            findings.append({"kind": "overdue", "detail": late})
        recorded = meta.get("cited_hashes")
        for cited in meta.get("cites", []):
            item = by_id.get(cited)
            status = item.meta.get("status") if item else "missing"
            if status != "active":
                findings.append({"kind": "cited-inactive", "detail": f"`{cited}` is {status}"})
            elif recorded is not None:
                expected = recorded.get(cited)
                current = synthesis_mod.item_content_hash(item.path)
                if expected != current:
                    findings.append({
                        "kind": "cited-changed",
                        "detail": f"`{cited}` content hash {current}, synthesis recorded {expected or 'none'}",
                    })
            elif item.meta["edited_at"] > meta["verified_at"]:
                findings.append({"kind": "cited-changed",
                                 "detail": f"`{cited}` edited {item.meta['edited_at']}, after the synthesis was verified {meta['verified_at']}"})
        out[meta["id"]] = {"path": synth.rel, "findings": findings}
    return out


# ---------------------------------------------------------------------------
# Claude Code channel (#256)


def passage_matches(quote: str, passage: str) -> bool:
    """Does a passage WebFetch returned show the quote? The whole quote, or a long enough start of it."""
    wanted, got = compact(quote), compact(passage)
    if wanted in got:
        return True
    start = got.rstrip(".,;:…")
    return bool(start) and wanted.startswith(start) and len(start) >= MIN_PARTIAL_SHARE * len(wanted)


def claude_code_plan(report: dict) -> list[dict]:
    """One entry per page: the URL and the locators of the quotes the job must find on it."""
    pages: dict[str, list[str]] = {}
    for entry in report.get("claude_code", []):
        locators = pages.setdefault(entry["url"], [])
        if entry.get("quote") and locator(entry["quote"]) not in locators:
            locators.append(locator(entry["quote"]))
    return [{"url": url, "locators": locators} for url, locators in pages.items()]


def allowed_tools(plan: list[dict]) -> str:
    hosts = sorted({(urllib.parse.urlsplit(p["url"]).hostname or "").lower() for p in plan})
    return ",".join(["Read", *(f"WebFetch(domain:{h})" for h in hosts)])


def merge_claude_code(report: dict, result: dict | None) -> dict:
    """Add the channel job's findings to the report. Quotes are compared here, not by the job.

    result is the job's structured output, or None when the job did not run. Pages that were not
    listed in the report are ignored, so the job cannot add findings for anything else."""
    pages = {}
    for page in (result or {}).get("pages", []):
        if isinstance(page, dict) and isinstance(page.get("url"), str):
            pages[page["url"]] = page
    for entry in report.get("claude_code", []):
        findings = report["items"].setdefault(entry["item"], {"path": "", "findings": []})["findings"]
        page = pages.get(entry["url"])
        where = {"source": entry["source"]}
        if page is None:
            reason = "the Claude Code channel did not run" if result is None else "the Claude Code channel did not report it"
            findings.append({"kind": "not-fetchable", **where, "detail": f"{entry['url']}: not checked: {reason}"})
            continue
        outcome = page.get("outcome")
        detail = str(page.get("detail", ""))[:300]
        if outcome == "broken":
            findings.append({"kind": "broken", **where, "detail": f"{entry['url']}: {detail or 'not found'} (Claude Code WebFetch)"})
            continue
        if outcome != "ok":
            findings.append({"kind": "not-fetchable", **where, "detail": f"{entry['url']}: {detail or 'unreadable'} (Claude Code WebFetch)"})
            continue
        if entry.get("quote"):
            wanted = locator(entry["quote"])
            passages = [str(p.get("passage", "")) for p in page.get("passages", [])
                        if isinstance(p, dict) and p.get("locator") == wanted]
            if not any(passage_matches(entry["quote"], p) for p in passages):
                findings.append({"kind": "quote-missing", **where,
                                 "detail": f"the quote was not found in the passage Claude Code WebFetch returned from {entry['url']}"})
    return report


# ---------------------------------------------------------------------------
# Issues


def issue_findings(findings: list[dict]) -> list[dict]:
    """Findings that justify an issue. not-fetchable and pinned-changed only accompany an overdue item."""
    kinds = {f["kind"] for f in findings}
    if not kinds & ISSUE_FINDINGS:
        return []
    return findings


def issue_label(findings: list[dict]) -> str:
    return "drift" if any(f["kind"] == "quote-missing" for f in findings) else "stale"


def issue_subject(findings: list[dict]) -> str:
    """The findings, in order of first appearance: "overdue, quote missing"."""
    return ", ".join(dict.fromkeys(f["kind"].replace("-", " ") for f in findings))


def fingerprint(findings: list[dict]) -> str:
    canonical = json.dumps(sorted((f["kind"], f.get("source", 0), f["detail"]) for f in findings))
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


FINGERPRINT_RE = re.compile(r"<!-- findings:([0-9a-f]{16}) -->")


def issue_body(item_id: str, path: str, findings: list[dict], date: str, run_url: str | None, synthesis: bool = False) -> str:
    marker = (SYNTHESIS_MARKER if synthesis else MARKER).format(id=item_id)
    lines = [marker, f"<!-- findings:{fingerprint(findings)} -->", f"{'Synthesis' if synthesis else 'Item'}: `{path}`", ""]
    lines.append(f"Findings from the freshness scan on {date}" + (f" ([run]({run_url}))" if run_url else "") + ":")
    lines.append("")
    for f in findings:
        where = f" (source {f['source']})" if "source" in f else ""
        lines.append(f"- **{f['kind']}**{where}: {f['detail']}")
    if synthesis:
        lines += [
            "",
            "Next step: re-read the cited items, have a verifier that does not share the writer's context check each principle "
            "against them, and update `verified_at` only after that check (ADR 0012). The weekly agent run does not pick this issue up.",
            "",
            "The scan updates this issue and closes it when the findings are gone.",
        ]
        return "\n".join(lines)
    lines += [
        "",
        "Next step: open the sources, re-verify the item, and update `verified_at` only after opening them (ADR 0001, principle 1). "
        "If a source cannot be fetched, check it by hand; never work around the refusal (ADR 0003).",
        "",
        "The scan updates this issue and closes it when the findings are gone.",
    ]
    return "\n".join(lines)


def plan_sync(report: dict, open_issues: list[dict], run_url: str | None, max_new: int = MAX_NEW_ISSUES) -> list[dict]:
    """Pure planning step: decide which issues to create, update, or close."""
    by_key: dict[tuple[bool, str], dict] = {}
    held: set[tuple[bool, str]] = set()  # items with an open content-fix issue (ADR 0014)
    for issue in open_issues:
        for synthesis, regex in ((False, MARKER_RE), (True, SYNTHESIS_MARKER_RE)):
            match = regex.search(issue.get("body") or "")
            if match and "content-fix" in issue.get("labels", []):
                held.add((synthesis, match.group(1)))
            elif match:
                by_key.setdefault((synthesis, match.group(1)), issue)
    entries = [(False, i, d) for i, d in sorted(report["items"].items())]
    entries += [(True, i, d) for i, d in sorted(report.get("syntheses", {}).items())]
    actions: list[dict] = []
    created = 0
    for synthesis, item_id, data in entries:
        findings = issue_findings(data["findings"])
        issue = by_key.get((synthesis, item_id))
        if (synthesis, item_id) in held:
            # One open issue per item (AGENTS.md): the scan looks again after the content-fix issue closes.
            if findings and issue is None:
                actions.append({"action": "skip", "item": item_id})
            continue
        if findings:
            label = issue_label(findings)
            body = issue_body(item_id, data["path"], findings, report["date"], run_url, synthesis)
            title = issue_title(label, area_of(data["path"]), issue_subject(findings), item_id)
            if issue is None:
                if created < max_new:
                    actions.append({"action": "create", "item": item_id, "title": title, "label": label, "body": body})
                    created += 1
                continue
            labels = set(issue.get("labels", []))
            old = FINGERPRINT_RE.search(issue.get("body") or "")
            retitle = issue.get("title") not in (None, title)
            if old is None or old.group(1) != fingerprint(findings) or label not in labels or retitle:
                actions.append({"action": "update", "item": item_id, "number": issue["number"], "label": label, "title": title,
                                "body": body, "remove_label": sorted(({"stale", "drift"} - {label}) & labels)})
        elif issue is not None:
            actions.append({"action": "close", "item": item_id, "number": issue["number"]})
    return actions


def _gh(args: list[str], stdin: str | None = None) -> str:
    return subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, check=True).stdout


def list_open_issues(repo: str) -> list[dict]:
    issues: dict[int, dict] = {}
    for label in ("stale", "drift", "content-fix"):
        out = _gh(["api", "--paginate", f"repos/{repo}/issues?state=open&labels={label}&per_page=100",
                   "--jq", ".[] | select(has(\"pull_request\") | not) | {number, title, body, labels: [.labels[].name]}"])
        for line in out.splitlines():
            if line.strip():
                issue = json.loads(line)
                issues[issue["number"]] = issue
    return list(issues.values())


def apply_actions(repo: str, actions: list[dict]) -> None:
    for a in actions:
        if a["action"] == "create":
            _gh(["issue", "create", "-R", repo, "--title", a["title"], "--label", a["label"], "--assignee", repo.split("/")[0],
                 "--body-file", "-"], a["body"])
        elif a["action"] == "update":
            args = ["issue", "edit", str(a["number"]), "-R", repo, "--body-file", "-", "--add-label", a["label"], "--title", a["title"]]
            for label in a["remove_label"]:
                args += ["--remove-label", label]
            _gh(args, a["body"])
        elif a["action"] == "close":
            _gh(["issue", "close", str(a["number"]), "-R", repo, "--comment", "The freshness scan found nothing left to do for this item."])


# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p_scan = sub.add_parser("scan")
    p_scan.add_argument("--report", type=Path, required=True)
    p_scan.add_argument("--state", type=Path)
    p_scan.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
    p_plan = sub.add_parser("claude-code-plan")
    p_plan.add_argument("--report", type=Path, required=True)
    p_plan.add_argument("--out", type=Path, required=True)
    p_plan.add_argument("--event", default="")
    p_sync = sub.add_parser("sync")
    p_sync.add_argument("--report", type=Path, required=True)
    p_sync.add_argument("--claude-code", type=Path, help="the Claude Code channel's result; missing means it did not run")
    p_sync.add_argument("--repo", required=True)
    p_sync.add_argument("--run-url")
    p_sync.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.command == "scan":
        state = json.loads(args.state.read_text()) if args.state and args.state.exists() else {}
        report, new_state = scan(ROOT, args.today, Fetcher(), state, os.environ.get("GH_TOKEN"))
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n")
        if args.state:
            args.state.parent.mkdir(parents=True, exist_ok=True)
            args.state.write_text(json.dumps(new_state, indent=2) + "\n")
        scanned = {**report["items"], **report["syntheses"]}
        flagged = [i for i, d in scanned.items() if issue_findings(d["findings"])]
        print(f"scanned {len(report['items'])} items and {len(report['syntheses'])} syntheses; "
              f"{len(flagged)} need an issue: {', '.join(flagged) or 'none'}")
        return 0

    if args.command == "claude-code-plan":
        plan = claude_code_plan(json.loads(args.report.read_text()))
        if plan and not window.is_open(args.event):
            print(window.NOTE)
            plan = []
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(plan, indent=2) + "\n")
        print(f"{len(plan)} Anthropic pages for the Claude Code channel")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            schema = json.loads(CLAUDE_CODE_SCHEMA.read_text())
            schema.pop("$schema", None)
            with open(output, "a") as fh:
                fh.write(f"count={len(plan)}\ntools={allowed_tools(plan)}\nschema={json.dumps(schema, separators=(',', ':'))}\n")
        return 0

    report = json.loads(args.report.read_text())
    if args.claude_code is not None:
        result = None
        if args.claude_code.exists():
            try:
                result = json.loads(args.claude_code.read_text())
            except ValueError:
                print(f"::warning::{args.claude_code} is not JSON; treating the Claude Code channel as not run")
        report = merge_claude_code(report, result)
    actions = plan_sync(report, list_open_issues(args.repo), args.run_url)
    for a in actions:
        print(f"{a['action']}: {a['item']}" + (f" (#{a['number']})" if "number" in a else ""))
    if not args.dry_run:
        apply_actions(args.repo, actions)
    return 0


if __name__ == "__main__":
    sys.exit(main())
