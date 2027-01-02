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
    retrieved_at: 2027-01-02
    quote: "But no matter how strongly you word it, whether Claude follows that line on a given turn is still Claude's call."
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
    retrieved_at: 2027-01-02
    quote: "Whether the action that triggered the hook goes ahead when the hook fails"
    license: unknown
verified_at: 2026-12-05
edited_at: 2027-01-02
review_interval_days: 90
related: [harness-instructions-map-not-manual, harness-prove-checks-fail]
---

## Claim

Text in an instruction file is advice the model may judge inapplicable on a given turn. When a rule truly has no exceptions (never read secrets, never edit generated migrations, always format), adding IMPORTANT or capitals does not make it reliable and can make the model over-apply it. Move such rules into something the harness or CI runs itself, and leave judgment calls in prose.

## Decision questions

- Would any reasonable exception to this rule exist? If yes, keep it as prose and let the model weigh it.
- Does the model keep missing the line even though it is emphasized? Look for the cause first. In an overlong file, cut other text before you touch this line. If the rule has no exceptions, convert it.
- Does the enforcing mechanism run without the model choosing to run it (a command hook, deny rule, CI check), or does it ask another model to decide?
- If the enforcing check crashes or times out, does the action stop or go through?

## Misuse and limits

- Do not turn preferences into hard blocks. A hard block costs upkeep, and now and then it stops work that was right. Spend that cost only on rules without exceptions.
- A hook or check that delegates the decision to a model is still a judgment, not enforcement.
- In Claude Code, choose an event that can block, such as `PreToolUse`: there, a hook stops the action by exiting with code 2 or returning a block decision. After the tool has run (`PostToolUse`), exit code 2 cannot undo it.
- A policy hook that breaks usually enforces nothing. On most events, the action goes ahead after a crash, a wrong path, a timeout, or exit code 1 without valid JSON output. To make a failure block, set `onFailure: "block"` on the command, HTTP, or MCP tool hook (Claude Code v2.1.295 or later; v2.1.328 or later for MCP tool hooks). The setting has no effect on `Stop`, `SubagentStop`, `TaskCompleted`, and `TeammateIdle` hooks, or on command hooks that run in the background.
- Converting a rule into a check does not remove the need to tell the agent the command it can run to check its own work.
