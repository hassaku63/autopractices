---
id: go-log-or-return-error
title: Let the caller decide whether to log an error you return
domain: go
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://google.github.io/styleguide/go/best-practices
    title: Go Best Practices
    publisher: Google
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In any case, giving the caller control helps avoid logspam."
    license: unknown
  - url: https://go.dev/wiki/CodeReviewComments
    title: "Go Wiki: Go Code Review Comments"
    publisher: The Go Authors (Go Wiki)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Handle the error, return it, or, in truly exceptional situations, panic."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When a Go function returns an error, usually leave logging to the caller. The caller can decide whether to log the failure, limit how often it is logged, continue after handling it, or abort. If this function handles the error and reports it through a log, give maintainers enough context to diagnose the failure while keeping sensitive user data out of logs visible to untrusted readers or retained beyond need.

## Decision questions

- Does the function log a failure and then return it? Prefer returning the error without logging it, or logging it without returning it, so the caller is not left with a duplicate entry.
- Does the function need to report an error without returning it? If it logs the failure, does the message say what went wrong and include only information appropriate for that destination?

## Misuse and limits

- When the caller logs the error, the source location in the log is the caller's, rather than the line where the error arose.
- The recommendation against duplicate logging comes from Google's advisory Go Best Practices, which leaves the logging decision to the caller in the usual case.
