---
id: oauth-pkce-every-client
title: Use PKCE with S256 on every authorization code flow, confidential clients included
domain: oauth-oidc
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.rfc-editor.org/rfc/rfc9700.txt
    title: "RFC 9700: Best Current Practice for OAuth 2.0 Security"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Note: Although PKCE was designed as a mechanism to protect native apps, this advice applies to all kinds of OAuth clients, including web applications."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

RFC 9700 makes PKCE mandatory for public clients and recommended for confidential ones, including server-side web apps that hold a client secret, because it blocks authorization code injection and also prevents CSRF.
Clients should send the S256 challenge method, never `plain`.
Authorization servers must support PKCE, check the verifier whenever a challenge was sent, and refuse a verifier when the authorization request carried no challenge.

## Decision questions

- Is this an authorization code flow? Then add PKCE whether the client is a mobile app, a single-page app, or a back end holding a client secret.
- Does the authorization server advertise PKCE support, for example through `code_challenge_methods_supported` in its metadata? RFC 9700 says a server must offer some way to detect support and recommends that metadata field.
- Is the client a confidential OpenID Connect client that already validates the ID Token `nonce`? RFC 9700 lets such a client rely on the nonce instead, but only with the extra precautions in its Section 4.5.3.2; PKCE remains the default because it needs none of those extra precautions.
- If you build the authorization server: does the token endpoint verify `code_verifier` whenever a `code_challenge` was sent, and reject a `code_verifier` when the authorization request had no challenge (PKCE downgrade)?

## Misuse and limits

- Do not use `code_challenge_method=plain`. It puts the verifier in the authorization request, so an attacker who can read that request defeats PKCE; RFC 9700 names S256 as the only method that avoids this.
- Do not reuse a fixed verifier or challenge. The challenge must be generated per transaction and bound to the client and the user agent that started it.
- Keep using `state` (or the OIDC nonce) for CSRF protection until you have confirmed the authorization server supports PKCE; without that support, `state` or nonce is still required.
- PKCE does not replace client authentication for confidential clients; it protects the authorization code, not the client's identity.
- The implicit grant is out of scope: RFC 9700 advises against it rather than fixing it with PKCE.
