---
id: ts-node-import-meta-dirname
title: Use import.meta.dirname and import.meta.filename in file-backed Node.js ES modules
domain: typescript-node
kind: version-dependent
strength: official
applies_to:
  node: ">=24.0"
status: active
sources:
  - url: https://nodejs.org/api/esm.html
    title: "Modules: ECMAScript modules | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The directory name of the current module."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In file-backed ES modules, use `import.meta.dirname` and `import.meta.filename` instead of reconstructing paths from `import.meta.url`. Both properties are stable from Node.js 22.16 on the 22 line and 24.0 on the 24 line.

## Decision questions

- What is the minimum Node.js version consumers run? Keep the existing conversion if you require a stable API and still support an earlier release.
- Does the module need its path as a string, or just need to resolve a nearby resource? Node.js also shows using `new URL('./resource', import.meta.url)` directly.

## Misuse and limits

- These properties belong to file-backed ES modules. A module imported through another scheme such as `data:` does not receive them.
- `import.meta.filename` gives an absolute filename with symlinks resolved.
