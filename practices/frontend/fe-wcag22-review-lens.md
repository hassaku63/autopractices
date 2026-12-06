---
id: fe-wcag22-review-lens
title: Review UI against the criteria WCAG 2.2 added, not only a 2.1 checklist
domain: frontend
kind: review-lens
strength: official
status: active
sources:
  - url: https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/
    title: What's New in WCAG 2.2
    publisher: W3C Web Accessibility Initiative (WAI)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The 2.0 and 2.1 success criteria are essentially the same in 2.2, with one exception: 4.1.1 Parsing is obsolete and removed from WCAG 2.2."
    license: unknown
  - url: https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
    title: "Understanding Success Criterion 2.5.8: Target Size (Minimum)"
    publisher: W3C Accessibility Guidelines Working Group (AG WG)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The requirement is for targets to be at least 24 by 24 CSS pixels in size. There are five exceptions:"
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

A WCAG 2.1 checklist misses the criteria 2.2 added, including four at level AA. Check that keyboard focus never lands on a component that sticky or overlay content hides completely (2.4.11); anything done by dragging also works with single clicks or taps (2.5.7); pointer targets are at least 24 by 24 CSS pixels or spaced so they qualify (2.5.8); and login avoids memory or puzzle tests unless an alternative or aid exists (3.3.8). Stop citing 4.1.1 Parsing; 2.2 removed it.

## Decision questions

- Which version does the audit, contract, or policy name? If it says 2.1, the 2.2 criteria are good practice but not the stated target; say which one you are reviewing against.
- Do sticky headers, footers, cookie bars, or chat widgets stay on screen while the user tabs? Tab through the page and confirm each focused control shows at least partly.
- Does any feature work only by dragging: sortable lists, sliders, map panning, file drop zones, kanban boards? Is there a click or tap path (buttons, arrows, a menu, a file picker) that does the same thing?
- Are icon buttons, close buttons, pagination links, or table row actions smaller than 24 by 24 CSS pixels? If so, does each one have enough empty space around it that a 24 pixel circle centered on it touches no other target or circle?
- Does sign-in block paste or password managers, force retyping a one-time code by hand, or require a puzzle CAPTCHA with no other route? Paste and autofill count as a Mechanism that helps the user complete the cognitive test; an email link or passkey is an Alternative that avoids the test.
- Does the same site place its help mechanism (contact details, chat, self-help link) in the same relative order on every page (3.2.6, level A)? Does a multi-step flow ask for something the user already entered instead of filling it in or offering it for selection (3.3.7, level A)?

## Misuse and limits

- The 2.2 criteria are minimums. A target smaller than 24 by 24 CSS pixels that passes 2.5.8 only through spacing is still harder to hit; the Understanding document encourages meeting the 24 by 24 size itself, and 44 by 44 pixels for important controls (2.5.5 Target Size (Enhanced)).
- 2.5.8 does not cover links inside running text, controls whose size the browser sets and the author left alone, or cases where a particular size or position is essential (map pins, dense charts) or legally required. Do not flag those as failures.
- The target size is measured in CSS pixels at the default zoom. Claiming users can zoom in does not satisfy it.
- 2.4.11 fails only when the focused component is entirely hidden by author content. Partial overlap passes AA; full visibility is the AAA criterion 2.4.12. Content the user opened, which they can dismiss without moving focus, does not count as hiding focus.
- Dragging may stay the only method when it is essential to the task, or when the browser provides the behavior and the author did not change it.
- 3.3.8 does not ban passwords. A password field passes when password managers and paste work; recognizing objects or content the user supplied is allowed at AA (not at AAA, 3.3.9).
