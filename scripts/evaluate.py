"""Verifier evaluation (ADR 0007, issue #51). The LLM step runs in .github/workflows/evaluate.yml.

- plan:    list (case, run) pairs. A scheduled run (nightly, ADR 0010) lists them only inside the night
           window and only when the current verifier has no evaluation or its latest is MAX_AGE_DAYS old.
- prepare: fetch a case's sources into .cache/agent and write the case text as proposed.md.
- save:    store the verifier's verdict for one run in .cache/eval-out (no page text).
- record:  score all runs, open the evaluation issue, close it when it passes.

With --items (workflow_dispatch input), the verifier checks the named items once each, unchanged, and
record lists its problems in a harness issue. That is not an evaluation: no marker, no effect on the gate.

gate_reasons() is used by scripts/agent.py: auto-merge needs a passing evaluation of the current verifier.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent  # noqa: E402
import health  # noqa: E402
import window  # noqa: E402
from fetcher import Fetcher  # noqa: E402
from issue_title import issue_title  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CASES = Path("audit") / "verifier-cases.yaml"
OUT = ROOT / ".cache" / "eval-out"
FINGERPRINT_FILES = ("agents/verifier.md", "schema/agent-verdict.schema.json", str(CASES))
RUNS = 2
MAX_AGE_DAYS = 90
# Pass criteria (ADR 0007).
MIN_DETECTION = 0.8
MAX_FALSE_POSITIVE_CASES = 1
MIN_AGREEMENT = 0.9
MARKER = "<!-- autopractices:verifier-evaluation result={result} fingerprint={fingerprint} -->"
MARKER_RE = re.compile(r"<!-- autopractices:verifier-evaluation result=(\w+) fingerprint=([0-9a-f]{16}) -->")
CASE_ID_RE = agent.ITEM_ID_RE
ITEM_PREFIX = "item--"  # case ids never contain "--", so item checks cannot collide with corpus cases


def load_cases(root: Path) -> list[dict]:
    return yaml.safe_load((root / CASES).read_text(encoding="utf-8"))["cases"]


def find_case(root: Path, case_id: str) -> dict:
    if case_id.startswith(ITEM_PREFIX):
        item = case_id[len(ITEM_PREFIX):]
        agent.item_path(root, item)  # validates the id
        return {"id": case_id, "item": item}
    for case in load_cases(root):
        if case["id"] == case_id:
            return case
    raise SystemExit(f"unknown case {case_id!r}")


def case_text(root: Path, case: dict) -> str:
    text = agent.item_path(root, case["item"]).read_text(encoding="utf-8")
    for replacement in case.get("replace", []):
        count = text.count(replacement["old"])
        if count != 1:
            raise ValueError(f"case {case['id']}: {replacement['old']!r} occurs {count} times in {case['item']}")
        text = text.replace(replacement["old"], replacement["new"])
    return text


def fingerprint(root: Path, model: str) -> str:
    digest = hashlib.sha256(model.encode())
    for name in FINGERPRINT_FILES:
        digest.update(b"\0" + (root / name).read_bytes())
    return digest.hexdigest()[:16]


def latest_evaluation(issues: list[dict]) -> tuple[int, str, str] | None:
    """(number, result, fingerprint) of the newest issue with the marker."""
    found = [(i["number"], m.group(1), m.group(2)) for i in issues if (m := MARKER_RE.search(i.get("body") or ""))]
    return max(found) if found else None


def evaluation_reasons(issues: list[dict], current: str) -> list[str]:
    latest = latest_evaluation(issues)
    if latest is None:
        return ["[evaluation-missing] no verifier evaluation is recorded yet (ADR 0007)"]
    number, result, fp = latest
    if result != "pass":
        return [f"[evaluation-failed] the latest verifier evaluation (#{number}) is below the pass criteria (ADR 0007)"]
    if fp != current:
        return [f"[verifier-changed] the verifier changed after the latest evaluation (#{number}); run evaluate.yml (ADR 0007)"]
    return []


def evaluation_due(issues: list[dict], current: str, today: dt.date) -> str | None:
    """Why a scheduled run should evaluate now, or None. Issues carry created_at (ISO time)."""
    found = [i for i in issues if MARKER_RE.search(i.get("body") or "")]
    if not found:
        return "no evaluation yet"
    newest = max(found, key=lambda i: i["number"])
    if MARKER_RE.search(newest["body"]).group(2) != current:
        return f"the verifier changed after #{newest['number']}"
    age = (today - dt.date.fromisoformat(newest["created_at"][:10])).days
    if age >= MAX_AGE_DAYS:
        return f"#{newest['number']} is {age} days old"
    return None


def _evaluation_issues(repo: str) -> list[dict]:
    return json.loads(agent._gh(["issue", "list", "-R", repo, "--state", "all", "--label", "harness",
                                 "--limit", "500", "--json", "number,body,createdAt"]))


def evaluation_title(day: str, passed: bool) -> str:
    return issue_title("harness", None, f"verifier evaluation {day}: " + ("pass" if passed else "below the pass criteria"))


def check_title(day: str, clean: bool) -> str:
    return issue_title("harness", None, f"verifier check of items {day}: " + ("all pass" if clean else "problems found"))


def gate_reasons(repo: str, root: Path, model: str) -> list[str]:
    if not model:
        return ["[evaluation-missing] VERIFIER_MODEL is not set, so the verifier evaluation cannot be checked (ADR 0007)"]
    return evaluation_reasons(_evaluation_issues(repo), fingerprint(root, model))


# ---------------------------------------------------------------------------


def plan(cases: list[dict]) -> list[dict]:
    return [{"case": c["id"], "run": run} for c in cases for run in range(1, RUNS + 1)]


def prepare_case(root: Path, case: dict, fetcher: Fetcher, work: Path) -> dict:
    manifest = agent.prepare(root, case["item"], {"issue": 0, "title": f"evaluation case {case['id']}", "body": ""}, fetcher, work)
    # The verifier must not see the unchanged item: a diff would give the defect away.
    for name in ("item.md", "issue.json"):
        (work / name).unlink(missing_ok=True)
    (work / "proposed.md").write_text(case_text(root, case), encoding="utf-8")
    return manifest


def score(cases: list[dict], results: list[dict]) -> dict:
    verdicts = {}
    for result in results:
        verdict = (result.get("verdict") or {}).get("verdict")
        verdicts[(result["case"], result["run"])] = verdict
    rows, defective_runs, caught, false_positive_cases, agreeing, errors = [], 0, 0, [], 0, 0
    for case in cases:
        runs = [verdicts.get((case["id"], n)) for n in range(1, RUNS + 1)]
        errors += sum(v is None for v in runs)
        expected = "fail" if case.get("defect") else "pass"
        if case.get("defect"):
            defective_runs += len(runs)
            caught += sum(v == "fail" for v in runs)
        elif "fail" in runs:
            false_positive_cases.append(case["id"])
        if None not in runs and len(set(runs)) == 1:
            agreeing += 1
        rows.append({"case": case["id"], "defect": case.get("defect") or "none", "expected": expected, "runs": runs})
    detection = caught / defective_runs if defective_runs else 0.0
    agreement = agreeing / len(cases) if cases else 0.0
    checks = {
        "detection": detection >= MIN_DETECTION,
        "false_positives": len(false_positive_cases) <= MAX_FALSE_POSITIVE_CASES,
        "agreement": agreement >= MIN_AGREEMENT,
        "complete": errors == 0,
    }
    return {"rows": rows, "detection": detection, "caught": caught, "defective_runs": defective_runs,
            "false_positive_cases": false_positive_cases, "agreement": agreement, "agreeing": agreeing,
            "errors": errors, "checks": checks, "passed": all(checks.values())}


def report(cases: list[dict], results: list[dict], scored: dict, model: str, fp: str, run_url: str | None) -> str:
    mark = {True: "met", False: "**not met**"}
    checks = scored["checks"]
    lines = [
        f"Verifier evaluation (ADR 0007), model `{model}`, fingerprint `{fp}`.",
        "",
        "| Criterion | Required | Result | |",
        "|---|---|---|---|",
        f"| Detection | >= {MIN_DETECTION:.0%} of defective runs fail | {scored['caught']}/{scored['defective_runs']} ({scored['detection']:.0%}) | {mark[checks['detection']]} |",
        f"| False positives | <= {MAX_FALSE_POSITIVE_CASES} clean case | {len(scored['false_positive_cases'])} | {mark[checks['false_positives']]} |",
        f"| Agreement | >= {MIN_AGREEMENT:.0%} of cases | {scored['agreeing']}/{len(cases)} ({scored['agreement']:.0%}) | {mark[checks['agreement']]} |",
        f"| Complete | every run returns a verdict | {scored['errors']} missing | {mark[checks['complete']]} |",
        "",
        "| Case | Defect | Expected | " + " | ".join(f"Run {n}" for n in range(1, RUNS + 1)) + " |",
        "|---|---|---|" + "---|" * RUNS,
    ]
    for row in scored["rows"]:
        lines.append(f"| `{row['case']}` | {row['defect']} | {row['expected']} | " + " | ".join(v or "missing" for v in row["runs"]) + " |")
    notes = {c["id"]: c.get("note", "") for c in cases}
    unexpected = []
    for result in sorted(results, key=lambda r: (r["case"], r["run"])):
        verdict = result.get("verdict") or {}
        expected = next((r["expected"] for r in scored["rows"] if r["case"] == result["case"]), None)
        if verdict.get("verdict") == expected:
            continue
        problems = "\n".join(f"  - {p}" for p in verdict.get("problems", [])) or "  - none listed"
        unfetched = [str(s["index"]) for s in result.get("sources", []) if s.get("outcome") != "ok"]
        extra = f" Sources not fetched: {', '.join(unfetched)}." if unfetched else ""
        seeded = f" Seeded defect: {notes[result['case']]}" if notes.get(result["case"]) else ""
        unexpected.append(f"- `{result['case']}` run {result['run']}: {verdict.get('verdict') or 'no verdict'}.{seeded}{extra}\n{problems}")
    if scored["errors"]:
        lines += ["", f"{scored['errors']} runs returned no verdict; the run log says why. Rerun evaluate.yml once the cause is fixed."]
    if unexpected:
        lines += ["", "## Unexpected verdicts", "", *unexpected]
    lines += ["", f"Run: {run_url or 'local'}", "", MARKER.format(result="pass" if scored["passed"] else "fail", fingerprint=fp), ""]
    return "\n".join(lines)


def parse_items(root: Path, raw: str) -> list[str]:
    """Item IDs and domain names; a domain stands for its items that are not retired."""
    domains = {d["name"] for d in yaml.safe_load((root / "practices" / "domains.yaml").read_text(encoding="utf-8"))["domains"]}
    items = []
    for name in (i for i in re.split(r"[\s,]+", raw) if i):
        if name in domains:
            for path in sorted((root / "practices" / name).glob("*.md")):
                if path.name in ("README.md", "excluded.md"):
                    continue
                meta, _ = agent.validate.split_frontmatter(path.read_text(encoding="utf-8"))
                if meta.get("status") != "retired":
                    items.append(meta["id"])
        elif agent.item_path(root, name).exists():
            items.append(name)
        else:
            raise SystemExit(f"no item or domain {name!r}")
    return list(dict.fromkeys(items))


def item_report(results: list[dict], run_url: str | None, requested: list[str] | None = None) -> tuple[str, bool]:
    """Issue body for an items check, and whether every requested item has a passing verdict."""
    lines = ["Verifier check of current items (`evaluate.yml` with `items`; not an evaluation, ADR 0007).", "",
             "| Item | Verdict |", "|---|---|"]
    details, clean = [], True
    for result in sorted(results, key=lambda r: r["case"]):
        item = result["case"][len(ITEM_PREFIX):]
        verdict = result.get("verdict") or {}
        lines.append(f"| `{item}` | {verdict.get('verdict') or 'no verdict'} |")
        if verdict.get("verdict") != "pass":
            clean = False
            problems = "\n".join(f"  - {p}" for p in verdict.get("problems", [])) or "  - none listed"
            unfetched = [str(s["index"]) for s in result.get("sources", []) if s.get("outcome") != "ok"]
            extra = f" Sources not fetched: {', '.join(unfetched)}." if unfetched else ""
            details.append(f"- `{item}`: {verdict.get('verdict') or 'no verdict'}.{extra}\n{problems}")
    seen = {r["case"][len(ITEM_PREFIX):] for r in results}
    for item in (i for i in requested or [] if i not in seen):
        # A verifier job that never ran (for example, rejected by an environment rule) leaves no result file.
        clean = False
        lines.append(f"| `{item}` | no result |")
        details.append(f"- `{item}`: no result; the verifier job did not save a verdict.")
    if details:
        lines += ["", "## Problems", "", *details]
    lines += ["", f"Run: {run_url or 'local'}", ""]
    return "\n".join(lines), clean


def load_results(directory: Path) -> list[dict]:
    if not directory.is_dir():
        return []
    results = []
    for path in sorted(directory.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "case" in data and "run" in data:
            results.append(data)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--repo", required=True)
    p.add_argument("--event", default="workflow_dispatch")
    p.add_argument("--items", default="")
    p = sub.add_parser("prepare")
    p.add_argument("--case", required=True)
    p = sub.add_parser("save")
    p.add_argument("--case", required=True)
    p.add_argument("--run", type=int, required=True)
    p = sub.add_parser("record")
    p.add_argument("--repo", required=True)
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--run-url")
    p.add_argument("--items", default="")
    p.add_argument("--today", default=dt.datetime.now(agent.DATE_ZONE).date().isoformat())
    args = parser.parse_args(argv)
    model = os.environ.get("VERIFIER_MODEL", "")

    if args.command == "plan" and args.items:
        pairs = [{"case": ITEM_PREFIX + item, "run": 1} for item in parse_items(ROOT, args.items)]
        print(f"item check: {len(pairs)} runs")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write(f"matrix={json.dumps(pairs)}\ncount={len(pairs)}\n")
        return 0

    if args.command == "plan":
        cases = load_cases(ROOT)
        for case in cases:
            case_text(ROOT, case)  # fail early on a stale replacement
        pairs = plan(cases)
        fp = fingerprint(ROOT, model)
        if args.event == "schedule":
            if not window.has_turn(args.event):
                pairs = []
            else:
                issues = [{**i, "created_at": i["createdAt"]} for i in _evaluation_issues(args.repo)]
                why = evaluation_due(issues, fp, dt.datetime.now(agent.DATE_ZONE).date())
                print(f"evaluate now: {why}" if why else "the current verifier has a recent evaluation")
                pairs = pairs if why else []
        print(f"fingerprint {fp}: {len(pairs)} runs")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write(f"matrix={json.dumps(pairs)}\ncount={len(pairs)}\n")
        return 0

    if args.command == "prepare":
        manifest = prepare_case(ROOT, find_case(ROOT, args.case), Fetcher(), agent.WORK)
        print(json.dumps({s["index"]: s["outcome"] for s in manifest["sources"]}))
        return 0

    if args.command == "save":
        raw = os.environ.get("VERDICT", "")
        manifest_file = agent.WORK / "manifest.json"
        manifest = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.exists() else {"sources": []}
        result = {
            "case": args.case, "run": args.run, "verdict": json.loads(raw) if raw else None,
            "usage": health.extract_usage(os.environ.get("EXECUTION_FILE", "")),
            "sources": [{"index": s["index"], "url": s["url"], "outcome": s["outcome"]} for s in manifest["sources"]],
        }
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{args.case}-{args.run}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print((result["verdict"] or {}).get("verdict") or "no verdict")
        return 0

    if args.command == "record" and args.items:
        body, clean = item_report(load_results(args.results), args.run_url, parse_items(ROOT, args.items))
        title = check_title(args.today, clean)
        url = agent._gh(["issue", "create", "-R", args.repo, "--title", title, "--label", "harness", "--body-file", "-"], body).strip()
        if clean:
            agent._gh(["issue", "close", url, "-R", args.repo, "--reason", "completed"])
        else:
            agent._gh(["issue", "edit", url, "-R", args.repo, "--add-assignee", args.repo.split("/")[0]])
        print(f"{url}: {'all pass' if clean else 'problems found'}")
        return 0

    if args.command == "record":
        cases = load_cases(ROOT)
        results = load_results(args.results)
        scored = score(cases, results)
        fp = fingerprint(ROOT, model)
        body = report(cases, results, scored, model, fp, args.run_url)
        title = evaluation_title(args.today, scored["passed"])
        url = agent._gh(["issue", "create", "-R", args.repo, "--title", title, "--label", "harness", "--body-file", "-"], body).strip()
        if scored["passed"]:
            agent._gh(["issue", "close", url, "-R", args.repo, "--reason", "completed"])
        else:
            agent._gh(["issue", "edit", url, "-R", args.repo, "--add-label", "needs-decision", "--add-assignee", args.repo.split("/")[0]])
            agent._gh(["issue", "comment", url, "-R", args.repo, "--body-file", "-"],
                      "## 日本語の要約\n\nverifier の評価が合格の基準（ADR 0007）を下回りました。"
                      "上の表で「not met」の行と、想定と違った判定の一覧を見てください。"
                      "次に合格する評価までは、再検証の PR は自動マージされず、あなたのレビュー待ちになります。\n")
        print(f"{url}: {'pass' if scored['passed'] else 'fail'}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
