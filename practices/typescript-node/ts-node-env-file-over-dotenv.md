---
id: ts-node-env-file-over-dotenv
title: Use Node.js built-in .env loading when the supported LTS versions have stabilized it
domain: typescript-node
kind: version-dependent
strength: official
applies_to:
  node: ">=24.10"
status: active
sources:
  - url: https://nodejs.org/api/cli.html
    title: "Command-line API | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If the same variable is defined in the environment and in the file, the value from the environment takes precedence."
    license: unknown
  - url: https://nodejs.org/api/process.html
    title: "Process | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This API is no longer experimental."
    license: unknown
  - url: https://nodejs.org/api/environment_variables.html
    title: "Environment Variables | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Node.js defines its own specification described below."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

To load plain `key=value` pairs from a `.env` file into `process.env` with Node's built-in loader, use `node --env-file` or `process.loadEnvFile()` without adding a runtime dependency. Variable expansion, multiline values, or other dotenv-package features belong with that package or another parser. On the supported LTS lines, the CLI flags and loader are stable from Node.js 22.21 on the 22 line and 24.10 on the 24 line. An existing environment variable wins over the file.

## Decision questions

- Is the file required to start? Use `--env-file` so a missing file fails at launch. Use `--env-file-if-exists` for an optional local file.
- Does a setting come from multiple files? Later CLI files override earlier files. An existing environment value still takes precedence.

## Misuse and limits

- A script launched with `node --run` does not receive settings loaded by its parent's `--env-file`. Check the invocation of the command that actually consumes them.
- `NODE_OPTIONS` from the CLI env file can configure Node.js at startup. Calling `process.loadEnvFile()` from a running process cannot apply those options.
- Node.js specifies its own `.env` syntax in the Environment Variables documentation. Before migrating from another parser, check whether your files rely on that other parser's features (for example expansion or multiline values) that Node's loader does not define.
