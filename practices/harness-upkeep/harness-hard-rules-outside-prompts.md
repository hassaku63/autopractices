---
id: harness-hard-rules-outside-prompts
title: Enforce rules with zero exceptions in hooks, deny rules, or linters, not in emphasized instruction text
domain: harness-upkeep
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://code.claude.com/docs/en/best-practices.md
    title: Best practices for Claude Code
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "If something has to happen every time, make it a hook, a deny rule, or a managed setting."
    license: unknown
  - url: https://openai.com/index/harness-engineering/
    title: "Harness engineering: leveraging Codex in an agent-first world"
    publisher: OpenAI (Ryan Lopopolo)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "These constraints are enforced mechanically via custom linters (Codex-generated, of course!) and structural tests."
    license: unknown
  - url: https://code.claude.com/docs/en/hooks.md
    title: Hooks reference
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Whether the action that triggered the hook goes ahead when the hook fails"
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
related: [harness-instructions-map-not-manual, harness-prove-checks-fail]
---

## Claim

Text in an instruction file is advice the model may judge inapplicable on a given turn. When a rule truly has no exceptions (never read secrets, never edit generated migrations, always format), adding IMPORTANT or capitals does not make it reliable and can make the model over-apply it. Move such rules into something the harness or CI runs itself, and leave judgment calls in prose.

## Decision questions

- Would any reasonable exception to this rule exist? If yes, keep it as prose and let the model weigh it.
- Has the line already been emphasized or repeated after a miss? That is the signal to convert it.
- Does the enforcing mechanism run without the model choosing to run it (a command hook, deny rule, CI check), or does it ask another model to decide?
- If the enforcing check crashes or times out, does the action stop or go through?

## Misuse and limits

- Do not turn preferences into hard blocks; every enforced rule fires wrongly sometimes and must be maintained, so keep the enforced set small.
- A hook or check that delegates the decision to a model is still a judgment, not enforcement.
- In Claude Code, a hook stops the action by exiting with code 2 or returning a block decision. On most events, exit 1, a crash, a wrong path, or a timeout counts as a failed hook, and the action goes ahead unless the hook sets `onFailure: "block"` (Claude Code v2.1.295 or later; v2.1.328 or later for MCP tool hooks). Without that setting, a broken policy hook enforces nothing.
- Converting a rule into a check does not remove the need to tell the agent the command it can run to check its own work.
