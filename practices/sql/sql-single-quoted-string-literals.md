---
id: sql-single-quoted-string-literals
title: Put SQL string values in single quotes; SQLite turns unknown double-quoted names into strings
domain: sql
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.sqlite.org/quirks.html
    title: Quirks, Caveats, and Gotchas In SQLite
    publisher: SQLite
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This misfeature means that a misspelled double-quoted identifier will be interpreted as a string literal, rather than generating an error."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In SQL, single quotes delimit text values and double quotes delimit identifiers such as column names. SQLite bends this for old MySQL compatibility: a double-quoted token that names nothing in scope becomes a text value, with no error. A mistyped column name in double quotes then turns into a constant instead of an error, and a value written in double quotes changes meaning as soon as a column with that name appears. Write every string value in single quotes.

## Decision questions

- Does SQL in the code, migrations, or tests put text values in double quotes, such as `WHERE status = "active"`? Change them to single quotes.
- Would the query still mean the same thing if someone added a column whose name matches one of those double-quoted values? If not, it depends on the fallback.
- Can the application build SQLite itself? The SQLite authors suggest compiling with `-DSQLITE_DQS=0` so the fallback is off by default.
- If not, can each connection turn it off? From SQLite 3.29.0, `sqlite3_db_config()` with `SQLITE_DBCONFIG_DQS_DDL` and `SQLITE_DBCONFIG_DQS_DML` disables it at run time.

## Misuse and limits

- Turning the fallback off makes existing SQL that relies on double-quoted strings fail, so fix that SQL first.
- Since SQLite 3.27.0 the error log records a warning whenever this fallback fires; check it to find the cases still left.
- SQLite keeps the fallback because many applications depend on it, even though its authors regret adding it.
- SQLite's CLI has the fallback off by default since 3.41.0, so SQL that relies on it inside an application can fail when tried in the CLI.
