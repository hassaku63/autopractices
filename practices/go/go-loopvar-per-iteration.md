---
id: go-loopvar-per-iteration
title: Drop per-iteration copies of loop variables only when go.mod declares go 1.22 or later
domain: go
kind: version-dependent
strength: official
applies_to:
  go: ">=1.22"
status: active
sources:
  - url: https://go.dev/doc/go1.22
    title: Go 1.22 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "In Go 1.22, loop variables are created anew for each iteration, so such references are no longer at risk of using a variable after it has been updated by the loop."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.22.md
  - url: https://go.dev/blog/loopvar-preview
    title: Fixing For Loops in Go 1.22 - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "the new semantics will only apply in packages contained in modules that declare go 1.22 or later in their go.mod files."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
related: [go-mod-go-line-is-minimum, go-waitgroup-go]
---

## Claim

In a module whose go.mod says `go 1.22` or higher, every pass of a `for` loop gets fresh variables, so closures and goroutines started inside the loop already see their own value. Writing `v := v` or passing the variable as a goroutine argument just to capture it is dead code there. The behavior is keyed to the module's declared language version, not to the toolchain that happens to run the build.

## Decision questions

- What does the `go` line of the module containing this file say? Is there a `//go:build go1.N` constraint on the file that changes its language version?
- Is the copy there only to pin the loop variable for a closure, goroutine, or `&v`, or does it serve another purpose (for example shadowing to change the type, or intentionally sharing state)?
- When reviewing a diff that adds `x := x`, is the target module already at 1.22+? If so, ask for the line to be removed rather than accepted.
- When lowering a module's `go` line below 1.22 (rare), have the loops that capture variables been rechecked?

## Misuse and limits

- Do not remove copies in a module still declaring `go 1.21` or older: the old shared-variable semantics still apply there even when building with a new toolchain.
- Code copied between modules can change meaning if the two modules declare different `go` lines.
- The change covers variables declared by the `for` statement (including 3-clause loops); it does not make a variable declared outside the loop per-iteration.
- Per-iteration variables can cost an allocation when the address escapes; this is rarely relevant, but do not reintroduce copies as a "performance fix" without a benchmark.
