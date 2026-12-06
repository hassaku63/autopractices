---
id: go-error-wrap-boundary
title: Wrap an error only when callers may depend on it
domain: go
kind: review-lens
strength: official
status: active
sources:
  - url: https://go.dev/blog/go1.13-errors
    title: Working with Errors in Go 1.13
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In other words, wrapping an error makes that error part of your API."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Before adding context with `fmt.Errorf`, decide whether callers should be able to match the original error. Use `%w` when callers may rely on a match through `errors.Is` or `errors.As`. Use `%v` when the error comes from an implementation detail you may later replace.

## Decision questions

- Did the caller supply the failing dependency, such as an `io.Reader`? Wrapping allows the caller to inspect that dependency's error.
- Would a caller's match still hold if you changed database packages? If preserving that match is outside your API contract, return a message with `%v` that does not wrap the database error.

## Misuse and limits

- Both verbs preserve the same message text. Choosing `%v` prevents callers from unwrapping the original error through this value, but does not hide the error text.
