---
id: sre-alertmanager-grouping-inhibition
title: Contain alert storms with Alertmanager grouping and inhibition, and scope inhibit rules with equal
domain: sre
kind: anti-pattern
strength: official
status: draft
sources:
  - url: https://prometheus.io/docs/alerting/latest/alertmanager/
    title: Alertmanager
    publisher: Prometheus Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Grouping categorizes alerts of similar nature into a single notification. This is especially useful during larger outages when many systems fail at once and hundreds to thousands of alerts may be firing simultaneously."
    license: unknown
  - url: https://prometheus.io/docs/alerting/latest/configuration/
    title: Alertmanager Configuration
    publisher: Prometheus Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Semantically, a missing label and a label with an empty value are the same thing. Therefore, if all the label names listed in equal are missing from both the source and target alerts, the inhibition rule will apply."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

In a large outage hundreds of alerts can fire at once. Group them into one notification with `group_by` on labels such as `cluster` and `alertname`; `group_by: ['...']` turns grouping off. Use an inhibit rule so an alert such as "cluster unreachable" mutes the alerts it explains, and list the shared labels in `equal`: if every listed label is missing from both alerts, the rule still applies. Write `source_matchers` and `target_matchers`; `source_match` and `target_match` are deprecated.

## Decision questions

- Which labels describe one problem that deserves one page? The Alertmanager docs group by `cluster` and `alertname`, so hundreds of per-instance alerts from one cluster arrive as one compact notification that still shows which instances were affected.
- Is there a real reason for `group_by: ['...']`? The configuration docs say it passes every alert through as-is, which fits only a very low alert volume or an upstream notification system that does its own grouping.
- Does a child route need different grouping? A route inherits `group_by` from its parent unless it sets its own; the documented example has a sub-route that groups by `product` and `environment` instead.
- Which labels must the muting alert and the muted alerts share? Put them in `equal` so a "cluster unreachable" alert mutes only alerts about that same cluster.
- Can one alert match both the source and the target matchers of a rule? The docs recommend choosing matchers so that no alert matches both sides, because that case is harder to reason about.
- Do you need to mute alerts for a fixed time rather than while another alert is firing? That is a silence, which is set in the Alertmanager web interface and is based on matchers, not an inhibit rule.

## Misuse and limits

- An `equal` list whose labels are absent from both alerts does not narrow the rule: a missing label counts as an empty value, so the values compare as equal. A source alert from one cluster can then mute matching target alerts from every cluster.
- An alert that matches both sides of an inhibit rule cannot be muted by alerts for which the same is true, including itself.
- Route `labels` do not change grouping; only `group_by` does.
- On routes, `match` and `match_re` are deprecated in favor of `matchers`; in inhibit rules, `source_match_re` and `target_match_re` are deprecated along with `source_match` and `target_match`.
- The `--alerts.per-alertname-limit` flag is a different control: once the limit for an alertname is reached, new alerts are dropped, not grouped into a notification.
