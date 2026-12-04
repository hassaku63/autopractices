---
id: go-mod-tool-directive
title: Track Go-based developer tools with go.mod tool directives instead of a tools.go file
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
    quote: "Go modules can now track executable dependencies using tool directives in go.mod."
    license: CC-BY-4.0
    pinned: golang/website@fb9c874ba2fd2728107c0335e337ec3afabc03ce:_content/doc/go1.24.md
  - url: https://go.dev/doc/modules/managing-dependencies
    title: Managing dependencies - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This will add a tool directive to your go.mod file, and ensure the necessary require directives are present."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
related: [go-mod-go-line-is-minimum]
---

## Claim

When the module is on Go 1.24 or later, pin code generators and linters written in Go with `go get -tool <pkg>` and invoke them as `go tool <name>`, including from `//go:generate` lines. The older habit of a build-tagged `tools.go` with blank imports plus `go run <full path>` or `go install` into a shared GOBIN is the pre-1.24 workaround and should not be reproduced in new code.

## Decision questions

- Does the module's `go` line already allow 1.24? If not, is raising it acceptable for this repository's consumers?
- Is the tool written in Go and fetched as a module? Non-Go tools (shell scripts, binaries from release pages) are outside this mechanism.
- Does an existing `tools.go` file still exist only to keep tool requirements in go.mod? If so, migrating removes it.
- Are Makefiles, CI scripts and `//go:generate` lines calling the tool via `go tool`, so they use the version pinned in go.mod?
- Is upgrading all tools at once (`go get tool`) intended, or should a single tool be bumped?

## Misuse and limits

- Tool requirements join the module graph and take part in version selection; a tool with heavy dependencies can raise versions of libraries your code also imports. Consider a separate module for such tools.
- Do not add a `tool` line by hand without the matching `require`; run `go mod tidy` or use `go get -tool`.
- If several tools share the last path element, or the name clashes with a built-in tool such as `vet`, `go tool` needs the full package path.
- Keep the `tools.go` pattern only for modules that must still build with Go older than 1.24.
