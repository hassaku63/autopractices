---
id: wid-k8s-no-automount-token
title: Disable automatic service account token mounts for Kubernetes Pods that do not need them
domain: workload-identity
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://kubernetes.io/docs/concepts/security/rbac-good-practices/
    title: RBAC Good Practices | Kubernetes
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Avoid the default auto-mounting of service account tokens by setting automountServiceAccountToken: false."
    license: CC-BY-4.0
  - url: https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/
    title: Configure Service Accounts for Pods | Kubernetes
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If both the ServiceAccount and the Pod's .spec specify a value for automountServiceAccountToken, the Pod spec takes precedence."
    license: CC-BY-4.0
  - url: https://kubernetes.io/docs/concepts/security/security-checklist/
    title: Security Checklist | Kubernetes
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Service account tokens should not be mounted into pods that do not require them."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [wid-k8s-no-token-secrets]
---

## Claim

Set `automountServiceAccountToken: false` for a Pod that has no use for its service account token. Put the setting on the ServiceAccount to establish a default for its Pods, or set it on the Pod when this workload needs a different value.

## Decision questions

- Does anything in the Pod use the token, for example to call the Kubernetes API? Check the workload's requirements before removing the mount.
- Which value takes effect for this Pod? Check the Pod spec first, then the ServiceAccount if the Pod leaves the field unset.

## Misuse and limits

- A ServiceAccount-level setting is a default. A Pod can override it, and workloads that need a service account token can still mount one.
- Use time-bound credentials for workloads that need a token. See `wid-k8s-no-token-secrets` for how to obtain them.
