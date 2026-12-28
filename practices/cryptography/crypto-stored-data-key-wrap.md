---
id: crypto-stored-data-key-wrap
title: Check what protects the data key, not only the data cipher, before you call stored data quantum-safe
domain: cryptography
kind: review-lens
strength: consensus
status: active
sources:
  - url: https://www.rfc-editor.org/rfc/rfc9980.txt
    title: "RFC 9980: Post-Quantum Cryptography in OpenPGP"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Note that the confidentiality of a message is not post-quantum secure when encrypting to different keys unless all keys support PQ(/T) encryption schemes."
    license: unknown
  - url: https://docs.cloud.google.com/kms/docs/key-encapsulation-mechanisms
    title: Key encapsulation mechanisms
    publisher: Google Cloud
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Unlike PQ-KEMs, ECDH KEMs are classical algorithms and aren't resistant to quantum computing attacks."
    license: CC-BY-4.0
  - url: https://docs.cloud.google.com/kms/docs/envelope-encryption
    title: Envelope encryption
    publisher: Google Cloud
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "For easy access, store the DEK near the data that it encrypts."
    license: CC-BY-4.0
  - url: https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html
    title: Key spec reference
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Data encrypted under AES-256-GCM is protected now and in the future."
    license: unknown
  - url: https://docs.aws.amazon.com/kms/latest/developerguide/symmetric-asymmetric.html
    title: Asymmetric keys in AWS KMS
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "These services do not support encryption with asymmetric KMS keys."
    license: unknown
  - url: https://www.ncsc.gov.uk/paper/next-steps-in-preparing-for-post-quantum-cryptography
    title: Next steps in preparing for post-quantum cryptography
    publisher: National Cyber Security Centre (UK)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Given the cost of storing vast amounts of old data for decades, such an attack is only likely to be worthwhile for very high-value information."
    license: OGL-UK-3.0
  - url: https://www.ncsc.gov.uk/guidance/pqc-migration-timelines
    title: Timelines for migration to post-quantum cryptography
    publisher: National Cyber Security Centre (UK)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "identifying how data is protected in transit and at rest"
    license: OGL-UK-3.0
  - url: https://www.rfc-editor.org/rfc/rfc9936.txt
    title: "RFC 9936: Use of ML-KEM in the Cryptographic Message Syntax (CMS)"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-29
    quote: "It does not address or preclude the use of ML-KEM as part of any hybrid scheme."
    license: unknown
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 90
related: [crypto-symmetric-keep-not-migrate, crypto-hybrid-kex-not-pure]
---

## Claim

AES on the data does not settle whether stored data survives a quantum computer. If the data key is encrypted (wrapped) with an RSA or elliptic-curve public key, an attacker can copy the data and the wrapped key today and decrypt both later. Wrapping with a symmetric key of 128 bits or more avoids this weakness. When a message is encrypted to several OpenPGP keys, one classical (RSA or elliptic-curve) key among them is enough to lose post-quantum confidentiality.

## Decision questions

- What encrypts the data key? Look for an RSA or elliptic-curve public key at this step. Google Cloud counts material encrypted with RSA as open to "store now, decrypt later", and says that its key encapsulation mechanisms (KEMs) based on ECDH, P-256 and P-384 alike, do not withstand quantum attacks.
- Is the wrapped key stored with the data? Google Cloud advises keeping it close to the data it belongs to, so a copy of the storage can contain both.
- Does an AWS service encrypt the data through AWS KMS? Then the KMS key is symmetric, because the services that use KMS for encryption accept no other type. The default key spec is AES-256-GCM, which AWS describes as resistant to quantum computers; in the China Regions it is SM4 with a 128-bit key instead, and the page makes no statement about its resistance. Look instead at the places where your own code uses an asymmetric KMS key, inside KMS or through its downloaded public key: an RSA key to encrypt, or an elliptic-curve key to derive a shared secret.
- Does whoever encrypts the data need a public key? AWS recommends asymmetric KMS keys for users outside AWS who cannot call KMS, and a symmetric key for data you store in an AWS service.
- If a public key is needed, which post-quantum option does the system offer? AWS KMS has ML-KEM keys, except in the China Regions. Cloud KMS has ML-KEM-768, ML-KEM-1024, and X-Wing, a hybrid of ML-KEM-768 and X25519. RFC 9980 adds hybrids of ML-KEM and elliptic curves to OpenPGP, and RFC 9936 adds ML-KEM to CMS, the Cryptographic Message Syntax.
- Who are all the recipients of an OpenPGP message? During the transition, RFC 9980 lets software encrypt to old and new keys together by default, so that older clients can still read it. Such a message has no post-quantum confidentiality unless every recipient key is post-quantum or hybrid.
- How valuable is the data, and for how long? The UK's National Cyber Security Centre (NCSC) makes these questions, and the protection of stored data, part of the discovery phase of a migration. Start with the data that is worth most to an attacker or has to stay confidential longest.

## Misuse and limits

- Do not treat all stored data as urgent. NCSC expects storing data for decades to pay off only for very high-value information, and calls the threat relevant now for organizations that must protect such data for a long time.
- Inside one OpenPGP hybrid key, both parts are combined, and the result holds while either part holds. Do not expect the same from separate recipient keys: they are alternatives, so the weakest one decides.
- Do not replace AES because of this item. NCSC says that symmetric algorithms with keys of at least 128 bits can stay in use. The step to change is the public-key one.
- An ML-KEM key does not encrypt a data key that you choose, as RSA does. It gives both sides a shared secret. RFC 9936 then uses a key derived from that secret to wrap the content key, for example with AES.
- RFC 9936 covers ML-KEM used directly. It defines no hybrid for CMS.
- Wrapping the data key again changes only the copies you hold. An attacker who copied the data with the old wrapped key still has both. This follows from the threat; none of these sources says it.
