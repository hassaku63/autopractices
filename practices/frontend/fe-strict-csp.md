---
id: fe-strict-csp
title: Mitigate XSS with a nonce- or hash-based strict CSP, not an allowlist of script hosts
domain: frontend
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP
    title: Content Security Policy (CSP)
    publisher: MDN contributors (Mozilla)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "To control script loading as a mitigation against XSS, recommended practice is to use nonce- or hash- based fetch directives."
    license: CC-BY-SA-2.5
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When a CSP is meant to limit XSS, let scripts run because they carry the right nonce or hash, not because of where they come from. Pair that with `object-src 'none'` and `base-uri 'none'`. A host list tends to include some host an attacker can still load code from, and third-party scripts can swell it beyond what anyone can keep accurate. A nonce must be fresh and unguessable per response, so a static page served unchanged cannot carry one.

## Decision questions

- Does the policy's `script-src` consist of hostnames? Plan a move to nonces or hashes.
- Can the server generate each response, through templating for example? Use a nonce. If the HTML must stay static, use hashes and recompute them whenever a script changes.
- Is the nonce a constant, or derived from a predictable value? Generate a new random one per response.
- Do third-party scripts load further scripts that carry no nonce or hash? Look at `strict-dynamic`, which passes trust from a nonced or hashed script to the scripts it loads.

## Misuse and limits

- Insert nonces through templates for the scripts you intend to include, not by stamping every `<script>` tag in the output; blanket insertion would also bless injected scripts.
- Other resource types get nothing from a nonce, because only script and style elements accept the attribute. A hash-based policy that admits an external file works only if that `<script>` tag carries a matching `integrity` value.
- `strict-dynamic` weakens the policy: if a trusted script builds new `<script>` elements from input an attacker can influence, the CSP no longer stops what they load.
