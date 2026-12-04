---
id: harness-context-file-generation
title: Treat an LLM-generated context file as a draft to prune and measure, not as a finished asset
domain: harness-upkeep
kind: contested
strength: school
status: active
sources:
  - url: https://arxiv.org/abs/2602.11988
    title: "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?"
    publisher: Thibaud Gloaguen, Niels Mündler-Sasahara, Mark Niklas Müller, Veselin Raychev, Martin Vechev
    kind: preprint
    tier: 1
    retrieved_at: 2026-12-05
    quote: "providing context files does not generally improve task success rates, while increasing inference cost by over 20% on average"
    license: CC-BY-4.0
  - url: https://code.claude.com/docs/en/best-practices
    title: Best practices for Claude Code
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "From there the work is mostly removing lines."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
related: [harness-instructions-map-not-manual, harness-prove-checks-fail]
---

## Claim

Contested: agent vendors encourage context files and ship commands that generate them, yet an independent study found such files, generated or hand-written, did not generally raise task success and added cost. Position taken here: a generated file is a starting draft. Strip repository overviews and anything the agent can read from the code, keep non-standard conventions and verification commands, and check results before keeping additions.

## Decision questions

- Which lines in the generated file describe things the agent would find by reading the repo anyway?
- Which lines record a convention or command that differs from what the agent would assume by default?
- Do we have a few repeatable tasks to compare runs with and without the file, or with and without a section?
- Has inference cost per task changed since the file was added or grew?

## Misuse and limits

- The study does not show context files are useless: it reports that agents follow their instructions and that they help for non-standard practices. Do not delete those parts.
- Counter-position: vendor guidance recommends context files, and at least one vendor reports value from AGENTS.md used as a short index into deeper docs (see harness-instructions-map-not-manual); the study measured issue-resolution tasks, not every workflow.
- Results are model- and agent-dependent; re-check after model upgrades rather than treating one measurement as permanent.
