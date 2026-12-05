# ADR 0001: Scope, upstream role, and principles

- Status: Accepted
- Date: 2026-12-05

## Context

AI coding harnesses (agent instructions, skills, checks, CI) need practices that are correct for the versions in use. Practices go stale: links rot, versions change, platforms change defaults. Earlier attempts by the owner to keep such knowledge in each project, or in a combined "collect and distribute" repository, detected staleness but stalled before anyone acted on the findings.

A separate repository, hassaku63/ai-dev-methodologies, used to select practices for target repositories and distribute them as Claude Code plugins. The owner deleted it on 2026-12-05, judging that this repository can take its place.

## Decision

### Scope

This repository is **upstream**. It does:

1. Watch public primary sources and find candidate practices.
2. Write practice items, each claim pinned to its sources.
3. Re-verify items on a schedule and propose updates.
4. Write syntheses across items (meta-analysis).
5. Publish versioned exports for consumers, including Claude Code plugins generated from items without per-target selection.
6. Check and improve its own mechanisms.

It does not:

- Adopt practices into target repositories (selecting items for a target, mapping tables, checks in target repositories). This is downstream work, done by consumers of the exports. Choosing which exports or plugins to install is the consumer's selection.
- Record general knowledge that models already follow without being told.
- Record facts specific to a particular repository or organization.
- Collect non-public information. Sources are public only.

### Principles

Each principle must be enforced by a machine check or covered by a scheduled audit. A principle that is neither is removed.

1. Do not write a claim without opening its source. Do not update a verification date without opening the source.
2. Include only four kinds of practice: version-dependent, contested (state the position), common anti-pattern, review lens.
3. Cap the number of items per domain. Over the cap, merge or drop. Record dropped items and the reason.
4. Keep the edit date and the verification date in separate fields.
5. Machines derive targets and check form, links, deadlines, and source changes. An LLM judges meaning, such as whether a source change affects a claim.
6. Every detection must have a path to resolution: one issue per item, picked up by a rule, not one overwritten report.
7. Separate the writer from the verifier. The verifier has no write access and does not share the writer's context.
8. Assume the mechanisms themselves go stale. When models change, check which parts are no longer needed.

## Consequences

- Downstream consumers depend on versioned exports, such as plugins, not on the repository layout.
- New domains are added only after the pilot domains complete a full loop.
