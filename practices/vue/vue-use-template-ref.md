---
id: vue-use-template-ref
title: On Vue 3.5+, get template refs with useTemplateRef('key'), not a ref() named after the ref attribute
domain: vue
kind: version-dependent
strength: official
applies_to:
  vue: ">=3.5"
status: active
sources:
  - url: https://vuejs.org/guide/essentials/template-refs.md
    title: Template Refs
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "In versions before 3.5 where `useTemplateRef()` was not introduced, we need to declare a ref with a name that matches the template ref attribute's value"
    license: unknown
  - url: https://blog.vuejs.org/posts/vue-3-5
    title: Announcing Vue 3.5
    publisher: Evan You (The Vue Point)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Prior to 3.5, we recommended using plain refs with variable names matching static ref attributes. The old approach required the ref attributes to be analyzable by the compiler and thus was limited to static ref attributes."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

In the Composition API, Vue 3.5 and later document `useTemplateRef('key')` as the way to reach an element or child component marked `ref="key"` in the template. The variable can have any name, because the match is the string argument, and Vue's IDE tooling and `vue-tsc` infer its type from the matched element. Declaring `ref(null)` with the same name as the attribute is documented only for versions before 3.5.

## Decision questions

- Does the project depend on Vue 3.5 or later? `useTemplateRef()` does not exist in earlier versions, where the same-named `ref(null)` is still the documented way.
- Is the code in `<script setup>` or `setup()`? The Options API reaches the same element through `this.$refs` instead.
- Does the `ref` attribute change at runtime? The release post says `useTemplateRef()` matches by a runtime string, so it also works with dynamic ref bindings, which the old name-matching approach could not handle.
- Is the ref inside `v-for`? With `useTemplateRef()` the value becomes an array of elements, which also needs 3.5 or later.

## Misuse and limits

- The string passed to `useTemplateRef()` must equal the template's `ref` value exactly; renaming the attribute without the argument leaves the ref empty.
- The value is `null` until the component is mounted and again after the element is unmounted (for example by `v-if`); guard for it in watchers and do not read it during setup.
- An array filled from `v-for` does not keep the order of the source list.
- A child component that uses `<script setup>` exposes nothing through the ref unless it calls `defineExpose`; prefer props and emits over reaching into a child.
