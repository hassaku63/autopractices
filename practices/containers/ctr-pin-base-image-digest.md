---
id: ctr-pin-base-image-digest
title: Pin the base image by digest, and let Dependabot keep the digest current
domain: containers
kind: contested
strength: official
status: active
sources:
  - url: https://docs.docker.com/build/building/best-practices.md
    title: Building best practices
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "By pinning your images to a digest, you're guaranteed to always use the same image version, even if a publisher replaces the tag with a new image."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

A tag such as `alpine:3.21` is whatever image its publisher last pointed it at. Rebuilding on it picks up new versions automatically, but builds can differ and leave no record of the exact image. Docker's position: add a digest (`FROM alpine:3.21@sha256:...`) so every build uses one fixed image, and let Dependabot with `package-ecosystem: "docker"` propose tag and digest bumps as pull requests. A digest nothing updates gives up automated security fixes.

## Decision questions

- Does each `FROM` line name only a tag, which follows the publisher, or a tag plus an `@sha256:` digest, which does not?
- Must every rebuild start from an identical base image, to rule out surprise breaking changes or to record which exact versions each build used? Then add the digest.
- Once a digest is pinned, what moves it forward? Dependabot opens scheduled pull requests for new base image tags and digests; without it, each update means finding the new digest by hand.
- Is the image evaluated against Docker Scout's default "No outdated base images" policy? It reports non-compliant when the publisher has updated an image you pinned. `docker scout recommendations` lists base image updates from the command line.
- If you keep a tag without a digest, does the build use `--pull`? Without it, Docker may reuse a base image cached locally instead of checking for a newer one.

## Misuse and limits

- The tag convention that `3.21` moves only to newer `3.21.x` patch releases is common among publishers, but nothing enforces it.
- In Docker's example the tag stays in the reference next to the digest; the digest decides the image, even after the publisher moves `3.21` elsewhere.
- A pinned digest also holds back the security patches a publisher rebuilds into the same tag, until the digest is changed.
- Going back to a floating tag is not Docker's answer to stale digests. Docker prefers Dependabot pull requests, because you decide when the change lands and keep a record of when and how it happened.
