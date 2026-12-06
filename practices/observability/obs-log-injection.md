---
id: obs-log-injection
title: Encode untrusted values as structured log fields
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
    quote: "Instead, use structured log formats, such as JSON."
    license: CC-BY-SA-4.0
  - url: https://cwe.mitre.org/data/definitions/117.html
    title: "CWE-117: Improper Output Neutralization for Logs"
    publisher: The MITRE Corporation
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The product constructs a log message from external input, but it does not neutralize or incorrectly neutralizes special elements when the message is written to a log file."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When a log event includes untrusted data, use a structured encoder that escapes values for the output format. Keep the message template constant, pass external values separately, and bound their size. With plain text, line breaks from a value can make one event appear to be several.

## Decision questions

- Which fields come from outside the application, and does the log encoder escape separators and line breaks for the format that readers consume?
- Are message templates constant, with external values passed as fields or arguments?
- Where does the logging path bound the size of the value recorded for an external field?

## Misuse and limits

- A fixed template with parameters still needs an encoder that handles special characters in the rendered output. Parameterization and output encoding address different problems.
- For malformed input, omit or replace the affected field and retain the security event with safe context.
