---
id: iac-refactor-with-moved-blocks
title: Record Terraform and OpenTofu address changes in moved blocks instead of accepting a destroy and re-create
domain: iac
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://opentofu.org/docs/language/modules/develop/refactoring/
    title: Refactoring
    publisher: OpenTofu (LF Projects, LLC)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Therefore by default OpenTofu understands moving or renaming an object as an intent to destroy the object at the old address and to create a new object at the new address."
    license: unknown
  - url: https://docs.aws.amazon.com/prescriptive-guidance/latest/terraform-aws-provider-best-practices/structure.html
    title: Best practices for code base structure and organization
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Use configuration blocks instead of `terraform state` commands to change what Terraform manages."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

OpenTofu ties each object in state to its address, and the AWS guide warns of the same destroy-and-recreate outcome for Terraform. Renaming a resource or module call, or moving a resource across a module boundary, gives it a new address, which by default plans a destroy and a fresh create. Write a `moved` block for each such change rather than running `terraform state mv`: it is reviewed with the code, and the resulting plan is a move, not a replacement.

## Decision questions

- Does a change rename a resource or module call, move a resource into or out of a module, or switch a single resource to `count` or `for_each`? Add a `moved` block from the old address to the new one. For `count`, OpenTofu would move the object to instance zero on its own, but its docs still recommend writing the block so later readers see the change.
- Before applying, read the plan: the AWS guide's check is that it reports the object moving and nothing being destroyed.
- Does a shared module drop an old `moved` block? Keep it; callers still on a version before the move would otherwise plan to delete the object.
- Is the goal to stop managing a resource, or to adopt one that already exists? The AWS guide points to `removed` blocks (Terraform 1.7+, with `destroy = false` to keep it running) and `import` blocks (Terraform 1.5+) instead of state commands.

## Misuse and limits

- `moved` blocks need Terraform 1.1 or later, according to the AWS guide.
- The OpenTofu page says removing old `moved` blocks can be safe in a private module once every user has applied the version with the move, but still urges caution. Some changes cannot be recorded at all, such as turning a managed resource into a data resource.
- To move an object twice, chain the blocks so each new one starts where the previous one ended.
