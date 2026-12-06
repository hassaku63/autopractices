---
id: fe-vite-env-not-secret
title: Never put API keys or other secrets in Vite's client-exposed VITE_ environment variables
domain: frontend
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://vite.dev/guide/env-and-mode
    title: Env Variables and Modes
    publisher: VoidZero Inc. and Vite contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "VITE_* variables should not contain sensitive information such as API keys. The values of these variables are bundled into your source code at build time."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In a Vite app, a variable whose name starts with `VITE_`, or with whatever prefix `envPrefix` sets, ends up in the JavaScript sent to the browser. Its value is written into the build output, so anyone who loads the site can read it. Treat such variables as public configuration only. Secrets such as API keys belong in server-side code; for production, the Vite guide names a backend or a serverless or edge function.

## Decision questions

- Does a `VITE_` variable hold a key, token, password, or anything else that should stay private? Move it to code that runs on a server and call that from the client.
- Is a secret given the `VITE_` prefix only so that client code can read it? If client code needs to read the value, the value ships to the browser and cannot stay secret; keep it unprefixed and server-side.
- Has `envPrefix` been changed? Apply the same rule to the new prefix.

## Misuse and limits

- Leaving the prefix off keeps a value out of the bundle (the guide's database password example reads as `undefined` in client code), but it does not keep the file that holds the value out of the repository. The guide's own answer for local secrets is the `.env.*.local` files, with `*.local` listed in `.gitignore`.
- Env variables read through `import.meta.env` are strings, even when they look like numbers or booleans, so convert them before use; built-in constants such as `PROD` and `DEV` are already booleans.
