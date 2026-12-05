---
id: iac-s3-native-state-locking
title: Move Terraform S3 state locking from DynamoDB to use_lockfile through a dual-lock period; OpenTofu supports both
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
    retrieved_at: 2026-12-06
    quote: "Locking through Amazon DynamoDB (the `dynamodb_table` argument) is deprecated, and HashiCorp plans to remove it in a future version."
    license: unknown
  - url: https://opentofu.org/docs/language/settings/backends/s3/
    title: "Backend Type: s3"
    publisher: OpenTofu (LF Projects, LLC)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This could end up in concurrent access on the same state file."
    license: unknown
  - url: https://opentofu.org/docs/v1.10/intro/whats-new/
    title: What's new in OpenTofu 1.10?
    publisher: OpenTofu (LF Projects, LLC)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The S3 backend now supports native state locking without requiring DynamoDB, simplifying your infrastructure and reducing costs."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Since Terraform 1.11 and OpenTofu 1.10, the S3 backend can keep the state lock in the bucket itself with `use_lockfile = true`, no DynamoDB table required. Terraform has deprecated `dynamodb_table` locking, so Terraform setups should move; OpenTofu prefers the S3 lock but supports both. Move in two stages: a period with both settings, where each run must win both locks, then removal of `dynamodb_table` after all users and pipelines carry the updated backend block.

## Decision questions

- Does a new Terraform S3 backend block use `dynamodb_table`? Use `use_lockfile = true` instead; the AWS guide pairs it with `required_version = ">= 1.11"`. In OpenTofu either works, with the S3 lock preferred.
- Is an existing backend being moved off DynamoDB? Add `use_lockfile = true` next to `dynamodb_table` first, and remove the table setting in a later change.
- Is the same backend configuration run from several places that may not all update at the same moment? Leave both locks on until each of them uses the new block; OpenTofu warns that a one-step switch can let an outdated and an updated copy access the state concurrently.
- In OpenTofu, does an S3 backend block set neither option? Its docs list both as optional and say locking is off when `dynamodb_table` is not configured, so set `use_lockfile`.

## Misuse and limits

- With bucket versioning on, lock writes can pile up object versions, so OpenTofu suggests a lifecycle rule to cap how many old versions are kept.
- A run that finds the lock taken fails by default; the AWS guide shows `-lock-timeout` for waiting instead.
