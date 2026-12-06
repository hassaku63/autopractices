---
id: fe-aria-role-is-a-promise
title: An ARIA role promises a widget's behavior; do not add one without building that behavior
domain: frontend
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.w3.org/WAI/ARIA/apg/practices/read-me-first/
    title: Read Me First
    publisher: W3C Web Accessibility Initiative (WAI)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Unlike HTML input elements, ARIA roles do not cause browsers to provide keyboard behaviors or styling."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Writing `role="button"` on a `div` tells screen reader users they can operate it like a button, but the browser supplies none of that: no keyboard handling, no styling. The author has to write the expected keyboard interaction in JavaScript. A role that announces a control which then does not work misleads users more than no role at all.

## Decision questions

- Does an element get a role such as `button` or `menuitem`? Check that it also responds to the keyboard as the ARIA Authoring Practices Guide (APG) defines for that role.
- Is a role going on a generic element where an HTML input element would serve? Using the element spares you from writing the keyboard handling yourself.
- Does a role or `aria-label` replace what the element already conveys, such as a list, table, or link text? Confirm that hiding the original meaning is intended.

## Misuse and limits

- The guide's examples also show that a role can override an element's own semantics, so a `ul` given `role="navigation"` is no longer perceived as a list.
- Code from the guide shows correct ARIA 1.2, not fixes for browsers or screen readers that implement it incompletely; check how it behaves with real assistive technology before production.
