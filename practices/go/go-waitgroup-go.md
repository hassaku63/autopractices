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
edited_at: 2026-12-05
review_interval_days: 180
related: [go-loopvar-per-iteration]
---

## Claim

With a `go` line of 1.25 or later, launch each counted task as `wg.Go(func() { ... })`. The method does the increment before the goroutine starts and the decrement when the function returns, so the classic bugs of calling `Add` inside the goroutine or forgetting `Done` on an early return disappear. Combined with per-iteration loop variables, a fan-out loop needs neither `Add`, `defer Done`, nor an argument just to capture the loop value.

## Decision questions

- Does the module's `go` line allow 1.25? Older modules must keep `Add`/`Done`.
- Does the task need to return an error or cancel siblings on failure? Then a group type with error propagation fits better than a bare WaitGroup.
- Can the task panic? A panic inside the function is not recovered by the WaitGroup and crashes the program.
- Is `Go` called before `Wait` for the initial set of tasks, as the method's contract requires?

## Misuse and limits

- Do not mix styles for the same task: calling `wg.Add(1)` and then `wg.Go(...)` double-counts and `Wait` never returns.
- `Go` takes `func()`; results must be written to captured variables or channels with proper synchronization.
- It does not bound concurrency; a loop over a large input still starts one goroutine per element unless you add a limit.
- When reusing one WaitGroup for successive batches, start a new batch only after the previous `Wait` has returned.
