---
id: authn-password-reset-token-handling
title: Make password reset tokens random, single-use, and securely stored; build links from a trusted host; skip auto-login
domain: authentication
kind: review-lens
strength: school
status: active
sources:
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html
    title: Forgot Password - OWASP Cheat Sheet Series
    publisher: OWASP Cheat Sheet Series
    kind: official-doc
    tier: 3
    retrieved_at: 2026-12-06
    quote: "Don't automatically log the user in, as this introduces additional complexity to the authentication and session handling code, and increases the likelihood of introducing vulnerabilities."
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [go-crypto-rand-for-secrets]
---

## Claim

Make each password reset token with a cryptographically secure random number generator, long enough to resist brute force, tied to one user, stored securely, and invalid once used or after an appropriate period. Build the reset link from a hard-coded URL or one checked against trusted domains, never from the Host header. Change nothing on the account before a valid token arrives. After the reset, send the user through normal login and invalidate existing sessions, or ask whether to.

## Decision questions

- Where does the host in the reset link come from? If the code takes it from the request's Host header, the link is open to Host header injection. Hard-code the URL or validate it against a list of trusted domains, and make sure it uses HTTPS.
- How is the token made? Use a cryptographically secure random number generator. A JSON Web Token can replace a random token, but the cheat sheet warns that this can bring extra vulnerabilities.
- Is the token linked to one user in the database and stored in a secure manner, as OWASP's Password Storage Cheat Sheet discusses?
- Does a used token stop working, and does an unused one expire after an appropriate period?
- Can someone try token after token against the reset URL? Add protection against brute force, such as rate limiting.
- Does the reset page set a Referrer Policy of `no-referrer`? The cheat sheet asks for it to avoid leaking the URL, which carries the token in its query string, through the referrer.
- Does requesting a reset lock the account or change it in any other way? Make no change until a valid token is presented. The cheat sheet also says not to lock accounts out when facing a forgotten password attack, because that can deny access to users whose usernames are known.
- Once the new password is set, does the code sign the user in? Send the user to the usual login instead. Are the user's existing sessions invalidated, or is the user asked whether to invalidate them? Does the user get an email saying the password was reset, without the password in it?

## Misuse and limits

- The cheat sheet allows a URL token to open a restricted session, as a PIN does, that only permits resetting the password. That session comes before the new password is set and differs from logging the user in after the reset.
- The lifetime limit does not apply to offline methods, where the user keeps an identifier received at registration or setup.
- For a compromised account, a new password may not be enough to take it back: the attacker might still hold a session, or might have changed recovery details or MFA methods. After recovering such an account, invalidate existing sessions and any outstanding reset or recovery links and codes.
- Scope: this item covers the reset token, the reset link, and what happens after the reset. Answering the reset request without revealing which accounts exist, limiting reset requests, and resetting MFA are left out; the cheat sheet points to the Multifactor Authentication Cheat Sheet for MFA resets.
