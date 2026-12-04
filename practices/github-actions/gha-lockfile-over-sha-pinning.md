---
id: gha-lockfile-over-sha-pinning
title: In repositories with an actions lockfile, regenerate the lockfile instead of hand-pinning SHAs
domain: github-actions
kind: version-dependent
strength: official
applies_to:
  github.com: ">=2026-10-28"
status: active
sources:
  - url: https://docs.github.com/en/actions/reference/security/secure-use
    title: Secure use reference
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This is the strongest protection available, and supersedes SHA pinning for repositories that adopt it."
    license: CC-BY-4.0
    pinned: github/docs@ecafe7144a016cab7a88e3e77437f38ce1a4ee73:content/actions/reference/security/secure-use.md
  - url: https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles
    title: Workflow dependency lockfiles
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "It doesn't pin calls to reusable workflows (jobs.<job_id>.uses). To pin a reusable workflow, reference it by its full commit SHA."
    license: CC-BY-4.0
    pinned: github/docs@8e7396e5e2e02bac9caba10c8d944f938bcd9b52:content/actions/concepts/security/workflow-dependency-lockfiles.md
  - url: https://blog.github.com/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/
    title: GitHub Actions workflow lockfiles are generally available
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Lockfiles help protect against unexpected dependency changes, but they don’t determine whether a dependency is safe."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
enforced_by: [zizmor:unpinned-uses]
related: [gha-checkout-unsafe-pr-optout]
---

## Claim

Once `.github/workflows/actions.lock` exists, the generated lockfile, not the `uses:` line, decides which action commit runs. Keep readable tags in workflow files, change dependencies, then rerun `gh actions-lock` and commit both files; never edit the lockfile by hand.
Reusable-workflow calls are outside its scope and still need a full SHA. Repositories without a lockfile keep classic SHA pinning.

## Decision questions

- Does the repository already contain `.github/workflows/actions.lock`, and is the workflow you are editing onboarded to it?
- Did you add or change an action reference? If so, did you regenerate the lockfile in the same change?
- Is the reference a `jobs.<job_id>.uses` reusable-workflow call? Then pin it by full commit SHA regardless of the lockfile.
- Is the target GitHub Enterprise Server or another environment where lockfile support is not confirmed? Then fall back to SHA pinning.

## Misuse and limits

- Do not run a bulk "pin everything to SHAs" rewrite over a lockfile-managed repository; it adds noise and can drift from the lockfile entries.
- A lockfile freezes whatever you locked. It is not a safety review: still read the action before locking or bumping it.
- zizmor's `unpinned-uses` stays silent on workflows covered by a lockfile, so a clean scan there says nothing about un-onboarded workflows or reusable-workflow calls.
- Lockfiles reached general availability on 2026-10-28 for github.com plans (Free, Team, Enterprise Cloud). Older guidance and training data treat per-line SHA pinning as the only answer.
