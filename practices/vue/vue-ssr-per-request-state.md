---
id: vue-ssr-per-request-state
title: In Vue SSR, create the app and its stores per request instead of sharing module-level state
domain: vue
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://vuejs.org/guide/scaling-up/ssr.md
    title: Server-Side Rendering (SSR)
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If we mutate the shared singleton state with data specific to one user, it can be accidentally leaked to a request from another user."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In a server-rendered Vue app, keep user- or request-specific data out of state created at a module's top level, such as an exported `reactive()` store. A server usually initializes modules once at startup and reuses them across requests, so such state is shared, and one user's data can surface in another user's page. Build a fresh app, router, and stores inside a function called for each request, and pass that request's state down with app-level `provide`.

## Decision questions

- Is any reactive state, store, or cache declared at the root of a module that the server also imports?
- Is server rendering being added to an app that so far ran only in the browser? There, each page load gave every visitor new module instances; on the server that no longer holds, so a store kept at module root has to move.
- Do components import the store directly? Inject it instead, after the per-request app has provided it.
- Does the project use Pinia? It is built for this setup; follow its SSR guide.

## Misuse and limits

- Reloading every module on each request would also avoid the problem, but the SSR guide warns that it would significantly affect server performance.
- The leak needs requests from different users to be handled by the same server instance, so a test with one user does not reveal it.
