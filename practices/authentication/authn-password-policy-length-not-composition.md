---
id: authn-password-policy-length-not-composition
title: Require password length and a blocklist check; do not impose character-type rules or scheduled changes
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
    quote: "Verifiers and CSPs SHALL require passwords that are used as a single-factor authentication mechanism to be a minimum of 15 characters in length."
    license: unknown
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
    title: Authentication - OWASP Cheat Sheet Series
    publisher: OWASP Cheat Sheet Series
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "There should be no password composition rules limiting the type of characters permitted. There should be no requirement for upper or lower case or numbers or special characters."
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Require at least 15 characters for a password used alone and at least 8 for one used only with multi-factor authentication, allow at least 64, and verify the whole password without truncating it. Do not require mixes of character types; accept spaces and Unicode. When a password is set or changed, reject it if it is on a blocklist of common, expected, or breached passwords. Force a change on evidence of compromise, never on a schedule.

## Decision questions

- Is the password the only factor? NIST requires 15 characters for a single-factor password. It allows a shorter one only when the password is used solely within multi-factor authentication, and never fewer than 8.
- Was the policy copied from an earlier revision of SP 800-63B? SP 800-63B-4 lists an increase in the minimum length of single-factor passwords among its changes, so an older minimum may be too low.
- How does the length check count Unicode? NIST counts each code point as one character. When Unicode is accepted, NIST recommends NFC normalization before hashing, and telling users that some endpoints may represent some characters differently.
- What goes on the blocklist? NIST's examples are passwords from earlier breaches, dictionary words, and words specific to the context, such as the service name and the username. OWASP points to the Pwned Passwords service, through its API or a self-hosted download, and warns that other password lists may not be kept up to date.
- How large should the blocklist be? NIST says large enough to stop passwords attackers are likely to guess before the attempt limit; a much larger list adds little, because rate limiting already bounds online guessing.
- What happens when a password is rejected? NIST requires telling the user why. It requires guidance toward a strong password in every case, and stresses that guidance after a rejection, because the guidance discourages small edits to a listed password. OWASP suggests a password strength meter such as the zxcvbn-ts library.
- Can the password hashing handle the maximum length? OWASP warns that some hashing implementations allow a denial of service with long passwords, and points to its Password Storage Cheat Sheet for passwords longer than the maximum, instead of silent truncation.
- When must a user change a password? NIST requires a forced change on evidence that the password was compromised. OWASP also names rotation when the authenticator technology changes, and recommends encouraging strong passwords and multi-factor authentication instead of periodic changes.

## Misuse and limits

- Dropping composition rules does not mean accepting every password: NIST requires rejecting a password that is on the blocklist and forbids other composition requirements.
- Compare the whole password with the blocklist. NIST says substrings or words inside the password are not compared, so rejecting any password that contains a dictionary word is not what it asks.
- Not truncating still leaves room for NIST's limited allowances for mistyping, such as trimming surrounding spaces, but only when the result still meets the minimum length and its complexity is not significantly reduced.
- These rules do not replace rate limiting: NIST requires limiting failed attempts on each account, and its blocklist sizing assumes that limit.
- NIST's section covers centrally verified passwords used as independent factors. A secret used locally to unlock a multi-factor authenticator, such as an unlock PIN, follows NIST's separate rules for activation secrets.
- NIST states that passwords are not phishing-resistant; a policy that meets these rules does not change that.
