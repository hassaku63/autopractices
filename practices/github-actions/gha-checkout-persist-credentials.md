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
  - url: https://github.com/actions/checkout
    title: actions/checkout README
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Improved credential security: persist-credentials now stores credentials in a separate file under $RUNNER_TEMP instead of directly in .git/config"
    license: MIT
  - url: https://docs.zizmor.sh/audits/
    title: Audit Rules - zizmor
    publisher: zizmor project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Unless needed for git operations, actions/checkout should be used with persist-credentials: false."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
enforced_by: [zizmor:artipacked]
related: [gha-token-permissions-review]
---

## Claim

Starting with checkout v6, the stored token is kept under the runner temp directory, not inside `.git/config`. That makes accidental leakage through an uploaded workspace less likely.
It does not remove the token: every later step in the job can still run authenticated `git`. So the move is no reason to delete `persist-credentials: false`.
Set it unless a later step must push or fetch with the token.

## Decision questions

- Does any later step in the job run `git push`, authenticated `git fetch`, or similar commands that rely on the checkout token?
- Do later steps run third-party actions or code you do not fully trust, which would inherit authenticated git access?
- Is checkout pinned below v6? Then the credential sits in `.git/config` and uploading the workspace as an artifact can expose it.
- If credentials are needed, is that made explicit with `persist-credentials: true` and a short reason?

## Misuse and limits

- zizmor 1.17.0 and later reports this finding at lower severity for checkout v6+. Read that as reduced exposure, not as permission to ignore the finding.
- `persist-credentials: false` does not hide `GITHUB_TOKEN` from steps that receive it through `github.token` or an explicit `env`; scope it with `permissions:`.
- Docker container actions doing authenticated git with v6+ credentials need runner v2.329.0 or later; this is a compatibility note, not a security control.
