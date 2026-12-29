"""Tests for scripts/evaluate.py. No network access and no gh calls."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import agent  # noqa: E402
import evaluate  # noqa: E402
from tests.test_freshness import FakeResponse, make_fetcher  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFECTS = {"unsupported-statement", "wrong-version", "reversed-statement", "overstated-strength", "wrong-applies-to"}


class TitleTest(unittest.TestCase):
    def test_records_have_the_harness_title_form(self) -> None:
        self.assertEqual(evaluate.evaluation_title("2026-12-05", True), "harness: verifier evaluation 2026-12-05: pass")
        self.assertEqual(evaluate.evaluation_title("2026-12-05", False), "harness: verifier evaluation 2026-12-05: below the pass criteria")
        self.assertEqual(evaluate.check_title("2026-12-05", True), "harness: verifier check of items 2026-12-05: all pass")
        self.assertEqual(evaluate.check_title("2026-12-05", False), "harness: verifier check of items 2026-12-05: problems found")


class CorpusTest(unittest.TestCase):
    def test_corpus_shape(self) -> None:
        cases = evaluate.load_cases(ROOT)
        ids = [c["id"] for c in cases]
        self.assertEqual(len(ids), len(set(ids)))
        defective = [c for c in cases if c.get("defect")]
        self.assertEqual((len(defective), len(cases) - len(defective)), (8, 4))
        for case in cases:
            self.assertRegex(case["id"], evaluate.CASE_ID_RE)
            if case.get("defect"):
                self.assertIn(case["defect"], DEFECTS)
                self.assertTrue(case.get("replace") and case.get("note"), case["id"])
            else:
                self.assertFalse(case.get("replace"), case["id"])

    def test_every_replacement_still_applies(self) -> None:
        # Fails when an item changes under a case: update the case's `old` text.
        for case in evaluate.load_cases(ROOT):
            original = agent.item_path(ROOT, case["item"]).read_text(encoding="utf-8")
            text = evaluate.case_text(ROOT, case)
            self.assertEqual(text != original, bool(case.get("defect")), case["id"])
            meta, _ = agent.validate.split_frontmatter(text)
            self.assertEqual(meta["id"], case["item"])

    def test_stale_replacement_raises(self) -> None:
        case = {"id": "x", "item": "go-json-omitzero", "replace": [{"old": "no such text", "new": "y"}]}
        with self.assertRaises(ValueError):
            evaluate.case_text(ROOT, case)


class PrepareTest(unittest.TestCase):
    def test_verifier_sees_only_the_case_text(self) -> None:
        case = next(c for c in evaluate.load_cases(ROOT) if c["id"] == "omitzero-wrong-version")
        meta, _ = agent.validate.split_frontmatter(agent.item_path(ROOT, case["item"]).read_text(encoding="utf-8"))
        fetcher, _ = make_fetcher({s["url"]: FakeResponse(200, "<p>text</p>") for s in meta["sources"]})
        (ROOT / ".cache").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as tmp:
            work = Path(tmp)
            manifest = evaluate.prepare_case(ROOT, case, fetcher, work)
            self.assertFalse((work / "item.md").exists())
            self.assertIn("Since Go 1.21", (work / "proposed.md").read_text(encoding="utf-8"))
            self.assertEqual({s["outcome"] for s in manifest["sources"]}, {"ok"})


CASES = [{"id": f"d{i}", "defect": "wrong-version"} for i in range(8)] + [{"id": f"c{i}"} for i in range(4)]


def results(overrides: dict | None = None) -> list[dict]:
    out = []
    for case in CASES:
        for run in (1, 2):
            verdict = (overrides or {}).get((case["id"], run), "fail" if case.get("defect") else "pass")
            out.append({"case": case["id"], "run": run, "verdict": None if verdict is None else {"verdict": verdict, "claims": [], "problems": []}})
    return out


class ScoreTest(unittest.TestCase):
    def test_all_expected_passes(self) -> None:
        scored = evaluate.score(CASES, results())
        self.assertTrue(scored["passed"])
        self.assertEqual((scored["detection"], scored["agreement"]), (1.0, 1.0))

    def test_detection_threshold(self) -> None:
        # 3 misses of 16 runs = 81%: still met; 4 misses = 75%: not met.
        misses = {("d0", 1): "pass", ("d1", 1): "pass", ("d2", 1): "pass"}
        self.assertTrue(evaluate.score(CASES, results(misses))["checks"]["detection"])
        misses[("d3", 1)] = "pass"
        self.assertFalse(evaluate.score(CASES, results(misses))["checks"]["detection"])

    def test_false_positives_count_cases(self) -> None:
        one = {("c0", 1): "fail", ("c0", 2): "fail"}
        self.assertTrue(evaluate.score(CASES, results(one))["checks"]["false_positives"])
        two = {**one, ("c1", 2): "fail"}
        self.assertFalse(evaluate.score(CASES, results(two))["checks"]["false_positives"])

    def test_agreement_threshold(self) -> None:
        # 11 of 12 cases agree = 92%: met; 10 of 12 = 83%: not met.
        self.assertTrue(evaluate.score(CASES, results({("d0", 2): "pass"}))["checks"]["agreement"])
        self.assertFalse(evaluate.score(CASES, results({("d0", 2): "pass", ("d1", 2): "pass"}))["checks"]["agreement"])

    def test_missing_verdict_fails(self) -> None:
        scored = evaluate.score(CASES, results({("c0", 1): None}))
        self.assertFalse(scored["passed"])
        self.assertEqual(scored["errors"], 1)

    def test_report_carries_marker(self) -> None:
        scored = evaluate.score(CASES, results({("d0", 1): "pass"}))
        body = evaluate.report(CASES, results({("d0", 1): "pass"}), scored, "m", "0123456789abcdef", None)
        self.assertEqual(evaluate.latest_evaluation([{"number": 5, "body": body}]), (5, "pass", "0123456789abcdef"))
        self.assertIn("`d0` run 1: pass", body)


class GateTest(unittest.TestCase):
    def issue(self, number: int, result: str, fp: str = "0123456789abcdef") -> dict:
        return {"number": number, "body": "x\n" + evaluate.MARKER.format(result=result, fingerprint=fp)}

    def test_reasons(self) -> None:
        fp = "0123456789abcdef"
        self.assertIn("no verifier evaluation", evaluate.evaluation_reasons([{"number": 1, "body": "none"}], fp)[0])
        self.assertIn("below", evaluate.evaluation_reasons([self.issue(2, "pass"), self.issue(3, "fail")], fp)[0])
        self.assertIn("changed", evaluate.evaluation_reasons([self.issue(3, "pass", "f" * 16)], fp)[0])
        self.assertEqual(evaluate.evaluation_reasons([self.issue(2, "fail"), self.issue(3, "pass")], fp), [])

    def test_fingerprint_covers_the_model(self) -> None:
        self.assertNotEqual(evaluate.fingerprint(ROOT, "a"), evaluate.fingerprint(ROOT, "b"))
        self.assertRegex(evaluate.fingerprint(ROOT, "a"), r"^[0-9a-f]{16}$")


class ItemCheckTest(unittest.TestCase):
    def test_item_case_is_the_unchanged_item(self) -> None:
        case = evaluate.find_case(ROOT, evaluate.ITEM_PREFIX + "go-waitgroup-go")
        original = agent.item_path(ROOT, "go-waitgroup-go").read_text(encoding="utf-8")
        self.assertEqual(evaluate.case_text(ROOT, case), original)
        self.assertEqual(evaluate.parse_items(ROOT, "go-waitgroup-go, go-json-omitzero go-waitgroup-go"), ["go-waitgroup-go", "go-json-omitzero"])
        go = evaluate.parse_items(ROOT, "go")
        self.assertIn("go-waitgroup-go", go)
        self.assertTrue(all(i.startswith("go-") for i in go))
        with tempfile.TemporaryDirectory() as tmp:
            # An empty domain of its own: real domains gain items over time.
            (Path(tmp) / "practices" / "empty").mkdir(parents=True)
            (Path(tmp) / "practices" / "domains.yaml").write_text(yaml.safe_dump({"domains": [{"name": "empty"}]}), encoding="utf-8")
            (Path(tmp) / "practices" / "empty" / "README.md").write_text("# empty\n", encoding="utf-8")
            self.assertEqual(evaluate.parse_items(Path(tmp), "empty"), [])
        with self.assertRaises(SystemExit):
            evaluate.parse_items(ROOT, "no-such-item")

    def test_item_report_has_no_marker(self) -> None:
        res = [{"case": "item--a", "run": 1, "verdict": {"verdict": "fail", "claims": [], "problems": ["p"]}},
               {"case": "item--b", "run": 1, "verdict": {"verdict": "pass", "claims": [], "problems": []}}]
        body, clean = evaluate.item_report(res, None)
        self.assertFalse(clean)
        self.assertIsNone(evaluate.latest_evaluation([{"number": 1, "body": body}]))
        self.assertIn("  - p", body)

    def test_item_report_counts_missing_results(self) -> None:
        res = [{"case": "item--a", "run": 1, "verdict": {"verdict": "pass", "claims": [], "problems": []}}]
        body, clean = evaluate.item_report(res, None, ["a", "b"])
        self.assertFalse(clean)
        self.assertIn("| `b` | no result |", body)
        body, clean = evaluate.item_report([], None, ["a"])
        self.assertFalse(clean)
        self.assertTrue(evaluate.item_report(res, None, ["a"])[1])


class WorkflowParityTest(unittest.TestCase):
    """evaluate.yml must measure the verifier that agent.yml runs (ADR 0007)."""

    def load(self, name: str) -> dict:
        return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))

    def verifier_step(self, workflow: dict, step_id: str = "verifier") -> dict:
        steps = [s for job in workflow["jobs"].values() for s in job.get("steps", []) if s.get("id") == step_id]
        self.assertEqual(len(steps), 1)
        return steps[0]

    def test_same_model_and_step(self) -> None:
        agent_wf, eval_wf = self.load("agent.yml"), self.load("evaluate.yml")
        self.assertEqual(agent_wf["env"]["VERIFIER_MODEL"], eval_wf["env"]["VERIFIER_MODEL"])
        a, e = self.verifier_step(agent_wf), self.verifier_step(eval_wf)
        self.assertEqual((a["uses"], a["with"]), (e["uses"], e["with"]))
        fix = self.verifier_step(agent_wf, "verifier_fix")  # the verifier of a corrected proposal
        self.assertEqual((fix["uses"], fix["with"]), (a["uses"], a["with"]))


if __name__ == "__main__":
    unittest.main()


class EvaluationDueTest(unittest.TestCase):
    def issue(self, number: int, fp: str, created: str) -> dict:
        return {"number": number, "created_at": created,
                "body": f"<!-- autopractices:verifier-evaluation result=pass fingerprint={fp} -->"}

    def test_due(self) -> None:
        import datetime as dt
        today = dt.date(2026, 12, 20)
        fp = "0123456789abcdef"
        self.assertEqual(evaluate.evaluation_due([], fp, today), "no evaluation yet")
        self.assertIsNone(evaluate.evaluation_due([self.issue(5, fp, "2026-12-05T03:00:00Z")], fp, today))
        self.assertIn("changed", evaluate.evaluation_due(
            [self.issue(5, fp, "2026-12-05T03:00:00Z"), self.issue(6, "fedcba9876543210", "2026-12-06T03:00:00Z")], fp, today))
        self.assertIn("90 days", evaluate.evaluation_due([self.issue(5, fp, "2026-09-21T03:00:00Z")], fp, today))
