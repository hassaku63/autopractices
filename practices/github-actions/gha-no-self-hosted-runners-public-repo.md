---
id: gha-no-self-hosted-runners-public-repo
title: Almost never attach self-hosted GitHub Actions runners to public repositories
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
    quote: "runners for GitHub do not have guarantees around running in ephemeral clean virtual machines, and can be persistently compromised by untrusted code in a workflow."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

GitHub-hosted runners start each job on a fresh virtual machine; a self-hosted one carries no such promise, so hostile workflow code can compromise it for good. A public repository accepts pull requests from everyone, and GitHub's guidance is to attach self-hosted runners to one almost never. Private and internal repositories narrow the exposure to people who can fork, typically readers, yet those people can still get at secrets and the `GITHUB_TOKEN`.

## Decision questions

- Does a change point `runs-on` at a self-hosted runner in a public repository? Use a GitHub-hosted runner instead.
- In a private or internal repository, who can fork and open pull requests, usually anyone with read access? Treat all of them as able to run code on the runner.
- Does the runner machine hold SSH keys, API tokens, or network access to services such as cloud metadata endpoints? Reduce that to the minimum.
- Is the runner registered at organization or enterprise level? Several repositories may share it, so split runners into groups limited to the repositories that need them.

## Misuse and limits

- Environments with required reviewers control who receives environment secrets, but the job still runs on the same unisolated machine, so they do not remove this risk.
- Tearing the runner down after every job does not fully solve this: GitHub's Secure use reference notes that nothing guarantees a runner handles only one job, and a secret passed on a command line can be read by another job sharing the machine.
