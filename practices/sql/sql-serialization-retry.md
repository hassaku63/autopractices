---
id: sql-serialization-retry
title: Retry the whole transaction on serialization failures under PostgreSQL Repeatable Read or Serializable
domain: sql
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/transaction-iso.html
    title: "13.2. Transaction Isolation"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "When an application receives this error message, it should abort the current transaction and retry the whole transaction from the beginning."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

PostgreSQL defaults to Read Committed. Under Repeatable Read or Serializable, concurrent transactions can cause a transaction to be rolled back with a serialization failure, and the documentation requires applications at these levels to be ready to retry. On that error, abort and rerun the whole transaction from the beginning, including its reads, not just the failing statement. Raising the isolation level without such a retry path leaves these failures unhandled.

## Decision questions

- Does the code raise the isolation level above the default, Read Committed? The documentation's retry requirement is stated for Repeatable Read and Serializable.
- Does the error handling recognize serialization failures? Under Serializable they always carry SQLSTATE `40001`, and the documentation recommends a general way to handle them, because it is hard to predict which transactions will be rolled back.
- Does the retry rerun every statement from the start of the transaction, including the reads whose results fed later writes? On the second attempt the transaction sees the change that caused the conflict as part of its starting view.
- Does the application act on data read inside a Serializable transaction before that transaction commits? The documentation says such data is not valid until commit, even for read-only transactions, except a deferrable read-only one.
- Under Repeatable Read, is the transaction read-only? The documentation says read-only transactions at this level never hit serialization conflicts; only those that update may need a retry.

## Misuse and limits

- Do not retry only the statement that failed, and do not keep results read during the aborted attempt; the documentation says applications must not depend on them.
- Do not switch to Repeatable Read to enforce a business rule across rows: it still allows serialization anomalies, and the documentation says such rules are unlikely to work at that level unless explicit locks block the conflicting transactions.
- Serializable can still report unique constraint violations that a serial execution would not, when some transactions insert keys without first checking that the key is free. The documentation's remedy is for every such transaction to check first.
- Changes to a sequence, including the counter behind a `serial` column, are not rolled back when a transaction aborts, so a retried transaction does not reuse the values the failed attempt consumed.
- Restarting transactions has a cost. For performance under Serializable, the documentation advises declaring transactions `READ ONLY` when possible and keeping each transaction no larger than integrity requires.
