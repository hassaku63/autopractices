---
id: fe-invoker-commands
title: Open and close dialogs and popovers with commandfor and command button attributes instead of click handlers
domain: frontend
kind: version-dependent
strength: official
applies_to:
  invoker-commands-api: "Baseline 2025 (newly available, December 2025)"
status: draft
sources:
  - url: https://developer.mozilla.org/en-US/docs/Web/API/Invoker_Commands_API
    title: Invoker Commands API
    publisher: MDN contributors (Mozilla)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Since December 2025, this feature works across the latest devices and browser versions. This feature might not work in older devices or browsers."
    license: unknown
  - url: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/popover
    title: popover HTML global attribute
    publisher: MDN contributors (Mozilla)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This feature is well established and works across many devices and browser versions."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

To open or close a `<dialog>` or popover from a `<button>`, set `commandfor` to the target's ID and `command` to an action such as `show-modal`, `close`, `toggle-popover`, or `hide-popover`, instead of writing a click handler. The button then works before any JavaScript has loaded. The Invoker Commands API has been Baseline only since December 2025, so check the browser target; for popovers alone, `popovertarget` has worked across browsers since April 2024.

## Decision questions

- Is the button's only job to show, hide, or toggle a dialog or popover? Then the built-in commands replace an `onclick` that calls `showModal()`, `close()`, or `togglePopover()`, along with any hand-written open/closed state or a modal library pulled in just for that.
- Does the supported browser list include versions released before December 2025? If so, the attributes do nothing there. Feature-detect (for example, check for `commandForElement` on `HTMLButtonElement.prototype`) and attach a script fallback, or, for a popover, use `popovertarget`, which has been widely available since April 2024.
- Does the button need behavior beyond the built-in actions? A custom command value (MDN's example uses `--rotate-left`) makes the browser fire a `command` event on the controlled element; handle it there with a listener and read `event.command`, rather than wiring a click listener on every button.
- Should the content be modal and block the rest of the page? Use a `<dialog>` with `show-modal`. For non-modal overlays that close when the user clicks outside or presses Esc, use a popover in the `auto` state.

## Misuse and limits

- Custom commands still need JavaScript: the attributes only route the event to the target element. They save the per-button wiring, not the logic.
- `commandfor` takes an element ID, so the target must have a unique `id` in the same document. Generated or duplicated IDs (for example in repeated list items) silently control the wrong element or none.
- Do not add these attributes and then also call `showModal()` from a click handler on the same button; the two paths fight over the open state.
- The API covers a limited set of actions on interactive elements. It does not replace application state management, and it does not make a `<div>` with a click handler accessible; keep using a real `<button>`.
