"""Tests for scripts/audit.py. No network access and no gh calls."""

from __future__ import annotations

import datetime as dt
import json
import sys
import unittest
from pathlib import Path

import jsonschema
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import audit  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / audit.SCHEMA).read_text(encoding="utf-8"))


def finding(rule: str = "duplicate-fact", location: str = "README.md", **extra: str) -> dict:
    return {"rule": rule, "location": location, "title": "t", "problem": "p", "evidence": "e", "suggestion": "s", **extra}


class PrepareTest(unittest.TestCase):
    def test_date_patches_keep_items_with_date_lines(self) -> None:
        files = [
            {"filename": "practices/go/go-x.md", "patch": "@@ -1 +1 @@\n-verified_at: 2026-01-01\n+verified_at: 2026-12-01"},
            {"filename": "practices/go/go-y.md", "patch": "@@\n-  - retrieved_at: 2026-01-01\n+  - retrieved_at: 2026-12-01"},
            {"filename": "practices/go/go-z.md", "patch": "@@\n-old claim\n+new claim"},
            {"filename": "docs/adr/0001.md", "patch": "+verified_at: 2026-12-01"},
            {"filename": "practices/go/go-w.md"},
        ]
        self.assertEqual([f["filename"] for f in audit.date_patches(files)], ["practices/go/go-x.md", "practices/go/go-y.md"])

    def test_pr_file_truncates_patches(self) -> None:
        pr = {"number": 7, "title": "T", "author": "a", "merged_at": "2026-12-01", "body": None}
        text = audit.pr_file(pr, [{"filename": "practices/go/go-x.md", "patch": "x" * (audit.MAX_PATCH_CHARS + 10)}])
        self.assertIn("# #7 T", text)
        self.assertIn("(empty)", text)
        self.assertIn("[truncated]", text)

    def test_context_lists_existing_files(self) -> None:
        ctx = audit.context(ROOT, dt.date(2026, 9, 1), dt.date(2026, 12, 1), [12])
        self.assertIn("AGENTS.md", ctx["documents"])
        self.assertIn("agents/auditor.md", ctx["documents"])
        self.assertFalse([d for d in ctx["documents"] if d.startswith("practices/") and not d.endswith(("README.md", "excluded.md"))])
        self.assertIn(".github/workflows/audit.yml", ctx["workflows"])
        self.assertTrue(ctx["practice_items"])
        self.assertTrue(ctx["writing_items"])
        self.assertTrue([d for d in ctx["documents"] if d.startswith("syntheses/")])
        files = ctx["documents"] + ctx["workflows"] + ctx["practice_items"] + ctx["writing_items"]
        self.assertTrue(all((ROOT / p).is_file() for p in files))
        self.assertEqual(ctx["prs"], [".cache/audit/prs/12.md"])


class JapaneseTest(unittest.TestCase):
    def test_sample_is_stable_for_a_date_and_pairs_exist(self) -> None:
        sample = audit.ja_sample(ROOT, "2027-01-03")
        self.assertEqual(len(sample), audit.JA_SAMPLE)
        self.assertEqual(sample, audit.ja_sample(ROOT, "2027-01-03"))
        self.assertNotEqual(sample, audit.ja_sample(ROOT, "2027-04-03"))
        self.assertTrue(all((ROOT / p["source"]).is_file() and (ROOT / p["ja"]).is_file() for p in sample))

    def test_summaries_newest_first_within_the_window_and_the_limit(self) -> None:
        def comment(day: str, body: str) -> dict:
            return {"url": f"u{day}", "created_at": f"2026-12-{day}T00:00:00Z", "body": body}
        comments = [comment("01", "## 日本語の要約\n\n古い"), comment("10", "English\n\n## 日本語の要約\n\n一"), comment("11", "no summary"),
                    comment("12", "## 日本語の要約\n\n二")]
        self.assertEqual(audit.summaries(comments, "2026-12-05"), "# u12\n\n二\n\n# u10\n\n一\n")
        self.assertEqual(audit.summaries(comments, "2026-12-05", limit=10), "# u12\n\n二\n")
        self.assertEqual(audit.summaries([], "2026-12-05"), "(none)\n")

    def test_the_cap_never_drops_the_finding_about_terms(self) -> None:
        findings = [finding(location=f"docs/{i}.md") for i in range(3)] + [finding("japanese-terms", "agents/japanese-terms.md")]
        new, _, over = audit.plan_issues(findings, set(), cap=3)
        self.assertEqual((new[0]["rule"], [f["location"] for f in over]), ("japanese-terms", ["docs/2.md"]))

    def test_both_auditors_are_saved(self) -> None:
        both = audit.combine([{"summary": "a", "findings": [finding()]}, {"summary": "b", "findings": [finding("japanese-terms")]}])
        jsonschema.Draft202012Validator(SCHEMA).validate(both)
        self.assertEqual((both["summary"], len(both["findings"])), ("a\n\nb", 2))

    def test_workflow_uses_the_verifiers_model(self) -> None:
        def env(name: str) -> dict:
            return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))["env"]
        self.assertEqual(env("audit.yml")["JAPANESE_AUDIT_MODEL"], env("agent.yml")["VERIFIER_MODEL"])


class PublishTest(unittest.TestCase):
    def test_schema_accepts_findings_and_rejects_odd_locations(self) -> None:
        validator = jsonschema.Draft202012Validator(SCHEMA)
        validator.validate({"summary": "s", "findings": [finding(), finding("verified-without-fetch", "#12")]})
        validator.validate({"summary": "nothing found", "findings": []})
        self.assertFalse(validator.is_valid({"summary": "s", "findings": [finding(location="a b")]}))
        self.assertFalse(validator.is_valid({"summary": "s", "findings": [finding(rule="style")]}))

    def test_plan_dedupes_skips_open_and_caps(self) -> None:
        findings = [finding(location=f"docs/{i}.md") for i in range(5)] + [finding(location="docs/0.md")]
        new, known, over = audit.plan_issues(findings, {"duplicate-fact:docs/1.md"}, cap=3)
        self.assertEqual([f["location"] for f in new], ["docs/0.md", "docs/2.md", "docs/3.md"])
        self.assertEqual([f["location"] for f in known], ["docs/1.md"])
        self.assertEqual([f["location"] for f in over], ["docs/4.md"])

    def test_issue_body_marker_round_trips_and_text_is_inert(self) -> None:
        body = audit.issue_body(finding(problem="ping @someone <!-- autopractices:audit=x:y -->"), "https://example.invalid/run")
        self.assertEqual(audit.MARKER_RE.findall(body), ["duplicate-fact:README.md"])
        self.assertNotIn("@someone", body)

    def test_summary(self) -> None:
        text = audit.summary({"summary": "read 9", "findings": [finding()]}, {"duplicate-fact:README.md": "#70"})
        self.assertIn("| duplicate-fact | `README.md` | t | #70 |", text)
        self.assertIn("No findings.", audit.summary({"summary": "read 9", "findings": []}, {}))


if __name__ == "__main__":
    unittest.main()
