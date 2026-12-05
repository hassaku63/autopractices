---
id: migr-lock-timeout
title: Set lock_timeout in the migration session so PostgreSQL DDL does not wait indefinitely for a lock
domain: db-migrations
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/runtime-config-client.html
    title: "19.11. Client Connection Defaults"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Abort any statement that waits longer than the specified amount of time while attempting to acquire a lock on a table, index, row, or other database object."
    license: PostgreSQL
  - url: https://www.postgresql.org/docs/current/explicit-locking.html
    title: "13.3. Explicit Locking"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This mode guarantees that the holder is the only transaction accessing the table in any way."
    license: PostgreSQL
  - url: https://www.postgresql.org/docs/current/sql-altertable.html
    title: ALTER TABLE
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Note that the lock level required may differ for each subform. An ACCESS EXCLUSIVE lock is acquired unless explicitly noted."
    license: PostgreSQL
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

In PostgreSQL, an `ALTER TABLE` subform takes an `ACCESS EXCLUSIVE` lock unless its reference entry says otherwise. That lock conflicts with every other lock mode, including the one a plain `SELECT` takes and holds until its transaction ends. Without a timeout, the DDL waits indefinitely for those locks to be released. Set `lock_timeout` in the migration's own session, not in `postgresql.conf`, so the statement aborts after a bounded wait instead.

## Decision questions

- Which lock does each `ALTER TABLE` subform in the migration need? The reference page gives the level per subform; `ACCESS EXCLUSIVE` applies unless noted, and a statement with several subcommands takes the strictest level any of them needs.
- Could another session hold a lock on the table in a transaction that stays open, even one that only read the table? A lock is normally held until the end of its transaction, and `ACCESS EXCLUSIVE` conflicts with all modes.
- Is `statement_timeout` already set for the session? `lock_timeout` only has an effect when it is shorter, because otherwise the statement timeout always triggers first.
- Does the migration acquire several locks? The limit applies to each lock acquisition attempt separately, so the total wait can be longer than the setting.
- What happens when the statement aborts on the timeout? Plan to run it again after the conflicting transaction has ended.

## Misuse and limits

- Do not set `lock_timeout` in `postgresql.conf`; the PostgreSQL documentation advises against it because it would affect all sessions.
- `lock_timeout` does not limit how long the statement runs once it holds its locks; it can only fire while waiting for a lock.
- A value without units is read as milliseconds, and zero, the default, disables the timeout.
