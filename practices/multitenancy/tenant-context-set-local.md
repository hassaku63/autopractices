---
id: tenant-context-set-local
title: Set per-request PostgreSQL settings such as the tenant with SET LOCAL inside a transaction, not session-level SET
domain: multitenancy
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/sql-set.html
    title: "PostgreSQL: Documentation: 19: SET"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The effects of SET LOCAL last only till the end of the current transaction, whether committed or not."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

After its transaction commits, a plain `SET` (the same as `SET SESSION`) stays in effect until the session ends. When one database session serves several requests, a per-request value such as a tenant ID set this way is still in effect for later requests. `SET LOCAL` lasts only until the current transaction commits or rolls back. Set per-request values with `SET LOCAL` inside the request's transaction. Outside a transaction block, `SET LOCAL` only emits a warning and changes nothing.

## Decision questions

- Can the session that receives the value later serve another request or tenant? If so, a session-level `SET` keeps its value after its transaction commits, until the session ends or another `SET` overrides it.
- Does the code that sets the value run inside an explicit transaction block? If not, `SET LOCAL` has no effect beyond a warning.
- Does the same transaction run a plain `SET` for the same parameter before the `SET LOCAL`? If the transaction commits, that `SET` value takes effect once the `SET LOCAL` value ends.
- Is the value set inside a function that has its own `SET` option for the same parameter? There, `SET LOCAL` is undone at function exit, while a plain `SET` overrides the function's option and persists.

## Misuse and limits

- Do not rely on rollback to clean up a plain `SET`: it disappears only when its transaction is aborted; after commit it lasts for the rest of the session.
- Do not expect a `SET LOCAL` value to carry into the next transaction: after `COMMIT` or `ROLLBACK` the session-level setting is back, so each transaction that needs the value must set it again.
- Rolling back to a savepoint taken before the `SET LOCAL` also cancels it.
- The `set_config` function is documented as equivalent to `SET`; read its own documentation for how to limit its effect to the current transaction.
