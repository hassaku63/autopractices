---
id: gha-reusable-workflow-named-secrets
title: Pass each secret by name to a reusable workflow instead of secrets inherit
domain: github-actions
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/how-tos/reuse-automations/reuse-workflows
    title: Reuse workflows
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "You can pass a secret by name even if it only exists in the environment."
    license: CC-BY-4.0
  - url: https://docs.zizmor.sh/audits/
    title: Audit Rules - zizmor
    publisher: zizmor project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In general, secrets: inherit should be replaced with a secrets: block that explicitly forwards each secret actually needed by the reusable workflow."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [zizmor:secrets-inherit, zizmor:overprovisioned-secrets]
related: [gha-token-permissions-review]
---

## Claim

When a workflow calls a reusable workflow, list under `secrets:` only the secrets the called workflow needs, one per line, instead of writing `secrets: inherit`. Inside a job, likewise read secrets one at a time, not the whole context through `toJson(secrets)`. `secrets: inherit` gives the called workflow every secret, and later nobody can tell which secrets it actually received. With `toJson(secrets)`, the runner receives every secret, however few the job uses.

## Decision questions

- Which secrets does the called workflow read? With `secrets: inherit` it can read secrets it never declares, so before switching to named secrets, declare each one under `on.workflow_call.secrets` in the called workflow.
- Should the called workflow fail when a secret is not passed? Mark it `required: true`. Without that, an environment secret the caller leaves out becomes an empty string, and the run shows no error.
- Does the secret exist only in an environment? Then the job inside the reusable workflow sets `environment` (the calling job cannot), and the caller still passes the secret by name.
- Does the called workflow call another one? Secrets reach only the workflow called directly, so each caller in a chain decides what the next workflow gets.

## Misuse and limits

- The sources disagree on environment secrets. A note under zizmor's `secrets-outside-env` audit says that, as of March 2026, reusable workflows handled environment secrets correctly only with `secrets: inherit`. GitHub's guide, read on 2026-12-06, says a secret can be passed by name even when only the environment holds it. If a named environment secret arrives empty, first check that the called job sets `environment`.
- `required: true` catches a secret the caller forgot to pass, not one that was passed but is empty.
