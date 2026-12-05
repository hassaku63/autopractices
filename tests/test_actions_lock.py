"""Every action a workflow uses is in .github/workflows/actions.lock for that workflow.

GitHub refuses to run a workflow whose actions are missing from the lockfile, and actionlint and zizmor
do not notice. Run `gh actions-lock` after changing any `uses:` (AGENTS.md)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
STEP_USES = re.compile(r"^\s*(?:-\s+)?uses:\s*['\"]?([\w.-]+/[\w./-]+@[\w.-]+)", re.M)


class ActionsLockTest(unittest.TestCase):
    def test_every_step_action_is_locked_for_its_workflow(self) -> None:
        locked = yaml.safe_load((WORKFLOWS / "actions.lock").read_text())["workflows"]
        for path in sorted(WORKFLOWS.glob("*.yml")):
            rel = f".github/workflows/{path.name}"
            used = set(STEP_USES.findall(path.read_text()))
            missing = used - set(locked.get(rel, []))
            self.assertEqual(missing, set(), f"{rel} uses actions missing from actions.lock; run `gh actions-lock`")

    def test_check_fails_on_a_missing_entry(self) -> None:
        text = "steps:\n  - uses: actions/checkout@v7.0.1\n  - uses: 'owner/new-action@v1'\n"
        self.assertEqual(set(STEP_USES.findall(text)) - {"actions/checkout@v7.0.1"}, {"owner/new-action@v1"})


if __name__ == "__main__":
    unittest.main()
