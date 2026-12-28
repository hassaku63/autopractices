"""Monthly health report and check ledger (ADR 0008, issue #51 part 2). No LLM.

- usage:  after the LLM steps, keep turns, duration, tokens, and API-equivalent cost from
          claude-code-action's execution files (env EXEC_<STEP>=<path>). No model text is kept.
- report: for one month, count what each check in audit/checks.yaml caught, measure the issue flow,
          sources that keep failing, and LLM usage. Comment on the tracking issue and keep one
          `harness` issue per finding.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from issue_title import issue_title

ROOT = Path(__file__).resolve().parent.parent
LEDGER = Path("audit") / "checks.yaml"
DATE_ZONE = ZoneInfo("Asia/Tokyo")
TRACKING_MARKER = "<!-- autopractices:health-report -->"
DATA_RE = re.compile(r"<!-- autopractices:health-data (\{.*?\}) -->", re.S)
FINDING_MARKER = "<!-- autopractices:health={key} -->"
FINDING_RE = re.compile(r"<!-- autopractices:health=(\S+) -->")
# Thresholds (ADR 0008).
IDLE_MONTHS = 6
UNFETCHABLE_RUNS = 3
OPEN_DAYS = 30
MAX_NEW_FINDINGS = 3
ISSUE_LABELS = ("stale", "drift", "content-fix", "candidate", "translation", "harness", "rights")

CODE_RE = re.compile(r"\[([a-z]+(?:-[a-z]+)*)\] ")
MAKE_FAIL_RE = re.compile(r"make: \*\*\* \[(?:Makefile:\d+: )?([a-z-]+)\] Error")
ZIZMOR_RE = re.compile(r"\berror\[[a-z0-9-]+\]")
ACTIONLINT_RE = re.compile(r"\.ya?ml:\d+:\d+: .+ \[[a-z0-9-]+\]")
GATE_LINE_RE = re.compile(r"#\d+: gate \[([^\]]*)\]")
QUOTE_MISSING_RE = re.compile(r'"status": "missing"')
AUDIT_RE = re.compile(r"<!-- autopractices:audit=([a-z]+(?:-[a-z]+)*):")


def load_ledger(root: Path) -> list[dict]:
    return yaml.safe_load((root / LEDGER).read_text(encoding="utf-8"))["checks"]


# ---------------------------------------------------------------------------
# usage


def extract_usage(path: str) -> dict | None:
    """Numbers from the result message of a claude-code-action execution file, or None."""
    try:
        messages = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    results = [m for m in messages if isinstance(m, dict) and m.get("type") == "result"]
    if not results:
        return None
    r = results[-1]
    usage = r.get("usage") or {}
    return {
        "num_turns": r.get("num_turns"), "duration_ms": r.get("duration_ms"), "total_cost_usd": r.get("total_cost_usd"),
        "input_tokens": usage.get("input_tokens"), "output_tokens": usage.get("output_tokens"),
        "cache_read_input_tokens": usage.get("cache_read_input_tokens"),
    }


# ---------------------------------------------------------------------------
# counting (pure)


def count_ci_log(text: str, validate_codes: set[str]) -> set[str]:
    """Checks that fired in one failed CI run."""
    fired = {f"validate:{c}" for c in CODE_RE.findall(text) if c in validate_codes}
    for target in MAKE_FAIL_RE.findall(text):
        if target == "lint-workflows":
            if ZIZMOR_RE.search(text):
                fired.add("zizmor")
            if ACTIONLINT_RE.search(text) or not ZIZMOR_RE.search(text):
                fired.add("actionlint")
        elif target == "test":
            fired.add("unit-tests")
        elif target == "line-budgets":
            fired.add("line-budgets")
    return fired


def count_agent_log(text: str, validate_codes: set[str], gate_codes: set[str]) -> set[str]:
    """Checks that fired in one agent run."""
    fired = {f"validate:{c}" for c in CODE_RE.findall(text) if c in validate_codes}
    for listed in GATE_LINE_RE.findall(text):
        fired |= {f"gate:{c}" for c in re.findall(r"'([a-z-]+)'", listed) if c in gate_codes}
    if QUOTE_MISSING_RE.search(text):
        fired.add("agent:quote-check")
    return fired


def count_freshness(reports: list[dict]) -> Counter:
    counts: Counter = Counter()
    for report in reports:
        for item in [*report.get("items", {}).values(), *report.get("syntheses", {}).values()]:
            for kind in {f["kind"] for f in item.get("findings", [])}:
                counts[f"freshness:{kind}"] += 1
    return counts


def count_audit(issues: list[dict], start: dt.date, end: dt.date) -> Counter:
    """Audit findings (scripts/audit.py) opened as issues in the window, by rule."""
    counts: Counter = Counter()
    for issue in issues:
        m = AUDIT_RE.search(issue.get("body") or "")
        if m and start <= _date(issue["created_at"]) <= end:
            counts[f"audit:{m.group(1)}"] += 1
    return counts


def unfetchable(reports_newest_first: list[dict], runs: int = UNFETCHABLE_RUNS) -> dict[str, list[str]]:
    """URL -> item ids, for sources not fetchable in each of the newest `runs` reports."""
    if len(reports_newest_first) < runs:
        return {}
    per_report = []
    for report in reports_newest_first[:runs]:
        found: dict[str, set[str]] = {}
        for item_id, item in report.get("items", {}).items():
            for f in item.get("findings", []):
                if f["kind"] == "not-fetchable":
                    found.setdefault(f["detail"].split(": ", 1)[0], set()).add(item_id)
        per_report.append(found)
    common = set(per_report[0]).intersection(*per_report[1:])
    return {url: sorted(per_report[0][url]) for url in sorted(common)}


def _date(value: str | None) -> dt.date | None:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(DATE_ZONE).date() if value else None


def issue_stats(issues: list[dict], start: dt.date, end: dt.date, today: dt.date) -> tuple[dict, list[dict]]:
    """Per label: opened and closed in the window, median days to close, open now. Also the open
    stale/drift issues older than OPEN_DAYS."""
    stats = {}
    for label in ISSUE_LABELS:
        tagged = [i for i in issues if label in i["labels"]]
        closed = [i for i in tagged if i.get("closed_at") and start <= _date(i["closed_at"]) <= end]
        days = [(_date(i["closed_at"]) - _date(i["created_at"])).days for i in closed]
        stats[label] = {
            "opened": sum(start <= _date(i["created_at"]) <= end for i in tagged),
            "closed": len(closed),
            "median_days": statistics.median(days) if days else None,
            "open": sum(i["state"] == "open" for i in tagged),
        }
    old = [i for i in issues if i["state"] == "open" and {"stale", "drift"} & set(i["labels"])
           and (today - _date(i["created_at"])).days > OPEN_DAYS]
    return stats, sorted(old, key=lambda i: i["number"])


def auto_merged(prs: list[dict], start: dt.date, end: dt.date) -> list[dict]:
    """Agent pull requests that auto-merged in the window, for the owner's review after the fact (ADR 0005)."""
    return sorted((p for p in prs if (p.get("head") or "").startswith("agent/") and _date(p.get("merged_at"))
                   and start <= _date(p["merged_at"]) <= end and "Auto-merge: yes" in (p.get("body") or "")),
                  key=lambda p: p["number"])


def summarize_usage(records: list[dict]) -> list[dict]:
    rows: dict[tuple[str, str], dict] = {}
    for r in records:
        key = (r["workflow"], r["step"])
        row = rows.setdefault(key, {"workflow": key[0], "step": key[1], "calls": 0, "turns": 0, "minutes": 0.0, "usd": 0.0})
        row["calls"] += 1
        row["turns"] += r.get("num_turns") or 0
        row["minutes"] += (r.get("duration_ms") or 0) / 60000
        row["usd"] += r.get("total_cost_usd") or 0.0
    return [rows[k] for k in sorted(rows)]


def history(comments: list[str]) -> list[dict]:
    """Monthly data blocks from the tracking issue, newest month first, one per month."""
    by_month = {}
    for body in comments:
        for raw in DATA_RE.findall(body or ""):
            try:
                data = json.loads(raw)
            except ValueError:
                continue
            by_month[data["month"]] = data
    return [by_month[m] for m in sorted(by_month, reverse=True)]


def idle_checks(ledger: list[dict], months: list[dict]) -> list[dict]:
    if len(months) < IDLE_MONTHS:
        return []
    recent = months[:IDLE_MONTHS]
    return [c for c in ledger if c["counted"] != "none" and not any(m["counts"].get(c["id"]) for m in recent)]


def findings(idle: list[dict], dead: dict[str, list[str]], old: list[dict]) -> dict[str, tuple[str, str]]:
    out = {}
    for check in idle:
        out[f"check-idle:{check['id']}"] = (
            f"Check {check['id']} caught nothing in {IDLE_MONTHS} months",
            f"`{check['id']}` (audit/checks.yaml) prevents: {check['prevents']}\n\n"
            f"The monthly health report counted no detection in the last {IDLE_MONTHS} months. Runs of `make check` "
            "on a local machine are not counted, so this does not prove the check is useless.\n\n"
            "Decide: delete it (ADR 0001 principle 8), or keep it and say why here.")
    for url, items in dead.items():
        key = hashlib.sha256(url.encode()).hexdigest()[:16]
        out[f"unfetchable:{key}"] = (
            f"Source not fetchable in {UNFETCHABLE_RUNS} freshness runs in a row",
            f"{url}\n\nUsed by: {', '.join(f'`{i}`' for i in items)}\n\n"
            "Never work around a refusal (ADR 0003). Decide: find another source, or keep the item on its other sources.")
    if old:
        lines = "\n".join(f"- #{i['number']} {i['title']} (opened {_date(i['created_at'])})" for i in old)
        out["open-over-30-days"] = (
            f"stale or drift issues open over {OPEN_DAYS} days",
            f"{lines}\n\nEach needs `stage:ready` for the weekly agent run, or an owner decision.")
    return out


KEY_ROTATION_DAYS = 180


def key_rotation(set_at: str | None, today: dt.date, days: int = KEY_ROTATION_DAYS) -> dict[str, tuple[str, str]]:
    """A finding when the publishing App's key is due for rotation (#164). set_at: the PUBLISH_APP_KEY_SET_AT variable."""
    if not set_at:
        return {}
    try:
        age = (today - dt.date.fromisoformat(set_at)).days
    except ValueError:
        age = None
    if age is not None and age < days:
        return {}
    when = f"was registered on {set_at}, {age} days ago" if age is not None else f"has an unreadable date ({set_at!r})"
    return {"publish-app-key-rotation": (
        "Rotate the publishing GitHub App's private key",
        f"The key of the publishing App (`autopractices-bot`) {when}; keys are rotated every {days} days "
        "(docs/repository-settings.md, Publishing GitHub App).\n\n"
        "1. On the App's settings page, generate a new private key (the browser downloads the `.pem`).\n"
        "2. Run `bash tools/publish-app-key.sh`. It registers the new key and records today's date.\n"
        "3. Delete the old key on the App's settings page.\n\n"
        "Close this issue when done.")}


def render(month: str, ledger: list[dict], counts: Counter, months: list[dict], stats: dict, dead: dict, usage: list[dict],
           finding_links: dict[str, str], run_url: str | None, merged: list[dict] | None = None) -> str:
    counted = [c for c in ledger if c["counted"] != "none"]
    six = months[:IDLE_MONTHS]
    fired = [c for c in counted if counts.get(c["id"])]
    quiet = [c["id"] for c in counted if not counts.get(c["id"])]
    lines = [f"## Health report {month}", "", "### Checks (audit/checks.yaml)", ""]
    if fired:
        lines += [f"| Check | Runs that caught something | Last {len(six)} months |", "|---|---|---|"]
        lines += [f"| `{c['id']}` | {counts[c['id']]} | {sum(m['counts'].get(c['id'], 0) for m in six)} |" for c in fired]
    else:
        lines.append("No check caught anything this month.")
    lines += ["", f"<details><summary>{len(quiet)} checks caught nothing this month</summary>", "",
              ", ".join(f"`{q}`" for q in quiet) or "none", "", "</details>", "",
              "Counted: failed CI runs, agent run logs, freshness reports, audit issues. Local `make check` runs are not counted.", "",
              "### Issues", "", "| Label | Opened | Closed | Median days to close | Open now |", "|---|---|---|---|---|"]
    for label, s in stats.items():
        median = "-" if s["median_days"] is None else f"{s['median_days']:g}"
        lines.append(f"| `{label}` | {s['opened']} | {s['closed']} | {median} | {s['open']} |")
    lines += ["", f"### Sources not fetchable in the last {UNFETCHABLE_RUNS} freshness runs", ""]
    lines += [f"- {url} ({', '.join(items)})" for url, items in dead.items()] or ["None."]
    lines += ["", "### LLM usage (owner's subscription; cost is the API-equivalent figure the CLI reports, not billed)", ""]
    if usage:
        lines += ["| Workflow | Step | Calls | Turns | Minutes | API-equivalent USD |", "|---|---|---|---|---|---|"]
        lines += [f"| {u['workflow']} | {u['step']} | {u['calls']} | {u['turns']} | {u['minutes']:.1f} | {u['usd']:.2f} |" for u in usage]
    else:
        lines.append("No usage records.")
    lines += ["", "### Auto-merged agent pull requests (owner review after the fact, ADR 0005)", ""]
    lines += [f"- #{p['number']} {p['title']}" for p in merged or []] or ["None."]
    lines += ["", "### Findings", ""]
    lines += [f"- `{key}`: {link}" for key, link in sorted(finding_links.items())] or ["None."]
    data = {"month": month, "counts": dict(sorted(counts.items()))}
    lines += ["", f"Run: {run_url or 'local'}", "", f"<!-- autopractices:health-data {json.dumps(data)} -->", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# GitHub I/O


def _gh(args: list[str], stdin: str | None = None, check: bool = True) -> str:
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if result.returncode != 0 and check:
        print(f"gh {' '.join(args[:3])} failed: {result.stderr.strip()}", file=sys.stderr)
        result.check_returncode()
    return result.stdout


def _lines(out: str) -> list[dict]:
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def runs(repo: str, workflow: str, start: dt.date, end: dt.date) -> list[dict]:
    return _lines(_gh(["api", "--paginate", f"repos/{repo}/actions/workflows/{workflow}/runs?created={start}..{end}&per_page=100",
                       "--jq", ".workflow_runs[] | {id, event, conclusion, created_at}"]))


def run_log(repo: str, run_id: int, failed_only: bool) -> str:
    return _gh(["run", "view", str(run_id), "-R", repo, "--log-failed" if failed_only else "--log"], check=False)


def download(repo: str, run_id: int, pattern: str, into: Path) -> Path:
    target = into / str(run_id)
    _gh(["run", "download", str(run_id), "-R", repo, "-p", pattern, "-D", str(target)], check=False)
    return target


def gather_usage(repo: str, start: dt.date, end: dt.date, tmp: Path) -> list[dict]:
    records = []
    for workflow, pattern in (("agent.yml", "*"), ("evaluate.yml", "eval-*"), ("audit.yml", "audit"), ("translate.yml", "translate")):
        for run in runs(repo, workflow, start, end):
            folder = download(repo, run["id"], pattern, tmp / workflow)
            for path in folder.rglob("usage.json"):
                for r in json.loads(path.read_text(encoding="utf-8")):
                    records.append({**r, "workflow": workflow.removesuffix(".yml")})
            for path in folder.rglob("*.json"):
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("usage") and "case" in data:
                    records.append({**data["usage"], "workflow": "evaluate", "step": "verifier"})
    return records


def gather(repo: str, root: Path, start: dt.date, end: dt.date, today: dt.date) -> dict:
    ledger = load_ledger(root)
    validate_codes = {c["id"].split(":", 1)[1] for c in ledger if c["id"].startswith("validate:")}
    gate_codes = {c["id"].split(":", 1)[1] for c in ledger if c["id"].startswith("gate:")}
    counts: Counter = Counter()
    for run in runs(repo, "ci.yml", start, end):
        if run["conclusion"] == "failure":
            counts.update(count_ci_log(run_log(repo, run["id"], True), validate_codes))
    for run in runs(repo, "agent.yml", start, end):
        counts.update(count_agent_log(run_log(repo, run["id"], False), validate_codes, gate_codes))
    with tempfile.TemporaryDirectory() as raw:
        tmp = Path(raw)
        month_reports, latest = [], []
        recent = runs(repo, "freshness.yml", end - dt.timedelta(days=62), end)
        for run in sorted(recent, key=lambda r: r["created_at"], reverse=True):
            folder = download(repo, run["id"], "freshness-report", tmp / "freshness")
            files = list(folder.rglob("report.json"))
            if not files:
                continue
            report = json.loads(files[0].read_text(encoding="utf-8"))
            latest.append(report)
            if start <= _date(run["created_at"]) <= end:
                month_reports.append(report)
        counts.update(count_freshness(month_reports))
        usage = summarize_usage(gather_usage(repo, start, end, tmp))
    issues = _lines(_gh(["api", "--paginate", f"repos/{repo}/issues?state=open&per_page=100", "--jq",
                         ".[] | select(has(\"pull_request\") | not) | {number, title, state, created_at, closed_at, labels: [.labels[].name], body}"]))
    issues += _lines(_gh(["api", "--paginate", f"repos/{repo}/issues?state=closed&since={start}T00:00:00Z&per_page=100", "--jq",
                          ".[] | select(has(\"pull_request\") | not) | {number, title, state, created_at, closed_at, labels: [.labels[].name], body}"]))
    counts.update(count_audit(issues, start, end))
    stats, old = issue_stats(issues, start, end, today)
    prs = _lines(_gh(["api", "--paginate", f"repos/{repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100", "--jq",
                      ".[] | {number, title, merged_at, body, head: .head.ref}"]))
    return {"ledger": ledger, "counts": counts, "dead": unfetchable(latest), "stats": stats, "old": old,
            "usage": usage, "issues": issues, "merged": auto_merged(prs, start, end)}


def publish(repo: str, month: str, data: dict, run_url: str | None) -> str:
    open_harness = [i for i in data["issues"] if i["state"] == "open" and "harness" in i["labels"]]
    tracking = next((i for i in open_harness if TRACKING_MARKER in (i.get("body") or "")), None)
    if tracking is None:
        url = _gh(["issue", "create", "-R", repo, "--title", issue_title("harness", None, "monthly health report"), "--label", "harness", "--body-file", "-"],
                  f"{TRACKING_MARKER}\nOne comment per month from `.github/workflows/health.yml` (ADR 0008). "
                  "Findings get their own issues; this issue stays open.\n").strip()
        number = int(url.rsplit("/", 1)[1])
        comments: list[str] = []
    else:
        number = tracking["number"]
        comments = [c["body"] for c in _lines(_gh(["api", "--paginate", f"repos/{repo}/issues/{number}/comments", "--jq", ".[] | {body}"]))]
    months = [m for m in history(comments) if m["month"] != month]
    months.insert(0, {"month": month, "counts": dict(data["counts"])})
    current = findings(idle_checks(data["ledger"], months), data["dead"], data["old"])
    current.update(data.get("extra_findings", {}))

    existing = {}
    for issue in open_harness:
        m = FINDING_RE.search(issue.get("body") or "")
        if m:
            existing[m.group(1)] = issue
    links, created = {}, 0
    for key, (title, body) in sorted(current.items()):
        full = f"{FINDING_MARKER.format(key=key)}\n{body}\n\nFrom the health report {month} (#{number}).\n"
        if key in existing:
            _gh(["issue", "edit", str(existing[key]["number"]), "-R", repo, "--body-file", "-"], full)
            links[key] = f"#{existing[key]['number']}"
        elif created < MAX_NEW_FINDINGS:
            url = _gh(["issue", "create", "-R", repo, "--title", issue_title("harness", None, title), "--label", "harness", "--assignee", repo.split("/")[0],
                       "--body-file", "-"], full).strip()
            links[key] = url
            created += 1
        else:
            links[key] = f"not opened (cap of {MAX_NEW_FINDINGS} new issues per run)"
    for key, issue in existing.items():
        if key not in current:
            _gh(["issue", "close", str(issue["number"]), "-R", repo, "--reason", "completed", "--comment",
                 f"No longer found by the health report {month}."])
    body = render(month, data["ledger"], data["counts"], months, data["stats"], data["dead"], data["usage"], links, run_url, data.get("merged"))
    _gh(["issue", "comment", str(number), "-R", repo, "--body-file", "-"], body)
    return f"#{number}"


def month_window(month: str) -> tuple[dt.date, dt.date]:
    start = dt.date.fromisoformat(f"{month}-01")
    end = (start.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
    return start, end


def previous_month(today: dt.date) -> str:
    return (today.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("usage")
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("report")
    p.add_argument("--repo", required=True)
    p.add_argument("--month", default="")
    p.add_argument("--run-url")
    args = parser.parse_args(argv)

    if args.command == "usage":
        records = []
        for name, path in sorted(os.environ.items()):
            if name.startswith("EXEC_") and path:
                usage = extract_usage(path)
                if usage:
                    records.append({"step": name.removeprefix("EXEC_").lower(), **usage})
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(records, indent=2), encoding="utf-8")
        print(f"{len(records)} usage records")
        return 0

    if args.command == "report":
        today = dt.datetime.now(DATE_ZONE).date()
        month = args.month or previous_month(today)
        if not re.fullmatch(r"\d{4}-\d{2}", month):
            raise SystemExit(f"month must be YYYY-MM, not {month!r}")
        start, end = month_window(month)
        data = gather(args.repo, ROOT, start, end, today)
        data["extra_findings"] = key_rotation(os.environ.get("PUBLISH_APP_KEY_SET_AT"), today)
        print(publish(args.repo, month, data, args.run_url))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
