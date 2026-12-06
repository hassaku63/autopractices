---
id: vue-computed-not-watcher-for-derived-state
title: Put Vue values derived from reactive state in computed(), not in a watcher-filled ref
domain: vue
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://vuejs.org/guide/essentials/computed.md
    title: Computed Properties
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Think of a computed property as declaratively describing how to derive a value based on other values - its only responsibility should be computing and returning that value."
    license: unknown
  - url: https://vuejs.org/guide/essentials/watchers.md
    title: Watchers
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Computed properties allow us to declaratively compute derived values. However, there are cases where we need to perform \"side effects\" in reaction to state changes - for example, mutating the DOM, or changing another piece of state based on the result of an async operation."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [vue-ref-over-reactive]
---

## Claim

In Vue, a value derived from other reactive state belongs in `computed()`, not in a separate `ref` filled by a `watch` or `watchEffect`. Computed getters declare how to derive a value; watchers exist for side effects in reaction to state changes, such as DOM work or async results that update other state.

## Decision questions

- Can this value be calculated from props or other reactive state already on hand? Prefer `computed()` so Vue tracks the dependencies and refreshes the result when they change.
- Does the reaction need async work, DOM mutation, or writing into another piece of state? That is a watcher (or an event handler), not a computed getter.
- Is the getter free of side effects? Computed getters must only compute and return; do not mutate other state, fetch, or touch the DOM inside them.
- Do you need to assign into the derived value from the template or from code? Prefer updating the source state. Writable computed exists for rare two-way cases, with an explicit setter that writes back to the sources.

## Misuse and limits

- Syncing a second `ref` from a watcher creates two places that hold the same idea; `computed` keeps a single derived view of the sources.
- Do not replace a watcher that must run async or talk to the outside world with a computed getter; the watchers page is for those side effects.
- Computed values are cached from their reactive dependencies. A getter that reads only non-reactive inputs, such as `Date.now()`, will not refresh the way a method call would.
- Treating a computed return value as mutable local state is wrong; change the sources and let a new snapshot be computed.
