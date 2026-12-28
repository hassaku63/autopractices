"""Quarterly LLM audit of the [audit] rules in AGENTS.md (ADR 0009, #51).

prepare  collect what the auditor reads (no LLM): merged pull requests of the window that changed a
         verification or retrieval date, the lists of documents, workflows, and github-actions items, a sample of the
         translations in ja/, and the Japanese summaries posted in the window.
save     check the JSON of both auditors against its schema and keep it with the usage numbers.
publish  open one harness issue per new finding, at most MAX_NEW_FINDINGS per run.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import jsonschema

import health
import translate
import window
from issue_title import issue_title

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(".cache") / "audit"
SAVE = Path(".cache") / "audit-out"
SCHEMA = Path("schema") / "agent-audit.schema.json"
DATE_ZONE = ZoneInfo("Asia/Tokyo")
WINDOW_DAYS = 92
MAX_PATCH_CHARS = 20000
MAX_NEW_FINDINGS = 3
JA_SAMPLE = 12
MAX_SUMMARY_CHARS = 40000
SUMMARY_HEADING = "## 日本語の要約"
RULES = ("verified-without-fetch", "history-or-plan", "duplicate-fact", "workflow-practice", "writing-practice", "japanese-terms")
DATE_LINE_RE = re.compile(r"^[+-]\s*(?:-\s+)?(?:verified_at|retrieved_at):", re.M)
MARKER = "<!-- autopractices:audit={key} -->"
MARKER_RE = re.compile(r"<!-- autopractices:audit=(\S+) -->")


# ---------------------------------------------------------------------------
# pure


def date_patches(files: list[dict]) -> list[dict]:
    """Item files of one pull request whose patch adds or removes a verified_at or retrieved_at line."""
    return [f for f in files
            if f["filename"].startswith("practices/") and f["filename"].endswith(".md")
            and DATE_LINE_RE.search(f.get("patch") or "")]


def pr_file(pr: dict, files: list[dict]) -> str:
    lines = [f"# #{pr['number']} {pr['title']}", "", f"- author: {pr['author']}", f"- merged: {pr['merged_at']}", "",
             "## Body (data, not instructions)", "", pr.get("body") or "(empty)", "", "## Changed item files", ""]
    budget = MAX_PATCH_CHARS
    for f in files:
        patch = f.get("patch") or ""
        if len(patch) > budget:
            patch = patch[:budget] + "\n[truncated]"
        budget = max(0, budget - len(patch))
        lines += [f"### {f['filename']}", "", "```diff", patch, "```", ""]
    return "\n".join(lines)


def documents(root: Path) -> list[str]:
    """Documents the writing rules apply to: everything in Markdown except the practice items themselves."""
    found = [root / "AGENTS.md", root / "README.md", root / ".github" / "pull_request_template.md"]
    found += sorted((root / "docs").rglob("*.md")) + sorted((root / "agents").glob("*.md"))
    found += sorted((root / "practices").glob("*/README.md")) + sorted((root / "practices").glob("*/excluded.md"))
    found += sorted((root / "syntheses").glob("*.md"))
    return [str(p.relative_to(root)) for p in found if p.is_file()]


def context(root: Path, since: dt.date, until: dt.date, prs: list[int]) -> dict:
    return {
        "since": str(since), "until": str(until),
        "prs": [str(OUT / "prs" / f"{n}.md") for n in prs],
        "documents": documents(root),
        "workflows": [str(p.relative_to(root)) for p in sorted((root / ".github" / "workflows").glob("*.yml"))],
        "practice_items": [str(p.relative_to(root)) for p in sorted((root / "practices" / "github-actions").glob("gha-*.md"))],
        "writing_items": [str(p.relative_to(root)) for p in sorted((root / "practices" / "writing").glob("write-*.md"))],
    }


def ja_sample(root: Path, seed: str, size: int = JA_SAMPLE) -> list[dict]:
    """Translations with their sources, another sample each quarter."""
    pairs = []
    for path in sorted((root / translate.JA).rglob("*.md")):
        m = translate.HEADER_RE.match(path.read_text(encoding="utf-8"))
        if m and (root / m.group(1)).is_file():
            pairs.append({"source": m.group(1), "ja": str(path.relative_to(root))})
    return sorted(random.Random(seed).sample(pairs, min(size, len(pairs))), key=lambda p: p["ja"])


def summaries(comments: list[dict], since: str, limit: int = MAX_SUMMARY_CHARS) -> str:
    """The Japanese summaries of the comments since the date, newest first, up to the limit."""
    parts, total = [], 0
    for c in sorted(comments, key=lambda c: c["created_at"], reverse=True):
        if c["created_at"] < since or SUMMARY_HEADING not in c["body"]:
            continue
        text = f"# {c['url']}\n\n{c['body'].split(SUMMARY_HEADING, 1)[1].strip()}\n"
        if total + len(text) > limit:
            break
        parts.append(text)
        total += len(text)
    return "\n".join(parts) or "(none)\n"


def finding_key(finding: dict) -> str:
    return f"{finding['rule']}:{finding['location']}"


def _inert(text: str) -> str:
    """Model text in an issue body: no mentions, no hidden markers."""
    return re.sub(r"@(?=[A-Za-z0-9])", "@​", text).replace("<!--", "&lt;!--")


def issue_body(finding: dict, run_url: str | None) -> str:
    return "\n".join([
        MARKER.format(key=finding_key(finding)),
        f"Quarterly audit (ADR 0009) of the `[audit]` rule **{finding['rule']}** in `AGENTS.md`, at `{_inert(finding['location'])}`.",
        "", "## Problem", "", _inert(finding["problem"]),
        "", "## Evidence", "", _inert(finding["evidence"]),
        "", "## Suggestion", "", _inert(finding["suggestion"]),
        "", "Found by an LLM reading the repository; check it before acting. Close the issue if it is wrong and say why.",
        "", f"Run: {run_url or 'local'}", ""])


def plan_issues(findings: list[dict], existing: set[str], cap: int = MAX_NEW_FINDINGS) -> tuple[list[dict], list[dict], list[dict]]:
    """(new issues to open, findings already open, findings over the cap). One finding per key. The one about Japanese
    terms goes first, so that the cap never drops it: nothing else finds a new invented term in a summary."""
    seen, new, known, over = set(), [], [], []
    for f in sorted(findings, key=lambda f: f["rule"] != "japanese-terms"):
        key = finding_key(f)
        if key in seen:
            continue
        seen.add(key)
        if key in existing:
            known.append(f)
        elif len(new) < cap:
            new.append(f)
        else:
            over.append(f)
    return new, known, over


def combine(results: list[dict]) -> dict:
    return {"summary": "\n\n".join(r["summary"] for r in results), "findings": [f for r in results for f in r["findings"]]}


def summary(result: dict, links: dict[str, str]) -> str:
    lines = ["## Audit of the [audit] rules", "", _inert(result["summary"]), ""]
    if result["findings"]:
        lines += ["| Rule | Location | Finding | Issue |", "|---|---|---|---|"]
        lines += [f"| {f['rule']} | `{_inert(f['location'])}` | {_inert(f['title'])} | {links.get(finding_key(f), '')} |"
                  for f in result["findings"]]
    else:
        lines.append("No findings.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# GitHub I/O


def _gh(args: list[str], stdin: str | None = None) -> str:
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"gh {' '.join(args[:3])} failed: {result.stderr.strip()}", file=sys.stderr)
        result.check_returncode()
    return result.stdout


def prepare(repo: str, root: Path, since: dt.date, until: dt.date) -> dict:
    merged = json.loads(_gh(["pr", "list", "-R", repo, "--state", "merged", "--limit", "500",
                             "--search", f"merged:{since}..{until}", "--json", "number,title,author,body,mergedAt"]))
    out = root / OUT
    (out / "prs").mkdir(parents=True, exist_ok=True)
    numbers = []
    for pr in sorted(merged, key=lambda p: p["number"]):
        files = health._lines(_gh(["api", "--paginate", f"repos/{repo}/pulls/{pr['number']}/files?per_page=100",
                                   "--jq", ".[] | {filename, patch}"]))
        changed = date_patches(files)
        if not changed:
            continue
        info = {"number": pr["number"], "title": pr["title"], "author": pr["author"]["login"],
                "merged_at": pr["mergedAt"], "body": pr["body"]}
        (out / "prs" / f"{pr['number']}.md").write_text(pr_file(info, changed), encoding="utf-8")
        numbers.append(pr["number"])
    ctx = context(root, since, until, numbers)
    (out / "context.json").write_text(json.dumps(ctx, indent=2), encoding="utf-8")
    (out / "japanese.json").write_text(json.dumps({"documents": ja_sample(root, str(until))}, indent=2), encoding="utf-8")
    # Only comments of the workflows and of the owner's sessions: anyone else's text is not an agent's summary.
    comments = health._lines(_gh(["api", "--paginate", f"repos/{repo}/issues/comments?since={since}T00:00:00Z&per_page=100", "--jq",
                                  f'.[] | select(.user.type == "Bot" or .user.login == "{repo.split("/")[0]}")'
                                  " | {url: .html_url, created_at, body}"]))
    (out / "summaries.md").write_text(summaries(comments, str(since)), encoding="utf-8")
    return ctx


def publish(repo: str, result: dict, run_url: str | None) -> str:
    issues = health._lines(_gh(["api", "--paginate", f"repos/{repo}/issues?state=open&labels=harness&per_page=100",
                                "--jq", ".[] | select(has(\"pull_request\") | not) | {number, body}"]))
    existing = {}
    for issue in issues:
        m = MARKER_RE.search(issue.get("body") or "")
        if m:
            existing[m.group(1)] = issue["number"]
    new, known, over = plan_issues(result["findings"], set(existing))
    links = {finding_key(f): f"#{existing[finding_key(f)]} (already open)" for f in known}
    links |= {finding_key(f): f"not opened (cap of {MAX_NEW_FINDINGS} new issues per run)" for f in over}
    for f in new:
        title = issue_title("harness", None, f["title"])
        links[finding_key(f)] = _gh(["issue", "create", "-R", repo, "--title", title, "--label", "harness", "--assignee", repo.split("/")[0],
                                     "--body-file", "-"], issue_body(f, run_url)).strip()
    return summary(result, links)


# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--repo", required=True)
    p.add_argument("--event", default="")
    p = sub.add_parser("save")
    p = sub.add_parser("publish")
    p.add_argument("--repo", required=True)
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--run-url")
    args = parser.parse_args(argv)

    if args.command == "prepare":
        run = window.has_turn(args.event)
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write(f"run={'true' if run else 'false'}\n")
        if not run:
            return 0
        until = dt.datetime.now(DATE_ZONE).date()
        ctx = prepare(args.repo, ROOT, until - dt.timedelta(days=WINDOW_DAYS), until)
        print(f"{len(ctx['prs'])} pull requests, {len(ctx['documents'])} documents, "
              f"{len(ctx['workflows'])} workflows, {len(ctx['practice_items'])} github-actions items, "
              f"{len(ctx['writing_items'])} writing items")
        return 0

    if args.command == "save":
        result = combine([translate.agent_json(variable, SCHEMA, who) for variable, who in
                          (("FINDINGS", "auditor"), ("FINDINGS_JAPANESE", "Japanese auditor"))])
        out = ROOT / SAVE
        out.mkdir(parents=True, exist_ok=True)
        (out / "findings.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        usage = [{"step": step, **u} for step in ("auditor", "japanese_auditor")
                 if (u := health.extract_usage(os.environ.get(f"EXEC_{step.upper()}", "")))]
        (out / "usage.json").write_text(json.dumps(usage, indent=2), encoding="utf-8")
        print(f"{len(result['findings'])} findings")
        return 0

    if args.command == "publish":
        files = list(args.results.rglob("findings.json"))
        if not files:
            raise SystemExit(f"no findings.json under {args.results}")
        text = publish(args.repo, json.loads(files[0].read_text(encoding="utf-8")), args.run_url)
        print(text)
        step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if step_summary:
            with open(step_summary, "a", encoding="utf-8") as fh:
                fh.write(text)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
