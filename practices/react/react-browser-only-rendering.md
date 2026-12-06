---
id: react-browser-only-rendering
title: On React DOM 19.3+, opt a component out of server rendering with use(browser())
domain: react
kind: version-dependent
strength: official
applies_to:
  react-dom: ">=19.3"
status: active
sources:
  - url: https://react.dev/reference/react-dom/browser
    title: browser
    publisher: React team (react.dev)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "use(browser()) must be inside a <Suspense> boundary during server rendering. Without one, the server render fails."
    license: unknown
  - url: https://react.dev/blog/2026/09/09/react-19-3
    title: React 19.3
    publisher: React team (react.dev)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This will trigger Suspense on the server, but not in the client. During server-side rendering, the nearest Suspense boundary’s fallback will show in the HTML. Once the component is hydrated on the client, use(browser()) does not suspend, allowing the component to continue rendering as normal."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

From React DOM 19.3, a Client Component that cannot produce useful HTML on the server should call `use(browser())` (imported from `react-dom`). On the server this suspends, so the closest `<Suspense>` fallback goes into the HTML; in the browser the call returns undefined and rendering carries on. The React docs offer it in place of a mounted flag set by an Effect, `typeof window` branches, or framework switches that turn off server rendering.

## Decision questions

- Is the project on `react-dom` 19.3 or later, and does it render on the server at all? Without server rendering there is nothing to opt out of.
- Is there a `<Suspense>` boundary above the component, with a fallback that is acceptable as the initial HTML? Without a boundary the server render fails instead of falling back.
- Is the file a Client Component? In a framework that defaults to Server Components, add `'use client'` or move the call into a child Client Component.
- Does the component only sometimes need the browser (for example, when no default value or initial data is passed)? `use` may be called conditionally or after an early return, so the opt-out can be limited to that case.
- Should browser-only bailouts be monitored? Pass `onBrowserBailout` to the server renderer; these bailouts do not reach `onError` or `onRecoverableError`. An optional reason string or function passed to `browser` becomes the reported error's cause.

## Misuse and limits

- Calling `browser()` without passing its result to `use`, or throwing that result, does nothing useful; only `use(browser())` marks the component.
- Do not reach for it when the component can render matching HTML on the server. The release post frames browser-only rendering as a rare case, because users see the fallback instead of content until the client renders.
- It does not apply to Server Components and does not remove the need for a Suspense boundary.
- Older React versions do not export `browser`; code that must support them still needs another approach.
- The value `browser()` returns can also be passed as the reason when aborting a server render, which leaves pending boundaries for the browser to finish. That is a separate use from opting a single component out.
