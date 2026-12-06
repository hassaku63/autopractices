---
id: ctr-compose-no-version-key
title: Leave the obsolete top-level version key out of Compose files
domain: containers
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.docker.com/reference/compose-file/version-and-name.md
    title: Version and name top-level elements
    publisher: Docker
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The top-level `version` property is defined by the Compose Specification for backward compatibility. It is only informative and you'll receive a warning message that it is obsolete if used. Compose always uses the most recent schema to validate the Compose file, regardless of the `version` field."
    license: unknown
  - url: https://docs.docker.com/reference/compose-file/legacy-versions.md
    title: Legacy versions
    publisher: Docker
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "They are no longer actively maintained."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Do not start a Compose file with a top-level `version` key such as `version: "3.8"`. The Compose Specification keeps the key only for backward compatibility: it is purely informational, current Compose warns that it is obsolete, and the file is always validated against the newest schema whatever number is written. Write new files against the current Compose file reference, not the legacy 2.x and 3.x formats.

## Decision questions

- Does the file begin with `version:`? Delete the line; the rest of the file is read the same way without it.
- Are you choosing or avoiding a feature because of a version number (for example "this needs 3.4")? Current Compose ignores the number, so check the feature against the current Compose file reference instead.
- Is the example you are copying written for the legacy 2.x or 3.x formats? Docker moved those references to the V1 branch of the Compose repository and no longer actively maintains them; prefer the current reference.
- Does anything still run Compose older than 1.27.0? The legacy versions page says the merged Compose Specification format is implemented from that release on, so only such old installations depend on the legacy formats.

## Misuse and limits

- Removing `version` does not make an invalid file valid. Compose still checks that it can parse the file, and it warns about fields it does not recognize, for example fields from a newer Specification than the installed Compose supports.
- The key is harmless apart from the warning; finding it in an existing file is a cleanup, not a bug that changes behavior.
- Do not confuse `version` with the top-level `name` key, which is still meaningful: it sets the project name and is exposed as `COMPOSE_PROJECT_NAME`.
- The item covers the Compose file format only. It says nothing about which Docker Engine or Compose release you should run.
