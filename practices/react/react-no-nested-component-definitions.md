---
id: react-no-nested-component-definitions
title: Define components at module level, never inside another component or during render
domain: react
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://react.dev/learn/preserving-and-resetting-state.md
    title: Preserving and Resetting State
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This is why you should not nest component function definitions."
    license: unknown
  - url: https://react.dev/reference/eslint-plugin-react-hooks/lints/static-components.md
    title: static-components
    publisher: The React Team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Validates that components are static, not recreated every render."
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
enforced_by: [eslint-plugin-react-hooks:static-components]
---

## Claim

Write every component function at the top level of a module. Do not declare one inside another component's body, and do not create one on the fly while rendering, for example by picking between two inline arrow functions. Because each render produces a new function, React treats it as an unrelated component, so whatever the child held, its state and its elements on the page, is thrown away and rebuilt whenever the parent renders.

## Decision questions

- Is a function that returns JSX, and is rendered as `<Name />`, declared inside another component? Move it out to module level.
- Was it nested to reach the parent's state or variables? Pass those values to it as props instead.
- Does the code choose between components at render time? Choose between components that are already defined at module level, rather than creating new ones in the branch.

## Misuse and limits

- The symptoms are typed input or other local state that disappears whenever the parent re-renders, and needless unmounting and remounting.
- `static-components` is listed in the `recommended` preset on the plugin's overview page, and that page is marked as documentation for a release candidate. Check that the installed plugin version includes the rule before relying on the lint.
