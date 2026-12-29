---
id: wid-spire-ml-dsa-key-types
title: "Test SPIRE ML-DSA key settings separately: the CA key does not change handshake signatures, and JWT-SVIDs grow"
domain: workload-identity
kind: version-dependent
strength: school
applies_to:
  spire: ">=1.16.1"
status: draft
sources:
  - url: https://spiffe.io/blog/2026-12-17-before-you-switch-spire-to-ml-dsa/
    title: Before you switch SPIRE to ML-DSA
    publisher: The SPIFFE authors
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-29
    quote: "You can get an X.509-SVID signed with ML-DSA and still use ECDSA every time you connect to another service. The CA signs the certificate. The workload uses its own private key to sign the TLS handshake. Changing the CA’s key leaves the workload’s key alone."
    license: unknown
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 90
related: [wid-spiffe-prefer-x509-svid]
---

## Claim

In SPIRE 1.16.1, the server's `ca_key_type` and the agent's `workload_x509_svid_key_type` are separate settings. Setting only the CA to `ml-dsa-65` puts an ML-DSA signature on the X.509-SVID, while a workload with a P-256 key still signs its TLS handshakes with ECDSA. Test each setting on its own, and before changing `ca_key_type`, set `jwt_key_type` explicitly, because an unset `jwt_key_type` follows the CA setting. An ML-DSA-65 JWT-SVID signature alone is 4,412 characters.

## Decision questions

- Which key did the change touch? Inspect the leaf certificate the workload actually presents: its public key algorithm comes from the workload key, and its signature algorithm from the CA key.
- Did the test use a new handshake? Open a fresh mutual TLS connection with session resumption disabled and check the CertificateVerify signature at each end, or at the proxy where TLS terminates. With connection pooling, many successful requests can share a handshake made before the change.
- Is the setting you changed `workload_x509_svid_key_type`? The similarly named `agent_svid_key_type` selects the agent's own key, not the workload's.
- Does the test run in an isolated SPIRE deployment with the same application and proxy builds as production, and with the caller's SPIFFE ID kept fixed? The source's goal is to see the signature change while the access decision stays the same.
- After changing `ca_key_type`, can the agents still reconnect? The setting also changes the key of the SPIRE Server's own SVID.
- While both CAs are trusted, does a still-valid leaf from the previous CA work as well as a fresh one from the new CA? Does the service still refuse a valid SVID for a SPIFFE ID it denies?
- What does each proxy limit: a single header value, or the whole header block? Under a 4 KiB limit on one value, an ML-DSA-65 token is rejected before the service sees it, and even with ML-DSA-44 only 860 bytes remain for the encoded JWT header and claims. Measure the Authorization field at each hop without logging the token.
- Does every caller's library accept ML-DSA JWT-SVIDs? go-spiffe v2.9.0 parses the token on fetch and excludes ML-DSA, so the client fails before it sends anything; go-spiffe v2.10.0 needs Go 1.27 or later for ML-DSA support.
- Did the JWT signing key actually rotate? SPIRE can restore an existing signing key after a restart, and the agent can return a cached JWT-SVID, so a successful request may show only that the old key still works. Check the verified token's `alg` and `kid` against the new key.
- After the new JWT key is published, do both a running verifier and a fresh verifier pick it up, still accept a valid token signed with the old key while both keys are trusted, and drop the old key from their trusted key sets after retirement?

## Misuse and limits

- An ML-DSA signature from the CA does not change the signature the workload makes in its TLS handshake; only the workload key setting does.
- These signatures authenticate the peers. They do not show how the connection's encryption keys were established; check the TLS key exchange separately.
- Testing one audience does not limit the JWT change: SPIRE 1.16.1 uses one active JWT signing key per server, so once a server switches keys, it signs new tokens for every audience with the new key.
- The source's table of expected results assumes a P-256 starting point and a SPIRE CA that signs the leaf directly, and its CA-only test uses a separate deployment with the disk or memory KeyManager.
- The source describes SPIRE 1.16.1, go-spiffe v2.9.0, and go-spiffe v2.10.0; it does not describe other versions.
