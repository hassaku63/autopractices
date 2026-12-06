---
id: harness-validate-config-frontmatter
title: Machine-check Claude Code skill, rule, and subagent frontmatter and hook matchers; a broken one can still seem to work
domain: harness-upkeep
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://code.claude.com/docs/en/skills.md
    title: Extend Claude with skills
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If the frontmatter YAML is malformed, Claude Code loads the skill body with empty metadata, so `/skill-name` still works but Claude can't match against your `description`."
    license: unknown
  - url: https://code.claude.com/docs/en/memory.md
    title: How Claude remembers your project
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "If the YAML between the markers doesn't parse, Claude Code ignores the frontmatter and loads the rule as if it had no `paths`."
    license: unknown
  - url: https://code.claude.com/docs/en/sub-agents.md
    title: Create custom subagents
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Multi-word field names use camelCase, such as `maxTurns` and `disallowedTools`, and must match the table exactly: Claude Code ignores a field it doesn't recognize without reporting an error."
    license: unknown
  - url: https://code.claude.com/docs/en/hooks.md
    title: Hooks reference
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The `.*` is required: a matcher like `mcp__memory` or `mcp__brave-search` contains only exact-match characters, so it is compared as an exact string and matches no tool."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [harness-prove-checks-fail, harness-hard-rules-outside-prompts]
---

## Claim

Several Claude Code configuration mistakes keep a file in place but disable part of it. Malformed skill frontmatter YAML leaves `/skill-name` working, but Claude stops choosing the skill by its description. A rule whose frontmatter fails to parse loses its `paths` scoping. A misspelled subagent field is dropped with no error. A hook matcher meant for a whole MCP server but lacking `.*`, such as `mcp__memory`, matches no tool. Check these files by machine, not by whether they seem to work.

## Decision questions

- Do the skills and agents directories pass `claude plugin validate`? It reports files whose frontmatter does not parse; for skills it needs Claude Code v2.1.233 or later.
- A skill works when typed as `/skill-name` but Claude never picks it on its own: has a run with `--debug` been checked for a frontmatter parse error?
- Does a rule meant for some paths load at launch instead? Parse errors in rule frontmatter are shown by `claude --debug`.
- Does each subagent field name match the reference table exactly, with camelCase for multi-word names? From v2.1.296, a loaded subagent's debug log names at most five top-level fields Claude Code does not know and suggests the supported field that is nearest, if there is one. Search that log for the string `does not recognize or apply`.
- Does every matcher meant for all tools of one MCP server end in `.*`? For a server bundled in a plugin, does the matcher use the scoped `mcp__plugin_<plugin-name>_<server-name>__` prefix? Matching on the bare server key catches none of those tools.

## Misuse and limits

- A clean `claude plugin validate` run does not prove every subagent loads: it checks only the named directory, and it does not flag a file that parses but has no `name`. In `agents` directories at the project, user, or managed level, Claude Code treats such a file as documentation.
- Frontmatter that does not parse fails differently by location. In `agents` directories at the project, user, or managed level, it makes Claude Code skip the subagent file and log the error. A plugin subagent with such frontmatter still loads, under its filename.
- Frontmatter is read only if the file's first line is its opening `---`. Otherwise Claude Code reads a skill's entire file, `---` lines too, as skill content; in `agents` directories at the project, user, or managed level, it treats a subagent file as documentation.
- A rule reads no frontmatter field except `paths`; Claude Code drops any other one without an error. Skill fields are also ignored without an error when their name differs from the skill frontmatter reference table, even by a hyphen.
- A `matcher` on a hook event without matcher support is ignored silently.
