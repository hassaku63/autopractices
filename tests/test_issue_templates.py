"""The issue templates parse and set a title and labels (ADR 0014)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from issue_labels import KINDS, STAGE  # noqa: E402

TEMPLATES = ROOT / ".github" / "ISSUE_TEMPLATE"


def front(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    return yaml.safe_load(text.split("---\n")[1] if path.suffix == ".md" else text)


class IssueTemplateTest(unittest.TestCase):
    def test_every_template_has_a_title_labels_and_a_description(self) -> None:
        paths = [p for p in sorted(TEMPLATES.iterdir()) if p.name != "config.yml"]
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path.name):
                meta = front(path)
                self.assertTrue(meta["title"])
                self.assertTrue(meta["description" if path.suffix == ".yml" else "about"])
                self.assertTrue(meta["labels"])
                for label in meta["labels"]:
                    self.assertTrue(label in KINDS or label.startswith(STAGE), label)

    def test_config_parses(self) -> None:
        self.assertIs(yaml.safe_load((TEMPLATES / "config.yml").read_text(encoding="utf-8"))["blank_issues_enabled"], False)


if __name__ == "__main__":
    unittest.main()
