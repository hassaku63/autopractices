---
id: authn-passkey-form-autofill
title: Offer passkeys in the sign-in form's autofill with conditional mediation, not only behind a separate button
domain: authentication
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://web.dev/articles/passkey-form-autofill
    title: Sign in with a passkey through form autofill
    publisher: web.dev (Google Chrome team, Eiji Kitamura)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "To initiate passkey authentication using form autofill, make a conditional WebAuthn get call when the sign-in page loads. This call to navigator.credentials.get() includes the mediation: 'conditional' option."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When a sign-in page accepts both passwords and passkeys, start a conditional WebAuthn request as the page loads: call `navigator.credentials.get()` with `mediation: 'conditional'` and mark the username field `autocomplete="username webauthn"`. Passkeys then appear in the field's autofill list next to saved passwords. Do not rely only on a separate "Sign in with a passkey" button that opens a modal prompt and makes users pick a method first.

## Decision questions

- Does the page still serve password users? If every account had a passkey, a single sign-in button would be enough; autofill matters during the transition.
- Does the username input carry both tokens, `username` and `webauthn`, in its `autocomplete` attribute? Without `webauthn` the browser does not offer passkeys there.
- Is conditional mediation feature-detected before the call: `window.PublicKeyCredential` exists, `PublicKeyCredential.getClientCapabilities` exists, and the returned capabilities report `conditionalGet === true`? What does the page do when it is not supported?
- Does the request options object from the server use a fresh challenge per attempt and an empty `allowCredentials`, so the browser can list every passkey for the RP ID?
- Is the pending call given an `AbortController` signal, so it can be cancelled before the page starts another WebAuthn call (for example, a modal passkey prompt) or when the user leaves the page?
- Are `NotAllowedError` and `AbortError` handled separately from other rejections?

## Misuse and limits

- The conditional call shows no UI on its own and may stay pending forever when the user picks a password or ignores the field. Do not await it in a way that blocks the normal password submit path.
- Feature detection through `getClientCapabilities()` needs a browser that implements that method; browsers that support WebAuthn but lack it fall back to the password form unless the page offers another path.
- With `userVerification: "preferred"` the authenticator may skip verification. The server must read the UV flag in the authenticator data and decide whether that is enough.
- This item covers presenting passkeys at sign-in. Server-side signature verification, creating passkeys after a password sign-in, and the Signal API are separate concerns on the same page.
