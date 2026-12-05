---
id: wid-k8s-no-token-secrets
title: Get Kubernetes service account tokens from TokenRequest, not from long-lived token Secrets
domain: workload-identity
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://kubernetes.io/docs/concepts/security/service-accounts/
    title: Service Accounts | Kubernetes
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Service Account Token Secrets (not recommended): You can mount service account tokens as Kubernetes Secrets in Pods. These tokens don't expire and don't rotate."
    license: CC-BY-4.0
  - url: https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/
    title: Managing Service Accounts | Kubernetes
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Although the manual mechanism for creating a long-lived ServiceAccount token exists, using TokenRequest to obtain short-lived API access tokens is recommended instead."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

Do not create a `kubernetes.io/service-account-token` Secret to give a workload, CI job, or external tool a token. Such a token never expires and is never rotated, so a leak stays useful until someone deletes the Secret. Since 1.22, Pods already receive a projected token that the kubelet fetches through TokenRequest and refreshes on its own. For anything else, request a time-bound token through TokenRequest, for example with `kubectl create token`.

## Decision questions

- Does the process run inside a Pod and only talk to the API server? Then the default projected token is enough; nothing needs to be created.
- Does it need the token at a different path or for an audience other than the API server? Use a `serviceAccountToken` projected volume source, or call TokenRequest from the application (a sidecar can do this for an app that knows nothing about Kubernetes).
- Does it run outside the cluster? Kubernetes lists ways to authenticate to the API server without service account tokens: OIDC tokens from your identity provider, accounts from an external IAM service such as a cloud provider, or client certificates issued through the CertificateSigningRequest API. If a service account token is still needed, request a short-lived one each time instead of storing a permanent one.
- If a permanent token is truly unavoidable, who owns it, where is it stored, and how will it be revoked (deleting the Secret)?
- Does anything that validates these tokens use offline OIDC checks? Those keep accepting a bound token until it expires, even after its Pod is deleted; TokenReview rejects it at once.

## Misuse and limits

- The legacy token cleaner does not make token Secrets safe. It only touches tokens that were generated automatically before 1.24 (those listed in the ServiceAccount's `secrets` field), that no Pod mounts, and that went unused for the cleanup period (one year by default). Manually created token Secrets are never cleaned up.
- Listing a manually created token Secret in the ServiceAccount's `secrets` field makes the cleaner treat it as auto-generated, so it can be invalidated and deleted.
- A short-lived token cannot be revoked one by one: there is no record of issued tokens. To cut one off early, delete the Pod it is bound to, or delete and recreate the ServiceAccount, which invalidates every token issued for it.
- Short lifetime limits the damage of a leak; it does not replace least-privilege RBAC for the ServiceAccount, or `automountServiceAccountToken: false` for Pods that never call the API.
- Clusters older than 1.22 still mount a static Secret token into Pods by default; this item assumes a current cluster.
