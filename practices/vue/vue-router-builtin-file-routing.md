---
id: vue-router-builtin-file-routing
title: On Vue Router 5, use the built-in file-based routing from vue-router/vite instead of unplugin-vue-router
domain: vue
kind: version-dependent
strength: official
applies_to:
  vue-router: ">=5"
status: active
sources:
  - url: https://router.vuejs.org/guide/migration/v4-to-v5.md
    title: Migrating to Vue Router 5
    publisher: Vue Router team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If you were using unplugin-vue-router for file-based routing, migration is mostly import path changes."
    license: unknown
  - url: https://router.vuejs.org/file-based-routing.md
    title: Getting Started (file-based routing) | Vue Router
    publisher: Vue Router team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Vue Router includes a built-in file-based routing plugin."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Vue Router 5 ships the file-based routing and typed routes that used to live in `unplugin-vue-router`. On Router 5, do not install that package: import the Vite plugin from `vue-router/vite` (other bundlers use `vue-router/unplugin`), register it before the Vue plugin, and take generated routes from `vue-router/auto-routes`. Apps on Router 4 without file-based routing upgrade with no code changes. Data loaders live under `vue-router/experimental`.

## Decision questions

- Which major version of `vue-router` does the project resolve? This item applies only from 5 on; on Router 4, `unplugin-vue-router` is still the way to get file-based routing.
- Does `package.json` still list `unplugin-vue-router`? If so, remove it and rewrite every import from `unplugin-vue-router/...` to the matching `vue-router/...` path (plugin, utilities, types, data loaders).
- Is the router plugin listed before `Vue()` in the bundler config? The guide warns that Vue must come after it.
- Do `tsconfig.json` and any `env.d.ts` still reference `unplugin-vue-router/client` or `unplugin-vue-router/volar/...`? Replace the Volar plugins with `vue-router/volar/sfc-typed-router` and `vue-router/volar/sfc-route-blocks`, and drop the old client types reference.
- Where should the generated type file live? The migration guide suggests setting `dts` to `src/route-map.d.ts` so common setups pick it up; without that setting, the plugin writes `typed-router.d.ts`, which must be added to `tsconfig.json`.
- Does the code rely on data loaders? Treat them as experimental and expect their API to change.

## Misuse and limits

- Do not rewrite a working Router 4 app that has no file-based routing: the upgrade needs only the dependency bump. The one exception the guide names is the IIFE build, which no longer bundles `@vue/devtools-api`.
- Do not present data loaders as stable because they moved into the core package. `defineBasicLoader` and `DataLoaderPlugin` import from `vue-router/experimental`; the Pinia Colada loader (`defineColadaLoader`) imports from `vue-router/experimental/pinia-colada`.
- Routes changed at runtime by other plugins are not reflected in the generated types.
- The migration guide calls Router 5 a transition release and says Router 6 will be ESM-only and remove deprecated APIs, so recheck this item when 6 is released.
- Nuxt apps are out of scope for this domain.
