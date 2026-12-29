"""Deterministic steps of the weekly agent run (.github/workflows/agent.yml, issue #32).

The LLM steps (writer, verifier) run in the workflow with read-only tools. This script does
everything around them, without an LLM:

- pick:         choose `stage:ready` stale/drift/content-fix/candidate issues by the AGENTS.md rule, or, in a run the
                owner dispatches with a list of issues, those issues without the open pull request limit.
- prepare:      fetch the item's sources (or, for a candidate, the URLs in the issue) with
                scripts/fetcher.py into .cache/agent (never uploaded).
- check-quotes: write the proposed item from the writer's JSON and check its quotes against the sources.
- accept-fix:   after a failed verification, replace the proposal with the writer's correction if it is usable.
- publish:      apply the proposal, validate, commit through the GitHub API, open a pull request,
                and enable auto-merge when merge_gate and the evaluation gate find no reason (ADR 0005).
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import freshness  # noqa: E402
import japanese_terms  # noqa: E402
import validate  # noqa: E402
import window  # noqa: E402
from fetcher import Fetcher  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / ".cache" / "agent"
KIND_LABELS = ("stale", "drift", "content-fix")
MAX_OPEN_AGENT_PRS = 3
BRANCH_PREFIX = "agent/"
BLOCKED_RE = re.compile(r"Blocked by #(\d+)", re.I)
CLOSES_RE = re.compile(r"\bCloses #(\d+)", re.I)
PROPOSED_ID_RE = re.compile(r"Proposed (?:item )?ID[^`\n]*\n*\s*`([a-z0-9]+(?:-[a-z0-9]+)*)`", re.I)
URL_RE = re.compile(r"https://[^\s)<>\]`'\"]+")
OWN_REPO_PREFIX = "https://github.com/hassaku63/autopractices"
MAX_CANDIDATE_SOURCES = 3
ITEM_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
GATE_CODE_RE = re.compile(r"(?:^|\s)\[([a-z]+(?:-[a-z]+)*)\]")
# Items are dated in the owner's time zone; runners use UTC.
DATE_ZONE = ZoneInfo("Asia/Tokyo")
# Files that leave the work job in the artifact. None of them holds page text (ADR 0003).
ARTIFACT_FILES = ("issue.json", "manifest.json", "proposal.json", "verdict.json", "verdict_first.json", "quotes.json", "usage.json")


# ---------------------------------------------------------------------------
# pick


def choose(issues: list[dict], open_agent_prs: list[dict], is_open, limit: int = MAX_OPEN_AGENT_PRS,
           only: list[int] | None = None) -> list[dict]:
    """issues: open issues with number, created_at, labels, body. is_open(n) tells whether issue n is open.
    only: the issues the owner listed in a dispatched run; then open agent pull requests use no slots."""
    if only:
        issues = [i for i in issues if i["number"] in only]
        slots = len(only)
    else:
        slots = max(0, limit - len(open_agent_prs))
    in_progress = {int(n) for pr in open_agent_prs for n in CLOSES_RE.findall(pr.get("body") or "")}
    picked = []
    for issue in issues:
        labels = set(issue["labels"])
        if "stage:ready" not in labels or "needs-decision" in labels or issue["number"] in in_progress:
            continue
        body = issue.get("body") or ""
        if labels & set(KIND_LABELS):
            match = freshness.MARKER_RE.search(body)
            if not match:
                continue
            item = match.group(1)
        elif "candidate" in labels:
            match = PROPOSED_ID_RE.search(body)
            item = match.group(1) if match else ""
        else:
            continue
        if any(is_open(int(n)) for n in BLOCKED_RE.findall(body)):
            continue
        picked.append({"issue": issue["number"], "item": item, "_key": ("priority:high" not in labels, issue["created_at"])})
    picked.sort(key=lambda p: p["_key"])
    return [{k: v for k, v in p.items() if k != "_key"} for p in picked[:slots]]


def parse_issues(text: str) -> list[int]:
    """Issue numbers from the dispatch input, such as "105, 106 #107". Empty means pick by rule."""
    if not re.fullmatch(r"[\s,#\d]*", text or ""):
        raise SystemExit(f"issues must be issue numbers separated by commas or spaces, not {text!r}")
    return list(dict.fromkeys(int(n) for n in re.findall(r"\d+", text or "")))


def _gh(args: list[str], stdin: str | None = None) -> str:
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"gh {' '.join(args[:3])} failed: {result.stderr.strip()}", file=sys.stderr)
        result.check_returncode()
    return result.stdout


def _gh_json(args: list[str], payload: dict | None = None):
    out = _gh(["api", *args, *(["--input", "-"] if payload is not None else [])], json.dumps(payload) if payload is not None else None)
    return json.loads(out) if out.strip() else None


def _lines(out: str) -> list[dict]:
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def pick_main(repo: str, only: list[int] | None = None) -> list[dict]:
    issues = _lines(_gh(["api", "--paginate", f"repos/{repo}/issues?state=open&labels=stage:ready&per_page=100",
                         "--jq", '.[] | select(has("pull_request") | not) | {number, created_at, body, labels: [.labels[].name]}']))
    prs = _lines(_gh(["api", "--paginate", f"repos/{repo}/pulls?state=open&per_page=100",
                      "--jq", f'.[] | select(.head.ref | startswith("{BRANCH_PREFIX}")) | {{number, body}}']))

    def is_open(number: int) -> bool:
        return _gh(["api", f"repos/{repo}/issues/{number}", "--jq", ".state"]).strip() == "open"

    picked = choose(issues, prs, is_open, only=only)
    skipped = sorted(set(only or ()) - {p["issue"] for p in picked})
    if skipped:
        print(f"not picked (not open and ready, needs a decision, blocked, or has an open agent pull request): {skipped}")
    return picked


# ---------------------------------------------------------------------------
# prepare


FINDING_KIND_RE = re.compile(r"^- \*\*([a-z-]+)\*\*", re.M)
OVERDUE_ONLY = {
    "outcome": "unchanged", "item_markdown": "",
    "summary_en": "Overdue only, with every source fetched and none moved: the writer was not run (ADR 0010). "
                  "The verifier checks the unchanged item against the freshly fetched sources.",
    "summary_ja": "期限切れのみで、source はすべて取得でき移動もないため、writer は実行していません（ADR 0010）。"
                  "verifier が、取得し直した source に照らして変更なしの item を確認します。",
}


def overdue_only(issue: dict, manifest: dict) -> bool:
    """A stale issue whose only finding is overdue, with every source fetched and none moved: nothing to write."""
    kinds = set(FINDING_KIND_RE.findall(issue.get("body") or ""))
    return (manifest["mode"] == "reverify" and "stale" in issue.get("labels", []) and kinds == {"overdue"}
            and all(s["outcome"] == "ok" and not s["moved"] for s in manifest["sources"]))


def readable_text(raw: str, content_type: str | None = None) -> str:
    """Page text for the agents to read: markup removed from HTML, original case and wording kept."""
    if (content_type and content_type in freshness.HTML_TYPES) or (not content_type and re.search(r"<(html|body|div|p)\b", raw[:20000], re.I)):
        extractor = freshness._TextExtractor()
        extractor.feed(raw)
        raw = " ".join(extractor.parts)
    return re.sub(r"\s+", " ", html.unescape(raw)).strip()


def item_path(root: Path, item_id: str) -> Path:
    if not ITEM_ID_RE.match(item_id):
        raise SystemExit(f"invalid item id {item_id!r}")
    matches = [p for p in (root / "practices").glob(f"*/{item_id}.md")]
    if len(matches) != 1:
        raise SystemExit(f"item {item_id!r} not found")
    return matches[0]


def candidate_urls(body: str) -> list[str]:
    urls = []
    for url in URL_RE.findall(body):
        url = url.rstrip(".,;:")
        if not url.startswith(OWN_REPO_PREFIX) and url not in urls:
            urls.append(url)
    return urls[:MAX_CANDIDATE_SOURCES]


def prepare(root: Path, item_id: str, issue: dict, fetcher: Fetcher, work: Path, new: bool = False, fix: bool = False) -> dict:
    """Re-verification: fetch the item's sources. New item (candidate issue): fetch the URLs in the issue.
    Content fix (content-fix issue): the same fetch as re-verification, and the writer is told the mode."""
    (work / "sources").mkdir(parents=True, exist_ok=True)
    (work / "issue.json").write_text(json.dumps(issue, ensure_ascii=False, indent=2), encoding="utf-8")
    if new:
        if item_id and not ITEM_ID_RE.match(item_id):
            raise SystemExit(f"invalid item id {item_id!r}")
        urls = candidate_urls(issue.get("body") or "")
        manifest = {"mode": "new", "item": item_id, "path": None, "sources": []}
    else:
        path = item_path(root, item_id)
        meta, _ = validate.split_frontmatter(path.read_text(encoding="utf-8"))
        (work / "item.md").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        urls = [source["url"] for source in meta["sources"]]
        manifest = {"mode": "content-fix" if fix else "reverify", "item": item_id, "path": str(path.relative_to(root)), "sources": []}
    for index, url in enumerate(urls, start=1):
        result = fetcher.fetch(url)
        entry = {
            "index": index, "url": url, "final_url": result.final_url, "outcome": result.outcome,
            "reason": result.reason, "moved": result.permanently_moved, "text_file": None,
        }
        if result.outcome == "ok" and result.text:
            text_file = work / "sources" / f"{index}.txt"
            text_file.write_text(readable_text(result.text, result.content_type), encoding="utf-8")
            entry["text_file"] = str(text_file.relative_to(root))
        manifest["sources"].append(entry)
    (work / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


# ---------------------------------------------------------------------------
# check-quotes


def check_quotes(item_text: str, manifest: dict, root: Path) -> list[dict]:
    meta, _ = validate.split_frontmatter(item_text)
    by_url = {s["url"]: s for s in manifest["sources"]} | {s["final_url"]: s for s in manifest["sources"]}
    results = []
    for index, source in enumerate(meta.get("sources", []), start=1):
        if not source.get("quote"):
            continue
        fetched = by_url.get(source["url"])
        if not fetched or not fetched["text_file"]:
            results.append({"source": index, "status": "unavailable"})
            continue
        text = (root / fetched["text_file"]).read_text(encoding="utf-8")
        found = freshness.compact(source["quote"]) in freshness.compact(text)
        results.append({"source": index, "status": "found" if found else "missing"})
    return results


# ---------------------------------------------------------------------------
# publish: dates, merge gate, pull request


def _frontmatter_bounds(text: str) -> tuple[int, int]:
    lines = text.split("\n")
    end = lines.index("---", 1)
    return 1, end


def finalize(old_text: str | None, new_text: str, manifest: dict, today: str, verified: bool) -> str:
    """Set dates the agents may not set: retrieved_at for sources fetched today, verified_at when
    the verifier passed, edited_at when anything but dates changed."""
    new_meta, new_body = validate.split_frontmatter(new_text)
    old_meta, old_body = validate.split_frontmatter(old_text) if old_text is not None else ({}, None)
    fetched_urls = {s["url"] for s in manifest["sources"] if s["outcome"] == "ok"}
    fetched_urls |= {s["final_url"] for s in manifest["sources"] if s["outcome"] == "ok"}
    refresh = {i for i, s in enumerate(new_meta["sources"]) if s["url"] in fetched_urls}
    edited = old_text is None or _strip_dates(old_meta) != _strip_dates(new_meta) or old_body.strip() != new_body.strip()

    lines = new_text.split("\n")
    start, end = _frontmatter_bounds(new_text)
    source_index = -1
    for n in range(start, end):
        line = lines[n]
        if re.match(r"\s*- url:", line):
            source_index += 1
        elif (m := re.match(r"(\s+)retrieved_at:\s*'?([0-9-]+)", line)) and source_index in refresh:
            lines[n] = f"{m.group(1)}retrieved_at: {max(today, m.group(2))}"
        elif (m := re.match(r"verified_at:\s*'?([0-9-]+)", line)) and (verified or old_text is None):
            lines[n] = f"verified_at: {max(today, m.group(1))}"
        elif (m := re.match(r"edited_at:\s*'?([0-9-]+)", line)) and edited:
            lines[n] = f"edited_at: {max(today, m.group(1))}"
        elif old_text is None and not verified and re.match(r"status:\s*active\s*$", line):
            # A new item the verifier did not pass enters as a draft; the owner promotes it in review.
            lines[n] = "status: draft"
    return "\n".join(lines)


def _strip_dates(meta: dict) -> dict:
    meta = json.loads(json.dumps(meta))
    for key in ("verified_at", "edited_at"):
        meta.pop(key, None)
    for source in meta.get("sources", []):
        source.pop("retrieved_at", None)
    return meta


STRENGTH_ORDER = {"school": 0, "consensus": 1, "official": 2}
AUTO_MERGE_NOTE = "Auto-merge: yes (verifier passed, every quote found; the owner reviews auto-merged items in the monthly health report, ADR 0005)."


def merge_gate(old_text: str | None, new_text: str, manifest: dict, verdict: dict | None, quotes: list[dict]) -> list[str]:
    """Reasons why the pull request needs owner review. Empty means auto-merge (ADR 0005).
    Each reason starts with a code in brackets: gate:<code> in audit/checks.yaml. The evaluation gate (ADR 0007) is added by publish."""
    reasons = []
    passed = bool(verdict) and verdict.get("verdict") == "pass"
    if old_text is None and not passed:
        reasons.append("[unverified-draft] proposed as `status: draft` because the verifier did not pass it; fix the problems and set `active`")
    if not passed:
        reasons.append("[verifier-not-pass] the verifier did not pass the item")
    if any(q["status"] != "found" for q in quotes):
        reasons.append("[quote-not-found] a quote was not found in its fetched source")
    if old_text is None:
        return reasons
    old_meta, _ = validate.split_frontmatter(old_text)
    new_meta, _ = validate.split_frontmatter(new_text)
    if new_meta.get("status") != old_meta.get("status") and new_meta.get("status") in ("deprecated", "retired"):
        reasons.append(f"[retired] the item becomes {new_meta.get('status')}")
    if STRENGTH_ORDER.get(new_meta.get("strength"), 0) > STRENGTH_ORDER.get(old_meta.get("strength"), 0):
        reasons.append(f"[strength-raised] strength raised from {old_meta.get('strength')} to {new_meta.get('strength')}")
    if (new_meta.get("id"), new_meta.get("domain")) != (old_meta.get("id"), old_meta.get("domain")):
        reasons.append("[identity-changed] the item's id or domain changed")
    return reasons


def commit_files(repo: str, branch: str, files: dict[str, str], message: str, remove: list[str] = ()) -> str:
    base = _gh_json([f"repos/{repo}/git/ref/heads/main"])["object"]["sha"]
    base_tree = _gh_json([f"repos/{repo}/git/commits/{base}"])["tree"]["sha"]
    tree = _gh_json([f"repos/{repo}/git/trees", "-X", "POST"], {
        "base_tree": base_tree,
        "tree": [{"path": p, "mode": "100644", "type": "blob", "content": c} for p, c in files.items()]
        + [{"path": p, "mode": "100644", "type": "blob", "sha": None} for p in remove],
    })["sha"]
    commit = _gh_json([f"repos/{repo}/git/commits", "-X", "POST"], {"message": message, "tree": tree, "parents": [base]})["sha"]
    # A branch left by an earlier run that failed before opening its pull request is replaced.
    # pick skips issues that already have an open agent pull request, so no open one is overwritten.
    exists = subprocess.run(["gh", "api", f"repos/{repo}/git/ref/heads/{branch}"], capture_output=True, text=True).returncode == 0
    if exists:
        _gh_json([f"repos/{repo}/git/refs/heads/{branch}", "-X", "PATCH"], {"sha": commit, "force": True})
    else:
        _gh_json([f"repos/{repo}/git/refs", "-X", "POST"], {"ref": f"refs/heads/{branch}", "sha": commit})
    return commit


STEP_NAMES = {"writer": "writer", "writer_retry": "writer (second attempt)", "verifier": "verifier",
              "writer_fix": "writer (after a failed verification)", "verifier_fix": "verifier (of the corrected proposal)"}


def _num(value, fmt: str = "{:,}") -> str:
    return "-" if value is None else fmt.format(value)


def usage_section(usage: list[dict]) -> str:
    """The Agent run section: numbers from usage.json (scripts/health.py usage). Cost is the API-equivalent
    figure the CLI reports; runs use the owner's subscription (ADR 0005)."""
    if not usage:
        return "No usage records (no LLM step ran, or its execution file was missing)."
    rows = [
        f"| {STEP_NAMES.get(u.get('step'), u.get('step'))} | {_num(u.get('duration_ms') and u['duration_ms'] / 60000, '{:.1f}')} "
        f"| {_num(u.get('num_turns'))} | {_num(u.get('total_cost_usd'), '{:.2f}')} | {_num(u.get('input_tokens'))} "
        f"| {_num(u.get('output_tokens'))} | {_num(u.get('cache_read_input_tokens'))} |"
        for u in usage
    ]
    return "\n".join([
        "| Step | Minutes | Turns | Cost (USD, API-equivalent) | Input tokens | Output tokens | Cache read tokens |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *rows,
    ])


def pr_body(issue: int, manifest: dict, proposal: dict, verdict: dict | None, quotes: list[dict], reasons: list[str], today: str,
            run_url: str | None, usage: list[dict] | None = None, first: dict | None = None) -> str:
    sources = "\n".join(
        f"- [{s['index']}] {s['url']}: {s['outcome']}" + (f" ({s['reason']})" if s["reason"] else "")
        + (f", moved permanently to {s['final_url']}" if s["moved"] else "")
        for s in manifest["sources"]
    )
    claims = "\n".join(
        f"- {'supported' if c['supported'] else 'NOT supported'}: {c['text']}" + (f" ({c['note']})" if c.get("note") else "")
        for c in (verdict or {}).get("claims", [])
    ) or "- (no verdict)"
    problems = "\n".join(f"- {p}" for p in (verdict or {}).get("problems", [])) or "- none"
    if first:
        problems += "\n\nThis is the second verdict. The first one was **fail**, and the writer corrected the item once. Problems of the first text:\n\n"
        problems += "\n".join(f"- {p}" for p in first.get("problems", [])) or "- none listed"
    quote_lines = "\n".join(f"- source {q['source']}: {q['status']}" for q in quotes) or "- no quotes"
    gate = AUTO_MERGE_NOTE if not reasons else "Auto-merge: no. Needs owner review because:\n" + "\n".join(f"- {r}" for r in reasons)
    return f"""Closes #{issue}

## Summary

{proposal['summary_en']}

## Items touched

- `{manifest['item']}` (`{manifest['path']}`)

## Sources opened ({today}, by `scripts/fetcher.py`)

{sources}

## Verifier result

Verdict: **{(verdict or {}).get('verdict', 'missing')}** (separate session; saw only the proposed item and the fetched sources).

{claims}

Problems:

{problems}

Quote check (deterministic, whitespace-insensitive):

{quote_lines}

## Merge gate

{gate}

## Not verified

- Sources that were not fetchable are listed above; nothing from them was checked.

## Agent run

{usage_section(usage or [])}

Run: {run_url or 'local'}

---
Generated by the weekly agent run (`.github/workflows/agent.yml`).
"""


def try_item(root: Path, rel_path: str, text: str, today: str) -> tuple[list[str], dict[str, str]]:
    """Validate the repository with `text` at `rel_path`, then restore it. Returns the errors and the
    files to commit (the item and the domain's generated files that changed: README index, plugin skill)."""
    path = root / rel_path
    old_text = path.read_text(encoding="utf-8") if path.exists() else None
    generated = [path.parent / "README.md", validate.skill_path(root, path.parent.name)]
    old_generated = {g: g.read_text(encoding="utf-8") if g.exists() else None for g in generated}
    try:
        path.write_text(text, encoding="utf-8")
        report = validate.run(root, None, True, dt.date.fromisoformat(today))
        files = {rel_path: text}
        for g, old in old_generated.items():
            new = g.read_text(encoding="utf-8") if g.exists() else None
            if new is not None and new != old:
                files[g.relative_to(root).as_posix()] = new
    finally:
        if old_text is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(old_text, encoding="utf-8")
        for g, old in old_generated.items():
            if old is None:
                g.unlink(missing_ok=True)
            else:
                g.write_text(old, encoding="utf-8")
    return [msg for _, msg in report.errors], files


def proposal_path(root: Path, manifest: dict, proposal: dict) -> str | None:
    """Where the proposed item goes, or None if a new item's id or domain is invalid."""
    if manifest.get("mode") != "new":
        return manifest["path"]
    try:
        meta, _ = validate.split_frontmatter(proposal["item_markdown"])
        item_id, domain = str(meta["id"]), str(meta["domain"])
    except (ValueError, KeyError, TypeError):
        return None
    if not ITEM_ID_RE.match(item_id) or not ITEM_ID_RE.match(domain) or not (root / "practices" / domain).is_dir():
        return None
    return f"practices/{domain}/{item_id}.md"


def check_proposal(root: Path, manifest: dict, proposal: dict, today: str) -> list[str]:
    """Errors for the writer to fix before the verifier runs: words in the Japanese summary that are ruled out, and, for
    an update, the item's validation errors. Empty when there are none."""
    words = [f"summary_ja has a word that {japanese_terms.TERMS} rules out: {w}"
             for w in japanese_terms.found(proposal.get("summary_ja", ""), japanese_terms.banned())]
    return words + check_item(root, manifest, proposal, today)


def check_item(root: Path, manifest: dict, proposal: dict, today: str) -> list[str]:
    if proposal["outcome"] != "update":
        return []
    rel = proposal_path(root, manifest, proposal)
    if rel is None:
        return ["the frontmatter needs a valid id and an existing domain"]
    if manifest.get("mode") == "new" and (root / rel).exists():
        return [f"{rel} already exists; propose a different id or return needs-owner"]
    old_text = None if manifest.get("mode") == "new" else (root / rel).read_text(encoding="utf-8")
    text = proposal["item_markdown"] if proposal["item_markdown"].endswith("\n") else proposal["item_markdown"] + "\n"
    text = finalize(old_text, text, manifest, today, verified=True)
    errors, _ = try_item(root, rel, text, today)
    return errors


def proposed_text(proposal: dict, manifest: dict, work: Path) -> str:
    if proposal["outcome"] == "update":
        return proposal["item_markdown"]
    return "" if manifest.get("mode") == "new" else (work / "item.md").read_text(encoding="utf-8")


def accept_fix(root: Path, work: Path, raw: str, today: str) -> list[str]:
    """Replace the proposal with the writer's correction. Reasons why it is not usable; then the first proposal and its verdict stay."""
    try:
        proposal = json.loads(raw)
    except json.JSONDecodeError:
        return ["the writer returned no structured output"]
    if proposal["outcome"] != "update":
        return [f"the writer returned {proposal['outcome']}: {proposal['summary_en']}"]
    manifest = json.loads((work / "manifest.json").read_text(encoding="utf-8"))
    errors = check_proposal(root, manifest, proposal, today)
    if errors:
        return errors
    quotes = check_quotes(proposal["item_markdown"], manifest, root)
    (work / "proposal.json").write_text(raw, encoding="utf-8")
    (work / "proposed.md").write_text(proposal["item_markdown"], encoding="utf-8")
    (work / "quotes.json").write_text(json.dumps(quotes, indent=2), encoding="utf-8")
    (work / "verdict.json").unlink()  # the next verifier must not see the first verdict
    return []


def publish_one(repo: str, art: Path, root: Path, today: str, run_url: str | None) -> str:
    issue = json.loads((art / "issue.json").read_text(encoding="utf-8"))
    manifest = json.loads((art / "manifest.json").read_text(encoding="utf-8"))
    proposal = json.loads((art / "proposal.json").read_text(encoding="utf-8"))
    verdict_file = art / "verdict.json"
    verdict = json.loads(verdict_file.read_text(encoding="utf-8")) if verdict_file.exists() else None
    first_file = art / "verdict_first.json"
    first = json.loads(first_file.read_text(encoding="utf-8")) if first_file.exists() else None
    quotes_file = art / "quotes.json"
    quotes = json.loads(quotes_file.read_text(encoding="utf-8")) if quotes_file.exists() else []
    usage_file = art / "usage.json"
    usage = json.loads(usage_file.read_text(encoding="utf-8")) if usage_file.exists() else []
    number = issue["issue"]
    summary_ja = japanese_terms.summary(proposal["summary_ja"])

    new = manifest.get("mode") == "new"
    fix = manifest.get("mode") == "content-fix"
    # A content-fix without a change is not "already up to date": the verifier is not stable on the sentences a finding
    # names, so the owner reads the finding. A bumped date must not close it either.
    if proposal["outcome"] == "needs-owner" or ((new or fix) and proposal["outcome"] != "update"):
        _gh(["issue", "comment", str(number), "-R", repo, "--body-file", "-"],
            f"The weekly agent run could not resolve this without an owner decision.\n\n{proposal['summary_en']}\n\n"
            f"## 日本語の要約\n\n{summary_ja}\n\nRun: {run_url or 'local'}\n")
        _gh(["issue", "edit", str(number), "-R", repo, "--add-label", "needs-decision", "--remove-label", "stage:ready",
             "--add-assignee", repo.split("/")[0]])
        return f"#{number}: needs owner decision"

    if new:
        try:
            meta, _ = validate.split_frontmatter(proposal["item_markdown"])
            item_id, domain = str(meta["id"]), str(meta["domain"])
        except (ValueError, KeyError, TypeError) as err:
            meta, item_id, domain = {}, "", ""
            print(f"#{number}: proposal has no valid frontmatter ({err})")
        if not ITEM_ID_RE.match(item_id) or not ITEM_ID_RE.match(domain) or not (root / "practices" / domain).is_dir():
            _gh(["issue", "comment", str(number), "-R", repo, "--body-file", "-"],
                f"The weekly agent run produced an item without a valid id or domain, so no pull request was opened.\n\nRun: {run_url or 'local'}\n")
            return f"#{number}: invalid new item"
        manifest = dict(manifest, item=item_id, path=f"practices/{domain}/{item_id}.md")
        path = root / manifest["path"]
        if path.exists():
            _gh(["issue", "comment", str(number), "-R", repo, "--body-file", "-"],
                f"The weekly agent run proposed `{item_id}`, which already exists, so no pull request was opened.\n\nRun: {run_url or 'local'}\n")
            return f"#{number}: item exists"
        old_text = None
    else:
        path = root / manifest["path"]
        old_text = path.read_text(encoding="utf-8")
    new_text = old_text if proposal["outcome"] == "unchanged" else proposal["item_markdown"]
    if not new_text.endswith("\n"):
        new_text += "\n"
    verified = bool(verdict and verdict.get("verdict") == "pass")
    new_text = finalize(old_text, new_text, manifest, today, verified)

    errors, files = try_item(root, manifest["path"], new_text, today)
    if errors:
        errors = "\n".join(f"- {msg}" for msg in errors)
        _gh(["issue", "comment", str(number), "-R", repo, "--body-file", "-"],
            f"The weekly agent run produced an item that fails validation, so no pull request was opened.\n\n{errors}\n\nRun: {run_url or 'local'}\n")
        return f"#{number}: validation failed"

    reasons = merge_gate(old_text, new_text, manifest, verdict, quotes)
    if not reasons:
        import evaluate  # imports this module, so not at the top
        reasons = evaluate.gate_reasons(repo, root, os.environ.get("VERIFIER_MODEL", ""))
    # The monthly health report counts these codes from the run log (audit/checks.yaml).
    print(f"#{number}: gate {sorted(set(GATE_CODE_RE.findall(' '.join(reasons))))}")
    if new_text == old_text:
        if reasons:
            problems = "\n".join(f"- {p}" for p in (verdict or {}).get("problems", [])) or "- none listed"
            _gh(["issue", "comment", str(number), "-R", repo, "--body-file", "-"],
                "The weekly agent run made no change but could not confirm the item:\n\n"
                + "\n".join(f"- {r}" for r in reasons)
                + f"\n\n## Verifier problems\n\n{problems}\n\n## Writer summary\n\n{proposal['summary_en']}"
                + f"\n\n## 日本語の要約（writer）\n\n{summary_ja}\n\nRun: {run_url or 'local'}\n")
            _gh(["issue", "edit", str(number), "-R", repo, "--add-label", "needs-decision", "--remove-label", "stage:ready",
                 "--add-assignee", repo.split("/")[0]])
            return f"#{number}: no change, needs owner decision"
        _gh(["issue", "close", str(number), "-R", repo, "--reason", "completed", "--comment",
             f"Re-verified on {today}: the verifier passed and every quote was found; the item is already up to date, so no pull request is needed.\n\n"
             f"{proposal['summary_en']}\n\nRun: {run_url or 'local'}"])
        return f"#{number}: already up to date, closed"
    branch = f"{BRANCH_PREFIX}{manifest['item']}-{number}"
    verb = "Add" if new else "Fix" if fix else "Re-verify"
    commit_files(repo, branch, files, f"{verb} {manifest['item']}\n\nCloses #{number}")
    body = pr_body(number, manifest, proposal, verdict, quotes, reasons, today, run_url, usage, first)
    url = _gh(["pr", "create", "-R", repo, "--base", "main", "--head", branch,
               "--title", f"{verb} {manifest['item']}", "--body-file", "-"], body).strip()
    _gh(["pr", "comment", url, "-R", repo, "--body-file", "-"], f"## 日本語の要約\n\n{summary_ja}\n")
    if not reasons:
        _gh(["pr", "merge", url, "-R", repo, "--squash", "--auto"])
    return f"#{number}: {url}" + (" (auto-merge)" if not reasons else " (owner review)")


# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("pick")
    p.add_argument("--repo", required=True)
    p.add_argument("--event", default="")
    p.add_argument("--issues", default="", help="issue numbers from a dispatched run; empty: pick by rule")
    p = sub.add_parser("prepare")
    p.add_argument("--item", required=True)
    p.add_argument("--issue", type=int, required=True)
    p.add_argument("--repo", required=True)
    sub.add_parser("check-quotes")
    p = sub.add_parser("check-proposal")
    p.add_argument("--today", default=dt.datetime.now(DATE_ZONE).date().isoformat())
    p = sub.add_parser("accept-fix")
    p.add_argument("--today", default=dt.datetime.now(DATE_ZONE).date().isoformat())
    p = sub.add_parser("publish")
    p.add_argument("--repo", required=True)
    p.add_argument("--artifacts", type=Path, required=True)
    p.add_argument("--run-url")
    p.add_argument("--today", default=dt.datetime.now(DATE_ZONE).date().isoformat())
    args = parser.parse_args(argv)

    if args.command == "pick":
        if not window.has_turn(args.event):
            picked = []
        else:
            picked = pick_main(args.repo, parse_issues(args.issues))
        print(f"picked: {picked}")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write(f"matrix={json.dumps(picked)}\ncount={len(picked)}\n")
        return 0

    if args.command == "prepare":
        issue = _gh_json([f"repos/{args.repo}/issues/{args.issue}", "--jq", "{number, title, body, labels: [.labels[].name]}"])
        new = "candidate" in issue["labels"]
        fix = "content-fix" in issue["labels"]
        if not new and freshness.MARKER.format(id=args.item) not in (issue.get("body") or ""):
            raise SystemExit(f"issue #{args.issue} is not about {args.item}")
        manifest = prepare(ROOT, args.item, {"issue": args.issue, "title": issue["title"], "body": issue["body"]}, Fetcher(), WORK, new=new, fix=fix)
        print(json.dumps({s["index"]: s["outcome"] for s in manifest["sources"]}))
        skip = overdue_only(issue, manifest)
        if skip:
            (WORK / "proposal.json").write_text(json.dumps(OVERDUE_ONLY, ensure_ascii=False, indent=2), encoding="utf-8")
            print("overdue only: the writer is skipped")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write(f"skip_writer={'true' if skip else 'false'}\n")
        return 0

    if args.command == "check-quotes":
        proposal = json.loads((WORK / "proposal.json").read_text(encoding="utf-8"))
        manifest = json.loads((WORK / "manifest.json").read_text(encoding="utf-8"))
        proposed = proposed_text(proposal, manifest, WORK)
        (WORK / "proposed.md").write_text(proposed, encoding="utf-8")
        quotes = check_quotes(proposed, manifest, ROOT) if proposed else []
        (WORK / "quotes.json").write_text(json.dumps(quotes, indent=2), encoding="utf-8")
        print(json.dumps(quotes))
        return 0

    if args.command == "check-proposal":
        proposal = json.loads((WORK / "proposal.json").read_text(encoding="utf-8"))
        manifest = json.loads((WORK / "manifest.json").read_text(encoding="utf-8"))
        errors = check_proposal(ROOT, manifest, proposal, args.today)
        (WORK / "validation.txt").write_text("".join(f"- {e}\n" for e in errors), encoding="utf-8")
        print("\n".join(errors) or "valid")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write(f"valid={'false' if errors else 'true'}\n")
        return 0

    if args.command == "accept-fix":
        reasons = accept_fix(ROOT, WORK, os.environ.get("PROPOSAL", ""), args.today)
        print("\n".join(["the correction is not usable; the first proposal stays:", *reasons]) if reasons else "the correction replaces the first proposal")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write(f"usable={'false' if reasons else 'true'}\n")
        return 0

    if args.command == "publish":
        results = []
        # download-artifact extracts a single matching artifact without a subdirectory, so look for issue.json.
        arts = sorted({p.parent for p in args.artifacts.rglob("issue.json")}) if args.artifacts.is_dir() else []
        for art in arts:
            if not (art / "proposal.json").exists():
                results.append(f"{art.name}: no proposal (the work job failed)")
                continue
            results.append(publish_one(args.repo, art, ROOT, args.today, args.run_url))
        print("\n".join(results) or "nothing to publish")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
