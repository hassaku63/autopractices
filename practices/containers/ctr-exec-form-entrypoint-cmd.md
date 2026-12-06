---
id: ctr-exec-form-entrypoint-cmd
title: Write ENTRYPOINT and CMD in exec form, and end entrypoint scripts with exec, so the program gets stop signals
domain: containers
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.docker.com/reference/build-checks/json-args-recommended.md
    title: JSONArgsRecommended
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "When you use shell form, the executable runs as a child process to a shell, which doesn't pass signals."
    license: unknown
  - url: https://docs.docker.com/reference/dockerfile.md
    title: Dockerfile reference
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "When combining exec form `ENTRYPOINT` with `CMD`, use the exec form of `CMD` as well."
    license: unknown
  - url: https://docs.docker.com/build/building/best-practices.md
    title: Building best practices
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This allows the application to receive any Unix signals sent to the container."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [docker-build-checks:JSONArgsRecommended]
related: [ctr-dockerfile-build-checks]
---

## Claim

Use the JSON array (exec) form for `ENTRYPOINT` and `CMD`. In shell form, Docker runs the program under `/bin/sh -c`, a shell that does not forward signals, so the program is not PID 1 and never sees the `SIGTERM` from `docker stop`; after the stop timeout the container gets `SIGKILL`. Pair an exec-form `ENTRYPOINT` with an exec-form `CMD`. An entrypoint script should start the final program with `exec`, which makes it PID 1.

## Decision questions

- Is `CMD` there to give default arguments to `ENTRYPOINT`? Write both as JSON arrays. With a shell-form `CMD`, the entrypoint gets `/bin/sh -c` plus the command as its arguments, not the bare parameters.
- Should `docker run <image> <args>` pass arguments to the entrypoint? Only an exec-form `ENTRYPOINT` appends them; a shell-form `ENTRYPOINT` ignores both `CMD` and the `docker run` arguments.
- Does startup need variable expansion, pipes, or `&&`, `||`, `;` chaining? Exec form has none of them. Put the steps in a script that an exec-form `ENTRYPOINT` runs, and finish the script with `exec "$@"` (Docker's Postgres example uses `exec gosu postgres "$@"` to switch user first).
- Must `ENTRYPOINT` stay in shell form? Then begin the long-running command with `exec`, as in `ENTRYPOINT exec top -b`, so it runs as PID 1 and `docker stop` reaches it.
- Does shutdown need cleanup, or does the container coordinate more than one program? Then the script itself may need to receive the signals, pass them on, and do the cleanup or coordination itself; the Dockerfile reference shows this with `trap`.

## Misuse and limits

- An exec-form `ENTRYPOINT` that runs a script is not enough by itself. The wrapper-script example on the `JSONArgsRecommended` page, marked good, starts the program without `exec`, and the page notes that its workarounds still leave executables as children of a shell.
- Setting `SHELL` silences the `JSONArgsRecommended` check, since Docker takes it as a deliberate choice of shell form. The program still runs as a child of that shell.
- Exec form does no variable substitution, so `$HOME` inside the array is not expanded. To get it, run a shell yourself, for example `["sh", "-c", "echo $HOME"]`; that shell then does the substitution.
- The array must be valid JSON: double quotes around each word, and backslashes escaped. An array that fails to parse, such as a Windows path with single backslashes, is treated as shell form.
- Once the program is PID 1, it inherits that role's special behavior and responsibilities in Linux; cleaning up exited children is one of them.
