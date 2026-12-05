---
id: wid-spiffe-prefer-x509-svid
title: Prefer X.509-SVIDs; when a JWT-SVID is unavoidable, scope it to one audience and reject the rest
domain: workload-identity
kind: review-lens
strength: official
status: active
sources:
  - url: https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/
    title: SPIFFE Concepts
    publisher: The SPIFFE authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "it is advised to use X.509-SVIDs whenever possible. However, there may be some situations in which the only option is the JWT token format, for example, when your architecture has an L7 proxy or load balancer between two workloads."
    license: unknown
  - url: https://spiffe.io/docs/latest/spiffe-specs/jwt-svid/
    title: JWT-SVID
    publisher: The SPIFFE authors
    kind: standard
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Validators MUST reject tokens without an aud claim set, or if the value that the validator identifies with is not present as an aud element. It is strongly recommended that the number of values be limited to one in normal cases."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

A JWT-SVID is a bearer token: anyone who captures it can present it again as the workload. SPIFFE therefore steers workloads to X.509-SVIDs over mutual TLS, keeping JWT-SVIDs for paths where mTLS cannot run end to end, such as through an L7 proxy or load balancer. When you do use one, request it for a single, narrowly scoped audience, and have every validator refuse tokens that lack `aud` or do not name the validator itself.

## Decision questions

- Can the two workloads complete an mTLS handshake with each other directly? If yes, is there a concrete reason to use a JWT-SVID instead of an X.509-SVID?
- If a proxy or load balancer terminates TLS in between, is every hop (workload to proxy, proxy to workload) still encrypted, so the token is never sent in clear text?
- Does the token request name exactly one audience, and is that audience a specific service (for example `spiffe://example.org/reports`) rather than a whole environment or trust domain?
- Does the receiving service configure at least one acceptable audience in advance and reject tokens that do not contain it?
- Is the expiry as short as the call pattern allows, given that the specification sets no upper bound?

## Misuse and limits

- A token minted for several audiences lets any one recipient forward it to the others and act as the caller. Asking for many audiences "to save a round trip" widens the blast radius of a single compromised service.
- Broad audience values such as an environment name or the bare trust domain defeat the purpose of the check, even with one value.
- Audience and expiry checks reduce replay risk but do not remove it. The specification does not require validators to track `jti`, so do not assume a token can be used only once.
- With an off-the-shelf JWT library, the specification makes the implementer responsible for ensuring the JWT-SVID validation steps run: an allowed `alg`, an `aud` that matches a value configured in advance, and an `exp` that is set and not in the past.
- This lens does not apply to local, non-network links with strong isolation, such as a Unix domain socket between processes on one host, where the specification relaxes the transport-confidentiality expectation.
