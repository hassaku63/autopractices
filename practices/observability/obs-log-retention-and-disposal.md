---
id: obs-log-retention-and-disposal
title: Apply the required log retention period to debug logs and copies
domain: observability
kind: review-lens
strength: school
status: active
sources:
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
    title: Logging Cheat Sheet
    publisher: OWASP Cheat Sheet Series
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "Log data, temporary debug logs, and backups/copies/extractions, must not be destroyed before the duration of the required data retention period, and must not be kept beyond this time."
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When adding a log sink or export, identify the retention period that applies and how records are deleted at its end. Include temporary debug logs and every backup, copy, and extract in that review. Legal, regulatory, and contractual obligations, or an owner decision when none of those apply, set the period.

## Decision questions

- What retention period applies to these records, and which obligation or owner decision sets it?
- Where can the same records be found after export or backup, and how does each store expire them?
- When debug logging is enabled temporarily, how will the records already written be removed on schedule?

## Misuse and limits

- Deletion when a store fills can remove records before the required period ends or leave low-volume records past their deadline. Check the time requirement as well as storage limits.
- Check the applicable obligations before choosing a period. The logging guidance does not specify one duration for all logs.
