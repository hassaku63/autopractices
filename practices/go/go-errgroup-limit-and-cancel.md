---
id: go-errgroup-limit-and-cancel
title: Fan out fallible work with errgroup for shared cancel, Wait's error, and SetLimit
domain: go
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://pkg.go.dev/golang.org/x/sync/errgroup
    title: errgroup package - golang.org/x/sync/errgroup - Go Packages
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Package errgroup provides synchronization, error propagation, and Context cancellation for groups of goroutines working on subtasks of a common task."
    license: BSD-3-Clause
    pinned: golang/sync@5071ed6a9f1617117556b66384f765c934de3698:errgroup/errgroup.go
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [go-waitgroup-go, go-goroutine-lifetimes]
---

## Claim

When a loop fans out tasks that can fail, prefer `golang.org/x/sync/errgroup` over a bare `sync.WaitGroup`: `WithContext` cancels a shared context on the first error so peers can stop, `Wait` returns that error, and `SetLimit` bounds how many goroutines run at once.

## Decision questions

- Do the tasks return errors the caller must see? Use `errgroup`; a WaitGroup has no error channel of its own.
- Should the other tasks stop after the first failure? Create the group with `WithContext`, pass the derived context into each task, and honor `ctx.Done()`.
- Could a large input start too many goroutines at once? Call `SetLimit` before `Go`, and keep in mind that `Go` blocks until a slot is free under that limit.
- Is this a one-shot batch? Do not reuse a Group for a later batch; the package says a Group is for one overall task.

## Misuse and limits

- A zero Group does not cancel on error and has no limit; those behaviors need `WithContext` and `SetLimit`.
- `SetLimit` must not change while any goroutine in the group is still active.
- The first `Go` must happen before `Wait`; starting the group with `Wait` and no prior `Go` is wrong.
- Cancel alone does not stop work that never checks the context; each task still has to return when canceled.
- `golang.org/x/sync` is maintained by the Go team outside the standard library, so the module must be listed in `go.mod`.
