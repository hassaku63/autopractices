---
id: react-use-effect-event
title: On React 19.2+, move event-like logic out of Effects with useEffectEvent instead of disabling exhaustive-deps
domain: react
kind: version-dependent
strength: official
applies_to:
  react: ">=19.2"
status: draft
sources:
  - url: https://react.dev/reference/react/useEffectEvent.md
    title: useEffectEvent
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Do not use `useEffectEvent` to avoid specifying dependencies in your Effect's dependency array. This hides bugs and makes your code harder to understand. Only use it for logic that is genuinely an event fired from Effects."
    license: unknown
  - url: https://react.dev/blog/2025/10/01/react-19-2
    title: React 19.2
    publisher: The React Team
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "You should use useEffectEvent for functions that are conceptually “events” that happen to be fired from an Effect instead of a user event (that’s what makes it an “Effect Event”)."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

React 19.2 ships `useEffectEvent`. When code run by an Effect must read the latest props or state but should not make the Effect re-synchronize (for example, a notification shown after connecting), wrap that code in an Effect Event and keep the dependency array complete. Do not turn off `react-hooks/exhaustive-deps` or keep values in a ref by hand instead. Effect Events never belong in a dependency array and are not a tool for hiding dependencies.

## Decision questions

- Is the project on React 19.2 or later? The hook is part of the 19.2 release; older material calls it experimental.
- Should a change to this value re-run the Effect? If yes, it stays a dependency, and an Effect Event is the wrong tool.
- Is the logic really an "event" that the Effect fires, such as a timer tick, a listener callback, or a "connected" notification, rather than part of what the Effect synchronizes?
- Is the linter plugin up to date? The release post says to upgrade `eslint-plugin-react-hooks` so it stops proposing Effect Events as dependencies; the linter also enforces where they may be called.

## Misuse and limits

- Do not wrap an Effect's body in an Effect Event and pass `[]` just to silence the linter; the Effect then misses changes it should react to (the reference page shows a visit log that skips page changes).
- Do not list an Effect Event as a dependency. Its identity changes on every render on purpose, so the Effect would re-run every render.
- Call an Effect Event only from Effects or other Effect Events in the same component or Hook. Do not call it during render, from a click handler, or pass it to a child or another Hook; use a plain function or `useCallback` for those.
- Call `useEffectEvent` only at the top level of a component or custom Hook, like any Hook.
