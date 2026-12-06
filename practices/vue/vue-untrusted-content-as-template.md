---
id: vue-untrusted-content-as-template
title: Never let user content become a Vue template, including by mounting Vue over server-rendered user content
domain: vue
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://vuejs.org/guide/best-practices/security.md
    title: Security
    publisher: Vue.js
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The best practice is to **never mount Vue on nodes that may contain server-rendered and user-provided content**."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Do not build a Vue template from anything a user supplied, and do not mount Vue onto a page region whose server-rendered HTML can include user input. Vue compiles templates into JavaScript and runs their expressions, so text that is inert as HTML can run code, on the server too when rendering happens there. Vue's automatic escaping protects only text interpolation and attribute bindings; `v-html` and user-supplied URLs need their own safeguards.

## Decision questions

- Does any string that reaches `template:` or a mounted container come from a user, a database, or another service you do not control?
- Is Vue being added to an existing server-rendered page, for example in a legacy app? Mount it only on an element whose contents you fully control.
- Is user HTML rendered with `v-html` or `innerHTML`? Only isolation makes it fully safe: render it inside a sandboxed iframe, or where its author is the sole reader. Anything short of that is a risk the team has to weigh against the feature.
- Is a user-supplied URL bound to `href`? Sanitize it on the backend before it is saved, so web, mobile, and any other API client receive the sanitized value. Needing to sanitize it in the browser means the app already has a security issue.

## Misuse and limits

- Sanitizing a URL keeps out `javascript:` links but says nothing about where the link goes.
- User-controlled styles still allow clickjacking. Either isolate arbitrary CSS in a sandboxed iframe, or bind styles as an object and accept user values only for properties judged harmless.
- Event-handler attributes such as `onclick` take JavaScript as a string; keep user-supplied values out of them.
- Template injection through the two routes in the Claim, untrusted templates and mounting over server-rendered user content, is not something Vue counts as its own vulnerability: it has no way to know where template content came from, so preventing it is the application's job.
