---
id: gha-checkout-persist-credentials
title: Keep persist-credentials false on checkout v6+ unless the job runs authenticated git
domain: github-actions
kind: version-dependent
strength: official
applies_to:
  actions/checkout: ">=6"
status: active
sources:
  - url: https://docs.zizmor.sh/audits/
    title: Audit Rules - zizmor
    publisher: zizmor project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Unless needed for git operations, actions/checkout should be used with persist-credentials: false."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [zizmor:artipacked]
related: [gha-token-permissions-review]
---

## Claim

By default, `actions/checkout` leaves a git credential on disk. Below v6 it lives in the checked-out repo's `.git/config`; from v6 it lives under `$RUNNER_TEMP`, which lowers the chance of shipping it in a workspace artifact. Persisting it is still undesirable unless a later step needs authenticated git. Set `persist-credentials: false` unless that need is real; if it is, set `persist-credentials: true` so the choice is explicit.

## Decision questions

- Does any later step in the job run authenticated git, such as `git push` or an authenticated `git fetch`, that needs the checkout credential?
- Is checkout pinned below v6? Then the credential sits in `.git/config`, and uploading the workspace as an artifact can expose it.
- If credentials are needed, is that made explicit with `persist-credentials: true`?

## Misuse and limits

- zizmor 1.17.0 and later reports this finding at lower severity for checkout v6+. Read that as reduced exposure from the new storage location, not as permission to leave persistence on by default.
