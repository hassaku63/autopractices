---
id: go-goroutine-lifetimes
title: For each goroutine a change starts, find out when it stops
domain: go
kind: review-lens
strength: consensus
status: active
sources:
  - url: https://go.dev/wiki/CodeReviewComments
    title: "Go Wiki: Go Code Review Comments"
    publisher: The Go Authors (Go Wiki)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Goroutines can leak by blocking on channel sends or receives: the garbage collector will not terminate a goroutine even if the channels it is blocked on are unreachable."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When reviewing Go code that launches a goroutine, ask what ends it, and whether anything does. One parked on a channel operation that never completes is a leak. One that finishes eventually can still do damage while it lingers: closing a channel it still writes to makes it panic, it can race on data the caller has resumed using, and lingering goroutines make memory use hard to predict. Exit points should be easy to see, or stated in a comment.

## Decision questions

- Does the goroutine send or receive on a channel whose other side might never act? Then it can block for good.
- Could the goroutine still be running when the channel it writes to is closed?
- Does the goroutine keep using inputs that the caller starts changing again once it stops waiting for the result?
- Can a reader tell from the code alone when each goroutine finishes? If not, restructure until it is clear, or record the exit conditions in a comment.

## Misuse and limits

- This is a question for review, not a rule with a mechanical fix; the page gives no single pattern for ending goroutines.
