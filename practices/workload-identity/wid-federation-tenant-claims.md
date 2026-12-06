---
id: wid-federation-tenant-claims
title: When trusting a multi-tenant OIDC issuer, check tenant and workload claims on stable IDs, not just the issuer
domain: workload-identity
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.cloud.google.com/iam/docs/best-practices-for-using-workload-identity-federation
    title: Best practices for using Workload Identity Federation
    publisher: Google Cloud
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "When you use these identity providers, it's insufficient to let Workload Identity Federation check a token's issuer URL to ensure that it comes from a trusted source and that its claims can be trusted."
    license: CC-BY-4.0
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/concepts/security/openid-connect
    title: OpenID Connect - GitHub Docs
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "To validate the token, the cloud provider checks if the OIDC token's subject and other claims are a match for the conditions that were preconfigured on the cloud role's OIDC trust definition."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Some OIDC issuers, such as GitHub Actions and Terraform Cloud, use one issuer URL for every tenant, so a valid issuer only proves the token came from that platform. A trust policy that exchanges such tokens for cloud credentials must also check claims that name your organization and workload. Base those checks on attributes that users cannot edit and that are never reused later, such as numeric IDs, rather than names or emails.

## Decision questions

- Does the issuer serve many customers under one URL? If so, which claim in the token names your tenant (for GitHub, the repository owner or its ID; for Terraform Cloud, the organization)?
- Does the trust condition or role binding pin both the tenant and the specific workload (for example repository plus environment or branch in the subject), or only the issuer and audience?
- Are the attributes you match on immutable and never reused? Google warns that attributes a user can modify let one identity pose as another, and that a binding outlives a deleted user, so a reused attribute such as an email address can hand the binding to a new user; Google recommends unique IDs instead. GitHub states that repositories created after July 15, 2026 get a default subject format that includes owner and repository IDs; older repositories may still use the name-based format.
- If you match a name pattern with wildcards, can a different tenant or a new repository satisfy it?
- Who may change the attribute mapping or condition? Changing it can silently change who receives the credentials.

## Misuse and limits

- Checking the audience does not replace a tenant check. Google recommends the provider URL as the audience so that tokens issued for some other API cannot be replayed (a confused deputy attack), and separately recommends an attribute condition for multi-tenant providers, because their issuer URL does not identify your organization.
- Do not grant access to every identity in a federation pool and rely on the issuer alone; grant the role to specific subjects or attribute sets.
- A single-tenant issuer (your own identity provider, or a per-cluster Kubernetes issuer) is identified by its issuer URL, so the tenant risk here does not apply. You still need to check the workload claims and use stable attributes.
- Custom claims such as GitHub repository custom properties are set by organization admins. They are useful for attribute-based conditions, but count them as only as trustworthy as the people who can edit those properties.
- This item covers the trust-policy side. How a specific cloud expresses the condition (Google attribute conditions, AWS role trust policy conditions, Azure federated credential subjects) is out of scope.
