# ADR 0010: LLM work runs in a night window, in small and spread-out amounts

- Status: Accepted
- Date: 2026-12-05

## Context

The workflows use the owner's Claude subscription (ADR 0005). Its limits are shared with the owner's own use: a five-hour window that starts at the first message, and a weekly limit that resets at a fixed time. The owner asked for two things (2026-12-05): use the subscription in hours when they cannot use it themselves, so the five-hour windows do not overlap with theirs; and never consume a large amount at once, by making work lighter and spreading it over time. 03:00-07:00 JST is reliably free. Items will grow from 19 to a few hundred as domains are added.

A window opened at 03:00 lasts until 08:00, so no start inside the range closes its window by 07:00: the best is to start early and finish small. Timing does not help against the weekly limit; only volume does. GitHub starts scheduled runs late: between 2.7 and 19.5 hours late in this repository from 2026-12-05 to 2026-12-28.

## Decision

- **Night window.** A scheduled run does LLM work only if it starts between 03:00 and 07:00 JST. Runs the owner dispatches by hand are not limited.
- **Several starts a night.** Each workflow that uses an LLM is scheduled five times for a night, every 3 hours from 15:07 to 03:07 JST, so any delay from 0 to 15 hours puts at least one start inside the window if all starts of that night are equally late. A longer delay can miss the window (see Consequences). `scripts/window.py` gives the work to the first run that starts inside the window. The other runs do no LLM work, so each workflow's cap on work per night holds however many starts fall inside the window. A failed run still counts as that night's run; a cancelled one does not.
  - `agent.yml` (re-verification, new items, triage): for Monday morning.
  - `evaluate.yml`: every night. It evaluates only when the current verifier has no evaluation or its latest is 90 days old, so most nights end in the plan job without an LLM. A change to the verifier is evaluated the next night; until then the merge gate (ADR 0007) keeps agent pull requests from auto-merging. Its sessions run one at a time.
  - `audit.yml`: for the morning of the 3rd of January, April, July, and October.
  - `translate.yml`: every night (ADR 0011).
  - `freshness.yml`: for the morning of the 2nd and 16th. Only its `claude-code` job uses an LLM: one short session that reads the Anthropic sources (ADR 0003). The run that has the night's work also scans the other sources. If no run starts inside the window, the night's last scheduled start scans them without the `claude-code` job.
- **Lighter re-verification.** When a `stale` issue's only finding is `overdue` and every source was fetched and none moved, the writer is not run. The verifier checks the unchanged item against the freshly fetched sources, so each source is still opened before the date changes (ADR 0001 principle 1).
- **Due dates spread by week.** An item falls due at `verified_at` plus its interval, moved up to 3 weeks later into one of 4 weekly slots fixed by its ID. Items verified on the same day fall due in different weeks.
- **One topic at a time.** Dispatching `evaluate.yml` with `items` accepts domain names as well as item IDs, so one domain can be re-checked without checking everything.
- **New LLM jobs follow the same rules.** The translation job (ADR 0002) runs as one nightly batch with a cap on files per night, not once per merge.

This replaces the ADR 0004 statement that all LLM jobs run together in one weekly run.

## Consequences

- When no start falls inside the window, or the night's run fails, the LLM work waits for the next scheduled night: a week for the agent run, three months for the audit.
- The owner shares the window that the night run opened only between 07:00 and 08:00.
- When `stale` or `drift` issues stay open over 30 days (a health report finding, ADR 0008), the agent run can move from weekly to nightly with a small cap, instead of raising the cap of one run.
