---
id: gha-pull-request-target-blocked-public
title: Do not build new public-repository workflows on pull_request_target
domain: github-actions
kind: version-dependent
strength: official
effective_from: 2026-12-02
platform: github.com
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/reference/security/securely-using-pull_request_target
    title: Securely using pull_request_target
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If additional secret access is not needed, use pull_request."
    license: CC-BY-4.0
    pinned: github/docs@e8090f5f830a6dd6faf638181f002e3cf4b13d9d:content/actions/reference/security/securely-using-pull_request_target.md
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [zizmor:dangerous-triggers]
related: [gha-checkout-unsafe-pr-optout]
---

## Claim

GitHub's default Actions event policy for public repositories blocks `pull_request_target`. Until 2026-12-02 it runs in evaluate mode (runs continue; insights show what would be blocked). From that date GitHub enforces it for repositories that used the default `pull_request_target` policy before general availability.
Prefer `pull_request` for fork contributions.
Keep `pull_request_target` only when secrets or a write token are required, and keep that work off contributor code.
After enforcement, the event runs only when an Actions event policy explicitly allows it.

## Decision questions

- Is the repository public? Private and internal repositories are outside this default block.
- Does the job truly need repository secrets or a write-scoped token, or would `pull_request` with read access do?
- If it does need them, can the privileged part (labeling, commenting) run without checking out or executing pull request code?
- Is there an Actions event policy that allows `pull_request_target` here? Without one, after enforcement no YAML change makes that event run.

## Misuse and limits

- When you do not need elevated trust, change the trigger to a safer event such as `pull_request`. That is the guide's first remedy. No YAML edit makes `pull_request_target` itself run after enforcement without an allowing Actions event policy.
- Do not swap in `workflow_run` or `issue_comment` as a blanket workaround. Those events become the same kind of pwn request when they fetch and execute fork code.
- Treat artifacts from a triggering `workflow_run` as untrusted: a fork can control what they contain.
- Existing workflows on private repositories keep working; do not migrate them on the strength of this change alone.
