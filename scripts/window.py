"""The night window for LLM work (ADR 0010).

Scheduled runs that use an LLM work in the window, 03:00 to 07:00 JST, when the owner does not use
their Claude subscription. GitHub may start a scheduled run hours late, so each workflow has several
starts a night. The first run that starts inside the window does the work; every other run does none.
Runs the owner dispatches by hand are not limited.

freshness.yml runs this file as a script, because its scan uses no LLM and must not be lost with the window:
the night's last start scans even when it is late, if no run started inside the window.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Asia/Tokyo")
START_HOUR = 3
END_HOUR = 7

_HOURS = f"{START_HOUR:02d}:00-{END_HOUR:02d}:00 JST"
OUTSIDE = f"scheduled run outside {_HOURS}: no LLM work this time (ADR 0010)"
TAKEN = f"run {{id}} already started in {_HOURS} tonight: no LLM work this time (ADR 0010)"


def in_window(moment: dt.datetime) -> bool:
    return START_HOUR <= moment.astimezone(ZONE).hour < END_HOUR


def _created(run: dict) -> dt.datetime:
    return dt.datetime.fromisoformat(run["created_at"].replace("Z", "+00:00")).astimezone(ZONE)


def earlier_run(runs: list[dict], own: dict) -> int | None:
    """The first run that started inside the window before own, in the same night. runs: scheduled runs of own's workflow.

    A cancelled run does not count: GitHub cancels a run that waits in a concurrency group when a newer one arrives."""
    night = _created(own).date()
    before = [r for r in runs if (_created(r), r["id"]) < (_created(own), own["id"])
              and in_window(_created(r)) and _created(r).date() == night and r["conclusion"] != "cancelled"]
    return min(before, key=lambda r: (_created(r), r["id"]))["id"] if before else None


def _api(path: str, jq: str):
    result = subprocess.run(["gh", "api", path, "--jq", jq], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"gh api {path} failed: {result.stderr.strip()}", file=sys.stderr)
        result.check_returncode()
    return json.loads(result.stdout)


def own_and_scheduled_runs() -> tuple[dict, list[dict]]:
    """This run and the latest scheduled runs of its workflow. Needs `actions: read` and GH_TOKEN."""
    repo = os.environ["GITHUB_REPOSITORY"]
    own = _api(f"repos/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}", "{id, conclusion, created_at, workflow_id}")
    runs = _api(f"repos/{repo}/actions/workflows/{own['workflow_id']}/runs?event=schedule&per_page=30",
                "[.workflow_runs[] | {id, conclusion, created_at}]")
    return own, runs


def why_not(event: str, now: dt.datetime | None = None) -> str | None:
    """Why this run must do no LLM work, or None when it may."""
    if event != "schedule":
        return None
    if not in_window(now or dt.datetime.now(dt.timezone.utc)):
        return OUTSIDE
    own, runs = own_and_scheduled_runs()
    # A later run counts this one only by its start time, so a run that started just before the window does nothing.
    if not in_window(_created(own)):
        return OUTSIDE
    earlier = earlier_run(runs, own)
    return TAKEN.format(id=earlier) if earlier else None


def has_turn(event: str, now: dt.datetime | None = None) -> bool:
    """Whether this run does LLM work. Prints the reason when it does not."""
    reason = why_not(event, now)
    if reason:
        print(reason)
    return reason is None


def scan_anyway(now: dt.datetime | None = None) -> bool:
    """For the night's last start: whether it is too late for the window and no run started in the window tonight."""
    if in_window(now or dt.datetime.now(dt.timezone.utc)):
        return False
    own, runs = own_and_scheduled_runs()
    return earlier_run(runs, own) is None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", default="")
    parser.add_argument("--last-start", action="store_true", help="this run is the last start of the night")
    args = parser.parse_args(argv)
    llm = has_turn(args.event)
    scan = llm or (args.last_start and scan_anyway())
    print(f"LLM work: {llm}; scan: {scan}")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as fh:
            fh.write(f"llm={str(llm).lower()}\nscan={str(scan).lower()}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
