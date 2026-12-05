---
id: ctr-run-cache-mounts
title: Add RUN cache mounts at package manager cache directories; expect them empty on fresh builders
domain: containers
kind: review-lens
strength: official
status: active
sources:
  - url: https://docs.docker.com/build/cache/optimize.md
    title: Optimize cache usage in builds
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Having a persistent cache for packages means that even if you rebuild a layer, you only download new or changed packages."
    license: unknown
  - url: https://docs.docker.com/reference/dockerfile.md
    title: Dockerfile reference
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Your build should work with any contents of the cache directory as another build may overwrite the files or GC may clean it if more storage space is needed."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When a `RUN` step installs packages, add `--mount=type=cache` at the package manager's cache directory. That cache accumulates across builds, so rebuilding the layer fetches only packages that are new or changed. For apt, mount `/var/cache/apt` and `/var/lib/apt` with `sharing=locked`, after deleting `/etc/apt/apt.conf.d/docker-clean` as Docker's example does. Keep the step correct whatever the cache holds. Cache mounts are kept locally by the builder, so a CI job on a new builder starts with them empty.

## Decision questions

- Where does each package manager in the Dockerfile keep its cache? Docker's examples use `/root/.npm` for npm, `/go/pkg/mod` and `/root/.cache/go-build` for Go, `/root/.cache/pip` for pip, `/root/.gem` for `bundle install`, `/root/.nuget/packages` for `dotnet restore`, and `/tmp/cache` for Composer. When unsure, Docker points to the build tool's own documentation.
- Must one writer hold the cache at a time? apt must, so its mounts use `sharing=locked`, which makes a second build wait until the first releases the mount; `sharing=private` instead gives each concurrent writer a separate directory. Without the option, `shared` lets several writers use the cache together.
- For apt, is the setup step from Docker's example in place? In an earlier `RUN`, it deletes `/etc/apt/apt.conf.d/docker-clean` with `rm -f` and writes `Binary::apt::APT::Keep-Downloaded-Packages "true";` to `/etc/apt/apt.conf.d/keep-cache`.
- Do two mounts with the same `target` need separate caches? Give them different `id` values; without one, the `target` path is the ID.
- Does every build get a new builder, for example a CI runner provisioned per job? Then the mounts start empty each time: `--cache-to` leaves them out of the exported cache and `--cache-from` does not bring them back. Docker's reference links a workaround for GitHub Actions.

## Misuse and limits

- Treat the mount as a speed-up only. Another build can overwrite its files, and garbage collection can remove it when the builder needs space, so no step may depend on what it contains.
- What the mount holds does not invalidate the instruction cache: layer reuse is still decided by the instruction and its input files.
- Options differ by package manager, and Docker warns that wrong ones can cause unexpected behavior; apt's need for exclusive access is its example.
- An external cache (`--cache-to`, `--cache-from`) is what Docker suggests for ephemeral CI builders, but it does not carry cache mounts.
- In Docker's Rust example, pointing `CARGO_HOME` at the mount also moves where Cargo reads its global configuration and credentials; a project's `.cargo/config.toml` is not affected.
