---
id: crypto-explicit-group-list-drops-pq
title: Do not pin TLS key exchange groups to a classical list; it turns off the default hybrid X25519MLKEM768
domain: cryptography
kind: anti-pattern
strength: official
applies_to:
  go: ">=1.24"
  openssl: ">=3.5"
status: active
sources:
  - url: https://go.dev/doc/go1.24
    title: Go 1.24 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The new post-quantum X25519MLKEM768 key exchange mechanism is now supported and is enabled by default when Config.CurvePreferences is nil."
    license: CC-BY-4.0
  - url: https://go.dev/doc/go1.26
    title: Go 1.26 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "They can be disabled by setting Config.CurvePreferences or with the tlssecpmlkem=0 GODEBUG setting."
    license: CC-BY-4.0
  - url: https://go.dev/doc/go1.25
    title: Go 1.25 Release Notes - The Go Programming Language
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The new ConnectionState.CurveID field exposes the key exchange mechanism used to establish the connection."
    license: CC-BY-4.0
  - url: https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/
    title: SSL_CTX_set1_curves - OpenSSL Documentation
    publisher: The OpenSSL Project Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The DEFAULT list selects X25519MLKEM768 as one of the predicted keyshares."
    license: Apache-2.0
  - url: https://nodejs.org/api/tls.html
    title: "TLS (SSL) | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In TLSv1.3, this option configures the TLS Supported Groups and key share groups offered or accepted by the TLS stack."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc10024.txt
    title: "RFC 10024: Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The first group uses X25519 [RFC7748], is widely deployed, and often serves as the most practical choice for a single PQ/T hybrid combiner [RFC9794] in TLS 1.3."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Go 1.24 and later and OpenSSL 3.5 offer the hybrid post-quantum group X25519MLKEM768 through their default group lists. An explicit list replaces that default: if a Go `Config.CurvePreferences` list or an OpenSSL group string without `DEFAULT` leaves the hybrid group out, the group is off. Go's `GODEBUG=tlsmlkem=0` turns it off too. When writing or reviewing TLS configuration, leave the group list unset or name X25519MLKEM768 in it, and check the group a connection negotiates.

## Decision questions

- Does Go code set `Config.CurvePreferences`? X25519MLKEM768 is on by default only while the field is nil, and since Go 1.26 the same holds for SecP256r1MLKEM768 and SecP384r1MLKEM1024. A list that stays must name every hybrid group you want.
- Is the list there to set a preference order? From Go 1.24 the package picks the key exchange order itself; the field now only switches groups on or off, so keeping a list for its order achieves nothing.
- Is `GODEBUG=tlsmlkem=0` or `tlssecpmlkem=0` set? Each reverts its hybrid default. Go gives buggy servers that time out on large records as the case where `tlsmlkem=0` can help.
- Does an OpenSSL group string name `DEFAULT`? `SSL_CTX_set1_groups_list()` sets the supported groups to the string, so a plain colon-separated list offers only the groups it names. Prepend or append groups to `DEFAULT`, or remove one with a `-` prefix, to keep the built-in list as the base.
- Does Node.js code set `ecdhCurve`? Under TLS 1.3, `ecdhCurve` decides which groups and key shares the stack will offer or accept. The option accepts `X25519MLKEM768`, so a list given there offers the hybrid group only if it names it. When the option is not set, `tls.DEFAULT_ECDH_CURVE` (`'auto'`) applies.
- Which group did the connection use? Read `ConnectionState.CurveID` (Go 1.25 and later), `SSL_get0_group_name()` in OpenSSL, or `tlsSocket.getEphemeralKeyInfo()` on a Node.js client socket. Node.js names the negotiated group under type `'TLSGroup'` when it has no peer temporary key object to describe; otherwise the result has type `'ECDH'` or `'DH'`, and it has no fields at all for a non-ephemeral key agreement.
- Which hybrid group should a list name? RFC 10024 registers three and marks only X25519MLKEM768 as Recommended. The RFC ties the two NIST-curve hybrids to FIPS use cases: the P-256 one to settings where the ECDH half must be FIPS-approved too, the P-384 one to high-security settings that also want more margin.

## Misuse and limits

- The hybrid key share makes the ClientHello larger. OpenSSL reports rare handshake failures from firewalls for this reason. Its remedy is the string `?X25519MLKEM768:DEFAULT` (no `*` on the hybrid): the client still lists the group but sends no key share for it up front, and a server that wants it must ask with a Hello Retry Request.
- In an OpenSSL list, an unknown group name makes the whole list fail to parse unless it carries a `?` prefix, and whether a name is known may vary with the OpenSSL version, build, and loaded providers.
- Configure OpenSSL groups by name with `SSL_CTX_set1_groups_list()`, as its manual recommends, not as NIDs with `SSL_CTX_set1_groups()`. Given NIDs, OpenSSL ranks fewer round trips above preference order, and the manual warns that a post-quantum group from an external provider can then be downgraded by an attacker on the network.
- This is about TLS 1.3. Do not carry these hybrids into another protocol on the strength of RFC 10024: its security argument rests on the TLS 1.3 transcript.
