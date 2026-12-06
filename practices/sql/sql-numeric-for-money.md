---
id: sql-numeric-for-money
title: Store money and other exact quantities in PostgreSQL numeric, not real or double precision
domain: sql
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/datatype-numeric.html
    title: "8.1. Numeric Types"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "It is especially recommended for storing monetary amounts and other quantities where exactness is required."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Give columns that hold money, or any figure that has to come out exact, the PostgreSQL type `numeric`. `real` and `double precision` are binary floating point: some values are kept only as approximations, so what you read back can be a little off, the error carries into calculations, and equality tests between such values can surprise you. The price of exactness is speed, since math on `numeric` runs much slower than on integers or floats.

## Decision questions

- Does a column store prices, balances, totals, or other amounts that people will add up or compare? Use `numeric`.
- Does the query compare floating-point values for equality, or sum many of them for a figure that must match exactly? Expect small discrepancies.
- Is the value a measurement where a tiny approximation error is fine and speed matters? Then a floating-point type can be the right choice.

## Misuse and limits

- With a declared scale, as in `numeric(10, 2)`, PostgreSQL rounds extra fractional digits on input and raises an error if the integer part is too long. Choose the precision and scale on purpose.
- `numeric` is exact only where the operation allows it; the PostgreSQL manual names addition, subtraction, and multiplication, not every operation.
