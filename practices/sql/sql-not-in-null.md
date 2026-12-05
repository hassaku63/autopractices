---
id: sql-not-in-null
title: Do not use NOT IN (subquery) when the subquery can return NULL; use NOT EXISTS
domain: sql
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/functions-subquery.html
    title: "9.25. Subquery Expressions"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Note that if the left-hand expression yields null, or if there are no equal right-hand values and at least one right-hand row yields null, the result of the NOT IN construct will be null, not true."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

When the subquery behind `NOT IN` returns at least one NULL and no value equal to the left-hand expression, the result is null, not true. So once the subquery holds a NULL, `NOT IN` never yields true for any row. PostgreSQL describes this as SQL's normal rules for Boolean combinations of null values. Use `NOT EXISTS` with a correlated condition, which yields only true or false, or make sure the subquery cannot return NULL.

## Decision questions

- Can the column the subquery returns be NULL? If so, one NULL row makes `NOT IN` null for every left-hand value that has no match.
- Can the left-hand expression be NULL? Such a row gets null from `NOT IN` instead of true, except that the manual gives true when the subquery returns no rows at all. Decide separately how those rows should be handled.
- Does the test need values from the outer row? Inside a `NOT EXISTS` subquery you may use the outer query's columns; for each outer row, the subquery sees them as fixed values.

## Misuse and limits

- Rewriting the test as `<> ALL (subquery)` does not help: PostgreSQL states that `NOT IN` is equivalent to `<> ALL`, and `ALL` is null when no comparison is false and at least one is null.
- The row-constructor form, `(a, b) NOT IN (subquery)`, has the same problem: if no subquery row is equal and a NULL member leaves even one row comparison unknown, the result is null rather than true.
- When neither the left-hand expression nor the subquery column can be NULL, `NOT IN` yields only true or false, and no rewrite is needed.
- In `NOT EXISTS`, what the subquery selects is usually irrelevant, since only the presence of rows counts. The exception the manual names is a set-returning function in the output list: it might return zero rows and so change the result.
- The source is the PostgreSQL manual, which presents these forms as SQL-compliant; check your engine's own documentation before relying on the same behavior elsewhere.
