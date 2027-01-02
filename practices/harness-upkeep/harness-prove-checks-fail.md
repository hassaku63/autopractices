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
    retrieved_at: 2027-01-02
    quote: "You won't know if your graders are working well unless you read the transcripts and grades from many trials."
    license: unknown
  - url: https://code.claude.com/docs/en/best-practices.md
    title: Best practices for Claude Code
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2027-01-02
    quote: "To see it work, introduce a type error in your code, then ask Claude a question."
    license: unknown
verified_at: 2027-01-02
edited_at: 2027-01-02
review_interval_days: 90
related: [harness-hard-rules-outside-prompts, harness-review-stale-assumptions]
---

## Claim

A new harness check is unproven until someone has seen it work. Before you rely on one, give it a seeded failure that it must catch and a valid case that it must pass. For a hook, break something on purpose and watch the hook react. For a grader, one run is not enough, because the agent's output varies and a model-based grader can vary too: grade many trials, and read the transcripts. Prefer cases from real failures.

## Decision questions

- Has this check ever blocked or flagged anything? If not, how do we know it runs at all?
- Is there a known-bad input, ideally from a past real failure, that it must catch?
- Is there a known-good input it must let through, so it does not block valid alternative solutions?
- When it flags a failure, did anyone read the transcript to confirm the agent erred rather than the check?

## Misuse and limits

- One seeded case proves the check is wired up, not that it is complete; keep adding cases as new failures appear.
- Prefer grading the outcome to grading a fixed sequence of steps: when several paths lead to a correct result, a grader tied to one of them can fail valid work.
- This is a minimum bar for adopting a check. An eval suite still needs upkeep after that.
- The sources describe the seeded failure for hooks and deny rules, and the valid case for graders. Asking for both from every kind of check is this item's own extension.
