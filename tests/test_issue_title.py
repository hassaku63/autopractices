"""Tests for scripts/issue_title.py (ADR 0014)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from issue_title import area_of, issue_title  # noqa: E402


class IssueTitleTest(unittest.TestCase):
    def test_area_with_and_without_an_id(self) -> None:
        self.assertEqual(issue_title("content-fix", "github-actions", "date not stated", "gha-x"), "content-fix(github-actions/gha-x): date not stated")
        self.assertEqual(issue_title("harness", "health", "monthly health report"), "harness(health): monthly health report")

    def test_area_of_items_and_syntheses(self) -> None:
        self.assertEqual(area_of("practices/go/go-json-omitzero.md"), "go")
        self.assertEqual(area_of("syntheses/synth-go-x.md"), "synthesis")
        for path in ("p", "practices/go.md", "docs/adr/0014.md"):
            with self.assertRaises(ValueError):
                area_of(path)


if __name__ == "__main__":
    unittest.main()
