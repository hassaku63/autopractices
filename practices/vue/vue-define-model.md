---
id: vue-define-model
title: On Vue 3.4+, implement component v-model with defineModel() instead of a hand-wired prop and emit
domain: vue
kind: version-dependent
strength: official
applies_to:
  vue: ">=3.4"
status: active
sources:
  - url: https://vuejs.org/guide/components/v-model.md
    title: Component v-model
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Starting in Vue 3.4, the recommended approach to achieve this is using the [`defineModel()`](/api/sfc-script-setup#definemodel) macro:"
    license: unknown
  - url: https://vuejs.org/guide/components/props.md
    title: Props (One-Way Data Flow)
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This means you should **not** attempt to mutate a prop inside a child component."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

On Vue 3.4 and later, give a component `v-model` support by calling `defineModel()` rather than declaring a `modelValue` prop and emitting `update:modelValue` yourself. The macro generates that prop and event, and returns a ref: reading it gives the parent's bound value, and writing to it updates the parent. Never try to get two-way binding by assigning to a prop, because props only flow from parent to child.

## Decision questions

- Does a component declare `modelValue` and emit `update:modelValue` by hand, and does the project run Vue 3.4 or later? Replace both with one `defineModel()` call.
- Does the component wrap a native input? Bind the returned ref to the input's own `v-model`.
- Does the model prop need options such as `required` or a type? Pass them to `defineModel()`, which forwards them to the generated prop.
- Does the call set a `default`? If the parent binds a variable that is still undefined, the child shows the default while the parent keeps undefined, so the two drift apart. Give the parent's variable an initial value instead, or leave out the default.

## Misuse and limits

- The recommendation starts at Vue 3.4. For projects on older versions, the component v-model guide shows the component written with the prop and emit pair.
- The macro does not remove the prop and event; it writes them for you. The guide keeps the expanded form because it shows what actually happens.
