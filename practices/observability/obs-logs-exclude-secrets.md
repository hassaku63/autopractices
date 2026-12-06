---
id: obs-logs-exclude-secrets
title: Keep credentials and sensitive fields out of logs
domain: observability
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
    title: Logging Cheat Sheet
    publisher: OWASP Cheat Sheet Series
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "Session identification values (consider replacing with a hashed value if needed to track session specific events)"
    license: CC-BY-SA-4.0
  - url: https://cwe.mitre.org/data/definitions/532.html
    title: "CWE-532: Insertion of Sensitive Information into Log File"
    publisher: The MITRE Corporation
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The product writes sensitive information to a log file."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Before recording a log event, omit or redact fields that carry credentials or sensitive data. Inspect any request details included in the event, especially URLs that can contain credentials or sensitive query values. If session correlation needs a stable value, consider logging a hash of the session ID.

## Decision questions

- Which passwords, access tokens, session IDs, or sensitive personal data can reach the logger through the values supplied at this call site?
- Where are URL credentials removed and sensitive query values redacted before telemetry is exported?
- When a browser telemetry test submits sample values in those URL components or in sensitive form fields, are those values absent from the exported records?

## Misuse and limits

- Keep the security event and remove or redact the sensitive fields. The logging guidance also describes recording enough context to correlate events and investigate failures.
- Treat debugging output as part of the logging surface. A logger that records sensitive data can expose it to readers who lack access to the application's protected data.
