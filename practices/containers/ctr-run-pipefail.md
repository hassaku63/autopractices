---
id: ctr-run-pipefail
title: Start piped Dockerfile RUN steps with set -o pipefail, under a shell that supports it
domain: containers
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.docker.com/build/building/best-practices.md
    title: Building best practices
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Docker executes these commands using the `/bin/sh -c` interpreter, which only evaluates the exit code of the last operation in the pipe to determine success. In the example above, this build step succeeds and produces a new image so long as the `wc -l` command succeeds, even if the `wget` command fails."
    license: unknown
  - url: https://docs.docker.com/reference/dockerfile.md
    title: Dockerfile reference
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: 'The `SHELL` instruction allows the default shell used for the shell form of commands to be overridden. The default shell on Linux is `["/bin/sh", "-c"]`, and on Windows is `["cmd", "/S", "/C"]`.'
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

On Linux, a shell-form `RUN` runs under `/bin/sh -c`, and only the last command of a pipe decides whether the step passes, so `RUN wget ... | wc -l` yields an image even when the download fails. Start every piped step with `set -o pipefail &&`. Some shells, such as `dash` on Debian-based images, lack that option; there, call one that has it, for example `RUN ["/bin/bash", "-c", "set -o pipefail && ..."]`.

## Decision questions

- Does any `RUN` feed one command's output into another with `|`? Without `pipefail`, an error in an earlier command of that pipe does not stop the step from succeeding.
- Which shell runs the step? Shell form uses the default shell, `["/bin/sh", "-c"]` on Linux, unless an earlier `SHELL` instruction replaced it. Docker names `dash` on Debian-based images as a shell where `-o pipefail` may be missing.
- Should the shell change for one step or for the rest of the Dockerfile? The exec form, as in the Claim, picks it for that step alone. A `SHELL` instruction such as `SHELL ["/bin/bash", "-c"]` applies to every later shell-form `RUN`, `CMD`, and `ENTRYPOINT` until the next `SHELL`. Even with bash as the shell, keep `set -o pipefail &&` on each piped step: Docker's bash exec-form example still starts with it.
- Does the exec-form command use variables such as `$HOME`? The builder does not expand them in exec form; they are expanded only because the string is handed to a shell with `-c`.

## Misuse and limits

- Write the exec form as a JSON array with double quotes around every element. A line that is not valid JSON, for example because of single quotes or a lone backslash, is not run as exec form: Docker falls back to shell form, and the step may break in ways that are hard to predict.
- A `SHELL` instruction also changes how later shell-form `CMD` and `ENTRYPOINT` run, not only `RUN`.
- This item is about Linux images. On Windows the default shell is `["cmd", "/S", "/C"]`, and Docker's best-practices page does not discuss pipes there.
