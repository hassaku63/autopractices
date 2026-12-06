---
id: authn-bcrypt-prehash-pitfalls
title: Cap bcrypt input at 72 bytes or pre-hash with a peppered, base64-encoded HMAC, never with a raw fast hash
domain: authentication
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
    title: Password Storage - OWASP Cheat Sheet Series
    publisher: OWASP Cheat Sheet Series
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "This can be dangerous because of null bytes in the hash output value and because of password shucking."
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Most bcrypt implementations take at most 72 bytes, so cap passwords at 72 bytes, or at your library's lower limit. If you pre-hash, never feed bcrypt a fast hash's raw output: original bcrypt stops at the first null byte, and a leaked hash of the same password elsewhere can be tested against the bcrypt hash ("password shucking"). Use a base64-encoded HMAC keyed with a pepper kept out of the database: base64 removes null bytes; the pepper, not base64, mitigates shucking.

## Decision questions

- Is Argon2 or scrypt available? OWASP limits bcrypt to legacy systems where neither is. Its first recommendation is Argon2id with at least 19 MiB of memory, 2 iterations, and parallelism 1, or another of its listed minimums of equal strength; scrypt (at least N=2^17, r=8, p=1) comes next.
- Staying on bcrypt? Use a work factor as high as the verification server can bear, at least 10. As a general rule, one hash should take under a second.
- Can users live with a 72-byte maximum? Then enforce it on the password itself, using the smaller limit if your bcrypt implementation has one. If not, pre-hash in the form OWASP gives: `bcrypt(base64(hmac-sha384(data:$password, key:$pepper)), $salt, $cost)`.
- Why base64? The encoding turns the digest into a printable string, so a zero byte in it cannot end bcrypt's input early. A digest whose base64 form runs past 72 characters, such as SHA-512, has the characters beyond 72 ignored; OWASP calls the loss negligible.
- Where will the pepper live? OWASP says one pepper serves all stored passwords, should not sit next to the hashes, and belongs in a secrets vault or an HSM, separate from the password database.

## Misuse and limits

- base64 alone does not stop shucking. OWASP's shucking example already encodes the inner hash, and it rates `bcrypt(base64(sha512($password)))` as no more secure than plain SHA-512. The pepper is what OWASP offers against shucking.
- Shucking needs the attacker to know a leaked hash of the password, obtained from breached data or rainbow tables.
- A pepper is defense in depth: OWASP says it adds nothing secure on its own. It keeps the hashes uncrackable for an attacker who holds only the database, for example through SQL injection or a stolen backup.
- Plan for a pepper leak: the hashes cannot be re-peppered without the plaintext passwords, so after a leak every affected user has to choose a new password.
- OWASP's upgrade path for old hashes, such as wrapping `md5($password)` in bcrypt, is not a model for pre-hashing new passwords: OWASP warns that such layered hashes can be easier to crack and should be replaced by a direct hash at the user's next login. OWASP's recommended pre-hash also wraps one hash in another, but with a peppered HMAC and for new passwords, not as a stopgap for legacy hashes.
- Whatever library you use, OWASP requires it to handle input containing a NULL byte.
