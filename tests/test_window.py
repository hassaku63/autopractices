"""Tests for scripts/window.py and the schedules that rely on it (ADR 0010)."""

from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import window  # noqa: E402

WORKFLOWS = ROOT / ".github" / "workflows"
LLM_WORKFLOWS = ("agent", "audit", "evaluate", "freshness", "translate")


def utc(hour: int, minute: int = 0, day: int = 6) -> dt.datetime:
    return dt.datetime(2026, 12, day, hour, minute, tzinfo=dt.timezone.utc)


def run(number: int, created: dt.datetime, conclusion: str | None = "success") -> dict:
    return {"id": number, "conclusion": conclusion, "created_at": created.strftime("%Y-%m-%dT%H:%M:%SZ")}


class WindowTest(unittest.TestCase):
    def reason(self, own: dict, others: list[dict], now: dt.datetime) -> str | None:
        with mock.patch.object(window, "own_and_scheduled_runs", return_value=(own, [*others, own])):
            return window.why_not("schedule", now)

    def test_the_window_is_03_to_07_jst(self) -> None:
        self.assertFalse(window.in_window(utc(17, 59)))  # 02:59 JST
        self.assertTrue(window.in_window(utc(18, 0)))  # 03:00 JST
        self.assertTrue(window.in_window(utc(21, 59)))  # 06:59 JST
        self.assertFalse(window.in_window(utc(22, 0)))  # 07:00 JST

    def test_dispatch_is_not_limited(self) -> None:
        with mock.patch.object(window, "own_and_scheduled_runs", side_effect=AssertionError("no API call")):
            self.assertTrue(window.has_turn("workflow_dispatch", utc(3, 40)))
            self.assertTrue(window.has_turn("", utc(3, 40)))

    def test_outside_the_window_nothing_runs(self) -> None:
        self.assertEqual(self.reason(run(1, utc(3, 40)), [], utc(3, 40)), window.OUTSIDE)
        # Started inside, but waited in the concurrency group until after the window.
        self.assertEqual(self.reason(run(1, utc(21, 50)), [], utc(22, 5)), window.OUTSIDE)
        # Started just before the window: a later run would not count it, so it must not work.
        self.assertEqual(self.reason(run(1, utc(17, 59)), [], utc(18, 0)), window.OUTSIDE)

    def test_the_first_run_in_the_window_works_and_later_ones_do_not(self) -> None:
        outside, first, second = run(1, utc(15, 7)), run(2, utc(18, 30)), run(3, utc(21, 30))
        self.assertIsNone(self.reason(first, [outside], utc(18, 31)))
        self.assertIsNone(self.reason(first, [outside, second], utc(18, 31)), "a later run does not take the turn")
        self.assertIn("run 2 ", self.reason(second, [outside, first], utc(21, 31)))

    def test_a_failed_run_counts_and_a_cancelled_one_does_not(self) -> None:
        own = run(3, utc(21, 30))
        self.assertIn("run 2 ", self.reason(own, [run(2, utc(18, 30), "failure")], utc(21, 31)))
        self.assertIn("run 2 ", self.reason(own, [run(2, utc(18, 30), None)], utc(21, 31)), "still running")
        self.assertIsNone(self.reason(own, [run(2, utc(18, 30), "cancelled")], utc(21, 31)))

    def test_last_night_does_not_count(self) -> None:
        self.assertIsNone(self.reason(run(3, utc(18, 30, day=7)), [run(2, utc(18, 30, day=6))], utc(18, 31, day=7)))

    def test_a_night_is_a_jst_date(self) -> None:
        # 03:30 JST on the 7th is 18:30 UTC on the 6th.
        self.assertEqual(window._created(run(1, utc(18, 30))).date(), dt.date(2026, 12, 7))


class FreshnessTurnTest(unittest.TestCase):
    def outputs(self, own: dict, others: list[dict], now: dt.datetime, *args: str) -> str:
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(window, "own_and_scheduled_runs", return_value=(own, [*others, own])), \
                mock.patch.object(window, "dt", mock.Mock(wraps=dt, datetime=mock.Mock(wraps=dt.datetime, now=lambda tz: now))), \
                mock.patch.dict(os.environ, {"GITHUB_OUTPUT": f"{tmp}/out"}):
            window.main(["--event", "schedule", *args])
            return Path(f"{tmp}/out").read_text()

    def test_a_start_in_the_window_scans_with_the_llm(self) -> None:
        self.assertEqual(self.outputs(run(1, utc(18, 30)), [], utc(18, 31)), "llm=true\nscan=true\n")

    def test_a_second_start_in_the_window_does_nothing(self) -> None:
        self.assertEqual(self.outputs(run(2, utc(21, 30)), [run(1, utc(18, 30))], utc(21, 31), "--last-start"), "llm=false\nscan=false\n")

    def test_a_start_outside_the_window_leaves_the_scan_to_a_later_one(self) -> None:
        self.assertEqual(self.outputs(run(1, utc(6, 7)), [], utc(6, 8)), "llm=false\nscan=false\n")

    def test_a_late_last_start_scans_without_the_llm_if_nothing_ran(self) -> None:
        late = run(5, utc(23, 0))
        self.assertEqual(self.outputs(late, [run(1, utc(8, 0))], utc(23, 1), "--last-start"), "llm=false\nscan=true\n")
        self.assertEqual(self.outputs(late, [run(1, utc(18, 30))], utc(23, 1), "--last-start"), "llm=false\nscan=false\n")


class ScheduleTest(unittest.TestCase):
    def workflow(self, name: str) -> dict:
        return yaml.safe_load((WORKFLOWS / f"{name}.yml").read_text(encoding="utf-8"))

    def crons(self, name: str) -> list[str]:
        return [s["cron"] for s in self.workflow(name)[True]["schedule"]]  # YAML 1.1 reads the key `on` as true

    def test_any_delay_up_to_15_hours_puts_a_start_in_the_window(self) -> None:
        for name in LLM_WORKFLOWS:
            starts = [utc(int(hour), int(cron.split()[0])) for cron in self.crons(name) for hour in cron.split()[1].split(",")]
            for minutes in range(0, 15 * 60 + 1, 10):
                delay = dt.timedelta(minutes=minutes)
                self.assertTrue(any(window.in_window(s + delay) for s in starts), f"{name}: no start in the window at a delay of {delay}")

    def test_jobs_that_ask_for_the_turn_may_read_the_runs(self) -> None:
        targets = {"make agent-pick", "make watch-triage-prepare", "make audit-prepare", "make evaluate-plan", "make translate-plan", "make night-turn"}
        seen = set()
        for name in LLM_WORKFLOWS:
            for job_id, job in self.workflow(name)["jobs"].items():
                for step in job["steps"]:
                    found = {t for t in targets if t in step.get("run", "")}
                    if found:
                        seen |= found
                        self.assertEqual(job["permissions"].get("actions"), "read", f"{name}.{job_id}")
                        self.assertLessEqual({"GH_TOKEN", "EVENT"}, set(step["env"]), f"{name}.{job_id}")
        self.assertEqual(seen, targets)

    def test_freshness_names_its_last_start(self) -> None:
        env = next(s["env"] for s in self.workflow("freshness")["jobs"]["turn"]["steps"] if s.get("id") == "turn")
        self.assertIn(f"github.event.schedule == '{self.crons('freshness')[-1]}'", env["LAST_START"])


if __name__ == "__main__":
    unittest.main()
