---
id: sql-skip-locked-queues-only
title: Use PostgreSQL's SKIP LOCKED only for workers claiming rows from a queue-like table
domain: sql
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/sql-select.html
    title: SELECT
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Skipping locked rows provides an inconsistent view of the data, so this is not suitable for general purpose work, but can be used to avoid lock contention with multiple consumers accessing a queue-like table."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

`SELECT ... FOR UPDATE SKIP LOCKED` leaves out every matching row that another transaction holds locked, so the result is missing rows that exist. That suits several workers taking jobs from a shared queue table, where any free job will do. Do not reach for it as a general cure for lock waits: a report, a lookup, or a batch update that must cover every qualifying row will silently skip some.

## Decision questions

- Is this query a worker grabbing the next unclaimed job, where taking a different row is acceptable? Then `SKIP LOCKED` fits.
- Must the statement see or change all rows that match its condition? Then do not skip locked rows; wait for them, or use `NOWAIT` to get an error instead of waiting.
- Is `SKIP LOCKED` being added because a statement blocks on locks? First ask whether missing rows would be correct for that statement.

## Misuse and limits

- A `SKIP LOCKED` query can still block before it looks at a single row, because the table-level `ROW SHARE` lock it needs is unaffected by the option. If even that wait is unacceptable, acquire the table lock beforehand with `LOCK` and `NOWAIT`.
- `SKIP LOCKED` cannot be combined with `FETCH ... WITH TIES`.
