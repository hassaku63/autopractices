---
id: obs-histogram-over-summary
title: Use Prometheus histograms for latency percentiles across replicas
domain: observability
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://prometheus.io/docs/practices/histograms/
    title: Histograms and summaries
    publisher: Prometheus Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "averaging the quantiles yields statistically nonsensical values."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Use a Prometheus histogram when a latency percentile must represent requests served by multiple replicas. Combine the replica distributions before estimating the percentile with `histogram_quantile()`. A summary's precomputed percentiles do not reveal the service-wide percentile, even if the query knows how many requests each replica served.

## Decision questions

- Is the dashboard or alert supposed to describe one replica or all requests across the service? Look for queries that average the replicas' summary quantiles.
- Does the query aggregate the histogram rates before calculating the percentile? The Claim covers both classic and native Prometheus histograms. For a classic histogram, keep the `le` label when summing bucket rates so the query retains the bucket boundaries; for a native histogram, confirm the aggregation still feeds `histogram_quantile()` after combining replicas.
- Does the histogram resolution near the latency target give enough precision? For classic histograms, check that the bucket boundaries cover the needed range; for native histograms, check the configured resolution near that target.

## Misuse and limits

- Histogram percentiles are estimates. Choose the query's percentile and lookback window at query time, and account for the error introduced by the buckets.
- A summary can be useful for a single instance when its configured quantiles and time window meet the need. Observation sums and counts can still be aggregated to calculate a mean.
