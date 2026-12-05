---
id: harness-instructions-map-not-manual
title: Keep always-loaded agent instructions short and point to deeper docs instead of inlining them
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
    quote: "That's why the file works best when it only holds what Claude couldn't work out from the code itself"
    license: unknown
  - url: https://openai.com/index/harness-engineering/
    title: "Harness engineering: leveraging Codex in an agent-first world"
    publisher: OpenAI (Ryan Lopopolo)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "So instead of treating AGENTS.md as the encyclopedia, we treat it as the table of contents."
    license: unknown
  - url: https://arxiv.org/abs/2602.11988
    title: "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?"
    publisher: Thibaud Gloaguen, Niels Mündler-Sasahara, Mark Niklas Müller, Veselin Raychev, Martin Vechev
    kind: preprint
    tier: 1
    retrieved_at: 2026-12-05
    quote: "repository overviews, although popular and recommended by model providers, are not helpful"
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
related: [harness-hard-rules-outside-prompts, harness-context-file-generation]
---

## Claim

A file the harness loads on every turn (AGENTS.md, CLAUDE.md) costs attention on every task, relevant or not. Growing it into a full manual buries the lines that matter and lets stale rules pile up. Hold only what the agent cannot discover from the repo: verification commands, misleading spots, unwritten decisions. Link to topic docs that the agent opens when it needs them.

## Decision questions

- Could the agent learn this line by reading the code, the build files, or the directory layout? If yes, remove it.
- Does this line matter for most tasks in the repo, or only for one area that a linked doc or a path-scoped rule could cover?
- When a line is ignored, is the file long enough that the line is getting lost?
- Do the linked docs exist, and does each link say when the agent should open it?

## Misuse and limits

- Do not cut verification commands or known traps to hit a line count; those are what the file is for.
- Moving text into linked docs does not help if those docs are never opened or never maintained; the map needs a live territory.
- A small single-purpose repo may need almost nothing here; an empty file is a valid result.
