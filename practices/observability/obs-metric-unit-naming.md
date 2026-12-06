---
id: obs-metric-unit-naming
title: Follow metric unit conventions at instrumentation and exposition
domain: observability
kind: contested
strength: official
status: active
sources:
  - url: https://prometheus.io/docs/practices/naming/
    title: Metric and label naming
    publisher: Prometheus Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "SHOULD have a suffix describing the unit, in plural form."
    license: unknown
  - url: https://opentelemetry.io/docs/specs/semconv/general/metrics/
    title: Semantic conventions for metrics
    publisher: OpenTelemetry Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "SHOULD NOT include the units in the metric name."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Prometheus recommends base units and plural unit suffixes in metric names, such as `_seconds`. OpenTelemetry semantic conventions normally keep the unit in instrument metadata and out of the name. Follow the convention at each interface. For Prometheus, add `_total` to accumulating counts. For OpenTelemetry, set the instrument unit, such as `s` for a duration.

## Decision questions

- For a Prometheus duration metric, does the recorded value use seconds and does the metric name identify that unit?
- For an OpenTelemetry instrument, does the recorded value match its declared UCUM unit?
- If OpenTelemetry data is exposed in OpenMetrics format, does the exposition follow the OpenMetrics naming guidance referenced by OpenTelemetry?
- If a metric has multiple series, do they measure the same quantity in the same unit?

## Misuse and limits

- OpenTelemetry's general naming guidance is marked Development. It allows units in names when the unit adds information to the name.
- Prometheus's unit suffix recommendation applies to units such as seconds and bytes. It does not require a unit suffix for every countable noun.
