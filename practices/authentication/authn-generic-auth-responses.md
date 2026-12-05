---
id: authn-generic-auth-responses
title: Answer login, password reset, and sign-up failures with one generic message, status code, and code path
domain: authentication
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
    title: Authentication - OWASP Cheat Sheet Series
    publisher: OWASP Cheat Sheet Series Team
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "An application should respond (both HTTP and HTML) in a generic manner."
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Login, password reset, and password recovery must give the same generic answer whether the password or the user ID is wrong, the account does not exist, or it is locked or disabled. Sign-up can do the same when the user already exists. Keep the HTTP status code the same as well. Do not return early for an unknown user: hash the password and run the credential lookup on every path, so failures take about the same time.

## Decision questions

- What does a failed login say? It should not tell whether the user ID or the password was wrong, or that the account is disabled or not active. OWASP's correct example names the user ID and the password together as possibly invalid.
- What does a password reset or recovery request answer? It should neither confirm that a reset link was sent nor say that the address is unknown. OWASP's correct example says an email will be sent if the address is in the database.
- What does sign-up answer? It should neither say that the user ID is taken nor announce a successful sign-up. OWASP's correct example says an activation link was emailed to the address given.
- Do responses carry different HTTP status codes depending on the outcome, for example 200 for one and 403 for another? OWASP warns that a differing status code can reveal whether the account is valid even when the page shown is generic.
- Does the handler skip hashing and the lookup when the user is not found? Then that error comes back sooner than the one for a wrong password, and the difference in response time lets an attacker tell a wrong username from a wrong password.
- How critical are the application and its data? OWASP ties the choice of a generic message to that. For critical applications, a team can send every failure to the support page along with a generic message.

## Misuse and limits

- Generic messages cost usability: legitimate users can be confused and may leave after several retries. Where a feature must keep a specific message for that reason, OWASP suggests CAPTCHA on that feature.
- Generic responses are not the only defense. Brute-force protection also helps, because it keeps an attacker from enumerating accounts at scale.
- A single code path gives approximately the same response time, not an identical one.
- For sign-up, OWASP says the generic approach should be taken into consideration and can be applied, weaker wording than the "must" it uses for login, password reset, and password recovery.
- Other error disclosure can also reveal differences; OWASP points to its error handling cheat sheet for handling errors across the application.
