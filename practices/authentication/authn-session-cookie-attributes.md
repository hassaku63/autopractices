---
id: authn-session-cookie-attributes
title: Keep session IDs in a __Host- cookie with Secure, HttpOnly, and SameSite, out of reach of page script
domain: authentication
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://developer.mozilla.org/en-US/docs/Web/Security/Practical_implementation_guides/Cookies
    title: Secure cookie configuration - Security | MDN
    publisher: MDN Web Docs (Mozilla)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "In particular, cookies that contain session identifiers should not have JavaScript access, to help prevent a cross-site scripting (XSS) attack from stealing session identifiers."
    license: CC-BY-SA-2.5
  - url: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie
    title: Set-Cookie header - HTTP | MDN
    publisher: MDN Web Docs (Mozilla)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This guarantees that such cookies are only sent to the host that set them, and not to any other host on the domain."
    license: CC-BY-SA-2.5
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

Name a session cookie with the `__Host-` prefix: supporting browsers accept it only with `Secure`, `Path=/`, and no `Domain`, so it goes only to the host that set it. Add `HttpOnly` so injected script cannot read the session identifier, set `SameSite=Lax` or `Strict` explicitly as a partial CSRF defense, and give it a short `Max-Age`. A session token kept where page script can read it loses the `HttpOnly` protection.

## Decision questions

- Does the session need to reach other subdomains? If not, use `__Host-`. If it does, MDN recommends `__Secure-` with the narrowest `Domain` that works, and you accept that every host under that domain receives the cookie.
- Does any frontend code read the session token, or does the API return it in a response body for the client to store? If so, can the server set it as an `HttpOnly` cookie instead?
- Do cross-site top-level links into the app need to arrive logged in? `Lax` still sends the cookie on top-level navigations that use safe methods such as GET. `Strict` sends it only on same-site requests.
- Is `SameSite` set explicitly? Some browsers default to `Lax` when it is missing, but that default is looser: cookies set less than two minutes earlier still go with cross-site POST requests.
- How long should a session last? Prefer `Max-Age` over `Expires`, because `Expires` depends on clocks agreeing. A cookie with neither is dropped when the browser closes, but session restore can bring it back.
- Can the cookie be set only through `Set-Cookie`, never from script? Then the `__Host-Http-` prefix also requires `HttpOnly` in browsers that support it.

## Misuse and limits

- Browsers without prefix support accept prefixed cookies anyway. Treat the prefix as defense in depth: the server must still send `Secure`, `HttpOnly`, and the other attributes itself.
- `HttpOnly` stops script from reading the cookie, but script-initiated requests such as `fetch()` still carry it. XSS can still act as the user; this does not replace fixing XSS.
- `SameSite` only partly defends against CSRF. State-changing endpoints still need their own CSRF protection.
- `Secure` does not protect the cookie from anyone who can read the client's disk, or from script when `HttpOnly` is missing.
- `Path` is not a security boundary. A cookie scoped to one path can still be read from other paths on the same host.
- `__Host-` and `__Secure-` cookies can only be set from an HTTPS origin. Plain-HTTP setups other than localhost cannot use them.
