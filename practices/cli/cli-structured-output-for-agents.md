---
id: cli-structured-output-for-agents
title: Give every data command a stable machine-readable output mode with one shared flag
domain: cli
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://blog.cloudflare.com/cloudflare-cf-cli-launch/
    title: "Introducing cf: the agentic CLI for the entire Cloudflare API"
    publisher: Cloudflare
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-06
    quote: "JSON is the default interface, pretty printed for humans and condensed for agents for maximum context savings."
    license: unknown
  - url: https://blog.cloudflare.com/cf-cli-local-explorer/
    title: Building a CLI for all of Cloudflare
    publisher: Cloudflare
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-06
    quote: "always get , never info . Always --force , never --skip-confirmations . Always --json , never --format , and always supported across commands."
    license: unknown
  - url: https://docs.cloud.google.com/sdk/docs/scripting-gcloud
    title: Scripting gcloud CLI commands
    publisher: Google
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Don't depend on the raw output of messages printed to standard output. The default output for any command may change in a future release. You can minimize the impact of those changes by using the --format flag to format the output with one of the following: --format=json|yaml|csv|text|list to specify values to be returned."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When a command returns data, offer a stable machine-readable output mode and use one shared flag spelling for it on every such command. Cloudflare's agent-oriented CLI chooses JSON as the default interface and uses `--json` as its one shared spelling; another CLI may instead use a sole spelling such as `gcloud`'s `--format=json`. Prefer that stable machine-readable mode (this CLI's one flag, or a stable machine-readable default) over parsing default human text on stdout, because that default may change.

## Decision questions

- Does this command return data a script or agent will parse? Expose a machine-readable mode (for example JSON) and keep one flag spelling for it on every data-returning command.
- What flag selects that mode? Pick one shared spelling for this CLI (Cloudflare uses `--json`; `gcloud` uses `--format`) and keep it on every data-returning command.
- Are you scripting Google Cloud's `gcloud`? Use `--format` with a value such as `json` instead of parsing the default human text, which the docs say may change.

## Misuse and limits

- Mixing `--json` on some commands with `--format` or table-only output on others breaks the "one spelling everywhere" rule Cloudflare states for agent-facing CLIs.
- `gcloud` documents `--format` as its formatting flag; this item does not require every CLI to rename that to `--json`, only that one CLI keep one spelling everywhere.
- Opaque binary or archive output is not a data document to re-encode as JSON; leave those commands out of the machine-readable-document rule.
