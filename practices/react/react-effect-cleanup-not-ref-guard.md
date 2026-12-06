---
id: react-effect-cleanup-not-ref-guard
title: Undo an Effect's setup in its cleanup; do not stop the double run with a ref guard
domain: react
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://react.dev/learn/synchronizing-with-effects.md
    title: Synchronizing with Effects
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Remounting components only happens in development to help you find Effects that need cleanup."
    license: unknown
  - url: https://react.dev/learn/you-might-not-need-an-effect.md
    title: You Might Not Need an Effect
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This ensures that when your Effect fetches data, all responses except the last requested one will be ignored."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When an Effect sets something up, return a cleanup that reverses it: disconnect a connection, remove a listener, and for a fetch, flip a flag so that a late, outdated response is dropped instead of replacing a newer one. In development under Strict Mode, React mounts each component a second time to expose Effects without cleanup. Do not suppress that second run with a ref that lets the Effect run only once; write the cleanup instead.

## Decision questions

- What does this Effect start: a connection, a subscription, an animation, a request? Whatever it is, the returned function is where it ends.
- If the user leaves the screen and comes back, does the setup run again on top of an earlier one that was never undone? That is the bug the development remount is showing.
- Would anything look different to the user if the Effect were set up, torn down, and set up again in quick succession? If so, the cleanup is incomplete.
- Can an older request finish after a newer one, for example while the user types a search query? Have the cleanup mark the older request's result as one to ignore.

## Misuse and limits

- A ref guard only silences the development symptom. Each time the component leaves the screen, its connection stays open, and each return opens another one.
- Some Effects need no cleanup: running them twice with the same input changes nothing, such as setting a map widget's zoom level.
- An `AbortController` may be added to cancel requests nobody needs any more, but it does not replace the flag. Any asynchronous work after the fetch can still try to set state, so check the flag right before that update.
- The development remount comes from Strict Mode. React advises against disabling it to make the double run go away, since that remount is what reveals missing cleanups. In production there is no remount, so a fetch Effect sends its request once.
