---
id: go-vet-stdversion
title: Check standard-library calls against the go line with the stdversion vet check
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
    retrieved_at: 2026-12-06
    quote: "The go vet subcommand now includes the stdversion analyzer, which flags references to symbols that are too new for the version of Go in effect in the referring file."
    license: CC-BY-4.0
  - url: https://go.dev/doc/go1.27
    title: Go 1.27 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "go test now invokes the stdversion vet check by default."
    license: CC-BY-4.0
  - url: https://go.googlesource.com/tools/+/refs/heads/master/go/analysis/passes/stdversion/stdversion.go
    title: go/analysis/passes/stdversion/stdversion.go - tools - Git at Google
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Don't report diagnostics for modules marked before go1.21"
    license: BSD-3-Clause
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [go-mod-go-line-is-minimum]
---

## Claim

When code starts using a standard-library function, type, or other symbol, check that it is not newer than the Go version in force for the file. That version comes from the `go` directive in go.mod, or from a `//go:build go1.X` constraint in the file. `go vet` reports such references from Go 1.23 through its stdversion analyzer, and `go test` runs the same check by default from Go 1.27.

## Decision questions

- Does CI run `go vet` with Go 1.23 or later, or `go test` with Go 1.27 or later? With older toolchains, neither runs this check.
- When stdversion reports a symbol, is raising the `go` line intended, with what that means for users of the module (see `go-mod-go-line-is-minimum`)? If not, use an API that the declared version has.
- Does the file carry a `//go:build go1.X` constraint? Then that version, not the `go` line, is the one the file is checked against.

## Misuse and limits

- No report does not prove compatibility. The analyzer stays silent for modules whose `go` line is older than `go1.21`.
- Fields and methods are exempt when their type is also newer than the file's version. The analyzer's documentation gives the reason: such reports may be false, for example when a version-guarded type alias is involved.
- It checks standard-library symbols only. It says nothing about APIs of other modules.
