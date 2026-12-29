---
id: k8s-helm-registry-credentials-per-host
title: Log in to each OCI registry with helm registry login; --username and --password reach only the command-line registry
domain: kubernetes
kind: version-dependent
strength: consensus
applies_to:
  helm3: ">=3.22.2, <4"
  helm4: ">=4.3.3"
status: active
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

In Helm v3.22.2, v4.3.3, and later, `--username` and `--password` reach only the registry host given on the command line (an `oci://` chart reference or `--repo`) and dependencies on that host. `helm dependency update`, `helm dependency build`, and `helm package --dependency-update` give no host, so they ignore the flags and warn. Run `helm registry login <host>` per registry; avoid the `--pass-credentials-all` fallback, which turns this protection off.

## Decision questions

- Which Helm version runs this pipeline? Before v3.22.2 and v4.3.3, a chart could collect your password by listing a dependency on its author's registry (advisory GHSA-qjw6-785x-f32h). Upgrade first; a login per registry does not protect a run that still passes the flags to an older Helm.
- Does a script pass `--username` and `--password` to `helm dependency update`, `helm dependency build`, or `helm package --dependency-update` to reach private OCI dependencies? The flags do nothing there now. Add one `helm registry login <host>` per dependency registry before the command.
- Does `helm install`, `helm upgrade`, or `helm template` run with `--dependency-update`? Compare hosts: dependencies on the registry you named still authenticate with the flags, and those on any other host need a login. For a chart in a local directory there is no host to match, so every private dependency needs one.
- Did a run with these flags on an older Helm fetch dependencies? List the registries named in `Chart.yaml` at that time. If you do not run one of them, or cannot tell, its operator may hold the password: rotate it, as the Helm project advises, beginning with accounts that can push.
- Does Go code that embeds Helm call `registry.ClientOptBasicAuth`? Upgrading the library does not fix it, and neither does `go fix`, whose replacement, `registry.ClientOptBasicAuthAllHosts`, is the same behavior under a clearer name. Change the call by hand to `registry.ClientOptBasicAuthForHost`.

## Misuse and limits

- `--pass-credentials-all` brings back the behavior from before the fix, so whoever writes a chart's dependency list decides which registries receive your password. Remove `--pass-credentials` from old scripts as well: it is the deprecated name, and it now widens access to OCI registries too, where it used to matter only for HTTP repositories.
- `helm push` has nothing to scope: the registry you push to is the only one that receives the credentials, and no flag changes that.
- `--username` and `--password` no longer hide stored logins. In older versions they made Helm skip every saved login for that command; now a saved login still covers any host other than the command-line one. Adding `--pass-credentials-all` loses this again, because every host gets the command-line pair.
- Only OCI registries are new here: HTTP chart repositories have limited credentials to one host since Helm v3.6.1 (CVE-2021-32690).
