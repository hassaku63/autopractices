---
id: api-if-match-lost-updates
title: Guard PUT, PATCH, and DELETE with If-Match on a strong ETag; answer a mismatch with 412
domain: api-design
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.rfc-editor.org/rfc/rfc9110.txt
    title: "RFC 9110: HTTP Semantics"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "An origin server MUST use the strong comparison function when comparing entity tags for If-Match (Section 8.8.3.2), since the client intends this precondition to prevent the method from being applied if there have been any changes to the representation data."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc6585.txt
    title: "RFC 6585: Additional HTTP Status Codes"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Responses using this status code SHOULD explain how to resubmit the request successfully."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc5789.txt
    title: "RFC 5789: PATCH Method for HTTP"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Clients using this kind of patch application SHOULD use a conditional request such that the request will fail if the resource has been updated since the client last accessed the resource."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

A PUT, PATCH, or DELETE that the server applies without a precondition lets one client overwrite the work of another client acting in parallel: RFC 9110 calls this the "lost update" problem.
Give clients a strong `ETag`, have them send it back in `If-Match`, and when it no longer matches, do not perform the method; respond 412 (Precondition Failed).
A weak `W/` tag never matches in `If-Match`, because RFC 9110 requires strong comparison there.

## Decision questions

- Can the resource produce a strong validator? RFC 9110 requires an entity tag to be marked weak with `W/` when its generation does not meet every property of a strong validator. RFC 9110 names two ways to generate one: give every change its own revision identifier, or hash the representation data with a collision-resistant function. The hash qualifies only if the data exists before the response headers go out and the hash is not redone on each validation request.
- Is the same tag sent for a gzip-coded representation and an uncoded one? RFC 9110 counts that tag as weak, so it cannot guard updates.
- Where does the client get the tag? From the `ETag` of a GET response, and from the `ETag` of a 201 (Created) response, which RFC 9110 describes as usable in later conditional requests to prevent lost updates.
- Should a successful PUT return the new `ETag`? Only when the server saved the request content without any transformation and the tag reflects the new representation; otherwise RFC 9110 forbids validator fields such as `ETag` in that response. For PATCH, the success response in RFC 5789's example carries the `ETag` of the patched resource.
- Must every update be conditional? A server that requires it can answer a request without a precondition with 428 (Precondition Required) from RFC 6585. That response should explain how to resend the request successfully; RFC 6585's example tells the client to try `If-Match`.
- Does the PATCH format need a known base point? RFC 5789 says clients should then send a conditional request. Formats that need no base point, such as appending lines to a log file, do not need the conditional request.

## Misuse and limits

- Do not use weak comparison (matching the quoted values while ignoring `W/`) for `If-Match`. Under the strong comparison RFC 9110 requires, `W/"1"` does not match even `W/"1"`. RFC 9110 allows weak validators only where exact equality is not needed, such as validating a cache entry.
- `If-Match: *` is true whenever the resource has a current representation. It does not compare entity tags, so it does not detect another client's change.
- For PATCH, RFC 5789 says a 412 makes no sense when the request carried no precondition; a server that detects a possible conflicting modification in that case can return 409 (Conflict).
- 412 is not the only allowed answer to a failed `If-Match`: the server may answer 2xx when the requested change seems to be in place already. For resources where similar, non-cooperating requests from several clients could collide, such as a nonatomic increment used as a semaphore, RFC 9110 advises that the server answer 412 whenever a precondition on an unsafe method fails.
- Evaluate `If-Match` in the origin server, before it performs the method. Caches and intermediaries are allowed to skip it.
- A redirect or a failure that the server detects before significant processing takes precedence: RFC 9110 requires a server to ignore preconditions when, before processing the request content, the request without them would have received a status other than 2xx or 412.
- Caches must not store a 428 response.
