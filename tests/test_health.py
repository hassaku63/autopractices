"""Tests for scripts/health.py and the check ledger. No network access and no gh calls."""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import health  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LEDGER = health.load_ledger(ROOT)
IDS = {c["id"] for c in LEDGER}
VALIDATE = {i.split(":", 1)[1] for i in IDS if i.startswith("validate:")}
GATE = {i.split(":", 1)[1] for i in IDS if i.startswith("gate:")}


class LedgerTest(unittest.TestCase):
    def source(self, name: str) -> str:
        return (ROOT / "scripts" / name).read_text(encoding="utf-8")

    def test_shape(self) -> None:
        self.assertEqual(len(IDS), len(LEDGER))
        for check in LEDGER:
            self.assertIn(check["counted"], {"ci", "agent", "freshness", "audit", "none"}, check["id"])
            self.assertTrue(check["prevents"].strip(), check["id"])

    def test_audit_rules_match(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import audit
        schema = json.loads((ROOT / "schema" / "agent-audit.schema.json").read_text(encoding="utf-8"))
        enum = schema["properties"]["findings"]["items"]["properties"]["rule"]["enum"]
        ids = {i.split(":", 1)[1] for i in IDS if i.startswith("audit:")}
        self.assertEqual(set(audit.RULES), ids)
        self.assertEqual(list(audit.RULES), enum)
        for rule in audit.RULES:
            instructions = "japanese-auditor.md" if rule == "japanese-terms" else "auditor.md"
            self.assertIn(f"`{rule}`", (ROOT / "agents" / instructions).read_text(encoding="utf-8"))

    def test_validate_codes_match(self) -> None:
        used = set(re.findall(r'report\.error\([^,]+, "([a-z-]+)", ', self.source("validate.py")))
        self.assertEqual(used, VALIDATE)

    def test_gate_codes_match(self) -> None:
        text = self.source("agent.py") + self.source("evaluate.py")
        used = set(re.findall(r'(?:reasons\.append|return \[)\(?f?"\[([a-z-]+)\] ', text))
        self.assertEqual(used, GATE)

    def test_freshness_kinds_match(self) -> None:
        text = self.source("freshness.py")
        kinds = set(re.findall(r'findings\.append\(\("([a-z-]+)"', text)) | set(re.findall(r'findings\.append\(\{"kind": "([a-z-]+)"', text))
        self.assertEqual(kinds, {i.split(":", 1)[1] for i in IDS if i.startswith("freshness:")})


class CountTest(unittest.TestCase):
    def test_ci_log(self) -> None:
        log = ("validate\tRun make check\t##[error][claim-length] claim is longer than 80 words\n"
               "x\t##[error][claim-length] again\nmake: *** [Makefile:12: validate] Error 1\n")
        self.assertEqual(health.count_ci_log(log, VALIDATE), {"validate:claim-length"})
        zizmor = "error[unpinned-uses]: unpinned action reference\nmake: *** [lint-workflows] Error 14\n"
        self.assertEqual(health.count_ci_log(zizmor, VALIDATE), {"zizmor"})
        self.assertEqual(health.count_ci_log("make: *** [Makefile:20: test] Error 1", VALIDATE), {"unit-tests"})
        self.assertEqual(health.count_ci_log("[not-a-code] x", VALIDATE), set())

    def test_agent_log(self) -> None:
        log = ("[claim-length] claim is longer than 80 words\n"
               '[{"source": 1, "status": "missing"}]\n'
               "#45: gate ['retired', 'unverified-draft']\n")
        self.assertEqual(health.count_agent_log(log, VALIDATE, GATE),
                         {"validate:claim-length", "agent:quote-check", "gate:retired", "gate:unverified-draft"})
        self.assertEqual(health.count_agent_log("#45: gate []", VALIDATE, GATE), set())

    def test_freshness(self) -> None:
        report = {"items": {"a": {"findings": [{"kind": "overdue", "detail": "x"}, {"kind": "broken", "detail": "u"}, {"kind": "broken", "detail": "v"}]},
                            "b": {"findings": [{"kind": "broken", "detail": "w"}]}}}
        self.assertEqual(health.count_freshness([report]), Counter({"freshness:broken": 2, "freshness:overdue": 1}))

    def test_audit_issues(self) -> None:
        issues = [
            {"created_at": "2026-12-03T02:00:00Z", "body": "<!-- autopractices:audit=duplicate-fact:README.md -->\nx"},
            {"created_at": "2026-12-03T02:00:00Z", "body": "<!-- autopractices:audit=verified-without-fetch:#12 -->"},
            {"created_at": "2026-11-03T02:00:00Z", "body": "<!-- autopractices:audit=duplicate-fact:AGENTS.md -->"},
            {"created_at": "2026-12-03T02:00:00Z", "body": "<!-- autopractices:health=open-over-30-days -->"},
        ]
        self.assertEqual(health.count_audit(issues, dt.date(2026, 12, 1), dt.date(2026, 12, 31)),
                         Counter({"audit:duplicate-fact": 1, "audit:verified-without-fetch": 1}))

    def test_unfetchable_needs_every_run(self) -> None:
        def rep(urls):
            return {"items": {"a": {"findings": [{"kind": "not-fetchable", "detail": f"{u}: 403"} for u in urls]}}}
        reports = [rep(["https://x/1", "https://x/2"]), rep(["https://x/1"]), rep(["https://x/1", "https://x/2"])]
        self.assertEqual(health.unfetchable(reports), {"https://x/1": ["a"]})
        self.assertEqual(health.unfetchable(reports[:2]), {})


def issue(number, labels, created, closed=None):
    return {"number": number, "title": f"T{number}", "labels": labels, "created_at": created, "closed_at": closed,
            "state": "closed" if closed else "open", "body": ""}


class IssueStatsTest(unittest.TestCase):
    def test_stats(self) -> None:
        issues = [issue(1, ["stale"], "2026-10-01T00:00:00Z"),
                  issue(2, ["stale"], "2026-11-01T00:00:00Z", "2026-11-05T00:00:00Z"),
                  issue(3, ["candidate"], "2026-11-10T00:00:00Z", "2026-11-20T00:00:00Z"),
                  issue(4, ["drift"], "2026-11-25T00:00:00Z"),
                  issue(5, ["rights"], "2026-11-05T00:00:00Z", "2026-11-06T00:00:00Z")]
        stats, old = health.issue_stats(issues, dt.date(2026, 11, 1), dt.date(2026, 11, 30), dt.date(2026, 12, 2))
        self.assertEqual(stats["stale"], {"opened": 1, "closed": 1, "median_days": 4, "open": 1})
        self.assertEqual(stats["candidate"]["median_days"], 10)
        self.assertEqual(stats["rights"], {"opened": 1, "closed": 1, "median_days": 1, "open": 0})
        self.assertEqual([i["number"] for i in old], [1])


class HistoryTest(unittest.TestCase):
    def test_render_round_trips_and_idle_needs_six_months(self) -> None:
        counts = Counter({"validate:claim-length": 1})
        stats = {label: {"opened": 0, "closed": 0, "median_days": None, "open": 0} for label in health.ISSUE_LABELS}
        months = [{"month": "2026-11", "counts": dict(counts)}]
        body = health.render("2026-11", LEDGER, counts, months, stats, {}, [], {}, None)
        self.assertEqual(health.history(["noise", body]), months)
        self.assertEqual(health.idle_checks(LEDGER, months * 5), [])
        six = [{"month": f"2026-0{m}", "counts": {"validate:claim-length": 1}} for m in range(1, 7)]
        idle = {c["id"] for c in health.idle_checks(LEDGER, six)}
        self.assertNotIn("validate:claim-length", idle)
        self.assertIn("validate:duplicate-id", idle)
        self.assertNotIn("ruleset", idle)

    def test_findings_keys(self) -> None:
        old = [issue(1, ["stale"], "2026-10-01T00:00:00Z")]
        keys = health.findings([LEDGER[0]], {"https://x/1": ["a"]}, old)
        self.assertEqual(sorted(k.split(":")[0] for k in keys), ["check-idle", "open-over-30-days", "unfetchable"])


class UsageTest(unittest.TestCase):
    def test_extract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.json"
            path.write_text(json.dumps([{"type": "system"}, {"type": "assistant", "message": "text"},
                                        {"type": "result", "num_turns": 7, "duration_ms": 60000, "total_cost_usd": 0.5,
                                         "result": "model text", "usage": {"input_tokens": 10, "output_tokens": 20}}]))
            usage = health.extract_usage(str(path))
        self.assertEqual((usage["num_turns"], usage["output_tokens"]), (7, 20))
        self.assertNotIn("result", usage)
        self.assertIsNone(health.extract_usage("/no/such/file"))
        rows = health.summarize_usage([{**usage, "workflow": "agent", "step": "writer"}] * 2)
        self.assertEqual((rows[0]["calls"], rows[0]["turns"], rows[0]["minutes"]), (2, 14, 2.0))

    def test_month_window(self) -> None:
        self.assertEqual(health.month_window("2026-02"), (dt.date(2026, 2, 1), dt.date(2026, 2, 28)))
        self.assertEqual(health.previous_month(dt.date(2026, 1, 2)), "2025-12")


if __name__ == "__main__":
    unittest.main()


class AutoMergedTest(unittest.TestCase):
    def test_lists_only_auto_merged_agent_prs_in_the_month(self) -> None:
        prs = [{"number": 3, "title": "Add a", "merged_at": "2026-11-10T00:00:00Z", "head": "agent/a-1", "body": "x\nAuto-merge: yes (...)"},
               {"number": 4, "title": "Add b", "merged_at": "2026-11-11T00:00:00Z", "head": "agent/b-2", "body": "Auto-merge: no. Needs owner review"},
               {"number": 5, "title": "Translate", "merged_at": "2026-11-12T00:00:00Z", "head": "translate/2026-11-12", "body": "Auto-merge: yes"},
               {"number": 6, "title": "Add c", "merged_at": "2026-12-01T00:00:00Z", "head": "agent/c-3", "body": "Auto-merge: yes"},
               {"number": 7, "title": "Add d", "merged_at": None, "head": "agent/d-4", "body": "Auto-merge: yes"}]
        got = health.auto_merged(prs, dt.date(2026, 11, 1), dt.date(2026, 11, 30))
        self.assertEqual([p["number"] for p in got], [3])
        body = health.render("2026-11", LEDGER, health.Counter(), [], {}, {}, [], {}, None, got)
        self.assertIn("- #3 Add a", body)


class KeyRotationTest(unittest.TestCase):
    def test_due_after_180_days(self) -> None:
        today = dt.date(2027, 6, 3)
        self.assertEqual(health.key_rotation(None, today), {})
        self.assertEqual(health.key_rotation("2026-12-05", dt.date(2027, 6, 2)), {})
        self.assertIn("publish-app-key-rotation", health.key_rotation("2026-12-05", today))
        self.assertIn("unreadable", health.key_rotation("soon", today)["publish-app-key-rotation"][1])
