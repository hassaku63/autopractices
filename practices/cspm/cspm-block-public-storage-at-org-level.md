---
id: cspm-block-public-storage-at-org-level
title: Enforce object storage public access prevention at the highest level that fits
domain: cspm
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.cloud.google.com/storage/docs/public-access-prevention
    title: Public access prevention
    publisher: Google Cloud
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "To provide the most security to your resources, enforce public access prevention at the highest possible level of your organization."
    license: CC-BY-4.0
  - url: https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_s3.html
    title: Amazon S3 policies
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Accounts joining an organization will automatically inherit any Amazon S3 policies based on their location in the organization hierarchy."
    license: unknown
  - url: https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_s3_best_practices.html
    title: Best practices for using Amazon S3 policies
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Before implementing organization-level policies, identify accounts that require public Amazon S3 buckets for legitimate business purposes (such as static website hosting)."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Set an inherited organization-level public-access policy when most buckets should be private—for example Google Cloud public access prevention or AWS Organizations S3 policies. Before enforcing it, identify workloads that require public buckets and choose a policy scope that preserves those uses without leaving unrelated buckets outside the guardrail.

## Decision questions

- Which projects or accounts actually need public buckets, for example for static website hosting? In Google Cloud, identify the project that needs the exception. In AWS, plan which accounts or organizational units the S3 policy should cover, or consolidate the public buckets into dedicated accounts.
- Where will a new account or project land in the hierarchy? Check the policy it would inherit there.
- After changing an AWS S3 policy, do representative accounts below the affected level have the intended effective policy? Inspect the effective policy rather than relying on the attachment alone.

## Misuse and limits

- Google Cloud public access prevention blocks access through existing public IAM and ACL grants while it applies. Turning it off can make those grants effective again. Review the grants before changing enforcement in either direction.
- A fix at one bucket can address the immediate exposure. Check the inherited policy before concluding that other buckets are protected.
