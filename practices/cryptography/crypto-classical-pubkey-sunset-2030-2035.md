---
id: crypto-classical-pubkey-sunset-2030-2035
title: Treat every quantum-vulnerable public-key algorithm as deprecated after 2030 and disallowed after 2035
domain: cryptography
kind: version-dependent
strength: official
effective_from: 2026-10
platform: nist.gov
status: active
sources:
  - url: https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf
    title: "NIST IR 8547: Transition to Post-Quantum Cryptography Standards"
    publisher: NIST
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "NIST’s long-term cryptographic algorithm transition plans are outlined in SP 800-57pt1 (Part 1) [SP80057]. These guidelines had projected that NIST would disallow public-key schemes that provide 112 bits of security on January 1, 2031. However, based on the need to migrate to quantum-resistant algorithms during this time frame, NIST will instead deprecate all quantum-vulnerable digital signature algorithms after 2030 and disallow their use under NIST standards and guidelines after 2035."
    license: unknown
  - url: https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf
    title: "NIST IR 8547: Transition to Post-Quantum Cryptography Standards"
    publisher: NIST
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Similar to the transition for digital signature algorithms, NIST will deprecate all quantum-vulnerable cryptography after 2030 and disallow its use under NIST standards and guidelines after 2035."
    license: unknown
  - url: https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf
    title: "NIST IR 8547: Transition to Post-Quantum Cryptography Standards"
    publisher: NIST
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "As discussed in Sec. 4.1.3, the existing algorithm standards for symmetric cryptography are less vulnerable to attacks by quantum computers. NIST does not expect to need to transition away from these standards as part of the PQC migration."
    license: unknown
  - url: https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf
    title: "NIST IR 8547: Transition to Post-Quantum Cryptography Standards"
    publisher: NIST
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "NIST has a few symmetric cryptography standards at the 112-bit security level, which will be disallowed in 2030. Applications should move away from these when transitioning to post-quantum cryptography (see SP 800-131A)."
    license: unknown
  - url: https://csrc.nist.gov/pubs/ir/8547/final
    title: "IR 8547, Transition to Post-Quantum Cryptography Standards"
    publisher: NIST
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Date Published: October 2026"
    license: unknown
  - url: https://csrc.nist.gov/projects/post-quantum-cryptography
    title: Post-Quantum Cryptography
    publisher: NIST
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Under the transition timeline in NIST IR 8547, NIST will deprecate and ultimately remove quantum-vulnerable algorithms from its standards by 2035, with high-risk systems transitioning much earlier."
    license: unknown
  - url: https://www.ncsc.gov.uk/guidance/pqc-migration-timelines
    title: Timelines for migration to post-quantum cryptography
    publisher: National Cyber Security Centre (UK)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "By 2028 Define your migration goals Carry out a full discovery exercise (assessing your estate to understand which services and infrastructure that depend on cryptography need to be upgraded to PQC) Build an initial plan for migration By 2031 Carry out your early, highest-priority PQC migration activities Refine your plan so that you have a thorough roadmap for completing migration By 2035 Complete migration to PQC of all your systems, services and products"
    license: OGL-UK-3.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [crypto-hybrid-kex-not-pure, crypto-symmetric-keep-not-migrate]
---

## Claim

Under NIST IR 8547 (published October 2026), every quantum-vulnerable public-key algorithm is deprecated after 2030 and disallowed after 2035, including schemes that still meet 112-bit classical strength. Raising RSA or elliptic-curve sizes no longer postpones that sunset: earlier SP 800-57pt1 guidance had projected disallowing 112-bit public-key schemes on 2031-01-01. The UK NCSC sets milestones in 2028, 2031, and 2035. Systems that must remain secure through those dates need migration goals and an initial plan by 2028.

## Decision questions

- Does the system still rely on RSA, ECDSA, EdDSA, finite-field DH/MQV, or elliptic-curve DH/MQV under NIST standards? Plan replacement before the 2030 deprecate / 2035 disallow window, not a larger classical key size alone.
- Is the workload a federal high-value or high-impact system under OMB M-26-15 / EO 14412? Those face earlier migration deadlines than the general 2035 disallowance.
- What must stay confidential or authentic through 2030–2035? Per NCSC, set migration goals, finish discovery, and build an initial plan by 2028.
- Are you following NCSC as well as NIST? Use 2031 for highest-priority migrations and 2035 for completing migration.

## Misuse and limits

- Do not treat RSA-3072 or P-384 as a way to postpone post-quantum work past 2030 under the final IR 8547 timeline. The report replaces the earlier plan that singled out 112-bit schemes for disallowance on 2031-01-01.
- Do not read the public-key sunset as a call to replace AES-128 and above. IR 8547 says existing symmetric standards are less vulnerable to quantum attacks and that NIST does not expect to transition away from them as part of the PQC migration; the few symmetric standards at the 112-bit security level are still disallowed in 2030 (see SP 800-131A).
- "Deprecated after 2030" still allows continued use during migration under NIST standards until disallowance after 2035, except where earlier agency deadlines apply.
- NCSC notes a small set of rarely used technologies may struggle to finish by 2035; that exception is not a reason to skip planning for ordinary systems.
