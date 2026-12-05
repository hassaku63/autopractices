---
id: gha-checkout-unsafe-pr-optout
title: When actions/checkout refuses fork PR code, restructure the workflow instead of bypassing the check
domain: github-actions
kind: version-dependent
strength: official
applies_to:
  actions/checkout: ">=2"
status: active
sources:
  - url: https://blog.github.com/changelog/2026-06-18-safer-pull_request_target-defaults-for-github-actions-checkout/
    title: Safer pull_request_target defaults for GitHub Actions checkout
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Workflows pinned to a specific SHA, minor, or patch version aren’t affected by the backport"
    license: unknown
  - url: https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target
    title: Securely using pull_request_target
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Only do this after confirming the checked-out code is never executed."
    license: CC-BY-4.0
    pinned: github/docs@e8090f5f830a6dd6faf638181f002e3cf4b13d9d:content/actions/reference/security/securely-using-pull_request_target.md
  - url: https://github.com/actions/checkout
    title: actions/checkout README
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "checkout now refuses to check out fork pull request code by default when the workflow is triggered by pull_request_target or workflow_run."
    license: MIT
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
enforced_by: [zizmor:dangerous-checkout, zizmor:dangerous-triggers]
related: [gha-pull-request-target-blocked-public, gha-lockfile-over-sha-pinning]
---

## Claim

checkout v7, and since the 2026-07-20 backport the floating major tags of the other supported versions except v1, fail when a `pull_request_target` or PR-triggered `workflow_run` job tries to fetch a fork's head or merge commit. That failure is the guard working, not a bug to silence.
Adding `allow-unsafe-pr-checkout: true` is acceptable only when the fetched files are never run, built or installed. Swapping in `git fetch` or `gh pr checkout` bypasses the guard without making anything safer.

## Decision questions

- After checkout, does any step build, test, install dependencies from, or otherwise execute files from the fork? If yes, the opt-out is wrong; move that work to a `pull_request` workflow.
- Is the opt-out on the step that actually needs it, with a comment explaining why the code is only read (for example, diffed or linted as data)?
- Is checkout pinned by SHA or to a minor/patch version older than v7? Those pins never received the 2026-07-20 backport, so the guard may be absent until you upgrade.
- Does the same workflow pull PR code another way (`git`, `gh`, downloaded artifacts)? The checkout guard does not see those paths.

## Misuse and limits

- The guard covers only fork PR head and merge refs; checking out an unrelated third-party repository under a privileged event is still a pwn-request risk that review must catch.
- `pull_request` and same-repository pull requests are unaffected; do not add the opt-out to workflows that never needed it.
- Pwn requests through `issue_comment` and other events are not blocked by this change.
