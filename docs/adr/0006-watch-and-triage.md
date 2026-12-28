# ADR 0006: New items come from watched sources through triage and owner selection

- Status: Accepted
- Date: 2026-12-05

## Context

Items entered only when someone wrote them by hand. P4 (#43) adds collection. Sources must be read politely (ADR 0003), and agents that read web content stay read-only (ADR 0004, ADR 0005).

## Decision

- **Registry.** Watched sources live in `sources/registry.yaml` (schema: `schema/registry.schema.json`). Pilot: `go` (Go blog, Go releases) and `github-actions` (GitHub changelog entries labeled Actions). Changes go through pull requests.
- **Daily watch, no LLM.** `.github/workflows/watch.yml` reads each feed once a day with `scripts/fetcher.py` and queues new entries. The GitHub changelog feed holds only about ten entries, a few days' worth, so a weekly read would miss entries. A source's first scan queues only entries from the last 7 days. An entry published more than 90 days ago is not queued, and a queued entry is removed once its publication date is more than 90 days ago. The queue holds entry IDs and metadata, never page text.
- **Weekly triage.** The agent run fetches the queued entries' pages and runs a triage agent with read-only tools. It decides `candidate` or `skip` per entry, in the same safe-outputs pattern as ADR 0005.
- **At most three candidate issues per run.** A marker `<!-- autopractices:source=<16 hex> -->` keeps one issue per entry. Candidates over the cap are listed in the run log, not opened.
- **Owner selection.** The owner marks a candidate `stage:ready`, or closes it and adds a line to the domain's `excluded.md`. The next agent run writes `stage:ready` candidates with the P3 writer and verifier. New items auto-merge under the ADR 0005 rules; the owner's control points are `stage:ready` and the monthly health report.

## Consequences

- Entries skipped by triage are not recorded anywhere but the run log.
- Losing the Actions cache loses the queue; the next scan of each source starts over as a first scan.
- Harness sources have no usable feed and are not watched.
