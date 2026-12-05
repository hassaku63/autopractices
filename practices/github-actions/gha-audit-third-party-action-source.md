---
id: gha-audit-third-party-action-source
title: Read a third-party action's source before adopting it, even when it is pinned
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
    retrieved_at: 2026-12-06
    quote: "Ensure that the action is handling the content of your repository and secrets as expected."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [gha-lockfile-over-sha-pinning, gha-token-permissions-review]
---

## Claim

Before a workflow starts using a third-party action or reusable workflow, someone reads its source. The question is what it does with the repository's contents and its secrets: for example, whether it sends secrets to hosts it has no reason to contact, or lets them reach the logs. GitHub asks for this whatever other protections are in place. A compromised action puts the repository's secrets, and its `GITHUB_TOKEN` write access, in an attacker's reach.

## Decision questions

- Was the source of this action, at the commit the workflow will run, opened and read? A lockfile or SHA pin fixes which code runs; it says nothing about whether that code is safe.
- Does the change point an existing action at another commit or tag? Then the code that runs is not the code read before.
- Is the action referenced by tag? Whoever takes over the action's repository can repoint or remove the tag, and trusting the author does not remove that risk; a "Verified creator" badge on GitHub Marketplace is only a signal about who wrote it.
- What can the job that runs it reach: which secrets, and which `GITHUB_TOKEN` write scopes?
- Is it a reusable workflow from another owner? The same review applies.

## Misuse and limits

- The risk is not confined to the job that runs the action. GitHub notes that jobs in one workflow can affect each other, for example through environment variables, a shared directory, or the Docker socket.
- Reading the source is one check, not the only one. GitHub also advises running the workflow with valid and invalid inputs and then checking the logs, since secrets can end up in error output.
