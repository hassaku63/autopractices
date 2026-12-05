---
id: agent-separate-evaluator
title: Do not let an agent be the only judge of its own work; add a separate, skeptical evaluator for tasks at its limits
domain: agent-workflow
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://www.anthropic.com/research/harness-design-long-running-apps
    title: Harness design for long-running application development
    publisher: Anthropic (Prithvi Rajasekaran)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Separating the agent doing the work from the agent judging it proves to be a strong lever to address this issue."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [harness-review-stale-assumptions, harness-prove-checks-fail]
---

## Claim

An agent asked to evaluate its own work tends to praise it, even when the result is mediocre. This is strongest for subjective work such as design, but it also happens on tasks with verifiable outcomes. Give the judging to a separate evaluator agent, tuned to be skeptical, that checks the result against explicit criteria and gives the generator concrete feedback to iterate on. Use it where the task is beyond what the model does reliably alone.

## Decision questions

- Is the same agent producing the work and deciding that it is good enough? Its own approval is weak evidence: in the source's experiments, self-grading came out consistently favorable.
- Does the evaluator exercise the result the way a user would, rather than only reading it? In the source, the evaluator drove the running application through the Playwright MCP as a user would, checking the interface, the backend, and the stored data.
- Are the criteria explicit, with a threshold whose failure sends specific feedback back to the generator? In the source, every criterion carried a minimum; missing any one sent the sprint back to the generator with feedback.
- Is the task beyond what the current model does reliably on its own? Inside that boundary, the source's evaluator added cost without improving results; on the parts the model still struggled with, it kept improving them.
- After a model upgrade, is the evaluator still earning its cost? With a more capable model, the source found the boundary moved outward and reduced the evaluator to a single pass at the end of the run.

## Misuse and limits

- Separation reduces the leniency but does not remove it, since the evaluator is itself a model that tends to go easy on model output. Do not treat its approval as proof.
- An evaluator used without tuning makes a poor QA agent. The source saw it find real issues, talk itself out of them, approve the work, and test superficially. The fix was to read its logs, find where its judgment differed from the human's, and update its prompt, over several rounds.
- Even after tuning, it let through minor visual defects, awkward interactions, and bugs in features it had not tested deeply. Its approval says nothing about what it did not exercise.
- The evidence is one vendor's experiments with its own harness on a few applications.
