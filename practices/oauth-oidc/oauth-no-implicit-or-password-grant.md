---
id: oauth-no-implicit-or-password-grant
title: Do not build new OAuth clients on the implicit grant or the password grant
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
    quote: "In order to avoid these issues, clients SHOULD NOT use the implicit grant (response type token) or other response types issuing access tokens in the authorization response, unless access token injection in the authorization response is prevented and the aforementioned token leakage vectors are mitigated."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

New OAuth clients should not use the implicit grant (`response_type=token`) or any response type that puts access tokens in the authorization response. RFC 9700 says to use the authorization code grant instead. The resource owner password credentials grant must not be used at all: the client sees the user's password, and users learn to type it somewhere other than the authorization server. Public clients, including browser apps, use the code flow with PKCE.

## Decision questions

- Does the client send `response_type=token`, or another response type such as `id_token token` that returns an access token in the redirect? Switch it to `response_type=code` and redeem the code at the token endpoint.
- Is the client public (a browser app or native app with no secret)? RFC 9700 requires PKCE for public clients and recommends it for confidential ones.
- Does any code path send `grant_type=password` with a user's username and password? Replace it with a redirect to the authorization server.
- Does a tutorial, SDK sample, or older library default steer you toward either grant? Check its date against RFC 9700 (January 2025) before copying it.

## Misuse and limits

- The implicit grant rule is a SHOULD NOT with a stated exception: it applies unless access token injection is prevented and the ways tokens can leak that the RFC describes are mitigated. The password grant rule is a MUST NOT with no exception.
- The rule is about access tokens in the authorization response. A hybrid response type such as `code id_token` returns no access token there, so this rule does not cover it; judge it on its own terms.
- Besides exposing the password, the password grant does not fit multi-step login such as two-factor authentication, and cryptographic credentials such as WebAuthn may be impossible to use with it.
- Switching to the code flow does not finish the job: the other RFC 9700 measures (redirect URI matching, token replay protection, short token lifetimes) still apply.
- The item targets new clients. Moving an existing client off these grants is a migration that may need changes on the authorization server, such as enabling PKCE or registering redirect URIs.
