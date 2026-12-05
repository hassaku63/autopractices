"""Tests for scripts/window.py."""

from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import window  # noqa: E402


def utc(hour: int, minute: int = 0) -> dt.datetime:
    return dt.datetime(2026, 12, 6, hour, minute, tzinfo=dt.timezone.utc)


class WindowTest(unittest.TestCase):
    def test_schedule_runs_only_between_03_and_07_jst(self) -> None:
        self.assertTrue(window.is_open("schedule", utc(18, 7)))  # 03:07 JST
        self.assertTrue(window.is_open("schedule", utc(21, 59)))  # 06:59 JST
        self.assertFalse(window.is_open("schedule", utc(22, 0)))  # 07:00 JST
        self.assertFalse(window.is_open("schedule", utc(3, 40)))  # 12:40 JST, a late start

    def test_dispatch_is_not_limited(self) -> None:
        self.assertTrue(window.is_open("workflow_dispatch", utc(3, 40)))
        self.assertTrue(window.is_open("", utc(3, 40)))


if __name__ == "__main__":
    unittest.main()
