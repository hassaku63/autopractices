---
id: authz-opa-rego-v1-syntax
title: Write Rego v1 syntax for OPA 1.0 (if on rule bodies, contains on multi-value rules) and migrate old policies
domain: authorization
kind: version-dependent
strength: official
applies_to:
  opa: ">=1.0"
status: active
sources:
  - url: https://www.openpolicyagent.org/blog/announcing-opa-1-0-a-new-standard-for-policy-as-code-a6d8427ee828
    title: "Announcing OPA 1.0: A New Standard for Policy as Code"
    publisher: Open Policy Agent
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Using if for all rule definitions and contains for multi-value rules is now mandatory, not just when using the rego.v1 import. Other new keywords ( every , in ) are available without any imports."
    license: Apache-2.0
  - url: https://www.openpolicyagent.org/docs/v0-compatibility.md
    title: v0 Backwards Compatibility
    publisher: Open Policy Agent
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "This mode is intended to help users with large volumes of third party Rego stay up to date while performing a longer term migration to a OPA v1.0 compatible OPA feature set."
  - url: https://www.openpolicyagent.org/docs/v0-upgrade.md
    title: Upgrading to v1.0
    publisher: Open Policy Agent
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "To make things simpler, OPA v1.0 requires the usage of `if` and `contains` keywords when declaring rules."
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

Since OPA 1.0, a rule with a body must use `if`, and a multi-value (partial set) rule must use `contains`. The keywords `in` and `every` need no import, and several checks that used to run only in strict mode are now on by default. Old-style rules such as `allow { ... }` or `deny[msg] { ... }` fail to compile. Teams that own their policies should migrate them instead of running OPA with `--v0-compatible`.

## Decision questions

- Which OPA version loads the policy? The Rego v1 rules are the default from OPA 1.0. Before 1.0, a module gets the same restrictions when it imports `rego.v1`; OPA before 1.0 also has a `--v1-compatible` flag for producing and consuming Rego v1 bundles, and a bundle's `rego_version` manifest attribute takes precedence over that flag.
- Is the rule meant to produce a set of values (for example a list of denial messages)? Write `deny contains msg if { ... }`. Is it a single value? Write `allow if { ... }`.
- Do you control the Rego you load, or does a customer or tenant supply it? Only the second case is what `--v0-compatible` is meant for. Otherwise, migrate.
- Migrating existing policies? With an OPA 1.0 or later binary, run `opa check --v0-v1`, then `opa check --v0-v1 --strict`, rewrite with `opa fmt --write --v0-v1`, and finish with `regal lint`.
- Does the code embed OPA as a Go library? OPA 1.0 deprecates the v0 packages; import the v1 packages, for example `github.com/open-policy-agent/opa/v1/rego`.

## Misuse and limits

- Do not just add `if` to an old partial set rule. `deny[msg] if { ... }` builds an object keyed by `msg`, not a set; use `contains` when you mean a set.
- Constants and rules that only assign a value, such as `p := 1`, need no `if`. A bare reference such as `p.a` with no body and no value is no longer valid; write `p contains "a"` instead.
- OPA 1.0 rejects duplicate imports and imports that shadow each other, rejects rules or variables named `input` or `data`, and removes deprecated built-ins such as `any`, `all`, and `re_match`. Run `opa check --strict` to find these before upgrading.
- `--v0-compatible` is not a fix for a team's own policies. It exists for platforms that run third-party Rego while they migrate over a longer period.
- A bundle built by OPA v0.64.0 or later records a `rego_version` in its manifest, and the consuming OPA follows it. When producers and consumers run different versions, upgrade the producers first.
