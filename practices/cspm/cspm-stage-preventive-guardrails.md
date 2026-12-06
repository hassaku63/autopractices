---
id: cspm-stage-preventive-guardrails
title: Test preventive organization policies before enforcing them broadly
domain: cspm
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html
    title: Service control policies (SCPs)
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "AWS strongly recommends that you don't attach SCPs to the root of your organization without thoroughly testing the impact that the policy has on accounts."
    license: unknown
  - url: https://docs.cloud.google.com/organization-policy/test-policies
    title: Test organization policies
    publisher: Google Cloud
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "An organization policy in dry-run mode is created and enforced similarly to other organization policies, and violations of the policy are audit logged, but the violating actions aren't denied."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Before enforcing a preventive policy across the organization, test how it affects workloads that need the actions it can deny. Use a dry run and inspect would-be denials where supported. For an AWS service control policy, test on an organizational unit: move a few accounts first, confirm required actions still work, then move more before attaching the policy to the root. When Google Cloud dry-run is unavailable, stage first on a non-production folder or project.

## Decision questions

- Does Google Cloud dry-run mode support this constraint? If so, which audit log entries show operations allowed by the live policy that the proposed policy would deny? If dry-run is unavailable, which non-production folder or project will take the policy first?
- Which AWS accounts will enter the test unit first? Check service last accessed data or CloudTrail for actions those accounts use, then verify that the workloads can still perform the operations they require before moving more accounts.

## Misuse and limits

- Google Cloud dry-run mode supports custom constraints, managed constraints, and specific legacy managed constraints. Check the published list before planning to use dry-run mode for a legacy constraint.
- An AWS service control policy sets a permissions limit. An action within that limit still needs a grant from an applicable permissions policy.
