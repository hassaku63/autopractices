---
id: ts-node-native-type-stripping
title: Run TypeScript with Node's built-in type stripping, writing only erasable syntax, instead of adding a loader
domain: typescript-node
kind: version-dependent
strength: official
applies_to:
  node: ">=22.18"
status: active
sources:
  - url: https://nodejs.org/api/typescript.html
    title: "Modules: TypeScript | Node.js v26.14.0 Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "By default Node.js will execute TypeScript files that contain only erasable TypeScript syntax. Node.js will replace TypeScript syntax with whitespace, and no type checking is performed."
    license: unknown
  - url: https://nodejs.org/en/about/previous-releases
    title: Node.js — Node.js Releases
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Production applications should only use Active LTS or Maintenance LTS releases."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

On Node.js 22.18 and later, plain `node file.ts` runs TypeScript by blanking out the type annotations; it checks no types and reads no tsconfig.json. Write only erasable syntax: no enums, namespaces holding values, parameter properties, or import aliases; mark type-only imports with `type`; spell out the `.ts` extension in import paths. Use the tsconfig settings Node recommends (`erasableSyntaxOnly`, `verbatimModuleSyntax`, `rewriteRelativeImportExtensions`) and run `tsc` separately for type errors.

## Decision questions

- Is every runtime on a supported LTS line (22, 24, or 26 in the release table) at a version where type stripping is on by default (22.18 or 23.6 onward)?
- Does the code need syntax that generates JavaScript, such as enums, namespaces with runtime values, parameter properties, import aliases, or decorators? Node rejects these; if they must stay, the documentation points to a third-party package such as tsx for full TypeScript support.
- Does the project depend on tsconfig features such as `paths` aliases or compiling down to older JavaScript? Node ignores tsconfig, so these stop working; for path aliases, subpath imports (which must begin with `#`) are the closest built-in replacement.
- Is the code only executed (scripts, build tooling) or also published? For execute-only code, `noEmit` in tsconfig fits; published code still needs emitted `.js`.
- Which module system should each file use? A `.ts` file follows the nearest package.json `type` field like a `.js` file, `.mts` is always ESM, `.cts` is always CommonJS, and Node never converts between them.

## Misuse and limits

- A `.ts` file that runs under `node` may still have type errors; keep a `tsc` run in CI, since the runtime does no checking.
- TypeScript 5.8 or newer is the version Node recommends for the suggested settings.
- An import of a type without the `type` keyword is treated as a value import and fails at runtime; `verbatimModuleSyntax` makes the compiler enforce the same rule.
- Do not publish packages that ship `.ts` sources for consumers to strip: Node will not process TypeScript inside `node_modules`. `--experimental-strip-private-modules` lifts this only for packages marked `"private": true`, such as monorepo workspaces, and only for local development.
- `--experimental-transform-types` was removed in Node 26.0.0, so there is no built-in switch that makes enums or parameter properties run.
- `.tsx` files are not supported, and TypeScript syntax does not work in the REPL, with `--check`, or in inspect.
- The built-in parser needs WebAssembly; where it is unavailable, parsing fails with `ERR_WEBASSEMBLY_NOT_SUPPORTED` and there is no fallback. `--no-strip-types` turns the feature off.
