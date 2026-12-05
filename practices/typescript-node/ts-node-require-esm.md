---
id: ts-node-require-esm
title: Load ESM-only packages from CommonJS with require() on Node.js 22.12+ instead of dynamic import() workarounds
domain: typescript-node
kind: version-dependent
strength: official
applies_to:
  node: ">=22.12"
status: active
sources:
  - url: https://nodejs.org/api/modules.html
    title: "Modules: CommonJS modules | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This feature is no longer behind the --experimental-require-module CLI flag."
    license: unknown
  - url: https://nodejs.org/en/about/previous-releases
    title: Node.js Releases
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Production applications should only use Active LTS or Maintenance LTS releases."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

On Node.js 22.12 and later (and 20.19 and later on the 20 line), CommonJS code can load a synchronous ES module with plain `require()`, without a flag; since v25.4 the feature is no longer experimental. Use it to consume an ESM-only package instead of converting the project to ESM or wrapping `import()` in async code. The result is the module namespace object, so a default export sits in `.default` unless the module exports a `"module.exports"` value.

## Decision questions

- Which Node.js versions must the code run on? The releases page lists Node.js 20 as end of life and 22, 24, and 26 as LTS, and it says production should use only Active LTS or Maintenance LTS releases.
- Does the package, or any module it imports, use top-level await? If so, `require()` throws `ERR_REQUIRE_ASYNC_MODULE`, and the documentation says to load it with `import()` instead.
- Will Node.js treat the file as an ES module? It must have a `.mjs` extension, or be a `.js` file whose nearest `package.json` has `"type": "module"`, or be a `.js` file with ES module syntax whose nearest `package.json` does not say `"type": "commonjs"`.
- Does the calling code use the default export? Read it from `.default`, as with `import()`, unless the module exports a value under the string name `"module.exports"`.

## Misuse and limits

- Modules with top-level await anywhere in their graph cannot be loaded this way; `--experimental-print-required-tla` prints where those awaits are.
- Do not depend on the `__esModule` property in hand-written CommonJS: the documentation reserves it for tools that convert ES modules into CommonJS and marks it experimental.
- The documentation's history lists `"module.exports"` interop support for v23.0.0 and v22.12.0 only, not for v20.19.0, so do not rely on it on the 20 line.
- If loading ES modules with `require()` breaks something, `--no-require-module` turns it off; `--trace-require-module` shows where it is used, and `process.features.require_module` tells code whether it is available.
