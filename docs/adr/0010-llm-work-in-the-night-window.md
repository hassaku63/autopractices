# ADR 0010: LLM work runs in a night window, in small and spread-out amounts

- Status: Accepted
- Date: 2026-12-05

## Context

The workflows use the owner's Claude subscription (ADR 0005). Its limits are shared with the owner's own use: a five-hour window that starts at the first message, and a weekly limit that resets at a fixed time. The owner asked for two things (2026-12-05): use the subscription in hours when they cannot use it themselves, so the five-hour windows do not overlap with theirs; and never consume a large amount at once, by making work lighter and spreading it over time. 03:00-07:00 JST is reliably free. Items will grow from 19 to a few hundred as domains are added.

A window opened at 03:00 lasts until 08:00, so no start inside the range closes its window by 07:00: the best is to start early and finish small. Timing does not help against the weekly limit; only volume does. GitHub may start a scheduled run hours late (one run started 5 hours late).

## Decision

- **Night window.** Scheduled runs that use an LLM start at 03:07 or 04:07 JST. `scripts/window.py` makes a scheduled run that starts outside 03:00-07:00 JST do no LLM work; the next run picks the work up. Runs the owner dispatches by hand are not limited.
  - `agent.yml` (re-verification, new items, triage): Monday 03:07.
  - `evaluate.yml`: nightly at 04:07. It evaluates only when the current verifier has no evaluation or its latest is 90 days old, so most nights end in the plan job without an LLM. A change to the verifier is evaluated the next night; until then the merge gate (ADR 0007) keeps agent pull requests from auto-merging. Its sessions run one at a time.
  - `audit.yml`: 03:07 on the 3rd of each quarter.
  - `freshness.yml`: 03:07 on the 2nd and 16th. Only its `claude-code` job uses an LLM: one short session that reads the Anthropic sources (ADR 0003).
- **Lighter re-verification.** When a `stale` issue's only finding is `overdue` and every source was fetched and none moved, the writer is not run. The verifier checks the unchanged item against the freshly fetched sources, so each source is still opened before the date changes (ADR 0001 principle 1).
- **Due dates spread by week.** An item falls due at `verified_at` plus its interval, moved up to 3 weeks later into one of 4 weekly slots fixed by its ID. Items verified on the same day fall due in different weeks.
- **One topic at a time.** Dispatching `evaluate.yml` with `items` accepts domain names as well as item IDs, so one domain can be re-checked without checking everything.
- **New LLM jobs follow the same rules.** The translation job (ADR 0002) runs as one nightly batch with a cap on files per night, not once per merge.

This replaces the ADR 0004 statement that all LLM jobs run together in one weekly run.

## Consequences

- Work that misses its night waits for the next scheduled run: a week for the agent run.
- The owner shares the window that the night run opened only between 07:00 and 08:00.
- When `stale` or `drift` issues stay open over 30 days (a health report finding, ADR 0008), the agent run can move from weekly to nightly with a small cap, instead of raising the cap of one run.
