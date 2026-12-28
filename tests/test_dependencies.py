"""Tests for scripts/dependencies.py. No network access and no gh calls."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import dependencies as deps  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO = "o/r"
PULL = {"number": 1, "title": "Bump x", "draft": False, "user": {"login": deps.BOT}, "base": {"ref": "main"}, "head": {"sha": "s", "repo": {"full_name": REPO}}}
COMMIT = {"author": {"login": deps.BOT}, "commit": {"verification": {"verified": True}}}
FILE = {"filename": "uv.lock", "status": "modified"}
CHECK = {"name": "check", "app": {"slug": "github-actions"}, "conclusion": "success"}


def lock(*packages: tuple[str, str], head: str = "version = 1", registry: str = "https://pypi.org/simple") -> str:
    return head + "\n" + "".join(f'[[package]]\nname = "{n}"\nversion = "{v}"\nsource = {{ registry = "{registry}" }}\n' for n, v in packages)


class VersionTest(unittest.TestCase):
    def test_compatible(self) -> None:
        for old, new, want in (("7.2.0", "7.4.1", True), ("7.2.0", "7.2.1", True), ("7.2", "7.2.1", True), ("7.9.0", "7.10.0", True),
                               ("7.2.0", "8.0.0", False), ("0.7.0", "0.7.1", True), ("0.7.0", "0.8.0", False),
                               ("7.4.1", "7.2.0", False), ("7.2.0", "7.3.0rc1", False)):
            with self.subTest(old=old, new=new):
                self.assertEqual(deps.compatible(old, new), want)


class LockTest(unittest.TestCase):
    def test_only_compatible_updates_pass(self) -> None:
        old = lock(("a", "1.0.0"), ("b", "2.0.0"))
        self.assertEqual(deps.lock_reasons(old, lock(("a", "1.1.0"), ("b", "2.0.0"))), [])
        for new in (lock(("a", "2.0.0"), ("b", "2.0.0")), lock(("a", "1.1.0")), lock(("a", "1.1.0"), ("b", "2.0.0"), ("c", "1.0.0")),
                    lock(("a", "1.1.0"), ("b", "2.0.0"), head="version = 2"), lock(("a", "1.1.0"), ("b", "2.0.0"), registry="https://example.com")):
            with self.subTest(new=new):
                self.assertEqual(len(deps.lock_reasons(old, new)), 1)

    def test_reads_the_real_lock(self) -> None:
        text = (ROOT / "uv.lock").read_text(encoding="utf-8")
        self.assertEqual(deps.lock_reasons(text, text), [])


class PullTest(unittest.TestCase):
    def test_reasons(self) -> None:
        self.assertEqual(deps.pull_reasons(REPO, PULL, [COMMIT], [FILE], [CHECK]), [])
        fork = {**PULL, "head": {"sha": "s", "repo": {"full_name": "x/r"}}}
        person = {**COMMIT, "author": {"login": "someone"}}
        unsigned = {**COMMIT, "commit": {"verification": {"verified": False}}}
        workflow = {"filename": ".github/workflows/ci.yml", "status": "modified"}
        for args in ((fork, [COMMIT], [FILE], [CHECK]), ({**PULL, "draft": True}, [COMMIT], [FILE], [CHECK]), (PULL, [COMMIT, person], [FILE], [CHECK]),
                     (PULL, [unsigned], [FILE], [CHECK]), (PULL, [COMMIT], [FILE, workflow], [CHECK]), (PULL, [COMMIT], [FILE], []),
                     (PULL, [COMMIT], [FILE], [{**CHECK, "conclusion": "failure"}]), (PULL, [COMMIT], [FILE], [{**CHECK, "app": {"slug": "other"}}])):
            with self.subTest(args=args):
                self.assertEqual(len(deps.pull_reasons(REPO, *args)), 1)

    def run_merge(self, new_lock: str, pull: dict = PULL, refuse: bool = False) -> tuple[list[str], list[tuple]]:
        merges = []

        def api(path: str, *args: str) -> str:
            if path.endswith("/merge"):
                merges.append((path, *args))
                if refuse:
                    raise subprocess.CalledProcessError(1, "gh", stderr="HTTP 405")
                return "{}"
            if "/contents/" in path:
                return new_lock if path.endswith("ref=s") else lock(("a", "1.0.0"))
            for part, value in (("/commits?", [COMMIT]), ("/files?", [FILE]), ("/check-runs?", {"check_runs": [CHECK]}),
                                ("/compare/", {"merge_base_commit": {"sha": "b"}}), ("/pulls?", [copy.deepcopy(pull)])):
                if part in path:
                    return json.dumps(value)
            raise AssertionError(path)

        with mock.patch.object(deps, "_api", side_effect=api):
            return deps.merge(REPO), merges

    def test_merges_the_commit_it_checked(self) -> None:
        log, merges = self.run_merge(lock(("a", "1.1.0")))
        self.assertEqual(log, ["#1 Bump x: merged"])
        self.assertIn("sha=s", merges[0])

    def test_leaves_the_rest(self) -> None:
        self.assertEqual(self.run_merge(lock(("a", "2.0.0")))[1], [])
        self.assertEqual(self.run_merge(lock(("a", "1.1.0")), {**PULL, "user": {"login": "someone"}}), (["no open Dependabot pull request"], []))
        self.assertIn("refused", self.run_merge(lock(("a", "1.1.0")), refuse=True)[0][0])


class WorkflowTest(unittest.TestCase):
    def test_never_runs_the_code_of_a_pull_request(self) -> None:
        workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "watch.yml").read_text(encoding="utf-8"))
        self.assertEqual(set(workflow[True]), {"schedule", "workflow_dispatch"})  # YAML reads the key `on` as True
        job = workflow["jobs"]["dependencies"]
        self.assertEqual(job["steps"][0]["with"], {"persist-credentials": False})  # no `ref`: main
        self.assertNotIn("environment", job)
        self.assertNotIn("secrets.", json.dumps(job))


if __name__ == "__main__":
    unittest.main()
