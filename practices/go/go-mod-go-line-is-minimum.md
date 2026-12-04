---
id: go-mod-go-line-is-minimum
title: Treat the go.mod go line as an enforced minimum and use the toolchain line for build preferences
domain: go
kind: version-dependent
strength: official
applies_to:
  go: ">=1.21"
status: active
sources:
  - url: https://go.dev/doc/toolchain
    title: Go Toolchains - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Go 1.21 changed the go line to be a mandatory requirement instead."
    license: CC-BY-4.0
  - url: https://go.dev/doc/go1.25
    title: Go 1.25 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "When the go command updates the go line in a go.mod or go.work file, it no longer adds a toolchain line specifying the command’s current version."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.25.md
  - url: https://go.dev/doc/go1.26
    title: Go 1.26 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Running go mod init using a toolchain of version 1.N.X will create a go.mod file specifying the Go version go 1.(N-1).0."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.26.md
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
related: [go-loopvar-per-iteration, go-range-over-func-iterators]
---

## Claim

The `go` directive is not a note about which Go you built with. Toolchains older than it refuse the module, it sets the language version the compiler applies (loop semantics, available syntax), and every module that depends on yours inherits it as a floor. Raise it only when the code actually needs a newer feature or API. To build your own module with a newer release without forcing that on users, set the `toolchain` line instead.

## Decision questions

- Which language feature or standard-library API in this change actually requires the new `go` value? If none, why is it being raised?
- Is this a library (the `go` line constrains every consumer) or an application/main module (it mostly constrains your own builds and CI)?
- Is the desire really "build with a newer, patched compiler"? That is what the `toolchain` line expresses.
- Does every dependency's `go` line fit under ours? The go command will not accept a lower value than a required module declares.
- After an agent ran `go get` or `go mod tidy`, did the `go` or `toolchain` lines change unintentionally?

## Misuse and limits

- Do not write `go 1.N` matching the newest release by default in new modules or edits; recent `go mod init` deliberately picks an older version for wider compatibility.
- Do not lower the `go` line to "support more users" while the code uses newer APIs or relies on 1.22 loop semantics.
- A `toolchain` line only matters when working inside that module; it does not choose the compiler for modules that depend on you.
- Toolchain switching downloads code via the module proxy; offline or locked-down CI may need `GOTOOLCHAIN=local` and a preinstalled release.
