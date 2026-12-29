---
id: go-ssh-keyexchanges-keep-mlkem
title: Keep ssh.KeyExchangeMLKEM768X25519 in any explicit ssh.Config.KeyExchanges list in Go
domain: go
kind: version-dependent
strength: official
applies_to:
  "golang.org/x/crypto": ">=0.38.0"
  go: ">=1.24"
status: draft
sources:
  - url: https://go.dev/blog/go-256ecc-pqc
    title: Go, 256-bit ECC, and Post-Quantum Cryptography
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "From golang.org/x/crypto v0.38.0, the ssh package has supported and preferred the post-quantum mlkem768x25519-sha256 key exchange when built with Go 1.24 or later."
    license: CC-BY-4.0
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 90
related: [go-pq-in-stdlib-not-godebug-optouts, crypto-hybrid-kex-not-pure, crypto-ssh-pq-kex-warning-fix-server]
---

## Claim

When Go code sets `ssh.Config.KeyExchanges` in `golang.org/x/crypto/ssh`, include `ssh.KeyExchangeMLKEM768X25519` in the list. The Go blog says the package has supported and preferred the post-quantum `mlkem768x25519-sha256` key exchange since x/crypto v0.38.0 when built with Go 1.24 or later, and asks that any explicit list include it. To require it, set the list to that constant alone; connections to peers without it then fail instead of falling back to a classical exchange.

## Decision questions

- Does the code set `KeyExchanges` at all? If it does not, the package already prefers `mlkem768x25519-sha256` on x/crypto v0.38.0 or later built with Go 1.24 or later.
- Which x/crypto version does the module use? From v0.62.0, the package also ranks post-quantum, P-384, P-521, and 3072-bit or larger Diffie-Hellman key exchanges above `curve25519-sha256` and `ecdh-sha2-nistp256`.
- Does the peer support the exchange? The blog names OpenSSH 9.9 or later as a peer that negotiates it, and says connections that negotiate it are protected against passive and harvest-now-decrypt-later attacks.
- Must every connection use post-quantum key exchange? Then set `KeyExchanges` to `[]string{ssh.KeyExchangeMLKEM768X25519}` and expect connections to peers that lack it to fail rather than fall back to a classical key exchange.

## Misuse and limits

- `KeyExchanges` governs confidentiality, not authentication. From x/crypto v0.60.0, programs built with Go 1.27 or later can authenticate hosts and users with `ssh-mldsa44-ed25519` keys, the composite type that OpenSSH 10.6 or later supports.
- Go clients do not signal a preference for post-quantum host keys, so that `ssh.FixedHostKey` keeps working. To migrate, the blog says to distribute the new host key to clients first and then configure `ssh.ClientConfig.HostKeyAlgorithms` to prefer it.
- The Go team says it is considering more changes to `golang.org/x/crypto/ssh`, including GODEBUG settings like those of `crypto/tls`; check the package version in use before relying on the version details above.
