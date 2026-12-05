---
id: vue-no-v-if-with-v-for
title: Do not combine v-if and v-for on one element; filter with a computed list or move the condition
domain: vue
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://vuejs.org/style-guide/rules-essential.md
    title: "Priority A Rules: Essential"
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In these cases, replace `users` with a new computed property that returns your filtered list (e.g. `activeUsers`)."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Keep `v-if` and `v-for` on separate elements. Vue applies `v-if` before `v-for`, so a condition that refers to the loop variable runs before that variable exists, and the template throws an error. To show only some items, iterate over a computed value that already holds just those items. To hide the whole list, put the condition on the surrounding element instead.

## Decision questions

- Does the condition test each item, as in `v-if="user.isActive"`? Loop over a computed list of active users instead.
- Does the condition decide whether the list appears at all, as in `v-if="shouldShowUsers"`? Move it to the containing `ul` or `ol`.
- Is a per-item condition needed without adding a computed property? Put `v-for` on a `<template>` wrapper and `v-if` on the element inside it.

## Misuse and limits

- The style guide puts this rule in its "Essential" priority, whose rules are meant to prevent errors. Treat a departure from it as something to justify, not a matter of taste.
