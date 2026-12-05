---
id: cspm-suppress-with-expiry
title: Suppress a posture or IaC finding with a stated reason and an expiry date, not by disabling the check
domain: cspm
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://trivy.dev/docs/latest/configuration/filtering/
    title: Filtering
    publisher: Aqua Security (Trivy)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The expiration date of the ignore finding. If expired_at is not set, the ignore finding is always valid."
    license: unknown
  - url: https://docs.cloud.google.com/security-command-center/docs/how-to-mute-findings
    title: Mute findings in Security Command Center
    publisher: Google Cloud
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Static mute rules mute future findings indefinitely. Dynamic mute rules mute future and existing findings temporarily until a specified date or indefinitely until a finding no longer matches the configuration."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

Do not make a posture or IaC scan pass by disabling the check or muting its findings forever: the rule then stays silent for the next resource that breaks it. Suppress only the specific finding, record why, and give the suppression an end date so it comes back for review. Trivy's ignore files accept a per-entry expiry and a reason field; Security Command Center's dynamic mute rules can expire, while its static rules mute indefinitely.

## Decision questions

- Is the exception about one resource or about the rule? Scope the suppression to the finding ID plus the path or resource it applies to (Trivy's `.trivyignore.yaml` entries take `paths`; a mute rule takes a filter). If the rule is wrong for the whole organization, that is a policy change to propose and review, not a suppression.
- Why is it acceptable, and who decided? Write the reason next to the entry (the `statement` field in `.trivyignore.yaml`, a comment in plain `.trivyignore`), so a later reader can judge whether it still holds.
- When should someone look again? Pick a date tied to a real event, such as a planned fix or a vendor patch, and set it as the expiry (`expired_at` in `.trivyignore.yaml`, `exp:` in plain `.trivyignore`, an expiration time on a dynamic mute rule).
- What happens when it expires? With Trivy the ignore entry stops applying and the finding is reported again; with a dynamic mute rule Security Command Center unmutes the finding. Make sure that signal reaches someone who can act on it.
- Which mute type is already in use? Google recommends using one type exclusively and preferring dynamic rules, because a static rule overrides a dynamic one on the same finding and the expiry then has no effect.

## Misuse and limits

- An agent that adds a check ID to a global skip list, or a permanent ignore with no reason, to get a pipeline green has hidden the problem, not fixed it. Fix the resource first; suppress only when the risk is accepted, and say so in the change.
- An expiry date is not a review by itself. Renewing it automatically, or pushing it forward without rechecking the reason, turns it back into a permanent ignore.
- Muting does not remove the risk. In Security Command Center, muted findings are still generated and assets are still scanned; the findings are only hidden from the default view.
- Neither source requires a reason and an expiry; they provide the fields for them. Trivy's `.trivyignore.yaml` format is marked experimental and may change, and the reason field is not used for filtering.
- Tools differ: some scanners have no per-entry expiry. Where the tool lacks one, keep the reason and date next to the suppression and check them in review.
- A wrongly scoped filter can mute nothing, or far more than intended; check what a mute rule matches before relying on it.
