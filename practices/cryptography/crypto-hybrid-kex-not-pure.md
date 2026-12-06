---
id: crypto-hybrid-kex-not-pure
title: For TLS and SSH key exchange, negotiate a standardized ML-KEM plus elliptic-curve hybrid, not either one alone
domain: cryptography
kind: contested
strength: school
status: active
sources:
  - url: https://www.rfc-editor.org/rfc/rfc9954.txt
    title: "RFC 9954: Hybrid Key Exchange in TLS 1.3"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: '"hybrid" key exchange means the use of two (or more) key exchange algorithms based on different cryptographic assumptions, e.g., one traditional algorithm and one next-generation algorithm, with the purpose of the final session key being secure as long as at least one of the component key exchange algorithms remains unbroken.'
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc10024.txt
    title: "RFC 10024: Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This document defines three hybrid key agreement mechanisms for TLS 1.3 -- X25519MLKEM768, SecP256r1MLKEM768, and SecP384r1MLKEM1024 -- that combine the post-quantum ML-KEM (Module-Lattice-Based Key Encapsulation Mechanism) with an ECDHE (Ephemeral Elliptic Curve Diffie-Hellman) exchange."
    license: unknown
  - url: https://www.openssh.org/pq.html
    title: "OpenSSH: Post-Quantum Cryptography"
    publisher: OpenSSH
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: 'Additionally, all the post-quantum algorithms implemented by OpenSSH are "hybrids" that combine a post-quantum algorithm with a classical algorithm.'
    license: unknown
  - url: https://www.ncsc.gov.uk/paper/next-steps-in-preparing-for-post-quantum-cryptography
    title: Next steps in preparing for post-quantum cryptography
    publisher: National Cyber Security Centre (UK)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If a PQ/T hybrid scheme is chosen, the NCSC recommends it is used as an interim measure that allows a straightforward migration to PQC-only in the future."
    license: OGL-UK-3.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 30
---

## Claim

Positions differ on post-quantum key exchange: every post-quantum option in OpenSSH is a hybrid, while the UK NCSC sees hybrids as a costlier stopgap on the way to PQC-only. This item's position: for TLS and SSH today, negotiate a standardized hybrid of ML-KEM and an elliptic-curve exchange, not ML-KEM by itself and not the curve by itself. The session key then holds while either part stays unbroken. Do not design your own hybrid, and do not carry this to signatures.

## Decision questions

- Is it TLS 1.3, and which curve fits? Pick from the three RFC 10024 groups. RFC 10024 calls X25519MLKEM768 widely deployed and often the most practical one. When FIPS-approved mechanisms must produce both secrets, take the P-256 group; when such a setting also wants a larger security margin, take the P-384 group with ML-KEM-1024.
- Does FIPS certification matter? Under RFC 10024, the two NIST-curve groups need a certified ECDHE implementation but not a certified ML-KEM one; for X25519MLKEM768, only the ML-KEM implementation has to be certified.
- Is it SSH? OpenSSH has offered `mlkem768x25519-sha256` since 9.9 and made it the default in 10.0; `sntrup761x25519-sha512` has been available since 9.0 and was the default from 9.0 until 10.0. If the server runs one of these releases and clients still see no post-quantum exchange, look at whether its `KexAlgorithms` setting turned them off.
- Does a client warn when no post-quantum exchange is negotiated? From OpenSSH 10.1 the client warns when the chosen key agreement is not post-quantum. OpenSSH suggests silencing it with `WarnWeakCrypto` only for specific hosts whose risk is accepted, not everywhere.
- How long must the traffic stay secret? OpenSSH treats anything sent today without post-quantum key agreement as exposed to later decryption of recorded sessions. NCSC expects the cost of keeping recordings for decades to limit this attack to very high-value data; an organization that must keep such data confidential for a long time faces the threat today.
- Is the implementation built on published standards? NCSC advises running protocol implementations based on RFCs rather than drafts, and PQC based on the final standards. RFC 10024's code points are meant for the final ML-KEM of FIPS 203.

## Misuse and limits

- A hybrid is not the end state for NCSC. In its view, an attacker holding a cryptographically relevant quantum computer gets past the classical half for free; from then on the hybrid buys nothing over one post-quantum algorithm and still carries its extra complexity and overhead. NCSC asks that hybrids sit in a framework that can later move to PQC-only, and that owners count the cost of migrating twice.
- Do not invent a combiner or reuse the TLS one elsewhere. RFC 10024 notes that its security analysis depends on the TLS 1.3 transcript and may not hold in other protocols. RFC 9954's plain concatenation is safe only with fixed-length secrets, partly because secrets of varying length can open a timing side channel. NCSC warns that a careless way of combining can open new attacks.
- Signatures are a separate question. NCSC finds hybrid authentication harder to get right and less studied than hybrid schemes for confidentiality, and notes that nobody has yet settled how to make it secure. For PKIs, it prefers one move to a fully post-quantum PKI over an intermediate hybrid one. OpenSSH notes signatures have no counterpart to "store now, decrypt later"; the task there is to retire classical signature keys before a cryptographically relevant quantum computer arrives.
- Offering a hybrid group does not guarantee its use. When the peer does not support hybrids, RFC 9954 expects the two sides to settle on a non-hybrid secret if they allow downgrade.
- Expect bigger handshakes. ML-KEM keys and ciphertexts fit within TLS limits, but the ClientHello may no longer fit in one packet, and offering two hybrid groups that both use ML-KEM-768 puts two copies of an ML-KEM-768 key in it.
