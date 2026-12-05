---
id: go-crypto-rand-for-secrets
title: Make keys and tokens with crypto/rand, never math/rand; on Go 1.24+ use rand.Text and drop the Read error handling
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
    quote: "Do not use package math/rand or math/rand/v2 to generate keys, even throwaway ones."
    license: CC-BY-4.0
  - url: https://go.dev/doc/go1.24
    title: Go 1.24 Release Notes
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The Read function is now guaranteed not to fail. It will always return nil as the error result."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Produce keys, tokens, and any other secret from `crypto/rand`, including short-lived ones. `math/rand` and `math/rand/v2` are the wrong tool here: with a time-based seed their output has very little entropy. On Go 1.24 or later, `crypto/rand.Text` returns a secure random string directly, and `crypto/rand.Read` no longer reports errors, so code that checks its error result guards against something that cannot happen.

## Decision questions

- Does code that makes a session ID, API key, password-reset token, or similar value import `math/rand` or `math/rand/v2`? Switch it to `crypto/rand`.
- Is the project on Go 1.24 or later, and does it need the secret as text? Call `rand.Text()` instead of encoding bytes by hand.
- On an older Go, or when a specific format is required? Read bytes from `crypto/rand` and encode them with `encoding/hex` or `encoding/base64`.
- Does the code handle an error from `crypto/rand.Read` on Go 1.24 or later? That branch can no longer run; if reading from `crypto/rand.Reader` ever fails, the program crashes instead.

## Misuse and limits

- The rule against `math/rand` applies on every Go version; only `rand.Text` and the error-free `Read` depend on 1.24.
- The release notes say the no-fail change matters mainly to programs that replace `crypto/rand.Reader`, and they name Linux kernels older than 3.17 as a case where the default reader can still fail.
