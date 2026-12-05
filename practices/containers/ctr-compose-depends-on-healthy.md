---
id: ctr-compose-depends-on-healthy
title: Wait for a Compose dependency to be ready with condition service_healthy, not a plain depends_on list
domain: containers
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.docker.com/compose/how-tos/startup-order.md
    title: Control startup and shutdown order in Compose
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "On startup, Compose does not wait until a container is \"ready\", only until it's running."
    license: unknown
  - url: https://docs.docker.com/reference/compose-file/workload-spec.md
    title: Workload specification
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "With short syntax, Compose does not wait for dependency services to be \"healthy\" before starting a dependent service."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

A plain `depends_on` list only sets the order: Compose starts the dependency first, then the dependent, without checking that the dependency can serve yet. When the dependent needs it ready, for example a database that must accept connections, give the dependency a `healthcheck` and write the entry in the long form with `condition: service_healthy`. When the dependency has to finish successfully before the dependent starts, use `condition: service_completed_successfully`.

## Decision questions

- Is the dependency only named in a list under `depends_on`? That short form means the same as `condition: service_started`: Compose makes sure the container was started and nothing more.
- Can the dependency be running while it still cannot do its job, as a relational database is while its own services start up? Change that entry to the long form with `condition: service_healthy`.
- Does the dependency have a health check for Compose to wait on? A `HEALTHCHECK` defined in its image already counts. If the image has none, or its values do not fit, set `healthcheck` on the service in the Compose file. Docker's own PostgreSQL example uses `pg_isready` as the test.
- Should the dependency run to its end and exit with success first? Use `condition: service_completed_successfully`.
- When Compose itself restarts or updates the dependency, for example through `docker compose restart`, should the dependent be restarted too? Add `restart: true` to the entry. It does not cover the container runtime restarting a container that died.
- Can the dependent start without the dependency? With `required: false`, Compose just warns if the dependency is not started or not available; `required` is `true` unless set.

## Misuse and limits

- `service_healthy` means the dependency's `healthcheck` passed, so the wait is only as good as what that check tests.
- Ordering that comes from `links`, `volumes_from`, or `network_mode: "service:..."` does not wait for readiness either. The way Docker documents to detect a ready dependency is `condition`, which only the long `depends_on` syntax offers.
- A service can list only other services under `depends_on`, never a Compose job. Jobs differ: they may wait on services or on other jobs, and a scheduled job started by Docker Engine has its `depends_on` ignored.
- The same dependency order applies when Compose removes services: the dependent goes first.
