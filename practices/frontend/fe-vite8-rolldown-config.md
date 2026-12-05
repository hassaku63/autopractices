---
id: fe-vite8-rolldown-config
title: In Vite 8+, configure build.rolldownOptions and oxc instead of rollupOptions and esbuild options
domain: frontend
kind: version-dependent
strength: official
applies_to:
  vite: ">=8.0"
status: active
sources:
  - url: https://vite.dev/guide/migration.md
    title: Migration from v7
    publisher: VoidZero Inc. and Vite contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The object form `output.manualChunks` option is not supported anymore. The function form `output.manualChunks` is deprecated."
    license: unknown
  - url: https://vite.dev/blog/announcing-vite8
    title: Vite 8.0 is out!
    publisher: VoidZero Inc. and Vite contributors
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "We built a compatibility layer that auto-converts existing esbuild and rollupOptions configuration to their Rolldown and Oxc equivalents, so many projects will work without any config changes."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

Vite 8 bundles with Rolldown and uses Oxc to transform and minify JavaScript, in place of Rollup and esbuild. New config should use `build.rolldownOptions`, `worker.rolldownOptions`, `oxc`, and `optimizeDeps.rolldownOptions`. The older Rollup- and esbuild-named options are still translated by a compatibility layer, but they are deprecated and scheduled for removal. An object passed as `output.manualChunks` is no longer accepted.

## Decision questions

- Does the project depend on Vite 8 or later? On Vite 7 and earlier, `build.rollupOptions` and `esbuild` remain the current names.
- Does the config pass an object to `output.manualChunks`? That form no longer works; rewrite it with Rolldown's `codeSplitting` option. The function form still runs but is deprecated too.
- Does the config set `build.minify: 'esbuild'` or `build.cssMinify: 'esbuild'`, or does a plugin call `transformWithEsbuild`? Vite no longer ships esbuild as a direct dependency, so add `esbuild` to `devDependencies`, or move to the defaults (Oxc Minifier, Lightning CSS) and to `transformWithOxc`.
- Were `esbuild.minify*` or `esbuild.drop` settings used to tune minification? Their counterparts now live under `build.rolldownOptions.output.minify`.
- Does the config use `build.rollupOptions.watch.chokidar`? It was removed; the replacement is `build.rolldownOptions.watch.watcher`.

## Misuse and limits

- Do not treat "the build still passes" as proof the config is current: the compatibility layer hides deprecated names until they are removed. Check the resolved values in a `configResolved` hook if unsure.
- Not every esbuild setting has an Oxc counterpart. `esbuild.supported` is unsupported, `esbuild.banner` and `esbuild.footer` need a small transform plugin, and Oxc does not yet lower native decorators (Babel or SWC can do that for now).
- `build.commonjsOptions` is now a no-op; removing it is cleanup, not a behavior change. The new CommonJS default-import handling is a separate breaking change covered by the migration guide.
- This item covers configuration names. Output differences between the esbuild and Oxc minifiers, and Rollup features Rolldown lacks (such as `system` and `amd` output formats), are out of scope.
