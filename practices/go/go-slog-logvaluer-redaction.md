---
id: go-slog-logvaluer-redaction
title: Give secret values a safe log representation with slog.LogValuer
domain: go
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://pkg.go.dev/log/slog
    title: "slog package documentation"
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "A LogValuer is any Go value that can convert itself into a Value for logging."
    license: BSD-3-Clause
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When passing a secret as a structured attribute to Go's `log/slog`, use a `LogValue() slog.Value` method on the secret's type for value-based redaction that returns a safe replacement, such as a fixed placeholder. Use `HandlerOptions.ReplaceAttr` when the redaction rule depends on attribute or group names rather than the value's type.

## Decision questions

- Is the attribute value still the secret type, or has the call converted it to a string? Pass the typed value so the handler can resolve its `LogValue` method.
- Does the redaction rule depend on the key or the enclosing groups? Use the attribute and group names passed to `ReplaceAttr`.

## Misuse and limits

- `ReplaceAttr` receives resolved values and runs on the attributes inside a group. It does not run on the group attribute itself.
- The replacement applies when a handler resolves the value. A custom handler must resolve values before formatting them.
