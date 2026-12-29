# ADR 0013: One Claude Code plugin per domain

- Status: Accepted
- Date: 2026-12-06

## Context

ADR 0001 puts Claude Code plugins generated from items, without per-target selection, in scope as one form of versioned export (#264). Agents pay for every skill they can invoke: its name and description are always in context, while the skill body loads only on invocation and bundled files only when read. A consumer should pay only for the domains it uses, and should be able to choose them itself, including from an agent session. #266 compared the options and recorded the owner's decisions; a trial there showed an agent invoking a domain skill on a matching task, reading the item in full, and leaving the skill alone on an unrelated task.

## Decision

### Layout

- `.claude-plugin/marketplace.json` lists one plugin per domain in `practices/domains.yaml`, with `source: ./practices/<domain>`. There is no `plugin.json`; the marketplace entry is the manifest. [check]
- Each domain directory is a self-contained plugin: installed plugins are copied without files outside their directory, so a skill can read only that domain's items.
- Each domain has one skill, `practices/<domain>/skills/practices/SKILL.md`, invoked by agents as `<domain>:practices`. [check]

### What the skill holds

- Description, always loaded, in this order: the domain's `use_when` from `practices/domains.yaml`, a fixed sentence (`SKILL_NUDGE` in `scripts/validate.py`), the domain's `scope`, and the IDs of the active items. `use_when` names the tasks that need the domain. The fixed sentence tells the agent to load the skill before it writes the answer, also for a small edit or a review. Small models such as Haiku, which the items are also meant for (#857), often skipped the skill when the description lacked this instruction (#858). The IDs work as topic keywords (#266). The description must stay within the 1,536 characters Claude Code keeps in its skill listing. [check]
- Before changing the fixed sentence or the order, compare the new description with the current one on a small model, as #858 did. Keep the change only if the skill is used at least as often on tasks that need it and no more often on tasks that do not. The order was tested only together with the sentence. [review]
- Body, loaded on invocation: rules for applying items, an index row per `active` item (ID, kind, version bound, title, `verified_at`), `deprecated` items under a "do not apply" heading, the feedback rule, and a licenses note. `draft` and `retired` items are left out.
- Leaves: the item files themselves, read through `${CLAUDE_PLUGIN_ROOT}/<id>.md`.
- Reading a leaf needs permission, because the installed copy is outside the consumer's project. The consumer allows it once with a `Read` rule for the marketplace's cache directory (`README.md`). The skill does not use `allowed-tools`: with it, an agent's own invocation of the skill needs approval, which defeats automatic invocation (#266).
- Syntheses are not in the plugins: they live outside the domain directories.

### Generation

- `make index` writes the skills and the marketplace from `practices/domains.yaml` and the item frontmatter; `make check` fails when either is missing or differs (`validate:plugin`). No LLM and no new job: the scheduled jobs already run `make index` when items change. [check]
- The generator does not compute "overdue" from today's date, so its output changes only with a commit; staleness is visible as `verified_at`.
- Generated skills are not translated (ADR 0002 scope): consumers' agents read them in English. [check]

### Versions and updates

- No `version` field: a consumer's installed plugin follows the commit of its directory.
- Third-party marketplaces do not auto-update by default; the consumer turns it on or updates by hand. `README.md` says how.

### Quotes

- Item files ship as they are, quotes included, with each source's URL, publisher, and license (ADR 0003). The skill states that our text is CC BY 4.0 and that quotes are not covered by it.

### Feedback

- An agent using a skill may open a `stage:observation` issue here through `gh`, after searching for an open issue with the item marker `<!-- autopractices:item=<id> -->`; it comments there if one exists. The consumer's permission prompt for `gh issue create` is the human review. Without `gh`, it drafts the issue for its user. [review]
- The issue is in English and describes the mismatch in general terms, with no private details of the consumer's repository. [review]

## Consequences

- Adding a domain adds a plugin with no further work.
- A consumer's always-loaded cost is one description per installed domain; an invoked index is bounded by the domain cap.
- Pull requests that change items in the same domain also conflict in its generated skill, as they already do in its README index; `make index` resolves both.
