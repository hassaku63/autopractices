---
id: k8s-helm-registry-credentials-per-host
title: Log in to each OCI registry with helm registry login; --username and --password reach only the command-line registry
domain: kubernetes
kind: version-dependent
strength: consensus
applies_to:
  helm3: ">=3.22.2, <4"
  helm4: ">=4.3.3"
status: draft
sources:
  - url: https://helm.sh/blog/security-release-v4.3.3-v3.22.2/
    title: "Security Release: Helm v4.3.3 and v3.22.2"
    publisher: Helm Authors
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Credentials passed with --username and --password are now only sent to the registry host specified on the command line. They are not sent to the registries of a chart's dependencies, unless a dependency uses that same host."
    license: CC-BY-4.0
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 90
related: [k8s-helm4-cli-changes]
---

## Claim

In Helm v3.22.2, v4.3.3, and later, `--username` and `--password` reach only the registry host given on the command line (an `oci://` chart reference or `--repo`) and dependencies on that host. `helm dependency update`, `helm dependency build`, and `helm package --dependency-update` give no host, so they ignore the flags and warn. Run `helm registry login <host>` per registry; the `--pass-credentials-all` fallback is unsafe: it sends credentials to every OCI registry a chart's dependencies name.

## Decision questions

- Which Helm version runs this pipeline? In v3.22.1, v4.3.2, and earlier, credentials given with `--username` and `--password` went to every OCI registry that a chart's dependencies named (advisory GHSA-qjw6-785x-f32h), so upgrade to v3.22.2 or v4.3.3.
- Does a script pass `--username` and `--password` to `helm dependency update`, `helm dependency build`, or `helm package --dependency-update` to reach private OCI dependencies? Those flags no longer have any effect there; run `helm registry login <host>` for each dependency's registry before the command, which stores credentials scoped to that host.
- Does `helm install`, `helm upgrade`, or `helm template` run with `--dependency-update`? A dependency's registry receives the command-line credentials only when it is the same host as the command-line registry, and none does when the chart comes from a local directory.
- Did an older Helm run a dependency-resolving command with `--username` and `--password` against an untrusted chart, or a chart that uses an OCI registry outside your control? The Helm project says to treat those credentials as compromised and rotate them, which matters most when they grant write access to a registry.
- Does Go code that embeds Helm call `registry.ClientOptBasicAuth`? It still sends credentials to every registry after the upgrade; switch to `registry.ClientOptBasicAuthForHost`, because `go fix` rewrites the call to `registry.ClientOptBasicAuthAllHosts`, which keeps the unsafe behavior.

## Misuse and limits

- `--pass-credentials-all` exists only for backward compatibility and sends the credentials to any OCI registry a chart lists in its dependencies. `--pass-credentials` is deprecated in favor of it, and both now turn off credential scoping for OCI registries as well as HTTP repositories.
- `helm push` is not affected: its credentials only go to the destination registry, and it has no override flag.
- Command-line credentials and stored logins now work together: Helm uses the credentials from `helm registry login` for hosts other than the command-line one. With `--pass-credentials-all`, the command-line credentials go to every host and the stored logins are not consulted.
- HTTP chart repositories have scoped credentials this way since Helm v3.6.1; this change makes OCI registries behave the same.
