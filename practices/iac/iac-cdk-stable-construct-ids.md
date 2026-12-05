---
id: iac-cdk-stable-construct-ids
title: Keep AWS CDK construct IDs and placement stable for stateful resources, since a changed logical ID replaces the resource
domain: iac
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.aws.amazon.com/cdk/v2/guide/identifiers.html
    title: Identifiers and the AWS CDK
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Therefore, if you change the logical ID of a resource, AWS CloudFormation creates a new resource with the new logical ID, then deletes the existing one."
    license: unknown
  - url: https://docs.aws.amazon.com/cdk/v2/guide/best-practices.html
    title: Best practices for developing and deploying cloud infrastructure with the AWS CDK
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Stateful resources are more sensitive to construct renaming—​renaming leads to resource replacement."
    license: unknown
  - url: https://docs.aws.amazon.com/cdk/v2/guide/refactor.html
    title: Preserve deployed resources when refactoring CDK code
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "CDK refactoring is in preview release and is subject to change."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

The CDK derives every CloudFormation logical ID from the construct's path in the tree. Rename a construct, or move it under a different parent, and its logical ID changes; CloudFormation then provisions a fresh resource and removes the old one, which can mean downtime or lost data. Keep the paths of stateful resources such as databases fixed. To wrap one in a new construct, give the wrapper the resource's old ID and the resource the ID `Default`.

## Decision questions

- Does a change rename or re-parent a construct that holds data? Run `cdk diff` and look for a replacement before deploying.
- Is a flat stack being reorganized into higher-level constructs? Give the new wrapper the construct ID the resource had, and the resource the ID `Default`; a scope can have only one such child.
- Would losing the resource's contents be harmless, say for a cache? Then a replacement is tolerable. If not, place it where renames are unlikely; the guide gives this as one more reason for a dedicated stack of stateful resources.

## Misuse and limits

- Once IDs have changed anyway, `cdk refactor` can tell CloudFormation which new logical ID corresponds to which old one. It is in preview, needs `--unstable=refactor`, and must run in a deployment of its own with no other resource changes.
- `Default` drops out of the ID only for that one component; renaming any construct between the resource and its stack still changes the logical ID.
