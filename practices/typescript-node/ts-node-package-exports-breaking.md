---
id: ts-node-package-exports-breaking
title: Review a new Node.js exports map against the package entry points consumers already use
domain: typescript-node
kind: review-lens
strength: official
status: active
sources:
  - url: https://nodejs.org/api/packages.html
    title: "Modules: Packages | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "ensure that every previously supported entry point is exported."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When adding `exports` to an existing Node.js package, map the entry points consumers already rely on or treat their removal as a breaking change. An omitted package subpath now fails with `ERR_PACKAGE_PATH_NOT_EXPORTED`, including a direct package-name import of `package.json` if the map leaves it out.

## Decision questions

- Which root and subpath imports worked before? Check deep imports and package metadata access such as importing `package.json`. When consumers used both CommonJS `require` without a `.js` suffix and ESM `import` with `.js`, include both spellings in the map if those forms must keep working.
- Does an entry have multiple conditions? Node.js considers them in object order. Put the most specific applicable conditions first and `default` last.
- What module system do the package's `.js` files use? Set `type` explicitly, including `commonjs` for a CommonJS package.

## Misuse and limits

- `main` does not restore omitted exports on Node.js versions that support `exports`; the exports map takes precedence.
- The map controls package-name imports. It does not prevent consumers from loading a file by its absolute path.
