---
id: vue-ref-over-reactive
title: Declare Vue state with ref() by default; values copied out of a reactive() object, or a replaced one, stop being tracked
domain: vue
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://vuejs.org/guide/essentials/reactivity-fundamentals.md
    title: Reactivity Fundamentals
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Due to these limitations, we recommend using `ref()` as the primary API for declaring reactive state."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Declare reactive state with `ref()` by default. Vue tracks a `reactive()` object through property access on that one proxy. Copying a primitive property out, whether by destructuring or by handing it to a function as an argument, yields a plain value cut off from later changes. Assigning a new `reactive()` object to the same variable breaks the reactivity connection to the first one. A ref avoids both, since it can be passed around and its `.value` replaced while staying tracked.

## Decision questions

- Does the code write `let { count } = state` or `fn(state.count)` and expect the result to follow later changes? Keep reading through `state`, pass the whole object, or hold the value in a `ref()`.
- Is a `reactive()` variable ever reassigned, for example to reset a form or load fresh data? Use a `ref()` and set `.value`, or change the existing object's properties in place.
- Is the state a single primitive value rather than an object? `reactive()` cannot wrap it at all; use `ref()`.

## Misuse and limits

- The rule concerns `reactive()` objects. Destructuring props declared with `defineProps` is a separate case, covered by `vue-reactive-props-destructure`.
- Destructuring loses reactivity for primitive properties; a nested object pulled out of a `reactive()` object is itself still a reactive proxy.
