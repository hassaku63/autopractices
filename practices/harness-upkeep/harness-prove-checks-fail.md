---
id: harness-prove-checks-fail
title: Show a new hook, check, or grader both catching a seeded failure and passing a valid case before trusting it
domain: harness-upkeep
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
    title: Demystifying evals for AI agents
    publisher: Anthropic (Mikaela Grace, Jeremy Hadfield, Rodrigo Olivares, Jiri De Jonghe)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "You won't know if your graders are working well unless you read the transcripts and grades from many trials."
    license: unknown
  - url: https://code.claude.com/docs/en/best-practices.md
    title: Best practices for Claude Code
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "To check the hook, ask Claude to add a badly indented line to a file Prettier formats."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
related: [harness-hard-rules-outside-prompts, harness-review-stale-assumptions]
---

## Claim

A harness check that has never been seen to fire gives false confidence: a wrong matcher, a swallowed exit code, or a grader that rejects valid work all look like "no problems". Before relying on a new hook, lint rule, skill, or grader, run it once on a deliberately broken case and once on a correct one, and read what the agent actually did. Prefer cases taken from real failures.

## Decision questions

- Has this check ever blocked or flagged anything? If not, how do we know it runs at all?
- Is there a known-bad input, ideally from a past real failure, that it must catch?
- Is there a known-good input it must let through, so it does not block valid alternative solutions?
- When it flags a failure, did anyone read the transcript to confirm the agent erred rather than the check?

## Misuse and limits

- One seeded case proves the check is wired up, not that it is complete; keep adding cases as new failures appear.
- Do not grade a fixed sequence of steps when several paths can reach a correct result; check the outcome.
- This is a minimum bar for adopting a check, not a substitute for a maintained eval suite on high-stakes agents.
