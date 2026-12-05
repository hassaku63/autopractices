---
id: ts-tsconfig-ts7-removed-options
title: Remove baseUrl, node10 or classic resolution, target es5, and AMD/UMD module from tsconfig before TypeScript 7
domain: typescript-node
kind: version-dependent
strength: official
applies_to:
  typescript: ">=7.0"
status: active
sources:
  - url: https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/
    title: Announcing TypeScript 7.0
    publisher: Daniel Rosenwasser, TypeScript team (Microsoft)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "With that said, TypeScript 7.0 adopts 6.0’s new defaults, and provides hard errors in the face of any flags and constructs deprecated in TypeScript 6.0."
    license: unknown
  - url: https://devblogs.microsoft.com/typescript/announcing-typescript-6-0/
    title: Announcing TypeScript 6.0
    publisher: Daniel Rosenwasser, TypeScript team (Microsoft)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: 'For TypeScript 6.0, these deprecations can be ignored by setting "ignoreDeprecations": "6.0" in your tsconfig; however, note that TypeScript 7.0 will not support any of these deprecated options.'
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

TypeScript 7.0 turns the options deprecated in 6.0 into errors, and `ignoreDeprecations` cannot silence them there. Remove `target: es5`, `baseUrl`, `moduleResolution` `node10`/`classic`, and `module` `amd`/`umd`/`systemjs`/`none`. Use `nodenext` or `bundler` resolution, and move the `baseUrl` prefix into each `paths` entry. It also keeps 6.0's defaults: `strict` is on, `types` is `[]`, and `rootDir` is the tsconfig directory, so list global type packages and set `rootDir` when sources sit deeper.

## Decision questions

- Which TypeScript version builds this project? Under 6.0 these options only produce deprecation errors that `"ignoreDeprecations": "6.0"` can silence; under 7.0 they are hard errors.
- Is `baseUrl` used only as a prefix for `paths`? Remove it and write the prefix into each value, for example `"@app/*": ["./src/app/*"]`. If bare imports relied on `baseUrl` as a lookup root, add a catch-all `"*": ["./src/*"]` mapping instead; the TypeScript team calls that case extremely rare. Its experimental `ts5to6` tool can adjust `baseUrl` and `rootDir` automatically.
- Does the code run directly on Node.js, or through a bundler or Bun? Choose `moduleResolution: nodenext` for the first and `bundler` for the second.
- Does the project emit AMD, UMD, SystemJS, or `module: none`? Move to an ECMAScript module target such as `esnext` or `preserve` with a bundler or browser-based module resolution, or use a different compiler.
- Is ES5 output still needed? The lowest TypeScript target is now ES2015, so compile or post-process with an external compiler. Drop `downlevelIteration` too: it only affected ES5 emit, and setting it at all is now an error.
- After the upgrade, do many errors report missing names such as `process`, `fs`, or `describe`, or unresolved built-in modules? Add the needed packages to `types`, for example `["node", "jest"]`. `["*"]` restores the old behavior, but the TypeScript team recommends an explicit list for build performance and predictability.
- Does output land in `dist/src/index.js` instead of `dist/index.js`? Set `rootDir` to the source directory, such as `./src`.
- Did the project rely on `strict` being off by default? Set `"strict": false` explicitly.

## Misuse and limits

- Do not treat `ignoreDeprecations` as the fix: it works only in 6.0, and 7.0 does not support the deprecated options.
- The TypeScript team states that code compiling cleanly under 6.0, with `stableTypeOrdering` on and no `ignoreDeprecations` set, should compile identically under 7.0, and it encourages adopting 6.0 first to ease the move.
- If the tsconfig includes files outside its own directory, `rootDir` must point to a directory that covers them, such as `../src`.
- This item covers the tsconfig options most often written by habit. 7.0 also rejects other 6.0 deprecations: `esModuleInterop` or `allowSyntheticDefaultImports` set to `false`, `alwaysStrict: false`, the `module` keyword for namespaces, `asserts` on imports, and file paths on the command line when a `tsconfig.json` is present unless `--ignoreConfig` is passed.
- 7.0 ships without a programmatic API, so tools such as typescript-eslint, and Vue, MDX, Astro, and Svelte workflows, still rely on 6.0. The `@typescript/typescript6` package, which provides a `tsc6` executable, lets the two versions be installed side by side.
