---
id: vue-reactive-props-destructure
title: On Vue 3.5+, destructure defineProps with JS defaults instead of withDefaults; pass destructured props as getters
domain: vue
kind: version-dependent
strength: official
applies_to:
  vue: ">=3.5"
status: active
sources:
  - url: https://vuejs.org/guide/components/props.md
    title: Props (Reactive Props Destructure)
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "In addition, you can use JavaScript's native default value syntax to declare default values for the props. This is particularly useful when using the type-based props declaration:"
    license: unknown
  - url: https://blog.vuejs.org/posts/vue-3-5
    title: Announcing Vue 3.5
    publisher: Evan You (The Vue Point)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Reactive Props Destructure has been stabilized in 3.5. With the feature now enabled by default, variables destructured from a defineProps call in <script setup> are now reactive."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In Vue 3.5 and later, props destructured from `defineProps` in `<script setup>` stay reactive, because the compiler rewrites each use into a `props.` access. Declare defaults with JavaScript default-value syntax in the destructuring pattern instead of `withDefaults`. To watch a destructured prop or hand it to a composable while keeping reactivity, pass a getter such as `() => foo`, not the bare variable.

## Decision questions

- Does the project run Vue 3.5 or later? In 3.4 and earlier, a destructured prop is a constant that never updates.
- Does the component use type-based `defineProps<...>()` together with `withDefaults`? That is the case the guide calls particularly useful for JavaScript default values.
- Is a destructured prop passed directly to `watch` or to a composable? Wrap it in a getter; the compiler flags `watch(foo)` because it receives a value, not a reactive source.
- Does the composable that receives the getter read it inside a computed or watcher, for example after normalizing it with `toValue()`? Otherwise changes are not tracked.
- Would the team find destructured props hard to tell apart from local variables? Vue's editor tooling offers opt-in inlay hints for them.

## Misuse and limits

- Do not tell agents or readers that destructuring props always loses reactivity; the loss happens only in Vue 3.4 and earlier.
- The rewrite to `props.x` applies only to code in the same `<script setup>` block. A destructured variable passed out to another function is just its current value unless wrapped in a getter.
- `withDefaults` and `props.x` access still work; this item is about the destructuring form being available, not about the older form being removed.
