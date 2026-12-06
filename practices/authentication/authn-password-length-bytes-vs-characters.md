---
id: authn-password-length-bytes-vs-characters
title: Measure password length in characters for policy and in bytes at the hash boundary
domain: authentication
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf
    title: "NIST SP 800-63B-4, Digital Identity Guidelines: Authentication and Authenticator Management"
    publisher: NIST
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Verifiers and CSPs SHOULD accept Unicode [ISO/ISC 10646] characters in passwords. Each Unicode code point SHALL be counted as a single character when evaluating password length."
    license: unknown
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
    title: Password Storage - OWASP Cheat Sheet Series
    publisher: OWASP Cheat Sheet Series
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "bcrypt has a maximum length input length of 72 bytes for most implementations, so you should enforce a maximum password length of 72 bytes (or less if the bcrypt implementation in use has smaller limits)."
    license: CC-BY-SA-4.0
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
    title: Authentication - OWASP Cheat Sheet Series
    publisher: OWASP Cheat Sheet Series
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "Do not silently truncate passwords. The Password Storage Cheat Sheet provides further guidance on how to handle passwords that are longer than the maximum length."
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [authn-password-policy-length-not-composition, authn-bcrypt-prehash-pitfalls]
---

## Claim

A password length policy counted in characters and a hash input limit counted in bytes are different units. NIST counts each Unicode code point as one character and requires verifying the whole submitted password without truncating it. Most bcrypt implementations stop at 72 bytes. When a password that meets the character policy is longer than the hash accepts, pre-hash as the Password Storage cheat sheet describes, or use another hash, instead of truncating the input.

## Decision questions

- In which unit is the length policy checked? NIST counts each Unicode code point as one character; a language's string length that reports UTF-16 code units or UTF-8 bytes is not that count.
- At the hash call, how many bytes does the encoded password use? With bcrypt, OWASP's limit is 72 bytes for most implementations (or a lower library limit). A password that meets a long character allowance, such as NIST's SHOULD permit at least 64 characters, can still exceed that byte cap once non-ASCII characters are encoded.
- Does the code truncate to 72 bytes, or reject only after a silent cut? NIST requires verifying the entire submitted password without truncation, and the Authentication cheat sheet forbids silent truncation.
- If users may choose passwords longer than the hash accepts, is the answer OWASP's pre-hash form for bcrypt (`authn-bcrypt-prehash-pitfalls`), a switch to Argon2id or another listed scheme, or an explicit byte maximum the policy states up front?

## Misuse and limits

- NIST character minima in `authn-password-policy-length-not-composition` still apply, and NIST only recommends permitting a maximum of at least 64 characters rather than imposing a character maximum; this item only separates that character count from the hash's byte limit.
- When Unicode is accepted, NIST says the verifier SHOULD apply NFC normalization before hashing the byte string that represents the password; that step does not make one code point equal one byte.
- OWASP prefers Argon2id (or scrypt) over bcrypt for new systems. Where bcrypt remains, OWASP's answers are a 72-byte (or lower) maximum or the pre-hash form, not silent truncation.
