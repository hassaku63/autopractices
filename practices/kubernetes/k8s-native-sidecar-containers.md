---
id: k8s-native-sidecar-containers
title: Define sidecars as initContainers with restartPolicy Always, not as extra entries in containers
domain: kubernetes
kind: version-dependent
strength: official
applies_to:
  kubernetes: ">=1.29"
status: active
sources:
  - url: https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/
    title: Sidecar Containers
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "If an init container is created with its restartPolicy set to Always, it will start and remain running during the entire life of the Pod."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

For a helper that must run for the whole life of a Pod, such as a log shipper or proxy, list it under `initContainers` with `restartPolicy: Always`. Kubernetes then treats it as a sidecar: it starts before the app containers, keeps running, stops after them (sidecars in the reverse of their order in the Pod spec), and does not keep a Job from completing. The feature is on by default since v1.29 and stable since v1.33.

## Decision questions

- Must the helper be up before the app starts, or stay up while the app drains on shutdown? Then make it a sidecar. Plain `containers` entries start and stop with no ordering guarantee between them.
- Is the workload a Job or CronJob? A sidecar does not keep the Job from completing once the main container has finished.
- Does a later init container depend on the sidecar being ready? The kubelet starts the next entry in `initContainers` only after the sidecar is marked started, which means its `startupProbe` succeeded, or its process is running when there is no startup probe. Add a startup probe if "process running" is not enough.
- Should the sidecar gate traffic to the Pod? A `readinessProbe` on a sidecar is used for the Pod's ready state, so a failing sidecar marks the Pod not ready.
- Does the cluster run a version older than v1.29, or one where the `SidecarContainers` feature gate is off? Then `restartPolicy` on an init container is not available, and plain `containers` is the fallback.

## Misuse and limits

- Plain `containers` is still the right choice when every container is needed for the Pod to work and start or stop order does not matter; this item is about helpers that need ordering.
- Kubernetes treats a sidecar's graceful termination as less important: if app containers use the whole grace period, sidecars can be killed with SIGKILL. Non-zero sidecar exit codes at Pod termination are expected; do not alert on them.
- Sidecar resource requests add to the Pod's requests for scheduling, and their position in `initContainers` relative to regular init containers can change the Pod's effective request, because a sidecar listed before an init container is already running when that init container starts, so their requests are counted together.
- Changing a sidecar's image restarts that container, not the whole Pod.
- `restartPolicy: Always` on an init container is what makes it a sidecar; without it the entry is a regular init container that must exit before the app starts.
