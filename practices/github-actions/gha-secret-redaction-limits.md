---
id: gha-secret-redaction-limits
title: GitHub Actions log redaction relies on exact matches; store one value per secret and register derived values
domain: github-actions
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/reference/security/secure-use
    title: Secure use reference
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Structured data can cause secret redaction within logs to fail, because redaction largely relies on finding an exact match for the specific secret value."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [gha-audit-third-party-action-source]
---

## Claim

Log redaction in GitHub Actions looks for the exact secret string. A JSON, XML, or YAML document saved as one secret is therefore poorly protected: when one field is printed by itself, nothing matches. Split such data so that every secret holds a single value. A value derived from a secret, such as a signed JWT or a Base64 copy, stays visible unless the workflow registers it, for example with `::add-mask::`.

## Decision questions

- Is a service-account file, config blob, or other structured document stored as a single secret? Split it into one secret per sensitive field.
- Does a step mint a token, sign a JWT, or encode a secret differently? Register the result as a secret before anything could print it.
- Have you looked at the run log after trying valid and invalid inputs? Error output from a tool can carry a secret the redaction misses.

## Misuse and limits

- The runner does the redacting, so a secret the job never used, or that the runner cannot access, is not hidden. Once a secret has appeared in a log in the clear, removing that log and replacing the secret are the remedies the Secure use reference gives.
- Redaction concerns log output. The reference separately asks you to review the repository's code and the actions it uses, to check that secrets are not sent to hosts they should not reach.
