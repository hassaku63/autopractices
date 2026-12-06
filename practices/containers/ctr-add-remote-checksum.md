---
id: ctr-add-remote-checksum
title: Download remote files in a Dockerfile with ADD --checksum, not tools such as wget in RUN
domain: containers
kind: version-dependent
strength: official
applies_to:
  dockerfile-frontend: ">=1.6"
status: active
sources:
  - url: https://docs.docker.com/reference/dockerfile.md
    title: Dockerfile reference
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "For HTTP sources, the checksum is the SHA-256 content digest, formatted as `sha256:<hash>`. SHA-256 is the only supported hash algorithm."
    license: unknown
  - url: https://docs.docker.com/build/building/best-practices.md
    title: Building best practices
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The `ADD` instruction is best for when you need to download a remote artifact as part of your build. `ADD` is better than manually adding files using something like `wget` and `tar`, because it ensures a more precise build cache."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When a build needs a file from a URL, Docker's best-practices guide prefers `ADD` to fetching it with tools such as `wget` and `tar` in `RUN`: `ADD` caches more precisely and can validate a checksum. Pin the content with `--checksum=sha256:<hash>` (Dockerfile 1.6 or later); for a Git source, the value is the commit SHA. Keep `COPY` for build-context files the final image needs and for copying between stages.

## Decision questions

- Does a `RUN` step download a file with a tool such as `wget`? The guide names `ADD` as the better choice for a remote artifact fetched during the build.
- Does the Dockerfile use syntax 1.6 or later? The reference gives 1.6 as the minimum version for `--checksum`.
- Is the source an HTTP or HTTPS file? Pass its SHA-256 digest as `sha256:<hash>`; no other hash algorithm is accepted.
- Is the source a Git repository? Pass the commit SHA, either whole or as a prefix of one or more characters. A URL fragment selects a branch, tag, commit, or subdirectory.
- Is the remote file a tar archive that must be extracted? `ADD` leaves a remote archive packed unless `--unpack=true` is set, which needs Dockerfile 1.17 or later.
- Is the download only an input for a later step? Fetch it with `ADD --checksum` in its own stage, as the guide's example does, so only the result reaches the final stage.

## Misuse and limits

- The check comes from the `--checksum` flag. Replacing a `RUN wget` download with an `ADD <url>` that has no flag gains the caching benefit but verifies no checksum.
- The preference for `ADD` covers remote sources only. For build-context files that must stay in the image, and for copying from one stage to another, the guide uses `COPY`; `ADD` also extracts a local tar archive by default. A context file needed by a single `RUN` can be bind-mounted instead, and it does not persist in the image.
- A file downloaded from a URL gets permissions 600. A Git source is added without its `.git` directory unless `--keep-git-dir=true` is set.
- For a URL behind authentication, the reference says `ADD` does not authenticate and points to `RUN curl` or `wget`, yet the same page describes `HTTP_AUTH_TOKEN_<host>` and `HTTP_AUTH_HEADER_<host>` build secrets for credentials to remote sources. Adding a Git repository over SSH needs the build run with `--ssh`.
