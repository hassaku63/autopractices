---
id: api-cache-control-private-responses
title: Mark per-user API responses Cache-Control private or no-store; only Authorization requests are protected by default
domain: api-design
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.rfc-editor.org/rfc/rfc9111.txt
    title: "RFC 9111: HTTP Caching"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "A shared cache MUST NOT use a cached response to a request with an Authorization header field (Section 11.6.2 of [HTTP]) to satisfy any subsequent request unless the response contains a Cache-Control field with a response directive (Section 5.2.2) that allows it to be stored by a shared cache, and the cache conforms to the requirements of that directive for that response."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc9110.txt
    title: "RFC 9110: HTTP Semantics"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Responses with status codes that are defined as heuristically cacheable (e.g., 200, 203, 204, 206, 300, 301, 308, 404, 405, 410, 414, and 501 in this specification) can be reused by a cache with heuristic expiration unless otherwise indicated by the method definition or explicit cache controls [CACHING]; all other status codes are not heuristically cacheable."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

A response whose content depends on the caller needs an explicit `Cache-Control`. Without one, a 200 or 404 response to GET is heuristically cacheable. Among request headers that carry credentials, only `Authorization` stops a shared cache such as a CDN from storing it by default; a request with `Cache-Control: no-store` also forbids storage. Credentials in any other header do not. Send `private`, or `no-store` when nothing may store it.

## Decision questions

- Does the response carry one user's data, and did the request carry its credentials in a header other than `Authorization`? Then RFC 9111's `Authorization` condition on shared caches does not apply; set `Cache-Control: private` or `no-store` on the response yourself.
- May the user's own cache keep a copy? `private` forbids shared caches from storing the response and lets a private cache store it. `no-store` applies to private and shared caches alike and forbids storing any part of the request or the response.
- Does the request carry `Authorization`? RFC 9111 names `public`, `s-maxage`, and `must-revalidate` as the directives that let a shared cache reuse the response. Add them only to a response that may be served to other users.
- Is storage acceptable as long as every reuse is checked with the origin? Unqualified `no-cache` allows that: a cache may store the response, but must not use it for another request without a successful validation first.

## Misuse and limits

- `no-cache` does not mean "do not store". To keep a response out of storage, send `no-store` (every cache) or `private` (shared caches).
- Do not send `Pragma: no-cache` instead of `Cache-Control`: RFC 9111 deprecates `Pragma` and notes that no specification ever defined what `Pragma: no-cache` means in a response.
- A `Set-Cookie` header does not keep a response out of caches. RFC 9111 says a cacheable response with `Set-Cookie` can be reused for later requests, and encourages servers to send `Cache-Control` for such responses.
- `private` with a list of field names keeps only those header fields out of shared caches; a shared cache may store the rest of the response. Use the unqualified form for per-user content.
- The directives control caches that obey them; they do not guarantee privacy. RFC 9111 says `private` cannot ensure the privacy of the content, a cache that is malicious or compromised may ignore `no-store`, and traffic on the network might still be eavesdropped on.
