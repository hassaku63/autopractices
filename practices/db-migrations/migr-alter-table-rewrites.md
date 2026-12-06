---
id: migr-alter-table-rewrites
title: Check for table rewrites before running PostgreSQL ALTER TABLE
domain: db-migrations
kind: review-lens
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/sql-altertable.html
    title: "PostgreSQL Documentation: ALTER TABLE"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "An ACCESS EXCLUSIVE lock is acquired unless explicitly noted."
    license: PostgreSQL
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [migr-lock-timeout, migr-not-valid-then-validate, migr-create-index-concurrently]
---

## Claim

Before an ALTER whose rewrite or exclusive lock would be costly on this table's size, check whether the operation rewrites rows or rebuilds indexes and which lock it takes. Rebuilding can temporarily require up to twice the disk space, and PostgreSQL takes an `ACCESS EXCLUSIVE` lock unless the documentation lists an exception. A column addition that changes only metadata can still need that lock.

## Decision questions

- Does the new column have a volatile default such as `clock_timestamp()`, use stored generation or identity, or use a domain type with constraints? PostgreSQL rewrites the table and its indexes for these additions.
- Does the new column have a nonvolatile default? PostgreSQL evaluates it at statement time and stores the resulting value in metadata for existing rows. An ordinary nullable column without a default also needs no rewrite.
- Is the migration changing a column type? Check whether conversion changes any values and whether PostgreSQL can reuse the old indexes.
- Does the statement group several changes? Check the strongest lock required by any subcommand and estimate space for the table and index rebuilds that can result.

## Misuse and limits

- A type change can avoid rewriting rows when it leaves their contents unchanged and the old type is binary coercible to the new type or is an unconstrained domain over it. PostgreSQL can still rebuild affected indexes if they cannot be shown to be equivalent.
- A verification scan and a rewrite have different effects. For example, adding a regular `CHECK` constraint checks existing rows without rewriting them. See `migr-not-valid-then-validate` to separate validation from adding the constraint.
