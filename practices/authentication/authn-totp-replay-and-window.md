---
id: authn-totp-replay-and-window
title: Accept each TOTP code once, within the current and one previous time step, and keep seeds encrypted
domain: authentication
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html
    title: Multifactor Authentication - OWASP Cheat Sheet Series
    publisher: OWASP Cheat Sheet Series Team
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "Reject a code that has already been accepted for that user, even if it is still inside the window"
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When verifying a TOTP code, accept only the current time step and at most one previous step, and handle clock drift by recording each token's drift rather than widening the window for all users. Keep the last accepted time step per token, refuse that step and older ones, and update the record atomically, so a code seen after use cannot be replayed. Apply strict attempt limits and keep seeds encrypted.

## Decision questions

- How many time steps does the verifier accept? OWASP allows the current one plus at most one previous step, to cover network delay.
- Do some users' codes fail because their clock drifts? Record the drift detected for that token instead of accepting a wider window for everyone.
- Can two verifier instances check codes for the same user at once? Then the record of the last accepted time step must be updated atomically, or both can accept the same code.
- Is there a limit on failed attempts for TOTP verification? OWASP says strict attempt limits apply to TOTP as they do to codes the server sends.
- Where is the key that encrypts the seeds? OWASP suggests one held in an HSM or managed by a KMS, with a seed decrypted only while a code is being verified.
- Does any endpoint return the seed after enrollment? It should not.
- Do the authenticator app and the server use the same time step? They must; OWASP notes that RFC 6238 recommends 30 seconds as the default.

## Misuse and limits

- Refusing a reused code stops replay of a code observed or captured after use. It does not stop a real-time phishing proxy that passes the code on before the user submits it.
- The hashing advice for one-time codes the server generates and sends does not fit TOTP: the server computes expected codes from a long-lived seed, so the seed cannot be hashed.
- Whoever obtains a seed can produce valid codes until the user enrolls a new one. After a possible exposure, such as a database breach, require a new enrollment; changing the password or other credentials leaves the old seed valid.
