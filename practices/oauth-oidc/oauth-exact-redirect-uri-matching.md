---
id: oauth-exact-redirect-uri-matching
title: Match OAuth redirect URIs exactly against the registered ones; no wildcard patterns and no open redirectors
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
    quote: "When comparing client redirection URIs against pre-registered URIs, authorization servers MUST utilize exact string matching except for port numbers in localhost redirection URIs of native apps (see Section 4.1.3)."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [oauth-pkce-every-client, oauth-no-implicit-or-password-grant]
---

## Claim

Under RFC 9700, an authorization server accepts a redirect URI only when the string equals one the client registered. Registering patterns, such as a wildcard host or path, is the anti-pattern. The single exception is a native app's localhost redirect URI, whose port may vary. Neither clients nor authorization servers may run an endpoint that sends the browser on to any URL a query parameter names: such open redirectors let attackers walk off with codes and tokens.

## Decision questions

- Does the authorization server, or your provider's client settings, accept a registration like `https://*.somesite.example/*` or `https://client.somesite.example/cb?*`? RFC 9700 uses both as attack examples. Register every complete redirect URI instead.
- Is the check a plain comparison of two strings? For what "equal" means, RFC 9700 points to RFC 3986 Section 6.2.1, Simple String Comparison.
- Is the client a native app that redirects to localhost? Then the server must let the port number vary (RFC 8252 Section 7.3); that is the only part allowed to differ.
- Does any page on the host that serves a redirect URI forward the browser to a target read from a query parameter, such as a `redirect_to` endpoint or a "back to where you were before login" link? RFC 9700 forbids this. It advises clients to redirect only to allowed target URLs, or when they can authenticate where the request came from and that it is intact.
- If you build the authorization server: when `client_id` and `redirect_uri` do not belong together, does it show an error rather than redirecting the browser automatically? RFC 9700 cites RFC 6749 Section 4.1.2.1, which forbids the automatic redirect in that case.

## Misuse and limits

- A matcher that handles wildcards badly may treat `*` as any character, so `https://attacker.example/.somesite.example` passes the pattern `https://*.somesite.example/*` and the code goes to the attacker's domain.
- Handling the wildcard correctly is still not safe. If the pattern admits every host in a domain, an attacker who gains one host there, for example by taking over a subdomain whose outdated CNAME points at an external DNS name nobody holds anymore, can impersonate the client.
- A narrow pattern can still leak tokens when the client itself runs an open redirector. With the implicit grant, or `response_mode=fragment`, the browser re-attaches the token fragment when the client's redirector sends it on to the attacker. RFC 9700 says strict matching defeats this and narrow patterns do not.
- A client secret does not make patterns safe for confidential clients. The secret blocks direct redemption of a stolen code, but the attacker can inject the code into the legitimate client instead (RFC 9700 Section 4.5).
- The variable port applies only to localhost URIs of native apps.
- RFC 9700 lets the authorization server trust a redirect URI without further checks when it can verify where the authorization request came from and that nobody altered it, for example with RFC 9101 or RFC 9126 together with client authentication.
- Exact matching does not stop an attacker who registers a client, for example through dynamic client registration, with a phishing site as its correctly registered redirect URI. For that case RFC 9700 says the authorization server must authenticate the user before redirecting and should redirect automatically only to redirect URIs it trusts.
