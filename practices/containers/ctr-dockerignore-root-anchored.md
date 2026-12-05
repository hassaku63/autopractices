---
id: ctr-dockerignore-root-anchored
title: Prefix .dockerignore patterns with **/ to exclude matches below the context root
domain: containers
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.docker.com/build/concepts/context.md
    title: Build context
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "All markdown files right under the context directory _except_ `README.md` are excluded from the context. Note that markdown files under subdirectories are still included."
    license: unknown
  - url: https://git-scm.com/docs/gitignore
    title: gitignore Documentation
    publisher: Git project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Otherwise the pattern may also match at any level below the `.gitignore` level."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Docker matches each `.dockerignore` pattern against paths counted from the build context root. A plain `*.md` or `node_modules` therefore drops only top-level entries, and copies inside subdirectories still go to the builder. Git behaves differently: a `.gitignore` pattern with no leading or inner slash also hits nested directories. Write `**/node_modules` to exclude every depth. With `!` exceptions the final matching line decides, so put each exception below the lines it overrides.

## Decision questions

- Should a name be excluded wherever it occurs in the context, not just at the top? Write it as `**/<name>`: Docker's `**` stands for any number of directories, zero included, so the top-level copy is covered too.
- Was the `.dockerignore` adapted from a `.gitignore`? Slash-free patterns that git applied at every depth now reach only the context root in Docker; add `**/` where nested matches were intended.
- Is a pattern meant for one fixed path? Docker disregards leading and trailing slashes, so `/foo/bar`, `foo/bar/`, and `foo/bar` all name `bar` inside the top-level `foo`.
- Does the file use `!` exceptions? Read it bottom-up for each file: a later line that matches excludes the file again, and a later exception re-includes it even if an earlier line names it explicitly.
- Do several Dockerfiles need different exclusions? Docker reads an ignore file named after the Dockerfile (for example `build.Dockerfile.dockerignore`) placed next to it, and that file takes precedence over the root `.dockerignore` when both exist, so check which one a given build uses.

## Misuse and limits

- Docker states the purpose as keeping unwanted files away from the builder, which speeds up builds, most of all with a remote builder.
- Listing `Dockerfile` or `.dockerignore` in the file does not stop them from being sent, since the build needs them; it only prevents `ADD`, `COPY`, and bind mounts from using them.
- Docker's matching uses Go's `filepath.Match` rules plus `**`, not git's rules. For the exact logic Docker points to the source code in the moby/patternmatcher repository.
- A line is a comment only when `#` is in its first column, and a pattern consisting of `.` is ignored.
