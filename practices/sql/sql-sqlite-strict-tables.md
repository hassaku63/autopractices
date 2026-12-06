---
id: sql-sqlite-strict-tables
title: Do not assume SQLite enforces column types or non-NULL keys; use STRICT tables or explicit NOT NULL
domain: sql
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.sqlite.org/stricttables.html
    title: STRICT Tables
    publisher: SQLite
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "For this latter group, SQLite supports a strict typing mode, as of version 3.37.0 (2021-11-27), that is enabled separately for each table."
    license: unknown
  - url: https://www.sqlite.org/quirks.html
    title: Quirks, Caveats, and Gotchas In SQLite
    publisher: SQLite
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "You can work around this problem by adding a NOT NULL constraint on each column of the PRIMARY KEY."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

An ordinary SQLite table treats declared column types as hints: a value that cannot be converted is stored as given, with no error. Its primary key also accepts NULL, unless the column is `INTEGER PRIMARY KEY` or the table is `WITHOUT ROWID`. If the application expects the enforcement other SQL engines give, end `CREATE TABLE` with `STRICT` (SQLite 3.37.0 or later), which also makes primary-key columns `NOT NULL`. Without `STRICT`, mark each primary-key column `NOT NULL`.

## Decision questions

- Was the schema written with PostgreSQL, MySQL, or another rigidly typed engine in mind? Then the code likely relies on type checks that ordinary SQLite tables do not make.
- Will every program that opens the database file run SQLite 3.37.0 or later? If not, `STRICT` is not an option for that file.
- Does any column need to hold values of mixed types on purpose? In a `STRICT` table, declare it `ANY`.
- On a table without `STRICT` or `WITHOUT ROWID`, does every primary-key column carry `NOT NULL`? Only a column declared exactly `INTEGER PRIMARY KEY` is exempt; `INT PRIMARY KEY` is not a rowid alias and needs it too.

## Misuse and limits

- `STRICT` still converts values where the conversion loses nothing, so the text `'123'` goes into an `INTEGER` column as the number 123. Only values that cannot be converted that way raise an error, and `ANY` columns take anything.
- A `STRICT` table allows only the type names `INT`, `INTEGER`, `REAL`, `TEXT`, `BLOB`, and `ANY`, and every column needs one; names such as `VARCHAR(50)` or `DATETIME` must be changed.
- SQLite versions before 3.37.0 report an error on a database containing a `STRICT` table. Opening it there with `PRAGMA writable_schema=ON`, as the CLI's `.dump` does, skips the type checks and can let bad values in; `PRAGMA quick_check` on a newer version finds them.
- SQLite keeps the nullable primary key for compatibility even though its own documentation calls it a bug, so do not expect it to change.
