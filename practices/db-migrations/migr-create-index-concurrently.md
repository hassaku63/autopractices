---
id: migr-create-index-concurrently
title: Index live PostgreSQL tables with CREATE INDEX CONCURRENTLY outside a transaction; drop invalid leftovers
domain: db-migrations
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/sql-createindex.html
    title: "PostgreSQL: Documentation: CREATE INDEX"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Another difference is that a regular CREATE INDEX command can be performed within a transaction block, but CREATE INDEX CONCURRENTLY cannot."
    license: PostgreSQL
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

On a live PostgreSQL table, a plain `CREATE INDEX` blocks inserts, updates, and deletes until the build finishes, which can take hours on very large tables. Use `CREATE INDEX CONCURRENTLY` instead. It cannot run inside a transaction block, so do not put it in a migration step that runs in one. If a concurrent build fails, it leaves an invalid index that queries ignore but writes still maintain; drop it and run the build again.

## Decision questions

- Will anything write to the table while the migration runs? A plain build lets other sessions read the table, but their inserts, updates, and deletes wait until the build is done.
- Does your migration tool run each migration inside a transaction block? Then the concurrent build has to run in a step outside one, because PostgreSQL rejects `CREATE INDEX CONCURRENTLY` inside a transaction block.
- Is the table partitioned? Concurrent builds on a partitioned table are not supported. Build the index concurrently on each partition, then create the index on the partitioned table without `CONCURRENTLY`; that last step only records metadata.
- Is the index unique? From the second table scan on, other transactions already see the uniqueness constraint enforced, so they can get violation errors before the index is usable, even if the build later fails. An invalid index left by a failure in the second scan keeps enforcing uniqueness.
- Did a concurrent build fail, for example on a deadlock or a uniqueness violation? Look for an index marked `INVALID` in psql's `\d` output, drop it, and run `CREATE INDEX CONCURRENTLY` again, or rebuild it with `REINDEX INDEX CONCURRENTLY`.

## Misuse and limits

- A concurrent build does more work than a plain one: it scans the table twice and waits for existing transactions that could modify or use the index, so it takes significantly longer. Its extra CPU and I/O can slow other work.
- Long-running transactions hold the build up, because each phase waits for older transactions to end. Even after the command returns, queries may not use the index while transactions older than the start of the build are still open.
- Only one concurrent index build can run on a table at a time, and neither kind of build allows other schema changes to the table while it runs.
- Retrying with `IF NOT EXISTS` does not repair a failed build: the invalid index still holds the name, so the command only issues a notice and makes no new index. Drop the invalid index first.
- On temporary tables, `CREATE INDEX` is always non-concurrent; no other session can reach them.
