# autopractices

Raw material for AI coding harnesses: software engineering practices collected from public primary sources, with every claim pinned to its source and re-verified on a schedule.

This repository is upstream of the projects that use its practices. It collects, verifies, and keeps practices fresh, and publishes them as exports such as Claude Code plugins. Each downstream project selects the practices it needs.

This repository is being bootstrapped. See the open issues for the plan and [`docs/adr/`](docs/adr/) for decisions.

## Use as Claude Code plugins

Each domain in [`practices/domains.yaml`](practices/domains.yaml) is a plugin with one skill, `<domain>:practices`. Install only the domains you need (ADR 0013):

```sh
claude plugin marketplace add hassaku63/autopractices
claude plugin install go@autopractices --scope project
```

On Claude Code 2.1.275 or later, `/plugin install go --marketplace hassaku63/autopractices` does both in one step.

The skill reads items from the plugin's installed copy, which is outside your project, so each read asks for permission. To allow them once for all domains, add this rule to `permissions.allow` in your user settings (`~/.claude/settings.json`; adjust the path if you set `CLAUDE_CONFIG_DIR`):

```json
"Read(~/.claude/plugins/cache/autopractices/**)"
```

The skill's description is always in context; its index loads when an agent invokes it, and an item only when the agent reads it. Plugins follow the latest commit. Auto-update is off for third-party marketplaces: turn it on for `autopractices` in `/plugin`, or run `claude plugin update go@autopractices`.

## Licenses

- Code (scripts, workflows): MIT. See [`LICENSE`](LICENSE).
- Text written in this repository (items, syntheses, documents): CC BY 4.0. See [`LICENSE-CONTENT`](LICENSE-CONTENT).
- Quoted material belongs to its authors and is not covered by either license. Each quote names its source.

## For rights holders

If you hold rights to a source quoted here and want a quote changed or removed, please [open a rights holder contact issue](https://github.com/hassaku63/autopractices/issues/new?template=4-rights.yml). We will remove the quote.
