---
id: go-ssh-keyexchanges-keep-mlkem
title: Keep ssh.KeyExchangeMLKEM768X25519 in any ssh.Config.KeyExchanges list you set in Go
domain: go
kind: version-dependent
strength: official
applies_to:
  golang.org/x/crypto: ">=0.38.0"
  go: ">=1.24"
status: active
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
related: [go-pq-in-stdlib-not-godebug-optouts]
---

## Claim

Do not let an explicit key exchange list drop post-quantum protection from a Go SSH program: leave `ssh.Config.KeyExchanges` unset, or name `ssh.KeyExchangeMLKEM768X25519` in it. The package's own preference already puts this post-quantum hybrid, `mlkem768x25519-sha256`, first when x/crypto v0.38.0 or later is built with Go 1.24 or later. A list holding only that constant makes post-quantum key exchange mandatory; use it only when every peer supports the hybrid, because connections to the rest fail.

## Decision questions

- Is the program built with Go 1.24 or later? The blog ties the package's support for the hybrid to that toolchain as well as to x/crypto v0.38.0.
- Does each connection really settle on the hybrid? Both ends decide. Your program needs the two versions above and no list that omits the hybrid; the peer needs support too, which OpenSSH has from 9.9. A session that ends up on another exchange stays open to an attacker who records it now and decrypts it later.
- Can every peer the program connects to use the hybrid? Only then will a list holding `ssh.KeyExchangeMLKEM768X25519` alone keep all connections working, since the package does not fall back to a classical exchange for a peer that lacks it.

## Misuse and limits

- A list copied from older code that names only `curve25519-sha256` and `ecdh-sha2-nistp256` leaves the hybrid out, and keeps just the two exchanges that x/crypto v0.62.0 and later rank behind post-quantum, P-384, P-521, and 3072-bit or larger Diffie-Hellman exchanges.
- The key exchange setting covers confidentiality, not authentication. To authenticate hosts and users with post-quantum keys, plan on the `ssh-mldsa44-ed25519` type, which works with OpenSSH 10.6 or later and, in Go, needs x/crypto v0.60.0 or later built with Go 1.27 or later.
- Handing out a post-quantum host key does not make Go clients pick it. Once every client holds the new key, rank its type first in `ssh.ClientConfig.HostKeyAlgorithms` yourself; the package leaves this to you for the sake of programs that use `ssh.FixedHostKey`.
- For TLS in Go, the setting to check is `tls.Config.CurvePreferences`, not this one; see `go-pq-in-stdlib-not-godebug-optouts`.
