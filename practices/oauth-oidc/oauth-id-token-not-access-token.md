---
id: oauth-id-token-not-access-token
title: Do not accept OIDC ID tokens as API access tokens; check typ and aud on the resource server
domain: oauth-oidc
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://openid.net/specs/openid-connect-core-1_0.html
    title: OpenID Connect Core 1.0 incorporating errata set 2
    publisher: OpenID Foundation
    kind: standard
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Audience(s) that this ID Token is intended for. It MUST contain the OAuth 2.0 client_id of the Relying Party as an audience value."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc9068.txt
    title: "RFC 9068: JSON Web Token (JWT) Profile for OAuth 2.0 Access Tokens"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The JWT access token data layout described here is very similar to that of the id_token as defined by [OpenID.Core]. The explicit typing required in this profile, in line with the recommendations in [RFC8725], helps the resource server to distinguish between JWT access tokens and OpenID Connect ID Tokens."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

An ID token is addressed to the client: OIDC requires its `aud` to include the client's own client_id. A backend API should therefore never accept one as a Bearer credential. When the API takes JWT access tokens under RFC 9068, it should reject any `typ` other than `at+jwt` (or `application/at+jwt`), require its own identifier in `aud`, and check `iss` and the signature. The explicit type is what tells the two similar-looking tokens apart.

## Decision questions

- Does the frontend send the API the ID token it got at login, when it should send an access token requested for that API?
- Does the API check only the signature? If so, any token signed by the same issuer for any client or audience will pass.
- Does the API compare `aud` with its own resource identifier, and `iss` exactly with the issuer it expects (usually the one found through discovery)?
- Does the authorization server issue access tokens that follow RFC 9068 (header `typ` set to `at+jwt`)? If it does not, how does the API tell its access tokens apart from ID tokens without relying on `typ`?
- Does the API validate the signature with the keys the authorization server provides, and reject any token whose `alg` is `none`?

## Misuse and limits

- Checking `typ` alone is not enough. RFC 9068 lists `typ`, `iss`, `aud`, signature, and expiry checks together, and dropping any one of them weakens the rest.
- RFC 9068 covers only JWT access tokens. An API that gets opaque tokens validates them some other way, for example by introspection, and the `typ` check does not apply.
- The client still validates the ID token for its own login, including that `aud` contains its client_id. This item is about which token a resource server accepts, not about skipping ID token checks on the client.
- If several APIs accept tokens from one issuer, each must check that `aud` names itself. Otherwise an access token issued for one API can be replayed against another.
