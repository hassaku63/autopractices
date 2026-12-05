---
id: harness-skill-references-one-level
title: Keep SKILL.md a short overview that links every reference file itself, not through another reference file
domain: harness-upkeep
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
    title: Skill authoring best practices
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "When encountering nested references, Claude might use commands such as `head -100` to preview content rather than reading entire files, resulting in incomplete information."
    license: unknown
  - url: https://code.claude.com/docs/en/skills.md
    title: Extend Claude with skills
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "When you or Claude invoke a skill, the rendered `SKILL.md` content enters the conversation as a single message and stays there across later turns."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [harness-instructions-map-not-manual]
---

## Claim

After a Claude skill is invoked, its SKILL.md text remains in the conversation for the turns that follow, so its length is paid again on each one. Hold the body under 500 lines as an overview, and move detail to separate files that SKILL.md links by itself, each link saying what the file holds and when to read it. Claude may only preview a file reached through another reference file, for instance with `head -100`, and miss the rest.

## Decision questions

- Is the SKILL.md body close to 500 lines? Anthropic's guide says to split material into separate files as it nears that size.
- Can you reach every reference file from a link in SKILL.md, or do some appear only inside another reference file, such as `advanced.md` pointing to `details.md`?
- Does each link in SKILL.md tell Claude what the file contains and in which situation to open it?
- Does a reference file run past 100 lines? Put a contents list at its top, so a partial read still shows everything the file covers.
- Does the skill serve several domains, such as finance and sales data? One reference file per domain lets a question load only the file it needs.
- When you watch the skill used on real tasks, does Claude skip a file that matters? Make its link clearer or more visible.

## Misuse and limits

- A split file Claude ends up opening on most runs may belong back in SKILL.md; the guide suggests weighing that when the same file is read again and again.
- A bundled file that Claude never opens is either not needed or not signaled well enough from SKILL.md. Find out which before deleting it or rewording its link.
- Files a skill bundles cost no context until Claude reads them, so moving detail out of SKILL.md does not add a per-turn cost.
- In Claude Code, auto-compaction brings back each skill's latest invocation cut to its opening 5,000 tokens, within 25,000 tokens shared by all skills. A long body can be cut there, and older skills can be dropped when many were invoked in one session.
