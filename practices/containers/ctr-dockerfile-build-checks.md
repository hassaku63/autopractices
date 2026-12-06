---
id: ctr-dockerfile-build-checks
title: Run Dockerfile build checks with --check, and pin the syntax version when check=error=true
domain: containers
kind: version-dependent
strength: official
applies_to:
  buildx: ">=0.15.0"
  dockerfile-frontend: ">=1.8"
status: active
sources:
  - url: https://docs.docker.com/build/checks.md
    title: Checking your build configuration
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Check violations for builds are reported as warnings, with exit code 0, by default. You can configure Docker to fail the build when violations are reported, using a `check=error=true` directive in your Dockerfile."
    license: unknown
  - url: https://docs.docker.com/reference/dockerfile.md
    title: Dockerfile reference
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Note that the checks available depend on the Dockerfile syntax version."
    license: unknown
  - url: https://docs.docker.com/reference/cli/docker/buildx/build.md
    title: docker buildx build
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The `check` method evaluates build checks without executing the build. The `--check` flag is a convenient shorthand for `--call=check`."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Every build runs Docker's built-in Dockerfile checks, but a violation is only a warning and the build still exits 0. `docker build --check` (shorthand for `--call=check`) runs the checks without building and exits non-zero on any violation. The `# check=` parser directive skips checks (`skip=`) or makes violations fail the build (`error=true`). With `error=true`, pin `# syntax=` to a specific version, because newer frontends add checks.

## Decision questions

- Does the toolchain support checks? They need Dockerfile frontend 1.8 or later and Buildx 0.15.0 or later; in GitHub Actions, `docker/build-push-action` 6.6.0 or later, or `docker/bake-action` 5.6.0 or later.
- Should CI gate on checks without building? Use `--check`, which fails on violations even without `error=true`. Add `--target` to evaluate a single stage instead of the whole Dockerfile.
- Should every build fail on a violation? Then set `# check=error=true`, or pass `--build-arg BUILDKIT_DOCKERFILE_CHECK=error=true` from CI so the Dockerfile stays unchanged.
- Is `error=true` set while `# syntax=` names a floating tag such as `docker/dockerfile:1`, which pulls the latest stable syntax before each build? Pin it to a specific version so a frontend release with new checks cannot break builds unannounced, and raise the version as a deliberate change.
- Does a check not fit this project? Skip it by ID with `skip=` (comma-separated); combine with `error=` using a semicolon.

## Misuse and limits

- Do not use `skip=all` to silence warnings; it turns off every stable check, and the build loses the lint it was meant to have.
- Experimental checks are off by default. Enabling them with `experimental=` overrides `skip`, so they run even with `skip=all`.
- Pinning the syntax version also freezes the set of checks; an old pin misses newer checks, so review the pin on a schedule.
- Checks lint the Dockerfile and build options only. They do not replace image vulnerability scanning or a review of what the image contains.
