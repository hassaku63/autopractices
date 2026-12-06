---
id: gha-token-permissions-review
title: In review, require an explicit empty or read-only token default and justify every write scope per job
domain: github-actions
kind: review-lens
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/reference/security/secure-use
    title: Secure use reference
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "It's good security practice to set the default permission for the GITHUB_TOKEN to read access only for repository contents."
    license: CC-BY-4.0
    pinned: github/docs@ecafe7144a016cab7a88e3e77437f38ce1a4ee73:content/actions/reference/security/secure-use.md
  - url: https://docs.zizmor.sh/audits/
    title: Audit Rules - zizmor
    publisher: zizmor project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "In general, permissions should be declared as minimally as possible, and as close to their usage site as possible."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [zizmor:excessive-permissions]
related: [gha-checkout-persist-credentials]
---

## Claim

A workflow with no `permissions:` key inherits whatever the repository or organization default is, which reviewers cannot see from the diff.
Look for a workflow-level `permissions: {}` (or `contents: read`), then job-level grants that match what each job actually does.
Any `write` scope should sit only on the job that uses it, ideally with a comment explaining why.

## Decision questions

- Is there a `permissions:` key at workflow level? If not, the effective token scope depends on settings outside the repository.
- Is every `write` scope (`contents`, `pull-requests`, `id-token`, `packages`) used by a step in that same job, not granted workflow-wide for one publishing job?
- Are third-party actions running in a job that also holds write scopes they do not need?

## Misuse and limits

- `permissions: {}` at workflow level breaks jobs that omit their own grants; review the whole file, not only the top block.
- Token permissions do not limit secrets passed to the job; a minimal token does not make an untrusted-code job safe.
