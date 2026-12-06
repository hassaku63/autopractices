---
id: go-interfaces-at-consumer
title: Declare Go interfaces where they are used, and return concrete types from the implementing package
domain: go
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://go.dev/wiki/CodeReviewComments
    title: "Go Wiki: Go Code Review Comments"
    publisher: The Go Authors (Go Wiki)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Go interfaces generally belong in the package that uses values of the interface type, not the package that implements those values."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

By default in Go, put an interface in the package whose code accepts it, not beside the type that satisfies it. Constructors should give callers the struct itself or a pointer to it, so adding methods later needs no large refactor. An interface that exists only so a type can be faked does not belong in that type's package. Nor does an interface pay off ahead of its first caller: until one exists, there is nothing to shape it against.

## Decision questions

- Does a package declare `type Thinger interface` beside its only implementation and return that interface from `NewThinger()`? Export the concrete type and return it instead.
- Was the interface added so the type could be mocked? First see whether tests can exercise the real implementation through its exported API. If a fake is still needed, the consuming package already declares the interface it calls, and the test provides a fake type that satisfies it.
- Is there already a caller whose needs fix the method set? If not, wait before writing the interface.

## Misuse and limits

- The Code Review Comments page says "generally": treat this as the default for review, not a ban on every interface that an implementing package exports.
- The page presents itself as a collection of recurring review remarks and a companion to Effective Go, so read it as review guidance rather than a full rulebook.
