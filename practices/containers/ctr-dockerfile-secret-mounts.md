---
id: ctr-dockerfile-secret-mounts
title: Pass build-time secrets with RUN --mount=type=secret, never through ARG or ENV
domain: containers
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.docker.com/reference/build-checks/secrets-used-in-arg-or-env.md
    title: SecretsUsedInArgOrEnv
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "setting secrets in a Dockerfile using `ENV` or `ARG` is insecure because they persist in the final image."
    license: unknown
  - url: https://docs.docker.com/reference/dockerfile.md
    title: Dockerfile reference
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This mount type allows the build container to access secret values, such as tokens or private keys, without baking them into the image."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [docker-build-checks:SecretsUsedInArgOrEnv]
---

## Claim

Do not put credentials in `ARG` or `ENV`. Their values stay in the final image, and build arguments also show up in `docker history` and in `max` mode provenance attestations. Use a secret mount instead: it gives one `RUN` instruction access to the secret and does not store it in the image. A secret mount is a file by default. Since Dockerfile v1.10.0, the `env` option can expose it as an environment variable instead of, or alongside, the file.

## Decision questions

- Does any `ARG` or `ENV` in the Dockerfile hold a token, password, private key, or cloud credential, even if only for a single step?
- Does the step that needs the secret read it from a file (then mount it at a `target` path) or from an environment variable (then use `env=` with Dockerfile v1.10.0 or later)?
- Does the build invocation pass the secret with `docker buildx build --secret id=...`, taking it from a file (`src=`) or from the caller's environment (`env=`)?
- Should the build fail when the secret is missing? Then set `required=true` on the mount, because by default a missing secret does not stop the build.
- Is the `SecretsUsedInArgOrEnv` build check enabled in CI, so a new secret-like `ARG` or `ENV` is reported?

## Misuse and limits

- The build check matches on key names only. A secret held in an innocent-looking name such as `ARG CONFIG` is not reported, and a name that only looks secret-like may be reported when it is not a secret.
- A secret mount only keeps the secret out of the image if the `RUN` step does not write it into a layer, for example by copying it into a config file or echoing it into the filesystem.
- Changing `ARG` to a secret mount does not remove a secret already pushed in an older image or layer; rotate that credential.
- Secrets needed at container runtime are outside this item; this covers build time only.
