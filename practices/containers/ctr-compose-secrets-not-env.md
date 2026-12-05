---
id: ctr-compose-secrets-not-env
title: Give Compose services credentials through secrets, not the environment attribute
domain: containers
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.docker.com/compose/how-tos/use-secrets.md
    title: Manage secrets securely in Docker Compose
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Environment variables are often available to all processes, and it can be difficult to track access. They can also be printed in logs when debugging errors without your knowledge."
    license: unknown
  - url: https://docs.docker.com/compose/how-tos/environment-variables/best-practices.md
    title: Best practices for working with environment variables in Docker Compose
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Be cautious about including sensitive data in environment variables."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [ctr-dockerfile-secret-mounts]
---

## Claim

Keep passwords, API keys, and similar credentials out of a Compose service's `environment` block. Docker warns that environment variables are widely visible and can leak into logs. Define each credential under the top-level `secrets` key and name it in the `secrets` list of just the services that need it; Compose then mounts it as a file at `/run/secrets/<secret_name>`.

## Decision questions

- Does some service's `environment` carry a password, API key, certificate, or token value directly? Docker's secrets page counts such data as secrets.
- Which services really need each secret? Compose hands out access service by service: a service can read a secret only when its own `secrets` list names it.
- Where does the value come from? The top-level `secrets` entry names its origin: a `file` in Docker's runtime examples, or an `environment` variable, as the page's build example does with `NPM_TOKEN`.
- Does the image read a `_FILE` form of the variable, as the mysql and wordpress services do in Docker's example with `MYSQL_PASSWORD_FILE` and `WORDPRESS_DB_PASSWORD_FILE`? Then set that variable to the path under `/run/secrets/` rather than to the value itself.
- Should only some processes inside the container read the secret? Because it arrives as a file, ordinary filesystem permissions can restrict it.

## Misuse and limits

- Only Linux containers can receive Compose secrets. The mount is one file per secret, which a Windows container cannot take, since it bind-mounts whole directories and nothing smaller.
- A `_FILE` variable helps only in an image that reads it. Per Docker, that is an image-side habit, not something every image supports; the official mysql and postgres images are its examples.
- Moving the values into an `env_file` does not avoid the problem: Docker's warning is about environment variables in general, not only the `environment` key.
- This item covers what a container receives at runtime. Secrets needed while building an image go under the service's `build.secrets`; inside the Dockerfile, see `ctr-dockerfile-secret-mounts`.
