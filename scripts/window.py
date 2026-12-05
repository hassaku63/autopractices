"""The night window for LLM work (ADR 0010).

Scheduled runs that use an LLM start in the window, 03:00 to 07:00 JST, when the owner does not use
their Claude subscription. GitHub may start a scheduled run hours late; such a run does no LLM work and
leaves it to the next run. Runs the owner dispatches by hand are not limited.
"""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Asia/Tokyo")
START_HOUR = 3
END_HOUR = 7


def is_open(event: str, now: dt.datetime | None = None) -> bool:
    if event != "schedule":
        return True
    hour = (now or dt.datetime.now(dt.timezone.utc)).astimezone(ZONE).hour
    return START_HOUR <= hour < END_HOUR


NOTE = f"scheduled run outside {START_HOUR:02d}:00-{END_HOUR:02d}:00 JST: no LLM work this time (ADR 0010)"
