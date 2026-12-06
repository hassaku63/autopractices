---
id: authn-webauthn-signal-api
title: Tell passkey providers about deleted credentials and changed user names with the WebAuthn Signal API
domain: authentication
kind: version-dependent
strength: official
applies_to:
  web-authentication: "Level 4"
status: active
sources:
  - url: https://developer.chrome.com/docs/identity/webauthn-signal-api
    title: Keep passkeys consistent with credentials on your server with the Signal API
    publisher: Google (Chrome for Developers)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Unlike signalAllAcceptedCredentials , this method does not require you to pass the entire list of credential IDs, so use it whenever the user is not authenticated to avoid revealing the number of passkeys for a given user."
    license: CC-BY-4.0
  - url: https://developer.mozilla.org/en-US/docs/Web/API/PublicKeyCredential/signalUnknownCredential_static
    title: "PublicKeyCredential: signalUnknownCredential() static method"
    publisher: MDN contributors (Mozilla)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This feature is not Baseline because it does not work in some of the most widely-used browsers."
    license: CC-BY-SA-2.5
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When a passkey sign-in fails because the server no longer knows the credential, call `PublicKeyCredential.signalUnknownCredential()` so the passkey provider can drop it. After each sign-in and when a user deletes a passkey, call `signalAllAcceptedCredentials()` with every valid credential ID for that user; after a username or display name change, call `signalCurrentUserDetails()`. While the user is not signed in, use only the first method, because the full list reveals how many passkeys an account has. Feature-detect each method.

## Decision questions

- Can the user delete a passkey, or change their username or display name, on the server? Without a signal, the password manager keeps offering a deleted passkey, and every sign-in attempt with it fails. After a rename, it keeps showing the old name.
- Does the sign-in endpoint tell the browser that the credential was not found (for example with a 404), as distinct from other failures? `signalUnknownCredential()` needs that distinction and the credential ID that came back from `navigator.credentials.get()`.
- Is the user signed in at the moment of the call? Only then send the full credential list or the user details; before sign-in, send only the single unknown credential ID.
- Does the browser expose the method? The API is not Baseline, so check that each static method exists before calling it, and fall back to asking the user to remove the passkey from their password manager by hand.

## Misuse and limits

- Do not pass an incomplete or empty list to `signalAllAcceptedCredentials()`: the provider hides every passkey that is not on the list, so a bug or a failed database query can lock users out of passkey sign-in. Hidden passkeys can come back on a later call that includes their IDs, but not every provider supports that.
- A signal is a request, not a command. Each provider decides how to handle it; Chrome extension-based providers may ignore it, and Google Password Manager keeps a name the user edited there even if the relying party later sends a different one.
- The signals only clean up the client side. Deleting or renaming the credential on the server is still the source of truth, and authentication must not depend on whether a provider acted on a signal.
- Calling `signalUnknownCredential()` for a credential the server merely failed to verify for another reason (a network error, a bad signature) can remove a passkey that still works; call it only when the server has no record of the credential ID.
