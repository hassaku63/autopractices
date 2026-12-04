---
id: go-range-over-func-iterators
title: Use range-over-func iterators and the iter-based slices/maps helpers instead of hand-rolled collection loops
domain: go
kind: version-dependent
strength: official
applies_to:
  go: ">=1.23"
status: active
sources:
  - url: https://go.dev/doc/go1.23
    title: Go 1.23 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Keys returns an iterator over keys in a map."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.23.md
  - url: https://go.dev/doc/go1.22
    title: Go 1.22 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "“For” loops may now range over integers."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.22.md
  - url: https://pkg.go.dev/iter
    title: iter package - iter - Go Packages
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Yield panics if called after it returns false."
    license: BSD-3-Clause
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
related: [go-loopvar-per-iteration, go-mod-go-line-is-minimum]
---

## Claim

From Go 1.23, a function of type `iter.Seq[V]` or `iter.Seq2[K, V]` can be the operand of `for ... range`, and the standard `slices` and `maps` packages produce and consume such sequences. Expose traversal as an iterator instead of a visitor callback, a channel generator, or a freshly built slice. Note that `maps.Keys`/`maps.Values` in the standard library yield a sequence, not a slice; wrap them with `slices.Collect` or `slices.Sorted` when a slice is required.

## Decision questions

- Does the module's `go` line allow 1.23 features (1.22 for `for i := range n`)?
- Does the caller need all elements at once (return a slice) or only to walk them, possibly stopping early (return an iterator)?
- Is map iteration order visible in output or tests? If so, is it passed through `slices.Sorted(maps.Keys(m))`?
- Would a channel-based generator here leak a goroutine when the consumer breaks out early? An iterator avoids that.
- Is a hand-written `for i := 0; i < n; i++` loop that never uses anything but `i` better written as `for i := range n`?

## Misuse and limits

- An iterator body must stop calling `yield` once it returns false; ignoring that result causes a runtime panic.
- Do not convert hot inner loops over plain slices to iterators for style alone; a direct `range` over the slice is simplest.
- Single-use sequences (for example ones that read from a stream) cannot be ranged twice; document it when an iterator is not reusable.
