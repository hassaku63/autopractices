---
id: react-refs-not-during-render
title: Keep ref.current out of rendering and hold values the output depends on in state
domain: react
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://react.dev/learn/referencing-values-with-refs.md
    title: Referencing Values with Refs
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Following these principles will make your components more predictable:"
    license: unknown
  - url: https://react.dev/reference/eslint-plugin-react-hooks/lints/refs.md
    title: refs
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Validates correct usage of refs, not reading/writing during render."
    license: unknown
  - url: https://react.dev/reference/eslint-plugin-react-hooks.md
    title: eslint-plugin-react-hooks
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "These rules are included in the `recommended` preset in `eslint-plugin-react-hooks`:"
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
enforced_by: [eslint-plugin-react-hooks:refs]
---

## Claim

Neither read nor assign `ref.current` while the component body runs. Since a ref can change without React finding out, anything rendered from it can lag behind or contradict the rest of the output. Keep values that affect what is shown in state, and use refs in event handlers and Effects. Lazily filling a still-empty ref on the first render is allowed.

## Decision questions

- Does what the component shows depend on this value? Then it belongs in state, not in a ref.
- Where is `ref.current` used? Event handlers, Effects, and other code that runs outside rendering are fine; the component body is not.
- Is the render-time code only filling an empty ref once, as in `if (ref.current === null) ref.current = create()`? That lazy initialization is allowed.

## Misuse and limits

- Refs suit values that are not used for rendering, such as handles to browser APIs or external systems. An app whose logic leans heavily on refs is a sign that its design may need another look.
- The lint partly guesses from names: a `.current` access on something named like a ref is treated as a ref. If it flags a plain object by mistake, rename the object or move the value into state.
- `refs` is listed in the `recommended` preset on the plugin's overview page, and that page is marked as documentation for a release candidate. Check that the installed plugin version includes the rule before relying on the lint.
