---
id: crypto-symmetric-keep-not-migrate
title: Do not double AES key sizes for quantum resistance; migrate public-key key exchange and signatures instead
domain: cryptography
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://csrc.nist.gov/projects/post-quantum-cryptography/faqs
    title: Post-Quantum Cryptography FAQs
    publisher: NIST Computer Security Resource Center
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Based on such understanding, current applications can continue to use AES with key sizes 128, 192, or 256 bits. NIST will issue guidance regarding any transitions of symmetric key algorithms and hash functions to protect against threats from quantum computers when we can foresee a transition need."
    license: unknown
  - url: https://www.ncsc.gov.uk/paper/next-steps-in-preparing-for-post-quantum-cryptography
    title: Next steps in preparing for post-quantum cryptography
    publisher: National Cyber Security Centre (NCSC)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In contrast with PKC, the security of symmetric cryptography is not significantly impacted by quantum computers, and existing symmetric algorithms with at least 128-bit keys (such as AES) can continue to be used. The security of hash functions such as SHA-256 is also not significantly affected, and secure hash functions can also continue to be used."
    license: OGL-UK-3.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 30
---

## Claim

A post-quantum migration replaces the public-key algorithms used for key establishment and signatures, such as RSA, ECDH, ECDSA, and EdDSA. AES is not on that list: NIST says today's applications may keep 128-, 192-, or 256-bit AES keys, and NCSC says the same of existing symmetric algorithms keyed with 128 bits or more, and of hashes such as SHA-256. Do not offer a larger symmetric key as the quantum fix while public-key key exchange and signatures stay unchanged.

## Decision questions

- Does the migration plan schedule AES-128 or SHA-256 for replacement because of quantum computers? Neither NIST nor NCSC asks for that; put the effort into the public-key algorithms NCSC lists: RSA, ECDH, ECDSA, EdDSA, DSA, and finite field Diffie-Hellman.
- Where is the public-key risk already present? NCSC warns that traffic protected by key establishment can be stored now and decrypted later, which makes a future quantum computer a present concern for very high-value data that needs long-term protection. For signatures, it asks for forgery to be considered before such a computer exists, especially when an organization deploys long-lived signing keys for trust anchors of high value.
- Is a symmetric algorithm weak for classical reasons? That is a separate problem: NIST rules out anything offering under 112 bits of classical security, and NCSC's statement covers only keys of 128 bits or more.
- Has NIST published guidance on moving symmetric algorithms or hash functions away from quantum threats? NIST says it will do so once it foresees the need, and that its existing recommendations apply until then.

## Misuse and limits

- The "double the key" advice reads Grover's algorithm at face value, as letting a quantum attacker search keys up to twice as long. NIST expects little or no gain against AES in practice: quantum hardware will likely cost more to run than classical hardware, and the full speedup needs Grover's steps to run one after another, while real attacks rely on massive parallelism.
- Choosing AES-256 is still allowed: NIST lists 256-bit keys among the sizes current applications can use. Neither source calls for the larger key as a response to quantum computers.
- NIST's expectation that AES stays secure assumes no new classical or quantum weakness in AES is found.
- Keeping AES and SHA-256 still leaves the public-key migration to plan: NCSC warns that post-quantum algorithms may not slot into existing protocols or systems unchanged.
