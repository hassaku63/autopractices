---
id: harness-descriptions-are-triggers
title: Write skill and subagent descriptions as triggers, use case and user terms first, and test triggering on its own
domain: harness-upkeep
kind: review-lens
strength: official
status: active
sources:
  - url: https://code.claude.com/docs/en/skills.md
    title: Extend Claude with skills
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The listing always contains every skill name, but if you have many skills, Claude Code drops some descriptions to fit the listing's character budget, which removes the keywords Claude needs to match your request."
    license: unknown
  - url: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
    title: Skill authoring best practices
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The description is critical for skill selection: Claude uses it to choose the right Skill from potentially 100+ available Skills."
    license: unknown
  - url: https://code.claude.com/docs/en/sub-agents.md
    title: Create custom subagents
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Claude uses each subagent's description to decide when to delegate tasks."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [harness-prove-checks-fail, harness-instructions-map-not-manual]
---

## Claim

Claude chooses a skill to load, or a subagent to delegate to, by reading descriptions; the body enters context only once that choice is made. With many skills installed, Claude Code drops descriptions to stay within a listing budget and caps each one's length, so words that would match a request can vanish. Open each description with the main use case and the terms users say, keep it short, leave detail to the body, and measure triggering apart from output.

## Decision questions

- Does the description say when to use the skill, not only what it does? Anthropic lists "Helps with documents" as a vague example to avoid, and wants both parts present.
- Do the first words carry the key use case? Claude Code cuts a skill's `description` plus `when_to_use`, taken together, at 1,536 characters (the `skillListingMaxDescChars` setting), whatever the budget.
- Is it written in the third person? Anthropic's guide asks for this because Claude reads every description inside its system prompt, where mixing "I" and "you" phrasing can lead to skills being missed.
- With many skills, is the listing over budget? By default the budget is 1% of the context window, and the descriptions dropped first belong to the least-invoked skills. `/doctor` estimates the cost and `--debug` shows a warning on overflow. Turning unused skills off (`/skill-doctor` finds them), setting minor ones to `"name-only"` through `skillOverrides`, or raising `skillListingBudgetFraction` frees room.
- For subagents, do the custom descriptions together pass 15,000 tokens? Claude Code then warns at startup. Trim them and move the detail into the subagent's own prompt: Claude Code reads that prompt only for a subagent it actually starts. A phrase such as "use proactively" in the description encourages delegation.
- Has triggering been measured? Run a few realistic prompts in fresh sessions, once with the skill and once with it off, and include prompts that must not invoke it. For a plugin skill, `claude plugin eval` using a `tool_used: Skill` grader repeats this after each description edit.
- Does the skill fire on requests it should not? Narrow the description, or set `disable-model-invocation: true` if only manual use is wanted.

## Misuse and limits

- A skill that triggered once has only been found; whether its output is right needs its own check.
- Run trigger tests in a new session, not the one where the skill was drafted: what that session already knows can cover for whatever the written skill leaves out.
- A good description does not help when the frontmatter YAML fails to parse. Claude Code then keeps the body but no metadata: the skill still runs as `/skill-name`, yet Claude cannot match its description; `claude plugin validate` or `--debug` reveals the error.
- A subagent with preloaded skills receives their full content at startup, so routing by description does not apply for those skills.
- The figures above (1,536 characters, 1%, 15,000 tokens) are Claude Code's; the character cap and the budget are settings that can be changed. Anthropic's skill authoring guide sets a separate limit: a `description` of at most 1,024 characters.
