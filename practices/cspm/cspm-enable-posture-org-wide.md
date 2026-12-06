---
id: cspm-enable-posture-org-wide
title: Enable posture checks centrally and verify account, region, and data coverage
domain: cspm
kind: review-lens
strength: official
status: active
sources:
  - url: https://docs.cloud.google.com/security-command-center/docs/activate-scc-overview
    title: Overview of activating Security Command Center
    publisher: Google Cloud
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "When you activate Security Command Center at the project level, Security Command Center's access to logs, data, and other resources is limited to the project in which it is activated."
    license: CC-BY-4.0
  - url: https://docs.aws.amazon.com/securityhub/latest/userguide/accounts-orgs-auto-enable.html
    title: Automatically enabling Security Hub CSPM in new organization accounts
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "To generate control findings for enabled standards, the accounts in the OU must have AWS Config enabled and configured to record required resources."
    license: unknown
  - url: https://docs.aws.amazon.com/securityhub/latest/userguide/central-configuration-intro.html
    title: Understanding central configuration in Security Hub CSPM
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Configuration policies take effect in the home Region and all linked Regions."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Use organization-level activation or centrally managed configuration when posture checks are meant to cover the whole organization. Before treating findings as organization-wide, verify which accounts and regions the configuration covers and whether the checks receive the required resource data.

## Decision questions

- Does a Google Cloud Security Command Center deployment cover the organization or one project? Check for detection services that need data outside the project before relying on project-level findings.
- Which existing and future AWS accounts are covered by the Security Hub CSPM configuration? Check the policy association at the root or organizational unit, then check exceptions for accounts that are self-managed or use another policy.
- Under central configuration, are the AWS Regions in use included among the home and linked Regions? For an opt-in Region, check that the account has activated it. Under local auto-enablement, check each Region where accounts run.
- Does AWS Config record the resource types required by the Security Hub CSPM standards and controls you enabled?

## Misuse and limits

- AWS Security Hub CSPM local auto-enablement covers new accounts in the current Region. Check existing accounts and other Regions separately if you use it.
- Central activation alone does not establish that each finding type can be generated. Check the data prerequisites for the controls before judging coverage.
