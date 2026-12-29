---
id: wid-spire-ml-dsa-key-types
title: Change SPIRE ML-DSA key settings one at a time and check that ML-DSA JWT-SVIDs fit every proxy
domain: workload-identity
kind: version-dependent
strength: consensus
applies_to:
  spire: ">=1.16.1"
status: active
sources:
  - url: https://spiffe.io/blog/2026-12-17-before-you-switch-spire-to-ml-dsa/
    title: Before you switch SPIRE to ML-DSA
    publisher: The SPIFFE authors (Andrés Vega)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-29
    quote: "The CA signs the certificate. The workload uses its own private key to sign the TLS handshake. Changing the CA’s key leaves the workload’s key alone."
    license: unknown
  - url: https://spiffe.io/blog/2026-12-17-before-you-switch-spire-to-ml-dsa/
    title: Before you switch SPIRE to ML-DSA
    publisher: The SPIFFE authors (Andrés Vega)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Set jwt_key_type explicitly to its current value before changing the server’s ca_key_type to \"ml-dsa-65\" . Otherwise the JWT signing key type inherits the CA setting."
    license: unknown
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 90
related: [wid-spiffe-prefer-x509-svid]
---

## Claim

When moving SPIRE 1.16.1 to ML-DSA, change and test one key setting at a time. Setting the server's `ca_key_type` alone switches the CA's signature on each X.509-SVID, while the workload's TLS handshake signature keeps following the agent's `workload_x509_svid_key_type`. JWT-SVIDs switch along with `ca_key_type` unless `jwt_key_type` is set explicitly. Before issuing ML-DSA JWT-SVIDs, confirm that every proxy and client on the path accepts a token whose ML-DSA-65 signature alone is 4,412 characters.

## Decision questions

- Which signature must become ML-DSA: the CA's signature on the leaf, the workload's signature in the handshake, or both? Starting from P-256 with a SPIRE CA that signs the leaf directly, the post expects a workload-only change to give an ECDSA CA signature with an ML-DSA-65 handshake signature, a CA-only change to give the reverse, and changing both to give ML-DSA-65 in both places.
- Did you change `workload_x509_svid_key_type` on the agent? Changing `agent_svid_key_type` instead would move only the agent's own key, not the workload's.
- Do the leaf certificate the workload presents and the CertificateVerify from both ends show the algorithms you expect? Read both the public key algorithm and the signature algorithm of the leaf, and open a new mutual TLS connection with resumption turned off so that the handshake uses the new key. Where a proxy terminates TLS, the proxy is the end to inspect. Do not count pooled requests as evidence, since they may reuse a handshake from before the change.
- Is `jwt_key_type` fixed at its current value in the server configuration before `ca_key_type` changes, so that JWT-SVIDs stay on their old algorithm? Can the agents still reconnect to a server whose own SVID key moved with `ca_key_type`?
- During the overlap when the old and new issuers are both trusted, are unexpired leaves from either CA accepted? Is access still refused for a valid SVID whose SPIFFE ID the service denies?
- Will an ML-DSA JWT-SVID fit every hop? Encoded signatures take 3,227 characters for ML-DSA-44, 4,412 for ML-DSA-65, and 6,170 for ML-DSA-87. A 4 KiB cap on a single header value is already too small for an ML-DSA-65 token, and the request then never reaches the service. Find the size of the Authorization field as each hop receives it while keeping the token out of logs; where a proxy caps the whole header block, add the other fields to the total.
- Are you testing with the real callers? A go-spiffe v2.10.0 client gets ML-DSA only when built with Go 1.27 or later, and a go-spiffe v2.9.0 client does not accept ML-DSA when it parses a fetched JWT-SVID, so it can fail before anything leaves the client.

## Misuse and limits

- An ML-DSA SVID changes how the peers authenticate, not how the connection's encryption keys were agreed; the TLS key exchange has to be inspected on its own.
- Do not take a successful request after a JWT key change as proof of rotation: after a restart the server may have reloaded its previous signing key, and the agent may hand out a JWT-SVID from its cache. Proof comes from comparing the `alg` and `kid` of the verified token with those of the new key.
- Testing per audience does not stage the rollout per audience. A SPIRE 1.16.1 server holds a single active JWT signing key, so its key switch reaches the new tokens of all audiences at once.
- The expected handshake results in the first Decision question hold only for a P-256 starting point with a SPIRE CA that signs the leaf directly. For any other setup, rely on the chain each peer actually receives.
- Keep these tests away from production SPIRE, but use the application and proxy builds that production runs; the post gives the CA-only test its own deployment with the disk or memory KeyManager.
