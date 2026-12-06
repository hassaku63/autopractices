---
id: api-deprecation-sunset-headers
title: Announce HTTP API deprecation with the RFC 9745 Deprecation header as an @-date; use Sunset only for the shutdown time
domain: api-design
kind: version-dependent
strength: official
applies_to:
  http-deprecation-header: "RFC 9745"
  http-structured-fields: "RFC 9651"
status: active
sources:
  - url: https://www.rfc-editor.org/rfc/rfc9745.txt
    title: "RFC 9745: The Deprecation HTTP Response Header Field"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Deprecation is an Item Structured Header Field; its value MUST be a Date as per Section 3.3.7 of [RFC9651]."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc8594.txt
    title: "RFC 8594: The Sunset HTTP Header Field"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The Sunset value is an HTTP-date timestamp, as defined in Section 7.1.1.1 of [RFC7231], and SHOULD be a timestamp in the future."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc9651.txt
    title: "RFC 9651: Structured Field Values for HTTP"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Dates have a data model that is similar to Integers, representing a (possibly negative) delta in seconds from 1970-01-01T00:00:00Z, excluding leap seconds."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc9110.txt
    title: "RFC 9110: HTTP Semantics"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "When a sender generates a field that contains one or more timestamps defined as HTTP-date, the sender MUST generate those timestamps in the IMF-fixdate format."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Announce that an HTTP resource is or will be deprecated with the `Deprecation` response header (RFC 9745, Standards Track, March 2025). Its value must be a Structured Field Date: `@` followed by seconds since 1970-01-01T00:00:00Z, such as `@1688169599`, in the past or the future. Link documentation with `rel="deprecation"`. Add `Sunset` (RFC 8594) only when you know the time the resource is expected to stop responding, and give that time as an HTTP-date no earlier than the deprecation date.

## Decision questions

- Has the resource already been deprecated, or is the date ahead? The `Deprecation` date may be either. RFC 9745 says that once the date is in the past, client developers must no longer assume the resource behaves as it did before that date.
- Is the resource not deprecated yet, but should its deprecation policy be findable now? Send only `Link: <...>; rel="deprecation"` without a `Deprecation` header: in RFC 9745's example, a response with the link but no header shows a resource that is not (yet) deprecated, and the linked documentation can hold the deprecation policy, a timeline, and a migration guide.
- Is a time known when the resource will stop responding? Only then add `Sunset`. RFC 9745 says its timestamp must not be earlier than the `Deprecation` date, and RFC 8594 says it should be in the future and that a past timestamp is safest read as the present time: the resource may become unavailable at any moment.
- Does the deprecation cover more than the resource that returns the header, such as a whole API announced on its home document? Both RFCs let a resource define a wider scope, usually documented by the resource, but a client that does not know the scoping rules reads the header as applying only to that one resource.
- Does your code parse the header with a Structured Fields library? The Date type is defined in RFC 9651, and RFC 9651 says an implementation based on RFC 8941 fails to parse a Date because RFC 8941 does not define the type.

## Misuse and limits

- Do not send `Deprecation` with a value that is not a Date, such as an HTTP-date or a value without the leading `@`. RFC 9745 requires a Date. Under RFC 9651, a value that fails Structured Field parsing makes recipients ignore the whole field or treat the whole message as malformed. A value that parses but is not a Date breaks the field's constraint, and such a field is ignored as a whole unless its definition sets other handling, which RFC 9745 does not.
- Do not reuse one date format for both headers. RFC 9745 notes that `Sunset` uses a different date format for historical reasons: it is an HTTP-date, and RFC 9110 requires senders to generate an HTTP-date as IMF-fixdate, which ends in the literal `GMT` and is case sensitive. RFC 9745's own `Sunset` example ends in `UTC`; write `GMT` as RFC 8594's example does.
- Do not use `Sunset` as the deprecation signal. RFC 8594 says it is not appropriate while the API is still operational but no longer preferred; it marks only the time the resource is expected to stop responding.
- Do not announce deprecation by changing what the resource does, such as returning errors. RFC 9745 says deprecating a resource leaves its behavior unchanged and consumers can keep using it as before; it allows that non-functional details, such as efficiency and response time, may be affected.
- Do not build clients that depend on these headers. Both RFCs call them hints that cannot be depended on and say clients should work without them; RFC 8594 adds that a resource may not stay available until its `Sunset` time, or may stay available after it.
- RFC 9745 says client developers should check the linked documentation for authenticity and accuracy, and that a `Link` header not served over HTTPS may lack security, privacy, and integrity protection.
