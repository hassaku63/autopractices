---
id: go-benchmark-b-loop
title: Write new benchmarks with for b.Loop() instead of looping to b.N
domain: go
kind: version-dependent
strength: official
applies_to:
  go: ">=1.24"
status: active
sources:
  - url: https://go.dev/doc/go1.24
    title: Go 1.24 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Benchmarks may now use the faster and less error-prone testing.B.Loop method to perform benchmark iterations like for b.Loop() { ... } in place of the typical loop structures involving b.N like for range b.N."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.24.md
  - url: https://go.dev/doc/go1.26
    title: Go 1.26 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "With this fix, we expect that all benchmarks can be converted from the old B.N style to the new B.Loop style with no ill effects."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.26.md
  - url: https://pkg.go.dev/testing#B.Loop
    title: testing package - testing - Go Packages
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Benchmarks should either use Loop or contain a loop to b.N, but not both."
    license: BSD-3-Clause
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
related: [go-range-over-func-iterators]
---

## Claim

On Go 1.24+, the default shape of a benchmark is setup, then `for b.Loop() { ... }`. The function body runs once per measurement, so setup is not repeated, the timer is managed automatically, and values used in the loop are kept alive so the compiler cannot delete the work. That removes the usual `b.ResetTimer()` call and package-level "sink" variables. Before Go 1.26, `b.Loop` blocked inlining in the loop body, which could skew results.

## Decision questions

- Does the module's `go` line allow 1.24? Is the benchmark sensitive to inlining, so that 1.26+ is needed for representative numbers?
- Is there expensive setup before the loop that the old style reran (and then hid with `b.ResetTimer`)? That is the strongest reason to convert.
- Does the existing benchmark use a global sink or `runtime.KeepAlive` only to defeat dead-code elimination? With `b.Loop` it can usually go.
- Does the benchmark still contain a loop to `b.N`? Use either `b.Loop` or a `b.N` loop, never both. Reading `b.N` after `b.Loop` returns false, to report averages, is allowed.

## Misuse and limits

- Never combine `for b.Loop()` with a loop over `b.N` in the same benchmark function.
- Per-iteration setup inside the loop is still measured; use `b.StopTimer`/`b.StartTimer` only if it truly must be excluded.
- Benchmarks in modules that must support Go older than 1.24 keep the `b.N` form.
