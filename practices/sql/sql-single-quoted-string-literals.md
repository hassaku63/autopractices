---
id: sql-single-quoted-string-literals
title: Put SQL string values in single quotes; SQLite turns unknown double-quoted names into strings
domain: sql
kind: anti-pattern
strength: official
status: retired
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
edited_at: 2026-12-29
review_interval_days: 180
---

## Claim

Retired: the models tested in #857 quoted SQL string values correctly in new code and pointed out the double quotes in existing code, all without this item.

## Decision questions

- None; the item is retired.

## Misuse and limits

- Do not cite this item. It is kept only so that its ID is not reused.
