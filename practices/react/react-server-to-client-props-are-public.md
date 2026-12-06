---
id: react-server-to-client-props-are-public
title: Pass only the Client Component fields you mean the browser to see
domain: react
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://react.dev/reference/rsc/use-client.md
    title: "'use client'"
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Prop values passed from a Server Component to Client Component must be serializable."
    license: unknown
  - url: https://react.dev/reference/react/experimental_taintObjectReference.md
    title: experimental_taintObjectReference
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "A Client Component should never accept objects that carry sensitive data. Ideally, the data fetching functions should not expose data that the current user should not have access to."
    license: unknown
  - url: https://react.dev/reference/react/experimental_taintUniqueValue.md
    title: experimental_taintUniqueValue
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This API is experimental and is not available in a stable version of React yet."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [react-server-functions-untrusted-input]
---

## Claim

Props a Server Component passes to a Client Component are serialized for the client boundary, so treat every field in them as readable in the browser. Pass only the values that Client Component needs. Do not hand over a whole record that carries secrets or private fields. React's experimental taint APIs can flag objects or unique secrets that must not cross that boundary; they are experimental and do not replace choosing what to pass.

## Decision questions

- Does a Server Component pass a database row, user record, or similar object into a Client Component as a prop? Pick only the fields that UI needs on the client and keep the rest on the server; the taint docs treat choosing those fields as the main control, and use tainting only as a backstop when a sensitive object is passed through unchanged.
- Would any field in that prop be harmful if a user read it in the browser? Then keep it on the server and pass a narrower value.
- Are you relying on `experimental_taintObjectReference` or `experimental_taintUniqueValue` as the only control? Those APIs are experimental, protect mainly against passing the tainted value unchanged, and the pages say not to rely on tainting alone for security.
- Is the sensitive value a Server Function argument or return value instead of a Server-to-Client prop? That path is covered by `react-server-functions-untrusted-input`.

## Misuse and limits

- Serialization rules on the `'use client'` page define which prop types may cross the boundary; they do not make every serializable value safe to show to the user.
- Cloning or deriving from a tainted object can produce an untainted value that still holds the secret; the taint pages warn that derived and cloned values are not automatically protected.
- Taint APIs are available only in React Server Components on experimental React builds, not in a stable release yet.
