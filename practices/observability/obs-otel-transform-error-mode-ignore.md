---
id: obs-otel-transform-error-mode-ignore
title: Set error_mode explicitly in the OpenTelemetry Transform processor; since v1 it defaults to ignore, not propagate
domain: observability
kind: version-dependent
strength: consensus
applies_to:
  opentelemetry-collector-contrib: ">=1.6.0"
status: draft
sources:
  - url: https://opentelemetry.io/blog/2026/transform-processor-v1/
    title: Transform processor reaches v1
    publisher: OpenTelemetry Authors (Tyler Helmuth, Grafana Labs)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-29
    quote: "With propagate , one failing statement dropped the whole payload, valid data included. If you depend on propagate , set it explicitly."
    license: CC-BY-4.0
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 90
---

## Claim

The OpenTelemetry Collector's Transform processor is stable from opentelemetry-collector-contrib v1.6.0, and its `error_mode` now defaults to `ignore` rather than `propagate`. Under `ignore`, every statement or condition that fails produces a warn-level log entry. Under `propagate`, a single failing statement discards the entire payload, including its valid data. Set `propagate` explicitly where a pipeline depends on it. When upgrading, replace `flatten_data` with `flatten.log` and stop passing the removed feature gates `processor.transform.defaultErrorModeIgnore` and `processor.transform.ConvertBetweenSumAndGaugeMetricContext`.

## Decision questions

- Does this pipeline rely on a failing statement to stop the payload? Write `error_mode: propagate` in the configuration, because an unset field now means `ignore`.
- Under `ignore`, how will you see a statement that fails? The processor emits no metrics of its own, so failures appear only in the warn-level logs, next to the metrics the Collector produces for every processor: `otelcol_processor_incoming_items`, `otelcol_processor_outgoing_items`, and `otelcol_processor_internal_duration`. Metrics that count failed statements and conditions are planned (issue #52158), not shipped.
- Under `propagate`, where do the errors show? Watch the `otelcol_receiver_refused_*` metrics on the receiver that feeds the pipeline.
- Does the Collector's command line or configuration still pass either removed feature gate? Remove it before the upgrade, as the post asks.
- Is the upgrade a jump across several releases? Read the contrib changelog entries for `processor/transform` between the current version and v1.6.0.
- Which statement style should new configuration use? Both the flat list, where the processor infers the OTTL context from the paths, and statements grouped under an explicit `context` are part of v1. The post recommends the context.path style, because it is the style the project will keep in an eventual v2.
- Does a statement not do what you expect? Set the Collector's log level to `debug`: OTTL then logs the context it inferred for each statement group, the data before and after each statement, and the result of each condition.

## Misuse and limits

- The post says the default changed in the releases leading up to v1 and does not name the release. For a Collector older than v1.6.0, check the `processor/transform` changelog entries instead of assuming either default.
- The v1 compatibility promise freezes the configuration fields for all of 1.x, but some features behind them stay outside the guarantee: the profiles signal behind `processor.transform.enableProfiles`, which is enabled by default, and log flattening, which still needs the alpha `transform.flatten.logs` feature gate even though `flatten.log` is frozen.
- The context.path recommendation is not a requirement for 1.x: a working configuration in the other style does not need to be rewritten to stay on 1.x.
