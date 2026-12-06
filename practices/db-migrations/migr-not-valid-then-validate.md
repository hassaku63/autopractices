---
id: migr-not-valid-then-validate
title: Add PostgreSQL foreign key, CHECK, and not-null constraints as NOT VALID, then validate them separately
domain: db-migrations
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/sql-altertable.html
    title: "PostgreSQL Documentation: ALTER TABLE"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The main purpose of the NOT VALID constraint option is to reduce the impact of adding a constraint on concurrent updates. With NOT VALID , the ADD CONSTRAINT command does not scan the table and can be committed immediately. After that, a VALIDATE CONSTRAINT command can be issued to verify that existing rows satisfy the constraint."
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In PostgreSQL, adding a foreign key, CHECK, or not-null constraint normally scans the whole table to check existing rows, and the table accepts no other writes until that command commits. Add the constraint with `NOT VALID` instead: it skips the scan, still applies to new inserts and updates, and can commit at once. Then run `VALIDATE CONSTRAINT` as a separate command; it checks existing rows while holding only a SHARE UPDATE EXCLUSIVE lock on the table.

## Decision questions

- Is the table large or busy? The documentation warns that the verification scan on a large table can take a long time while other updates wait; that is the case the two-step form is for.
- Is the constraint a foreign key, CHECK, or not-null constraint? `NOT VALID` is currently allowed only for those three kinds.
- Is it a foreign key? Adding it takes a SHARE ROW EXCLUSIVE lock on both the table and the referenced table, and validating it also takes a ROW SHARE lock on the referenced table.
- Does the table already hold rows that break the rule? A `NOT VALID` constraint stops new violations, so the existing ones can be fixed over time until `VALIDATE CONSTRAINT` succeeds.
- Are you making a large column `NOT NULL` with `SET NOT NULL`? It scans the whole table unless a valid CHECK constraint already proves that no NULL exists. Adding `CHECK (col IS NOT NULL) NOT VALID`, validating it, and then running `SET NOT NULL` lets PostgreSQL skip that scan.

## Misuse and limits

- Do not stop after the first step: until the constraint is validated, the database does not assume it holds for every row in the table.
- Run `VALIDATE CONSTRAINT` after the `ADD CONSTRAINT` has committed. The lock taken by `ADD CONSTRAINT` lasts until that commit, so validating inside the same transaction brings the long lock back.
- The first step is short but not lock-free: most forms of adding a constraint still take an ACCESS EXCLUSIVE lock, and adding a foreign key takes a SHARE ROW EXCLUSIVE lock.
- `NOT VALID` does not apply to UNIQUE or PRIMARY KEY constraints. For those, the same page describes building the index with `CREATE UNIQUE INDEX CONCURRENTLY` and then adding the constraint `USING INDEX`.
- `VALIDATE CONSTRAINT` raises an error on a constraint set to `NOT ENFORCED`.
- With table inheritance, PostgreSQL refuses to treat the parent's constraint as valid while the same constraint on any descendant table is not yet valid.
