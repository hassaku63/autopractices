---
id: k8s-no-ingress-nginx
title: Do not target the retired Ingress NGINX controller in new manifests; prefer Gateway API
domain: kubernetes
kind: anti-pattern
strength: official
status: draft
sources:
  - url: https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/
    title: "Ingress NGINX Retirement: What You Need to Know"
    publisher: Kubernetes SIG Network and Security Response Committee (Tabitha Sable)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Best-effort maintenance will continue until March 2026. Afterward, there will be no further releases, no bugfixes, and no updates to resolve any security vulnerabilities that may be discovered."
    license: CC-BY-4.0
  - url: https://kubernetes.io/docs/concepts/services-networking/ingress/
    title: Ingress | Kubernetes
    publisher: The Kubernetes Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The Kubernetes project has no plans to remove Ingress from Kubernetes. The Ingress API is no longer being developed, and will have no further changes or updates made to it."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

Do not write new manifests or charts that depend on the community Ingress NGINX controller (`ingressClassName: nginx`, `nginx.ingress.kubernetes.io/*` annotations). The project was retired in March 2026 and will ship no fixes, including security fixes. Kubernetes now points users to Gateway API; the Ingress API remains stable but frozen. Write Gateway and HTTPRoute resources, or, where Ingress is required, target a maintained controller and use only the annotations it documents.

## Decision questions

- Is this new routing configuration, or a change to an existing cluster? For new work, start from Gateway API resources. For an existing cluster, first check whether Ingress NGINX is running (the announcement suggests listing Pods across all namespaces with the label selector `app.kubernetes.io/name=ingress-nginx`) and plan a migration rather than adding more Ingress objects for it.
- Does the target cluster already run a Gateway API implementation, and which one? Ask before writing Gateway manifests, because the class name and supported features depend on it.
- Must the configuration stay on the Ingress API (for example, a platform or chart that only accepts Ingress)? Then pick a controller that is still maintained, set `ingressClassName` to the class that controller provides, and check its documentation for which annotations it honors.
- Does the existing configuration rely on controller-specific behavior, such as raw NGINX configuration injected through snippet annotations? Each such use needs an explicit replacement, not a mechanical copy, when moving to another controller or to Gateway API.

## Misuse and limits

- Retirement does not switch anything off: existing installations keep serving traffic, and the Helm charts and images stay downloadable. That makes the controller easy to install by habit; availability is not a sign that it is supported.
- The retirement concerns one controller implementation, not the Ingress API. Ingress objects remain generally available and Kubernetes has no plans to remove them, so replacing a working Ingress with Gateway API is a recommendation, not a forced migration.
- Ingress NGINX (the Kubernetes community project) is easy to confuse with other NGINX-based controllers that have their own maintainers and annotation prefixes. This item is about the retired community project only; judge other controllers by their own support status.
- An annotation from one controller does nothing, or something different, on another. Moving to a new controller while keeping `nginx.ingress.kubernetes.io/*` annotations silently drops that behavior.
- The `ingressClassName` values in the Kubernetes documentation examples are placeholders, not the name of a real controller.
