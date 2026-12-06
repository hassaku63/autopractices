---
id: api-problem-details-rfc9457
title: Return HTTP API errors as RFC 9457 problem details with the real status code; RFC 7807 is obsolete
domain: api-design
kind: version-dependent
strength: official
applies_to:
  problem-details: "RFC 9457"
status: active
sources:
  - url: https://www.rfc-editor.org/rfc/rfc9457.txt
    title: "RFC 9457: Problem Details for HTTP APIs"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: 'This document defines a "problem detail" to carry machine-readable details of errors in HTTP response content to avoid the need to define new error response formats for HTTP APIs. This document obsoletes RFC 7807.'
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When an HTTP API needs a machine-readable error format and has none of its own, use problem details (`application/problem+json`) and cite RFC 9457, which obsoleted RFC 7807 in July 2023. Send the real status code in the HTTP response: the `status` member is only advisory, and generic HTTP software acts on the response's status code. Put problem-specific data in extension members, and when problems of different types occur together, return the most relevant or urgent one.

## Decision questions

- Does the API already have its own format that can carry the error, or is the response still a representation of a resource? In either case, RFC 9457 says the application's own format is often the better place for the details; problem details exist so that APIs need not invent a new error format, not to replace formats they already define. To add problem details to an existing API, the RFC points to content negotiation with the `Accept` header.
- Does a plain status code already say everything? The RFC says truly generic conditions are usually better left as status codes; its example is a 403 Forbidden answering a PUT, which needs no "write access disallowed" problem type.
- Is there already a type to reuse? Check the IANA "HTTP Problem Types" registry, which RFC 9457 created. A new problem type must document its type URI, a short title, and the status code it is used with; pick a URI you control that will not change. Use absolute URIs in `type` where possible. A problem details object without `type` means `about:blank`: no meaning beyond the status code, and its `title` should be that code's status phrase.
- Do clients need per-field validation errors? Define an extension member in your problem type; the RFC's example defines an `errors` array whose entries hold a `detail` and a JSON Pointer in `pointer`. Clients must ignore extensions they do not recognize, and should not parse `detail` for information. Extension names should start with a letter, use only letters, digits, and `_`, and be at least three characters long.
- Did several problems occur? If they share a type and the type is designed for it, one extension can carry more than one instance. If their types differ, return the most relevant or urgent one: the RFC says generic "batch" types that bundle different problems fit HTTP semantics poorly.

## Misuse and limits

- Do not let the `status` member differ from the response's status code. RFC 9457 requires generators to send the same code, and says that proxies and load balancers, as well as firewalls and virus scanners, will probably ignore the member.
- RFC 9457 presents problem details as a way to explain the HTTP interface, not to debug the code behind it. Keep stack dumps and other implementation internals out of them and out of anything linked from them, and write `detail` so the client can fix what went wrong, not as debugging output. The RFC warns that information leaks put the system, access to it, and its users' privacy at risk.
- Citing RFC 9457 instead of RFC 7807 does not change the format's names: Appendix D of RFC 9457 lists its changes from RFC 7807 as the problem type registry, guidance on multiple problems, and guidance on type URIs that cannot be dereferenced; a rename is not among them. The media types are still `application/problem+json` and `application/problem+xml`, with their IANA registrations now referring to RFC 9457, and the XML format in RFC 9457 still uses the namespace `urn:ietf:rfc:7807`.
- The `errors` member in the RFC's example belongs to a fictional problem type. RFC 9457 itself defines only `type`, `status`, `title`, `detail`, and `instance`.
