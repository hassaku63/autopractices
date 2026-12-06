---
id: sre-alert-on-symptoms
title: Page on user-visible symptoms that require action
domain: sre
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://prometheus.io/docs/practices/alerting/
    title: Alerting
    publisher: Prometheus Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Only page on latency at one point in a stack."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [sre-multiwindow-burn-rate-alerts]
---

## Claim

Page the on-call responder when users are experiencing errors or slow requests that call for intervention. Measure the symptom near the user-facing end of the stack, and link to dashboards that help identify the responsible component. Do not page on component metrics when a service-level alert already covers their effect; use those metrics for diagnosis.

## Decision questions

- What would a user notice when the alert fires, and what can the responder do?
- Would an alert at another layer page the responder for the same latency or errors? Keep one page when both alerts describe the same problem.
- Could high-volume traffic hide a failure that affects a low-volume request type? Check whether that traffic needs its own alert.
- Does the alert link to the dashboard that shows which component is failing? Can the threshold or duration tolerate a brief spike that requires no intervention?

## Misuse and limits

- Page on a failure without immediate user impact if it still needs intervention, such as a service approaching its capacity limit.
- For offline processing or batch jobs, check when a delay or missed run starts to affect users. For an online service, request latency is an example of a user-visible symptom.
