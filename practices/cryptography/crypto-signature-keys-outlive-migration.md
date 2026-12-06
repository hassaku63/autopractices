---
id: crypto-signature-keys-outlive-migration
title: When creating a long-lived signing key, ask how long verifiers will trust it and how it will be replaced
domain: cryptography
kind: review-lens
strength: consensus
status: active
sources:
  - url: https://www.openssh.org/pq.html
    title: "OpenSSH: Post-Quantum Cryptography"
    publisher: OpenSSH
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Yes, most currently-used signature algorithms (including RSA and ECDSA) can be broken by a quantum computer. However, there is no risk to existing traffic in this situation (i.e. there is no analogous \"store now, decrypt later\"). The only urgency for signature algorithms is ensuring that all classical signature keys are retired in advance of cryptographically-relevant computers becoming a reality."
    license: unknown
  - url: https://www.ncsc.gov.uk/paper/next-steps-in-preparing-for-post-quantum-cryptography
    title: Next steps in preparing for post-quantum cryptography
    publisher: National Cyber Security Centre (UK)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Note: Two previously standardised, stateful hash-based signature algorithms also offer protection against a quantum computer, but can only be used in a subset of use cases. They are Leighton-Micali Signatures (LMS) and eXtended Merkle Signature Scheme (XMSS)."
    license: OGL-UK-3.0
  - url: https://www.ncsc.gov.uk/paper/next-steps-in-preparing-for-post-quantum-cryptography
    title: Next steps in preparing for post-quantum cryptography
    publisher: National Cyber Security Centre (UK)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "ML-DSA Digital signature algorithm NIST FIPS 204 SLH-DSA Digital signature algorithm for use cases such as signing firmware and software NIST FIPS 205 LMS Digital signature algorithm for use cases such as signing firmware and software NIST SP 800-208 XMSS Digital signature algorithm for use cases such as signing firmware and software"
    license: OGL-UK-3.0
  - url: https://blog.google/security/cultivating-a-robust-and-efficient-quantum-safe-https/
    title: Cultivating a robust and efficient quantum-safe HTTPS
    publisher: Google
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Chrome has no immediate plan to add traditional X.509 certificates containing post-quantum cryptography to the Chrome Root Store. Instead, Chrome, in collaboration with other partners, is developing an evolution of HTTPS certificates based on Merkle Tree Certificates (MTCs)"
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc9881.txt
    title: "RFC 9881: Internet X.509 Public Key Infrastructure -- Algorithm Identifiers for ML-DSA"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This document specifies the conventions for using FIPS 204, the Module-Lattice-Based Digital Signature Algorithm (ML-DSA) in Internet X.509 certificates and certificate revocation lists (CRLs)."
    license: unknown
  - url: https://go.dev/doc/go1.27
    title: Go 1.27 Release Notes
    publisher: Go
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The new crypto/mldsa package implements the post-quantum ML-DSA signature scheme specified in FIPS 204. crypto/x509 now supports ML-DSA private keys, public keys, and signatures."
    license: BSD-3-Clause
  - url: https://blog.cloudflare.com/project-quantum-leap/
    title: Project Quantum Leap
    publisher: Cloudflare
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Authentication is different. Breaking it in the future doesn’t expose conversations that have already happened. So authentication could come second, as long as it was done before anyone could break it. AI-accelerated research changed that, and replacing all systems across the Internet could take years. So we’re hitting the gas on post-quantum authentication."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [crypto-hybrid-kex-not-pure, crypto-symmetric-keep-not-migrate]
---

## Claim

Key exchange faces record-now-decrypt-later, so it migrates first. Signatures do not, but stay safe only after every verifier stops trusting the old keys. When creating a long-lived signing key or trust anchor, ask how long verifiers will trust it, whether it rotates in the field, and which post-quantum scheme replaces it: ML-DSA generally; for firmware, LMS/XMSS only when state can be managed, otherwise SLH-DSA. Public web certificates differ: Chrome plans Merkle Tree Certificates, not PQ X.509, for its root store.

## Decision questions

- Is this a new long-lived signing key or trust anchor, or a short-lived leaf that rotates with the service?
- How long will verifiers keep trusting today's classical key, and can you force retirement in the field before a cryptographically relevant quantum computer arrives?
- For firmware or software signing, can you manage LMS/XMSS state safely? If not, prefer SLH-DSA (or ML-DSA where it fits).
- Is the trust path the public Web PKI in Chrome? Do not assume PQ X.509 in the Chrome Root Store; track Merkle Tree Certificates instead.
- Does your stack already speak ML-DSA in certificates (for example Go 1.27 `crypto/x509`, RFC 9881 identifiers)?

## Misuse and limits

- Do not delay signature migration forever because there is no store-now-decrypt-later risk. OpenSSH's point is only that existing recorded traffic is not exposed that way; classical signature keys still need retirement before a CRQC.
- Do not pick LMS/XMSS unless the use case can keep state; NCSC limits them to a subset of cases such as firmware and software signing.
- Hybrid authentication inside a PKI is harder than hybrid key exchange; NCSC prefers a clear path to a fully post-quantum PKI over an indefinite hybrid stopgap.
- Filippo Valsorda's post links the NSA advisory at https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF . This repository has not opened it, and this item does not rest on it.
