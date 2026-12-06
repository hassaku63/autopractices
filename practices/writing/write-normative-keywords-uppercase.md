---
id: write-normative-keywords-uppercase
title: In a document that adopts BCP 14, write MUST and SHOULD in capitals only where the defined meaning is intended
domain: writing
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.rfc-editor.org/rfc/rfc8174.txt
    title: "RFC 8174: Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This document updates RFC 2119 by clarifying that only UPPERCASE usage of the key words have the defined special meanings."
    license: unknown
  - url: https://www.rfc-editor.org/rfc/rfc2119.txt
    title: "RFC 2119: Key words for use in RFCs to Indicate Requirement Levels"
    publisher: IETF
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Imperatives of the type defined in this memo must be used with care and sparingly."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 365
---

## Claim

When a specification or rule document declares that it follows BCP 14, only the all-capital key words (MUST, SHOULD, MAY, and the rest) carry the defined requirement levels; in lowercase they are plain English. Cite RFC 8174 together with RFC 2119 in the declaration, capitalize a key word exactly where that level is meant, and never capitalize one for emphasis.

## Decision questions

- Does the declaration name RFC 8174 as well as RFC 2119? The updated boilerplate refers to BCP 14, cites both, and says the words apply only when they appear in all capitals.
- Where the text says "must" in lowercase, is a requirement level intended? If so, capitalize it; if not, it already reads as ordinary English.
- Is a capitalized key word needed at all? RFC 2119 reserves these imperatives for interoperation or for limiting behavior that could cause harm, not for imposing a method that interoperability does not need.
- Is a sentence without key words still a requirement? RFC 8174 says normative text does not have to use them.

## Misuse and limits

- The rules apply to documents that adopt the convention by declaration. Lowercase "should" in a document that never declares BCP 14 has no special meaning to clarify.
- Capitals do not add force by themselves. RFC 2119 wants the key words kept for real requirements, and used rarely.
