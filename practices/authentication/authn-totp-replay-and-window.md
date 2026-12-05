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

When verifying TOTP, never accept a code that has already worked once, so nobody who sees it after use can replay it. Do not widen the window for everyone either. Allow only the current time step plus one before it, and correct clock drift token by token. One way to enforce single use: keep a high-water mark of the newest accepted step for each token, change it atomically, and refuse anything at or below it. Limit attempts strictly and encrypt seeds.

## Decision questions

- How many time steps does the verifier accept? OWASP allows the present one and one step back at most, to absorb network delay.
- Do one user's codes keep failing because that device's clock runs fast or slow? Correct for it on that token alone; a looser window would apply to every account.
- Can two verifier instances check codes for the same user at once? Then the record of the last accepted time step must be updated atomically, or both could accept the same code.
- Is there a limit on failed attempts for TOTP verification? OWASP says strict attempt limits apply to TOTP as they do to codes the server sends.
- Where is the key that encrypts the seeds? OWASP suggests one held in an HSM or managed by a KMS, with a seed decrypted only while a code is being verified.
- Does any endpoint return the seed after enrollment? It should not.
- Do the authenticator app and the server use the same time step? They must; OWASP notes that RFC 6238 recommends 30 seconds as the default.

## Misuse and limits

- A real-time phishing proxy hands the code over before the user does, so refusing reused codes gives no protection there; the check covers only codes captured after use.
- Hashing, as advised for codes the server creates and delivers, does not work for TOTP seeds: the server needs the seed itself to compute each expected code.
- A password change leaves a seed working, and a leaked seed yields valid codes until a fresh enrollment replaces it. So when seeds may have leaked, for example through a database breach, the remedy is re-enrollment.
