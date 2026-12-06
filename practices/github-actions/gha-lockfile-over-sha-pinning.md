---
id: gha-lockfile-over-sha-pinning
title: In repositories with an actions lockfile, regenerate the lockfile instead of hand-pinning SHAs
domain: github-actions
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/reference/security/secure-use
    title: Secure use reference
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This is the strongest protection available, and supersedes SHA pinning for repositories that adopt it."
    license: CC-BY-4.0
    pinned: github/docs@ecafe7144a016cab7a88e3e77437f38ce1a4ee73:content/actions/reference/security/secure-use.md
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/concepts/security/workflow-dependency-lockfiles
    title: Workflow dependency lockfiles
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "It doesn't pin calls to reusable workflows (jobs.<job_id>.uses). To pin a reusable workflow, reference it by its full commit SHA."
    license: CC-BY-4.0
    pinned: github/docs@8e7396e5e2e02bac9caba10c8d944f938bcd9b52:content/actions/concepts/security/workflow-dependency-lockfiles.md
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [zizmor:unpinned-uses]
related: [gha-checkout-unsafe-pr-optout]
---

## Claim

For a workflow onboarded to `.github/workflows/actions.lock`, the locked commit, not the `uses:` line, is what runs. A repository may onboard its workflows gradually or in a single step. Keep readable tags in workflow files, change an action reference, then rerun `gh actions-lock` and commit both files; never edit the lockfile by hand.
Reusable-workflow calls are outside the lockfile's scope and still need a full SHA. Repositories without a lockfile keep classic SHA pinning.

## Decision questions

- Does the repository already contain `.github/workflows/actions.lock`, and is the workflow you are editing onboarded to it?
- Did you add or change an action reference? If so, did you regenerate the lockfile in the same change?
- Is the reference a `jobs.<job_id>.uses` reusable-workflow call? Then pin it by full commit SHA regardless of the lockfile.
- Is a lockfile unavailable for this repository? Then keep classic SHA pinning of third-party actions in each `uses:` line.

## Misuse and limits

- Do not run a bulk "pin everything to SHAs" rewrite over a lockfile-managed repository; for onboarded workflows, SHA pinning in the workflow file is no longer necessary, and every action dependency must stay recorded in the lockfile instead.
- A lockfile freezes whatever you locked. It is not a safety review: still read the action before locking or bumping it.
- Before lockfiles, GitHub's advice was to pin third-party actions by commit SHA in each `uses:` line.
