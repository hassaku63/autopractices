"""Tests for scripts/issue_labels.py (ADR 0014, #684)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from issue_labels import KINDS, labels_for, prefix_of, run  # noqa: E402

NEVER_FROM_A_TITLE = {"stage:proposal", "stage:ready", "needs-decision", "priority:high"}


class LabelsForTest(unittest.TestCase):
    def test_every_kind_gets_its_own_label(self) -> None:
        for kind in KINDS:
            expected = ["stage:observation", "content-fix"] if kind == "content-fix" else [kind]
            self.assertEqual(labels_for(f"{kind}(go/go-x): subject", []), expected, kind)

    def test_kinds_without_an_area(self) -> None:
        self.assertEqual(labels_for("rights: a quote of mine", []), ["rights"])
        self.assertEqual(labels_for("translation: AGENTS.md drops a condition", []), ["translation"])

    def test_a_title_with_no_kind_lands_as_observation(self) -> None:
        for title in ("cli: a domain for command-line interface design", "synthesis/synth-go-x: add a source", "harness-upkeep/harness-x: y",
                      "observation(go): an older title", "observation: an older title"):
            self.assertEqual(labels_for(title, []), ["stage:observation"], title)

    def test_no_domain_is_named_like_a_kind(self) -> None:
        domains = yaml.safe_load((Path(__file__).resolve().parent.parent / "practices" / "domains.yaml").read_text(encoding="utf-8"))["domains"]
        self.assertFalse({d["name"] for d in domains} & set(KINDS))

    def test_unmatched_titles_land_as_observation(self) -> None:
        for title in ("Feedback skill is confusing", "Fix the thing: details", "proposal(synthesis): x", "", "(go): x", "42: x"):
            self.assertEqual(labels_for(title, []), ["stage:observation"], title)

    def test_legacy_capitalized_prefix_still_matches(self) -> None:
        self.assertEqual(labels_for("Candidate: gha-x", []), ["candidate"])

    def test_a_placed_issue_is_left_alone(self) -> None:
        for existing in (["stage:observation"], ["stage:proposal"], ["stage:ready"], ["harness"], ["stage:ready", "harness"], ["candidate", "priority:high"]):
            self.assertEqual(labels_for("harness: y", existing), [], existing)

    def test_other_labels_do_not_count_as_placed(self) -> None:
        self.assertEqual(labels_for("harness: y", ["priority:high"]), ["harness"])

    def test_no_title_can_set_a_label_that_gates_the_agent_run(self) -> None:
        titles = [f"{word}{tail}" for word in (*KINDS, "ready", "proposal", "stage", "stage:ready", "needs-decision", "priority", "priority:high", "observation")
                  for tail in ("(go/x): y", ": y", "(x)", "")]
        for title in titles:
            self.assertFalse(NEVER_FROM_A_TITLE & set(labels_for(title, [])), title)

    def test_prefix_of_needs_one_word_before_the_bracket_or_colon(self) -> None:
        self.assertEqual(prefix_of("harness: x"), "harness")
        self.assertEqual(prefix_of("harness(issues): x"), "harness", "the form of older titles")
        self.assertIsNone(prefix_of("two words: x"))


class RunTest(unittest.TestCase):
    def env(self, title: str, labels: list[str]) -> dict[str, str]:
        return {"REPO": "o/r", "NUMBER": "7", "TITLE": title, "LABELS": json.dumps(labels)}

    def test_adds_the_labels_with_gh(self) -> None:
        calls: list[list[str]] = []
        gh = lambda args: (calls.append(args), subprocess.CompletedProcess(args, 0, "", ""))[1]
        code, line = run(self.env("content-fix(go/go-x): y", []), gh)
        self.assertEqual(code, 0)
        self.assertEqual(calls, [["issue", "edit", "7", "--repo", "o/r", "--add-label", "stage:observation", "--add-label", "content-fix"]])
        self.assertEqual(line, "#7: added stage:observation, content-fix.")

    def test_a_placed_issue_makes_no_call(self) -> None:
        gh = lambda args: self.fail("gh must not be called")
        code, line = run(self.env("harness: y", ["harness"]), gh)
        self.assertEqual((code, line), (0, "#7: already placed, nothing changed."))

    def test_a_failure_is_a_warning_not_a_failed_run(self) -> None:
        gh = lambda args: subprocess.CompletedProcess(args, 1, "", "HTTP 403")
        code, line = run(self.env("harness: y", []), gh)
        self.assertEqual(code, 0)
        self.assertIn("could not add harness", line)

    def test_the_title_never_reaches_the_summary_line(self) -> None:
        gh = lambda args: subprocess.CompletedProcess(args, 0, "", "")
        _, line = run(self.env("::set-output name=x::y", []), gh)
        self.assertNotIn("::", line)


if __name__ == "__main__":
    unittest.main()
