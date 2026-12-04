---
id: harness-review-stale-assumptions
title: On each model upgrade and on a fixed cadence, review harness parts for assumptions that no longer hold
domain: harness-upkeep
kind: review-lens
strength: consensus
status: active
sources:
  - url: https://www.anthropic.com/engineering/harness-design-long-running-apps
    title: Harness design for long-running apps
    publisher: Anthropic (Prithvi Rajasekaran)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "every component in a harness encodes an assumption about what the model can't do on its own, and those assumptions are worth stress testing"
    license: unknown
  - url: https://code.claude.com/docs/en/best-practices
    title: Best practices for Claude Code
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Most were workarounds for something the model couldn't reliably do yet, and the models have since caught up."
    license: unknown
  - url: https://openai.com/index/harness-engineering/
    title: "Harness engineering: leveraging Codex in an agent-first world"
    publisher: OpenAI (Ryan Lopopolo)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "A recurring “doc-gardening” agent scans for stale or obsolete documentation"
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
related: [harness-prove-checks-fail, harness-instructions-map-not-manual]
---

## Claim

Harness pieces go stale in two ways: a model upgrade removes the weakness a piece was built to cover, and code changes leave instructions pointing at files, commands, or patterns that no longer exist. Both decay silently. Review each piece by asking which weakness or fact it depends on and whether that still holds. Remove suspect pieces one at a time with a measurement, not all at once.

## Decision questions

- For this instruction, hook, or step, what model weakness or repo fact was it added for, and is that written down?
- Since the last model change, has anyone checked that the piece still changes outcomes?
- Do the paths, commands, and helper names it mentions still exist in the repo?
- Do two instructions now contradict each other because one was updated and the other was not?
- After removing one piece, did task results, cost, or failure modes change?

## Misuse and limits

- Do not strip the harness wholesale on a new model; cutting many pieces at once makes it hard to tell which ones were holding results up.
- A newer model can also make new harness pieces worthwhile; review means adding as well as removing.
- Without some eval or repeatable task set, "no longer needed" is a guess; see the related item on proving checks.
