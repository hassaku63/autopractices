---
id: go-goroutine-stop-signal
title: Put each blocking channel send or receive in a select that also watches cancellation
domain: go
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://go.dev/blog/pipelines
    title: "Go Concurrency Patterns: Pipelines and cancellation"
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This is a resource leak: goroutines consume memory and runtime resources, and heap references in goroutine stacks keep data from being garbage collected. Goroutines are not garbage collected; they must exit on their own."
    license: CC-BY-4.0
  - url: https://pkg.go.dev/context
    title: context package - context - Go Packages
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The callers of gen need to cancel the context once they are done consuming generated integers not to leak the internal goroutine started by gen."
    license: BSD-3-Clause
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [go-goroutine-lifetimes, go-range-over-func-iterators, go-waitgroup-go]
---

## Claim

Give every goroutine that can block on a channel send or receive a way to stop. Put each such operation in a `select` that also receives from `ctx.Done()` or a done channel, and cancel or close that signal when the consumer stops. A bare send or receive with no cancellation case stays blocked once the other side leaves, and the runtime does not collect that goroutine.

## Decision questions

- Does a channel generator or pipeline stage send with a bare `ch <- v`, or receive with no other case, while a consumer may return early? Then replace that operation with a `select` that also watches a done signal, as the pipelines post does with `done` and as the `context` package example does with `ctx.Done()`.
- Who closes or cancels that signal? The pipelines post closes a shared `done` channel (often with `defer`) so every stage returns; the `context` example calls the `CancelFunc` from `WithCancel` once the caller finishes consuming.
- Is the signal a done channel or a `context.Context`? Either works when every blocking case also selects on it; `context` is the form the package documentation shows for request-scoped cancellation across call boundaries.
- Could the consumer stop before all values are sent? Prefer an iterator when that fits (`go-range-over-func-iterators`); when a goroutine-fed channel remains, it still needs the cancellation select above.

## Misuse and limits

- Buffering the outbound channel only delays the leak; the pipelines post presents it as a temporary fix when the buffer holds every value that will be sent, not as a substitute for cancellation.
- Closing `done` or cancelling the context unblocks senders; it does not by itself wait for them. Pair this item with waiting on the goroutine (`go-waitgroup-go`) when the caller must see that work finished.
- `go-goroutine-lifetimes` asks when each goroutine ends and notes that its source gives no single ending pattern; this item names the cancellation select those two sources show.
