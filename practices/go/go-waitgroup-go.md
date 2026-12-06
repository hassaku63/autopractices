---
id: go-waitgroup-go
title: Start counted goroutines with sync.WaitGroup.Go instead of Add(1) plus defer Done
domain: go
kind: version-dependent
strength: official
applies_to:
  go: ">=1.25"
status: active
sources:
  - url: https://go.dev/doc/go1.25
    title: Go 1.25 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The new WaitGroup.Go method makes the common pattern of creating and counting goroutines more convenient."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.25.md
  - url: https://pkg.go.dev/sync#WaitGroup.Go
    title: sync package - sync - Go Packages
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The function f must not panic."
    license: BSD-3-Clause
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
related: [go-loopvar-per-iteration]
---

## Claim

With a `go` line of 1.25 or later, launch each counted task as `wg.Go(func() { ... })`. Each call starts the function on its own goroutine and counts it in the group until the function returns. That replaces the `wg.Add(1)` plus `go func() { defer wg.Done() ... }()` pattern, which the package documentation describes as common in code written before `Go` existed.

## Decision questions

- Does the module's `go` line allow 1.25? `Go` was added in Go 1.25; older modules keep `Add`/`Done`.
- Can the task panic? The function passed to `Go` must not panic, so recover inside the task if it might.
- Is `Go` called before `Wait` for the first tasks? While the WaitGroup is empty, `Go` must happen before `Wait`; once it holds tasks, a running task may itself call `Go`.

## Misuse and limits

- Do not also call `wg.Add(1)` for a task started with `Go`; `Go` already adds it.
- `Go` takes a `func()` with no result. Values the task writes are safe to read after the `Wait` it unblocks returns, because the return from the function synchronizes before that `Wait` returns.
- Each call starts a new goroutine, so a loop starts one goroutine per element of its input unless you limit how many run at once.
- When one WaitGroup waits for several independent sets of tasks, start a new set only after every previous `Wait` has returned.
