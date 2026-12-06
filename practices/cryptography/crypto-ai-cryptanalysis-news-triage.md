---
id: crypto-ai-cryptanalysis-news-triage
title: Do not swap algorithms from a headline about an AI-found cryptographic weakness
domain: cryptography
kind: review-lens
strength: consensus
status: active
sources:
  - url: https://www.ncsc.gov.uk/news/ncsc-statement-on-recent-post-quantum-cryptography-research
    title: NCSC statement on recent post-quantum cryptography research
    publisher: National Cyber Security Centre (UK)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "While this is significant theoretical work, it does not represent a threat to the standardised and deployed lattice-based post-quantum cryptography algorithms ML-KEM and ML-DSA. The research presents a theoretical quantum attack, but the resources needed to turn this into a practical cryptographic attack are enormous and far beyond the capabilities of any realistic future computer. Our advice to organisations remains unchanged."
    license: OGL-UK-3.0
  - url: https://blog.cloudflare.com/pq-is-still-safe/
    title: Post-quantum cryptography is still safe
    publisher: Cloudflare
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This research is purely theoretical, and does not impact the security of deployed cryptosystems. Your encrypted data and Internet connections are still safe, and so is your infrastructure protected by Cloudflare."
    license: unknown
  - url: https://blog.cloudflare.com/pq-is-still-safe/
    title: Post-quantum cryptography is still safe
    publisher: Cloudflare
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In the present case, executing the algorithm on parameters deployed in practice would require more resources than are available in our galaxy. It isn’t even really quasi-polynomial, but exponential, when scaling up the security level of ML-KEM and ML-DSA."
    license: unknown
  - url: https://www.ncsc.gov.uk/guidance/pqc-migration-timelines
    title: Timelines for migration to post-quantum cryptography
    publisher: National Cyber Security Centre (UK)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "By 2028 Define your migration goals Carry out a full discovery exercise (assessing your estate to understand which services and infrastructure that depend on cryptography need to be upgraded to PQC) Build an initial plan for migration"
    license: OGL-UK-3.0
  - url: https://words.filippo.io/nsa-advisory/
    title: What to Make of the NSA Advisory
    publisher: Filippo Valsorda
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "The NSA has just published an advisory recommending an “immediate transition to post-quantum cryptography.” Frustratingly, the implications are somewhat hard to interpret"
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 30
related: [crypto-hybrid-kex-not-pure, crypto-symmetric-keep-not-migrate]
---

## Claim

When news reports an AI-found cryptographic weakness, do not swap algorithms from the headline. Check which problem is attacked, whether the attack is classical or quantum, and what standards bodies say. As of December 2026, the published lattice result does not threaten ML-KEM or ML-DSA, so moving back to classical-only is wrong. Keep preparing PQC migration on published timelines, including discovery of cryptography-dependent systems. Do not treat commentary on an unfetched advisory as a confirmed break of a named algorithm.

## Decision questions

- Which mathematical problem and which standardised algorithms does the report name? If it does not name a deployed parameter set, do not change production algorithms from the headline alone.
- Is the claimed attack classical or quantum, and what resources does the publisher say it needs?
- Have NCSC, NIST, or another standards body changed their migration advice? As of this item's verification, NCSC says its advice is unchanged.
- Can you continue PQC migration planning and discover where public-key cryptography is used, without waiting for a clearer disclosure?

## Misuse and limits

- Do not roll back hybrid or ML-KEM/ML-DSA deployments because of the December 2026 lattice papers; NCSC and Cloudflare both say those results are not a practical break of the deployed algorithms.
- Do not treat a third-party reading of an unfetched advisory as a confirmed algorithm break. The NSA advisory host is not fetchable here; the Filippo post is tier 3 commentary that the advisory's implications are hard to interpret.
- This item is time-sensitive: re-check within thirty days, or sooner when a standards body updates its statement or a named algorithm is withdrawn.
