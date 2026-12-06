---
id: k8s-memory-limit-cpu-limit
title: Never let a Kubernetes memory limit exceed the memory request, and weigh CPU throttling before setting CPU limits
domain: kubernetes
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://kubernetes.io/docs/concepts/security/security-checklist/
    title: Security Checklist
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Caution: Memory limit superior to request can expose the whole node to OOM issues."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Every workload should carry a memory limit, and that limit must not exceed the memory request. A Pod allowed to use more memory than it requested can expose the whole node to out-of-memory issues. The security checklist names a cost of CPU limits: they throttle the process, which can hurt autoscaling and keep the process from using spare CPU. The checklist suggests CPU limits in particular for sensitive workloads.

## Decision questions

- Is `limits.memory` larger than `requests.memory`? Raise the request or lower the limit until they match or the limit is the smaller one.
- Is there no memory limit at all? Add one, so a malicious or compromised Pod cannot exhaust a node's memory.
- Is a CPU limit being set? Check whether throttling would interfere with the workload's autoscaling or its use of idle CPU, and weigh that against the protection the limit gives.

## Misuse and limits

- The security checklist page argues from security, as protection against denial of service by hostile or breached workloads; it adds that an admission controller can enforce a limits policy.
- The page is not uniform on CPU: its prose section recommends limiting both resources, while its checklist line treats CPU limits as a possibility for sensitive workloads. It does not say which workloads are sensitive.
