---
id: sql-sqlite-foreign-keys-pragma
title: Turn on PRAGMA foreign_keys on every SQLite connection; foreign key constraints are off by default
domain: sql
kind: anti-pattern
strength: official
status: draft
sources:
  - url: https://www.sqlite.org/foreignkeys.html
    title: SQLite Foreign Key Support
    publisher: SQLite
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Assuming the library is compiled with foreign key constraints enabled, it must still be enabled by the application at runtime, using the PRAGMA foreign_keys command."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

SQLite accepts FOREIGN KEY declarations but does not enforce them until the application turns enforcement on with `PRAGMA foreign_keys = ON`. The default is off, and the setting belongs to a single database connection. Run the pragma on every connection the application opens, for example in the driver or pool's connection setup, rather than once in a migration or setup script whose connection then closes.

## Decision questions

- Where does each connection get opened (driver, pool, ORM, test fixtures, command-line tools), and does every one of those paths run `PRAGMA foreign_keys = ON`?
- Is the pragma issued outside a transaction? Inside a multi-statement transaction it has no effect and returns no error.
- Does `PRAGMA foreign_keys` on a live connection return `1`? If it returns no data at all, this SQLite build does not support foreign keys (older than 3.6.19, or compiled with `SQLITE_OMIT_FOREIGN_KEY` or `SQLITE_OMIT_TRIGGER`).
- Was the SQLite library compiled with `SQLITE_OMIT_TRIGGER`? In that build the pragma is a no-op and foreign keys are parsed but never enforced.

## Misuse and limits

- Do not rely on the default either way: the SQLite documentation warns that a future release might enable foreign keys by default, so set the pragma explicitly to the value you want.
- A successful CREATE TABLE with a REFERENCES clause is not evidence that enforcement is on; CREATE TABLE behaves the same whether foreign keys are enabled or not.
- Turning the pragma off around a DROP TABLE or ALTER TABLE skips their foreign key handling, and nothing then stops rows that violate the constraints from being written.
- Enabling the pragma does not repair rows written while enforcement was off; those violations remain in the database.
