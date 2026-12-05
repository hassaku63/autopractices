---
id: supply-dependabot-default-cooldown
title: Rely on Dependabot's default 3-day wait for version updates; set cooldown only to change it, not for security updates
domain: supply-chain
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/code-security/reference/supply-chain-security/dependabot-options-reference
    title: Dependabot options reference
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "A new version is not considered for a version update until 3 days after its release."
    license: CC-BY-4.0
  - url: https://docs.github.com/api/article/body?pathname=/en/code-security/tutorials/secure-your-dependencies/optimizing-pr-creation-version-updates
    title: Optimizing the creation of pull requests for Dependabot version updates
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The number of cooldown days must be between 1 and 90."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Dependabot waits 3 days after a release before it considers that version for a version update, even when `dependabot.yml` has no `cooldown` key. Do not add `cooldown` to get a wait that already exists, and do not expect a version update pull request on release day unless the dependency is on its `exclude` list. The wait never applies to security updates. Set `cooldown` in an `updates` entry only to change the number of days or the dependencies it covers.

## Decision questions

- Is the goal a wait before new releases are proposed? Without a `cooldown` key Dependabot already waits 3 days; set `default-days` only when a different number is wanted.
- Should larger changes wait longer? Set `semver-major-days`, `semver-minor-days`, and `semver-patch-days`. They work only for package managers that support SemVer, so check the package manager table in GitHub's `cooldown` reference; an unset one falls back to `default-days`.
- Should the wait cover only some dependencies? Leaving out `include`, or listing `"*"` in it, covers every dependency. `include` and `exclude` each take up to 150 entries and accept `*` wildcards.
- Is a dependency named in both lists? `exclude` wins: GitHub says that dependency is left out of cooldown and updated without waiting.

## Misuse and limits

- Do not use `cooldown` to slow down or batch security updates: GitHub limits both the option and the 3-day default to version updates.
- Each number of days must be from 1 to 90.
- GitHub describes cooldown as a way to control how often version updates arrive. Do not cite GitHub for any other reason to use it.
