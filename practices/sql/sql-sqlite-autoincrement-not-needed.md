---
id: sql-sqlite-autoincrement-not-needed
title: In SQLite, INTEGER PRIMARY KEY already assigns IDs; add AUTOINCREMENT only if IDs must never repeat or go backwards
domain: sql
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.sqlite.org/autoinc.html
    title: SQLite Autoincrement
    publisher: SQLite
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The AUTOINCREMENT keyword imposes extra CPU, memory, disk space, and disk I/O overhead and should be avoided if not strictly needed."
    license: unknown
  - url: https://www.sqlite.org/quirks.html
    title: Quirks, Caveats, and Gotchas In SQLite
    publisher: SQLite
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This often causes confusion for people who initially learned SQL on MySQL and then start using SQLite, and expect the two systems to work identically."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In SQLite, a column declared `INTEGER PRIMARY KEY` is the table's rowid under a different name, and an insert that leaves it empty gets a fresh integer automatically. All `AUTOINCREMENT` adds is a guarantee that an ID, once committed, is never handed out again and that IDs always grow, which plain rowids can break after the row with the highest ID is deleted. It costs extra work on every insert, so leave it out unless the application depends on that.

## Decision questions

- Was `AUTOINCREMENT` added out of habit from another database, expecting it to be what makes IDs automatic? In SQLite, `INTEGER PRIMARY KEY` alone generates them, and the keyword behaves differently from MySQL's.
- Would it harm the application if a new row received the ID of a row deleted earlier, for example because IDs are kept outside the database? Then `AUTOINCREMENT` is justified.
- Does the code rely on IDs always increasing in insert order? Plain rowids can stop doing so after deletes; `AUTOINCREMENT` keeps them increasing.

## Misuse and limits

- The automatic ID comes from the rowid, so it does not apply to an `INTEGER PRIMARY KEY` column in a `WITHOUT ROWID` table.
- Even with `AUTOINCREMENT`, IDs from rolled-back inserts can be used again; only committed IDs are never reused.
- `AUTOINCREMENT` keeps its counter in the internal `sqlite_sequence` table; leave that table alone unless you understand how the counter is used.
