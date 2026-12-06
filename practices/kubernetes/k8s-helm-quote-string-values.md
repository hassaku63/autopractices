---
id: k8s-helm-quote-string-values
title: Quote every string in a Helm chart's values, and do not count on YAML type tags
domain: kubernetes
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://helm.sh/docs/chart_best_practices/values/
    title: Values
    publisher: Helm Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The easiest way to avoid type conversion errors is to be explicit about strings, and implicit about everything else."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In Helm values, put quotes around any value meant as a string and leave other types bare. YAML decides types on its own: unquoted `false` and quoted `"false"` are different values, and a large integer such as `12345678` can turn into scientific notation. For integers that must stay intact, Helm suggests a string plus `int` in the template. A `!!string` tag is no lasting fix, since the parser drops it after one pass.

## Decision questions

- Is a value that should be text left unquoted, such as `false` or a number-like string? Quote it.
- Does a large integer pass through values into a manifest? Store it as a string and convert it with `{{ int $value }}` where an integer is needed.
- Does a chart rely on an explicit tag such as `!!string` to keep a value's type? Quote the value instead; the tag survives only one parse.

## Misuse and limits

- This covers what the chart author writes in `values.yaml`. The Helm values best practices page lists other places values come from, such as a file passed with `-f` or a `--set` flag at install or upgrade time; this item does not say how those are typed.
