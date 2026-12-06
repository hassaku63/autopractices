---
id: obs-metric-label-cardinality
title: Keep unbounded values out of Prometheus metric labels
domain: observability
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://prometheus.io/docs/practices/naming/
    title: Metric and label naming
    publisher: Prometheus Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "such as user IDs, email addresses, or other unbounded sets of values."
    license: unknown
  - url: https://prometheus.io/docs/practices/instrumentation/
    title: Instrumentation
    publisher: Prometheus Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "As a general guideline, try to keep the cardinality of your metrics below 10"
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Keep user IDs, email addresses, and other values without a fixed set out of Prometheus labels. Prometheus records a separate series for every distinct combination of label values, so adding one dimension can multiply the cost in memory, CPU, storage, and network traffic. Omit labels unless a query needs them.

## Decision questions

- What query needs this label? Can it group requests by a fixed set of routes instead of recording paths with IDs in them?
- How many label combinations can one instance produce, and how many instances will expose the metric? Estimate both from production traffic, not the values seen in development.
- Does the design stay near Prometheus's fewer-than-10 combinations rule of thumb per metric? Treat that as the design target; a much larger count (on the order of 100 combinations) is a separate overload signal that should trigger removing dimensions or moving per-entity analysis to a general-purpose processing system.

## Misuse and limits

- The Prometheus guide gives fewer than 10 combinations as a rule of thumb. Treat it as a design target, and consider how many metrics and instances would incur the cost.
- Creating a different metric name per entity moves the growing set of values into the name and still creates separate series.
