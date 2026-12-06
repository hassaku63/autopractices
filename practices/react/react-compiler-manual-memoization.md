---
id: react-compiler-manual-memoization
title: With React Compiler on, skip new useMemo/useCallback/memo, keep existing ones, and pin the compiler version
domain: react
kind: version-dependent
strength: official
applies_to:
  babel-plugin-react-compiler: ">=1.0.0"
status: active
sources:
  - url: https://react.dev/blog/2025/10/07/react-compiler-1
    title: React Compiler v1.0
    publisher: React team (Lauren Tan, Joe Savona, Mofei Zhang)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "If you don’t have good test coverage, we recommend pinning the compiler to an exact version (eg 1.0.0 ) rather than a SemVer range (eg ^1.0.0 )."
    license: unknown
  - url: https://react.dev/learn/react-compiler/introduction.md
    title: React Compiler - Introduction
    publisher: React team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "For existing code, we recommend either leaving existing memoization in place (removing it can change compilation output) or carefully testing before removing the memoization."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When React Compiler 1.0 or later builds a project, it memoizes components and hooks on its own. In new code, write plain values and functions, and reach for `useMemo` or `useCallback` only when you need exact control, such as a stable Effect dependency. Keep memoization already in the code unless removal is tested, since removal can change compiled output. Unless end-to-end tests would catch changed renders or Effect timing, pin an exact compiler version: upgrades may memoize differently.

## Decision questions

- Is the compiler actually enabled in this build (Babel plugin, Vite or Next.js setting, or an Expo SDK 54+ default)? Without it, nothing memoizes automatically and the old manual advice still applies.
- Does a value feed an Effect's dependency list, where an Effect firing again on an equal but new value would be wrong? That is the case the React team names for keeping `useMemo` or `useCallback` as an escape hatch.
- Is this a clean-up that deletes existing `useMemo`, `useCallback`, or `React.memo`? Only do it with tests that would catch a changed render or Effect timing.
- Does `package.json` give the compiler a caret or tilde range? If end-to-end tests would not catch a changed render or Effect timing, switch to an exact version (`--save-exact` with npm or pnpm, `--exact` with yarn) and upgrade by hand.
- Is the expensive work in a plain helper used by many components? The compiler only memoizes inside components and hooks and does not share results between them, so such a helper may need its own cache, after profiling shows it matters.

## Misuse and limits

- Do not read this as "manual memoization is wrong": the hooks remain supported, and the guidance is about defaults for new code, not a rewrite of old code.
- The compiler assumes code follows the Rules of React. Code that breaks them can behave differently when memoization changes, which is why upgrades need tests or a pinned version; turn on the compiler rules in `eslint-plugin-react-hooks` to find violations.
- Projects on React 17 or 18 need a configured minimum target and the `react-compiler-runtime` package; check the compiler's version compatibility docs before relying on it there.
- The compiler is optional; a project that does not use it should not drop memoization because of this item.
