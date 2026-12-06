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
- If you build the authorization server: what happens when a request pairs a `client_id` with a `redirect_uri` that is not its own? The browser must not be sent there automatically; RFC 9700 cites RFC 6749 Section 4.1.2.1 for this rule.

## Misuse and limits

- A matcher that treats `*` as any character, rather than any character valid in a domain name, lets `https://attacker.example/.somesite.example` pass the pattern `https://*.somesite.example/*` and the code goes to the attacker's domain.
- A matcher that limits `*` to characters valid in a domain name is still not safe. If the pattern admits every host in a domain, an attacker who gains one host there, for example by taking over a subdomain whose outdated CNAME points at an external DNS name nobody holds anymore, can impersonate the client.
- A narrow pattern can still leak tokens when the client itself runs an open redirector. With the implicit grant, or `response_mode=fragment`, the browser re-attaches the token fragment when the client's redirector sends the browser on to the attacker. RFC 9700 says strict matching defeats this and narrow patterns do not.
- A client secret does not make patterns safe for confidential clients. The secret blocks direct redemption of a stolen code, but the attacker can inject the code into the legitimate client instead (RFC 9700 Section 4.5).
- One case needs no further redirect URI check: a request the server can confirm as authentic and unmodified. RFC 9700 names RFC 9101 or RFC 9126, each combined with client authentication, as ways to get there.
- A phishing site can itself be a registered redirect URI, for instance when an attacker creates a client through dynamic registration; exact matching does nothing against that. RFC 9700 puts the defense on the server: it must sign the user in before any redirect, and should redirect automatically only to URIs it trusts.
