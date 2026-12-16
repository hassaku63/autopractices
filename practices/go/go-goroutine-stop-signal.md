---
id: go-goroutine-stop-signal
title: Guard channel sends that may outlive the consumer with a cancellation select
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
    retrieved_at: 2026-12-16
    quote: "This is a resource leak: goroutines consume memory and runtime resources, and heap references in goroutine stacks keep data from being garbage collected. Goroutines are not garbage collected; they must exit on their own."
    license: CC-BY-4.0
  - url: https://pkg.go.dev/context
    title: context package - context - Go Packages
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-16
    quote: "The callers of gen need to cancel the context once // they are done consuming generated integers not to leak // the internal goroutine started by gen."
    license: BSD-3-Clause
verified_at: 2026-12-16
edited_at: 2026-12-16
review_interval_days: 180
related: [go-goroutine-lifetimes, go-waitgroup-go]
---

## Claim

When a goroutine sends on a channel and the receiver may stop early, put that send in a `select` that also receives from `ctx.Done()` or a done channel, and cancel or close that signal when the consumer leaves. A bare `ch <- v` with no cancellation case stays blocked once nobody receives, and the runtime does not collect that goroutine.

## Decision questions

- Does a channel generator or pipeline stage send with a bare `ch <- v` while a consumer may return before every value is taken? Then replace that send with a `select` that also watches a done signal, as the pipelines post does with `done` and as the `context` package example does with `ctx.Done()`.
- Who closes or cancels that signal? The pipelines post closes a shared `done` channel (often with `defer`) so upstream stages can return; the `context` example calls the `CancelFunc` from `WithCancel` once the caller finishes consuming.
- Is the signal a done channel or a `context.Context`? Either works for the send-side select; `context` is the form the package documentation shows for request-scoped cancellation across call boundaries.
- After senders are unblocked, does a stage still receive on an inbound channel? The pipelines post keeps receiving until that channel is closed, or returns early from its send loop once `done` fires; it does not require every receive to sit in a cancellation `select`.

## Misuse and limits

- The pipelines post also allows a buffer large enough to hold every value that will be sent, so those sends complete without a cancellation signal. That is an alternative when the total is known and fits, not a partial delay of the same leak. A smaller buffer does not fix a consumer that leaves early.
- Closing `done` or cancelling the context unblocks senders; it does not by itself wait for them. Pair this item with waiting on the goroutine (`go-waitgroup-go`) when the caller must see that work finished.
- `go-goroutine-lifetimes` asks when each goroutine ends and notes that its source gives no single ending pattern; this item names the send-side cancellation select those two sources show.
