---
id: gha-cache-poisoning-release-workflows
title: Disable Actions caches in release and other high-trust publish workflows
domain: github-actions
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/reference/workflows-and-actions/dependency-caching
    title: Dependency caching reference
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Multiple workflow runs in a repository can share caches. A cache created for a branch in a workflow run can be accessed and restored from another workflow run for the same repository and branch."
    license: CC-BY-4.0
  - url: https://docs.zizmor.sh/audits/
    title: Audit Rules - zizmor
    publisher: zizmor project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Generally speaking, release workflows should not read from the GitHub Actions cache."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [zizmor:cache-poisoning]
related: [gha-pull-request-target-blocked-public, gha-token-permissions-review]
---

## Claim

GitHub Actions caches are not scoped to one workflow: a run can restore an entry another run wrote for the same repository and branch. A workflow that publishes release artifacts or holds elevated write scopes should set `cache-mode: none` so it neither restores nor saves caches a less trusted run could have poisoned.

## Decision questions

- Does this workflow build or publish release artifacts, or hold secrets and write scopes used to publish? Prefer `cache-mode: none` at the workflow or job level so the run never restores or saves Actions caches.
- Is caching still enabled through `actions/cache`, a setup action's cache input, or another cache-aware action? With `cache-mode: none` those restores and saves are skipped; removing the cache steps or gating them with `if:` is an extra clear signal.
- Does a low-trust trigger such as `pull_request_target`, `issue_comment`, or `workflow_run` declare `cache-mode: write` or `write-only`? That overrides GitHub's read-only default for those events and reopens a write path into the default branch's cache scope.
- Must a privileged workflow still read a cache? Treat that entry as untrusted input, and prefer rebuilding instead of restoring into a publish job.

## Misuse and limits

- Branch and tag scope still apply: a run cannot restore caches from child or sibling branches, and pull_request caches stay on the merge ref. Cross-workflow sharing on the same branch is what this item addresses.
- GitHub already gives many low-trust default-branch triggers read-only cache access unless a write-capable `cache-mode` is set. That reduces one write path; it does not make restoring caches in a release workflow safe.
- `cache-mode: none` disables Actions cache restore and save for that job. It does not replace reviewing other shared channels such as artifacts or the workspace.
- Third-party cache actions still need their own inputs if you keep them in non-release jobs; examples in zizmor include setup-node's `package-manager-cache` and similar flags.
