---
id: gha-pull-request-target-blocked-public
title: Do not build new public-repository workflows on pull_request_target
domain: github-actions
kind: version-dependent
strength: official
applies_to:
  github.com-public-repositories: ">=2026-12-02"
status: active
sources:
  - url: https://blog.github.com/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/
    title: pull_request_target blocked by default December 2
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Starting December 2, 2026, GitHub Actions will block pull_request_target events by default in all public repositories, unless an applicable Actions event policy explicitly allows them."
    license: unknown
  - url: https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target
    title: Securely using pull_request_target
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "If additional secret access is not needed, use pull_request."
    license: CC-BY-4.0
    pinned: github/docs@e8090f5f830a6dd6faf638181f002e3cf4b13d9d:content/actions/reference/security/securely-using-pull_request_target.md
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
enforced_by: [zizmor:dangerous-triggers]
related: [gha-checkout-unsafe-pr-optout]
---

## Claim

From 2026-12-02, a `pull_request_target` workflow in a public github.com repository simply does not run unless an administrator has allowed the event through an Actions event policy.
Agents should default to `pull_request` for fork contributions.
Keep `pull_request_target` only for jobs that genuinely need secrets or a write token, and split those away from any handling of contributor code.

## Decision questions

- Is the repository public on github.com (Free, Team or Enterprise Cloud)? Private, internal and GitHub Enterprise Server repositories are outside this default block.
- Does the job truly need repository secrets or a write-scoped token, or would `pull_request` with read access do?
- If it does need them, can the privileged part (labeling, commenting) run without checking out or executing pull request code?
- Has an organization or repository admin created an event policy that targets this specific workflow file? Without it, the YAML change alone will not run.

## Misuse and limits

- Do not "fix" a blocked run by editing triggers in YAML; allowing the event is an admin policy decision, ideally scoped by workflow file targeting.
- Do not swap in `workflow_run` or `issue_comment` as a blanket workaround. GitHub's pull_request_target guide says those events become pwn requests too when they fetch and execute fork code.
- The secure-use reference still calls `workflow_run` better for privilege separation. That holds only when the privileged workflow treats artifacts from the untrusted run as data and never executes them.
- Existing workflows on private repositories keep working; do not migrate them on the strength of this change alone.
