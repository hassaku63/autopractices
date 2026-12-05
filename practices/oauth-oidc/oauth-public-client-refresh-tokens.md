---
id: oauth-public-client-refresh-tokens
title: Do not give public clients plain bearer refresh tokens; bind them to the client or rotate them on every use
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
    retrieved_at: 2026-12-06
    quote: "Refresh tokens for public clients MUST be sender-constrained or use refresh token rotation as described in Section 4.14."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc6749.txt
    title: "RFC 6749: The OAuth 2.0 Authorization Framework"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Clients incapable of maintaining the confidentiality of their credentials (e.g., clients executing on the device used by the resource owner, such as an installed native application or a web browser-based application), and incapable of secure client authentication via any other means."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When an authorization server gives refresh tokens to a public client, such as a browser-based app or an installed native app, RFC 9700 requires it to detect replay. Either the token is cryptographically tied to one client instance, through mutual TLS (RFC 8705) or DPoP (RFC 9449), or each refresh returns a new token and voids the old one. A public-client refresh token that is neither bound nor rotated breaks this MUST.

## Decision questions

- Is the client public? RFC 6749 calls a client public when it cannot keep its credentials secret and has no other secure way to authenticate, and gives a native app on the user's device and an app running in the web browser as examples. When one client has a server part and a browser part and the authorization server has no support or guidance for that shape, RFC 6749 says to register each part as its own client.
- Should this client get refresh tokens at all? RFC 9700 makes that a risk-based decision the authorization server must take. Without refresh tokens, the client can go through the authorization code grant again, and the server may use cookies and persistent grants to spare the user.
- Binding or rotation? With binding, the authorization server ties the refresh token to the client instance by cryptography; RFC 9700 notes that DPoP works for public clients. With rotation, every refresh response carries a fresh refresh token, the previous one stops working, and the server remembers which tokens belong together.
- With rotation, can the client recover when its refresh is refused? When a voided token comes back, the server cannot tell whether the attacker or the real client sent it, so it revokes the active refresh token, and the real client has to get a new authorization grant.
- Does the refresh token itself carry the grant it belongs to, so the server can find every token to revoke? Then RFC 9700 requires the server to protect the integrity of that value, for example by signing it.
- If you build the authorization server: is each refresh token limited to what the resource owner consented to, in scope and in resource servers (a MUST), and do they expire after the client has not used them for a while (a SHOULD, with the length left to the server)?

## Misuse and limits

- Binding does not help once an attacker holds both the token and its key, and RFC 9700 names two ways that happens: tampered client code, and cross-site scripting against a client that runs in the browser. If the key sits in a security module (hardware or software) or can be reached only indirectly, as inside a TLS stack, binding still blocks the token from being used while the client is offline.
- Rotation reveals a theft only after the attacker and the real client have both presented the same refresh token; the revocation then ends the attack, and the real client must start a new authorization grant as well.
- The rule is about public clients. For confidential clients, RFC 6749 already requires that a refresh token works only for the client it was issued to.
- Revoking refresh tokens on a security event, such as a password change or a logout at the authorization server, is allowed (MAY) but is not one of the two required methods.
