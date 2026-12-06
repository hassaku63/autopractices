---
id: ctr-init-for-pid1
title: Review whether the container's PID 1 can reap children and handle signals, or needs --init
domain: containers
kind: review-lens
strength: official
status: active
sources:
  - url: https://docs.docker.com/reference/cli/docker/container/run.md
    title: docker container run
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "You can use the `--init` flag to indicate that an init process should be used as the PID 1 in the container. Specifying an init process ensures the usual responsibilities of an init system, such as reaping zombie processes, are performed inside the created container."
    license: unknown
  - url: https://docs.docker.com/reference/compose-file/container-spec.md
    title: Container specification
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "`init` runs an init process (PID 1) inside the container that forwards signals and reaps processes."
    license: unknown
  - url: https://docs.docker.com/reference/dockerfile.md
    title: Dockerfile reference
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If you need to write a starter script for a single executable, you can ensure that the final executable receives the Unix signals by using `exec` and `gosu` commands:"
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [ctr-exec-form-entrypoint-cmd]
---

## Claim

When a container's main program is PID 1, Linux ignores signals that have only a default action for it, so `SIGTERM` and `SIGINT` do not stop it unless it handles them. Programs that neither handle those signals nor reap exited children can run under `docker run --init` or Compose `init: true`, which places a minimal init ahead of the program as PID 1 to forward signals and reap processes.

## Decision questions

- Is the long-running program PID 1 because of exec-form `ENTRYPOINT`/`CMD` or an entrypoint script that ends in `exec`? Then ask whether that program reaps children and handles stop signals itself.
- Does the program start subprocesses and leave zombies, or ignore `SIGTERM`/`SIGINT` that have only a default action? Prefer `docker run --init` or Compose `init: true` so a dedicated init is PID 1 and forwards signals while reaping.
- Does shutdown need custom cleanup or coordination among several processes inside one container? An init helps with reaping and forwarding; the program or a wrapper may still need its own signal handlers and teardown.
- Is the image already built around a full init system of its own? Adding Docker's `--init` on top may be redundant; confirm what actually runs as PID 1.

## Misuse and limits

- `--init` and Compose `init: true` do not replace exec-form entrypoints. Without exec form (or `exec` in a script), a shell may still sit between the stop signal and the program; see `ctr-exec-form-entrypoint-cmd`.
- Docker's default `docker-init` is backed by tini on the daemon host; Compose says the init binary is platform-specific. Do not assume a particular path inside the image.
- Making the app PID 1 is still right when the app is written to be init. This lens asks whether that role is earned, not whether exec form was a mistake.
- `STOPSIGNAL` only chooses which signal `docker stop` sends; it does not add reaping or default signal disposition for PID 1.
