---
id: k8s-helm4-cli-changes
title: For Helm 4, use --rollback-on-failure and --force-replace, and expect server-side apply on new releases
domain: kubernetes
kind: version-dependent
strength: official
applies_to:
  helm: ">=4.0.0"
status: active
sources:
  - url: https://helm.sh/docs/overview/
    title: Helm 4 Overview
    publisher: Helm Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Helm 4 will default to server-side apply when installing a new Chart release. When upgrading (or rolling back), Helm will by default follow the previous apply method of the release."
    license: CC-BY-4.0
  - url: https://helm.sh/blog/helm-v3-end-of-life/
    title: Helm 3 End of Life
    publisher: Helm Authors
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Security fixes end February 10th, 2027 (extended from November 2026)."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

In Helm 4 scripts, write `--rollback-on-failure` where Helm 3 used `--atomic`, and `--force-replace` where it used `--force`; the old spellings still run but print a deprecation warning. `--post-renderer` now expects the name of a post-renderer plugin, not a path to an executable. Fresh installs use server-side apply; upgrades and rollbacks keep whatever method the release already uses unless `--server-side` is set. Helm 3 stops getting security fixes on 2027-02-10.

## Decision questions

- Which Helm major version runs in this pipeline or on this workstation? If it is still 3.x, the old flags are correct and this item does not apply yet.
- Does a CI script or Makefile pass `--atomic` or `--force`? Rename them so logs stay free of deprecation warnings and the scripts survive a later removal.
- Does any `helm install`, `upgrade`, or `template` call pass a script path to `--post-renderer`? It must be wrapped as a post-renderer plugin and referenced by name.
- Was the release first installed by Helm 3? Then it keeps client-side apply after the binary upgrade; decide on purpose whether to switch it with `--server-side`.
- Do operators or other controllers also manage the chart's resources? The Helm docs present server-side apply as handling conflicts between such tools better, and advise testing it where they run.
- Does `helm registry login` receive a full URL? Helm 4 accepts only the registry domain.

## Misuse and limits

- Do not assume every release on a cluster now uses server-side apply: the method latches per release, so Helm 3 era releases stay on client-side apply until changed explicitly.
- Do not rewrite charts for this change; it concerns the CLI and apply behavior, and the Helm maintainers state that Helm 3 charts are expected to deploy with Helm 4.
- `--force-replace` is a rename of `--force`; the Helm docs give clearer naming as the reason for the rename.
- The end-of-support date comes from a project blog post and has been extended once already; recheck it before quoting it in a plan.
