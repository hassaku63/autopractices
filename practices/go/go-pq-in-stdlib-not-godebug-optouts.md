---
id: go-pq-in-stdlib-not-godebug-optouts
title: Check Go's built-in post-quantum support and distinguish TLS defaults from compatibility settings
domain: go
kind: version-dependent
strength: official
applies_to:
  go: ">=1.24"
status: active
sources:
  - url: https://go.dev/doc/go1.24
    title: Go 1.24 Release Notes
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Such keys are insecure and should not be used."
    license: CC-BY-4.0
  - url: https://go.dev/doc/go1.25
    title: Go 1.25 Release Notes
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "SHA-1 signature algorithms are now disallowed in TLS 1.2 handshakes"
    license: CC-BY-4.0
  - url: https://go.dev/doc/go1.26
    title: Go 1.26 Release Notes
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "post-quantum key exchanges are now enabled by default"
    license: CC-BY-4.0
  - url: https://go.dev/doc/go1.27
    title: Go 1.27 Release Notes
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "now supports ML-DSA private keys, public keys, and signatures."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Check the standard library before adding a post-quantum Go dependency. Go 1.24 adds `crypto/mlkem` and enables hybrid X25519MLKEM768 when TLS uses its default curve preferences. Go 1.26 adds two hybrid groups to that default, and Go 1.27 adds ML-DSA in `crypto/mldsa`, `crypto/x509`, and TLS 1.3. Go 1.24 also rejects RSA keys shorter than 1024 bits, and Go 1.25 disables SHA-1 signatures in TLS 1.2 by default; GODEBUG settings can restore older behavior for tests or old peers.

## Decision questions

- Is TLS using the default curve preferences or an explicit list? Check for X25519MLKEM768 on Go 1.24 and the additional SecP256r1MLKEM768 and SecP384r1MLKEM1024 groups on Go 1.26.
- Does an RSA operation fail with a key shorter than 1024 bits? Go 1.24 rejects these keys. Replace the key and use the GODEBUG setting `rsa1024min=0` only for a test that needs the old behavior.
- Does a peer require SHA-1 signatures in a TLS 1.2 handshake? Go 1.25 disables them. Check whether the peer can use a supported signature algorithm before retaining the GODEBUG setting `tlssha1=1` for compatibility.

## Misuse and limits

- Go 1.24 documents the GODEBUG setting `tlsmlkem=0` as a way to restore the old default for peers that cannot handle larger records. Go 1.26 adds the GODEBUG setting `tlssecpmlkem=0` for the two additional hybrid groups. On Go 1.27, explicitly configured hybrid groups can still be used with either flag set, since the flags govern the default curve preferences.
- Go 1.27 supports ML-DSA signatures in TLS 1.3. That support is separate from the hybrid key exchange defaults.
