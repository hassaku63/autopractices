---
id: go-context-parameter-not-field
title: Pass context.Context down as a parameter, usually the first, instead of storing it in a struct
domain: go
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://go.dev/wiki/CodeReviewComments
    title: "Go Wiki: Go Code Review Comments"
    publisher: The Go Authors (Go Wiki)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Don’t add a Context member to a struct type; instead add a ctx parameter to each method on that type that needs to pass it along."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Thread a `context.Context` through the call chain as an ordinary argument, conventionally the first, starting from the incoming request. That is the route by which deadlines, cancellation, credentials, and trace data reach the code below. Do not park a Context in a struct field. When unsure whether a function needs one, give it the parameter: build `context.Background()` locally only when you can name a reason that passing one in would be wrong.

## Decision questions

- Does a struct have a field of type `context.Context`? Move it to a `ctx` parameter on the methods that use it.
- Does a function create `context.Background()` because its callers do not pass one yet? Add the parameter and thread it through instead.
- Is a custom Context type, or another interface standing in for Context, appearing in signatures? Use `context.Context` itself.
- Is application data travelling as a Context value? Check the other homes the Code Review Comments page names first (parameters, the receiver, globals), and keep in the Context only what genuinely belongs there.

## Misuse and limits

- If a method has to fit an interface you do not control, such as one from the standard library, that page lets the Context live on the struct instead.
