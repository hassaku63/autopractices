---
id: k8s-rbac-hidden-escalation
title: Review Kubernetes RBAC grants for what they imply, not only what they name
domain: kubernetes
kind: review-lens
strength: official
status: active
sources:
  - url: https://kubernetes.io/docs/concepts/security/rbac-good-practices/
    title: Role Based Access Control Good Practices
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "It is also important to note that list and watch access also effectively allow for users to reveal the Secret contents."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When reviewing a Role or ClusterRole, ask what each rule makes possible, not only what it lists. A rule that omits `get` on Secrets but allows `list` or `watch` still exposes their values. A `*` grants every resource type, including types installed later. The right to create Pods in a namespace, directly or through workloads that create them, reaches whatever those Pods can mount and whatever any service account there may call.

## Decision questions

- Does the role allow `list` or `watch` on Secrets? Treat it as able to read every Secret in its scope.
- Does any rule use `*` for resources? Name the specific resources the subject needs, since resource types added to the cluster later will fall under the wildcard too.
- Can the subject create Pods, Deployments, Jobs, or other workload resources in a namespace? Count the Secrets, ConfigMaps, and volumes there, and the permissions of every service account there, as part of what it can reach.
- Is a ClusterRoleBinding used where the access is needed only in one namespace? Bind with a RoleBinding in that namespace instead.

## Misuse and limits

- Tight roles within a namespace still matter, yet a namespace is the real trust boundary here: anyone able to create workloads in it reaches much of what it holds, so keep workloads of different trust levels in separate namespaces.
- Where untrusted users can create Pods, the Kubernetes RBAC good practices page recommends enforcing the Baseline or Restricted Pod Security Standard, because privileged Pods can lead to node access.
- That page lists further escalation risks not covered here, such as creating PersistentVolumes and the `escalate`, `bind`, and `impersonate` verbs.
