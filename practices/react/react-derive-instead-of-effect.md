---
id: react-derive-instead-of-effect
title: Compute derived values during render instead of syncing state in an Effect
domain: react
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://react.dev/learn/you-might-not-need-an-effect.md
    title: You Might Not Need an Effect
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "To avoid the unnecessary render passes, transform all the data at the top level of your components."
    license: unknown
  - url: https://react.dev/reference/eslint-plugin-react-hooks/lints/set-state-in-effect.md
    title: set-state-in-effect
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Validates against calling setState synchronously in an effect, which can lead to re-renders that degrade performance."
    license: unknown
  - url: https://react.dev/reference/eslint-plugin-react-hooks.md
    title: eslint-plugin-react-hooks
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "These rules are included in the `recommended` preset in `eslint-plugin-react-hooks`:"
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
enforced_by: [eslint-plugin-react-hooks:set-state-in-effect]
related: [react-use-effect-event]
---

## Claim

Do not write an Effect whose job is to set state from other props or state. A value that can be computed from them belongs in a plain variable computed during render. To clear a component's state when a prop changes, give the component that prop as its `key`. Instead of Effects that set state only to trigger further Effects, do the follow-up updates in the event handler that started them. Effects exist to synchronize with systems outside React.

## Decision questions

- Can this value be computed from current props or state? Then remove the state variable and its Effect, and compute it in the component body.
- Is the Effect clearing state because an identifying prop such as a user ID changed? Split out an inner component and pass that prop as its `key`, so React treats each value as a different component and resets all state below it.
- Does one Effect set state that another Effect watches in order to set more state? Move that whole sequence into the event handler that kicked it off, and turn values that follow from state into plain variables.
- Does the Effect talk to something outside React, such as a non-React widget or a network request? That is what Effects are for. Even then, avoid setting state synchronously at its start, such as a loading flag: the `set-state-in-effect` lint rule flags that too.

## Misuse and limits

- Syncing through an Effect makes the component render once with an outdated value and then again; a chain of such Effects re-renders the tree after each link. Dropping the extra state also leaves fewer variables that can disagree.
- The lint does allow setting state in an Effect from a value read off a ref, as in its example that measures an element in `useLayoutEffect`.
- `set-state-in-effect` is listed in the `recommended` preset on the plugin's overview page, and that page is marked as documentation for a release candidate. Check that the installed plugin version includes the rule before relying on the lint.
