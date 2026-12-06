---
id: react-server-functions-untrusted-input
title: Validate the arguments and authorize the caller in every Server Function
domain: react
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://react.dev/reference/rsc/use-server.md
    title: "'use server'"
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Arguments to Server Functions are fully client-controlled."
    license: unknown
  - url: https://react.dev/reference/rsc/server-functions.md
    title: Server Functions
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Server Functions allow Client Components to call async functions executed on the server."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

A function marked `'use server'` runs on the server, but client code reaches it through a network request whose arguments the client chooses. Nothing about an argument's shape or content can be assumed: check it before use, and escape it wherever it ends up in output. Each Server Function also needs its own authorization step confirming that the current user has the right to do what the call asks; the page or form that calls it may not have checked.

## Decision questions

- Does this Server Function change data? Then it needs its own check that the current user is allowed to make that change.
- Is any argument used as an ID, a query value, or markup without being validated first?
- Is the function exported from a file with `'use server'` at the top? Every export of such a file becomes a Server Function that client code can import and call.
- Does the function return data the caller should not see? Whatever it returns ends up in the client.

## Misuse and limits

- Calling a Server Function like a local function is a convenience. React turns each client call into a request to a server endpoint, and that request can be made from anywhere in client code, not only from the form or button in your component.
- React mentions taint APIs for keeping specific sensitive values or objects from reaching the client. They are experimental and do not replace validating arguments or checking authorization.
