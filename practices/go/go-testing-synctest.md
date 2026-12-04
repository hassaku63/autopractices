---
id: go-testing-synctest
title: Test timeouts and background goroutines with testing/synctest instead of real sleeps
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
    quote: "The new testing/synctest package provides support for testing concurrent code."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.25.md
  - url: https://pkg.go.dev/testing/synctest
    title: synctest package - testing/synctest - Go Packages
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Time in a bubble only advances when every goroutine in the bubble is durably blocked."
    license: BSD-3-Clause
verified_at: 2026-12-04
edited_at: 2026-12-05
review_interval_days: 180
related: [go-waitgroup-go]
---

## Claim

With a `go` line of 1.25 or later, wrap tests of timeouts, tickers, contexts, and background goroutines in `synctest.Test`. Inside that bubble the `time` package runs on a fake clock that jumps forward as soon as every goroutine in the bubble is durably blocked, and `synctest.Wait` returns once the other goroutines have settled. Such tests run instantly and deterministically, unlike tests that call `time.Sleep` on the real clock and hope the code under test has finished.

## Decision questions

- Does the module's `go` line allow 1.25? In Go 1.24 the package existed only behind `GOEXPERIMENT=synctest` with a slightly different API, and that old API is slated for removal in Go 1.26; do not copy code written against it.
- Does the code under test block only on things the bubble controls (channels created inside it, `time.Sleep`, `sync.Cond.Wait`, a `sync.WaitGroup` used inside it)? Mutex waits, network I/O, and system calls do not count as durably blocked, so the fake clock will not advance past them.
- Does the test talk to a real network or external process? Replace it with an in-process fake such as `net.Pipe` first.
- Does the test need `t.Run`, `t.Parallel`, or `t.Deadline`? These must not be called on the `*testing.T` that `synctest.Test` passes in.
- On Go 1.27 or later, does the test sleep and then check state? `synctest.Sleep` combines the sleep with `Wait`, which avoids a race between the test and the code under test waking at the same instant.

## Misuse and limits

- Do not call `synctest.Test` from inside another bubble, and do not call `Wait` from outside a bubble or from several goroutines at once.
- Channels, timers, and tickers created inside the bubble panic if used from outside it; a `WaitGroup` tied to the bubble is a fatal error if `Add` or `Go` is called from outside.
- A `sync.WaitGroup` declared directly as a package variable cannot be tied to a bubble, so waiting on it may not count as durably blocking; use a pointer such as `new(sync.WaitGroup)`.
- `synctest.Test` waits for every goroutine started in the bubble to exit, so goroutines that leak make the test hang or fail. If all goroutines block with no timer left to fire, the test reports a deadlock.
- Time starts at a fixed fake instant (midnight UTC, 2000-01-01), so assertions on wall-clock values must use relative durations.
- It speeds up tests that wait on the clock; it is not a race detector and does not replace `go test -race`.
