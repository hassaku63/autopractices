---
id: obs-otel-transform-error-mode-ignore
title: Set the Transform processor's error_mode to propagate yourself when a failing statement must refuse the payload
domain: observability
kind: version-dependent
strength: consensus
applies_to:
  opentelemetry-collector-contrib: ">=1.6.0"
status: active
sources:
  - url: https://opentelemetry.io/blog/2026/transform-processor-v1/
    title: Transform processor reaches v1
    publisher: OpenTelemetry Authors (Tyler Helmuth, Grafana Labs)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-29
    quote: "The change most users will notice is the default error_mode, which is now ignore instead of propagate. With propagate, one failing statement dropped the whole payload, valid data included. If you depend on propagate, set it explicitly."
    license: CC-BY-4.0
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 90
---

## Claim

On opentelemetry-collector-contrib v1.6.0 and later, leaving the Transform processor's `error_mode` unset means `ignore`, where the processor reports a failing statement or condition only through a log entry at warn level. A pipeline that must refuse a payload when any statement fails has to name `propagate` itself. Before upgrading, move any `flatten_data` setting to `flatten.log` and drop the two feature gates that were removed on the way to v1.

## Decision questions

- Does any pipeline count on the Transform processor refusing data when a statement fails? Add `error_mode: propagate` to that processor's configuration, because an unset field no longer gives that behavior.
- How will you notice failures under `ignore`? The processor has no metrics of its own, so watch the Collector logs for its warn-level entries. A metric that counts failed statements and conditions is listed in the post as planned work (#52158), not as something that ships in v1.
- Under `propagate`, where do failures show up? Look at the `otelcol_receiver_refused_*` metrics of the receiver that feeds the pipeline.
- Does the Collector still get `processor.transform.defaultErrorModeIgnore` or `processor.transform.ConvertBetweenSumAndGaugeMetricContext`? Take both gates off the command line before the upgrade. If the configuration still uses `flatten_data`, switch to `flatten.log`, which still needs the alpha `transform.flatten.logs` feature gate to flatten anything.
- Does a statement behave differently from what you expect? With the Collector's log level at `debug`, you can compare the data going into and coming out of each statement, see what each condition evaluated to, and check which context OTTL picked for a statement group.
- Are you writing new statements? Prefer the `context.path` style, such as `log.attributes["environment"]`, which the project says it will keep in an eventual v2. Existing grouped-style configurations keep working across 1.x, so converting them is optional.

## Misuse and limits

- The post says only that the default changed at some point before v1, not in which release. This item's bound, v1.6.0, is the release the post ties to v1. An upgrade that skips several releases can cross more than this one change, so go through the contrib changelog for `processor/transform` over the whole span from your current version to v1.6.0.
- The 1.x compatibility promise does not cover everything the processor exposes: profiles support (behind `processor.transform.enableProfiles`, which is on by default), log flattening behind its alpha gate, and the experimental Go APIs in the separately versioned `xtransformprocessor` module stay outside it.
- The advanced configuration style also has a per-group `error_mode`. The post lists it among the frozen fields but does not describe how it combines with the top-level one.
