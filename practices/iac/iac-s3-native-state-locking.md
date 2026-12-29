---
id: iac-s3-native-state-locking
title: "Set use_lockfile on S3 state backends: OpenTofu does not lock by default; replace a DynamoDB lock in two stages"
domain: iac
kind: version-dependent
strength: official
status: active
applies_to:
  terraform: ">=1.11"
  opentofu: ">=1.10"
sources:
  - url: https://docs.aws.amazon.com/prescriptive-guidance/latest/terraform-aws-provider-best-practices/backend.html
    title: Backend best practices
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Locking through Amazon DynamoDB (the `dynamodb_table` argument) is deprecated, and HashiCorp plans to remove it in a future version."
    license: unknown
  - url: https://opentofu.org/docs/language/settings/backends/s3/
    title: "Backend Type: s3"
    publisher: OpenTofu (LF Projects, LLC)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "This could end up in concurrent access on the same state file."
    license: unknown
  - url: https://opentofu.org/docs/v1.10/intro/whats-new/
    title: What's new in OpenTofu 1.10?
    publisher: OpenTofu (LF Projects, LLC)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "The S3 backend now supports native state locking without requiring DynamoDB, simplifying your infrastructure and reducing costs."
    license: unknown
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 180
---

## Claim

Give every S3 state backend a lock. An OpenTofu backend that sets neither `use_lockfile` nor `dynamodb_table` runs without one. Since Terraform 1.11 and OpenTofu 1.10, `use_lockfile = true` keeps the lock in the bucket, without DynamoDB. Terraform has deprecated `dynamodb_table`; OpenTofu supports both but prefers the S3 lock. If a DynamoDB lock exists, do not swap it in one step: a run that sets both options needs both locks, which covers the time when old copies still run.

## Decision questions

- Does an OpenTofu S3 backend block set neither option? Its docs list both as optional and say locking is off when `dynamodb_table` is not configured, so set `use_lockfile`.
- Does a new Terraform S3 backend block use `dynamodb_table`? Use `use_lockfile = true` instead; the AWS guide pairs it with `required_version = ">= 1.11"`. In OpenTofu either works, with the S3 lock preferred.
- Is an existing backend being moved off DynamoDB, from several places that may not all update at the same moment? Add `use_lockfile = true` next to `dynamodb_table`, and keep the table setting while any place still has the old block or, with Terraform, a version older than 1.11. OpenTofu warns that a one-step switch can let an outdated and an updated copy access the state concurrently.

## Misuse and limits

- With bucket versioning on, lock writes can pile up object versions, so OpenTofu suggests a lifecycle rule to cap how many old versions are kept.
- A Terraform run that finds the lock taken fails by default; the AWS guide shows `-lock-timeout` for waiting instead.
- Do not slip a lock setting into an unrelated edit; report the missing lock instead. Each working directory needs `init -reconfigure` after the backend block changes, and a copy without the new setting does not respect the S3 lock.
