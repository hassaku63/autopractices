---
id: cli-consistent-verbs-and-flags
title: Keep verb and flag names consistent across the whole command tree
domain: cli
kind: review-lens
strength: consensus
status: active
sources:
  - url: https://blog.cloudflare.com/cf-cli-local-explorer/
    title: Building a CLI for all of Cloudflare
    publisher: Cloudflare
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-06
    quote: "It’s always get , never info . Always --force , never --skip-confirmations . Always --json , never --format , and always supported across commands."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [cli-structured-output-for-agents]
---

## Claim

Use the same verbs and the same flag names for the same jobs across every subcommand. Prefer `get` over `info`, `--force` over `--skip-confirmations`, and `--json` over `--format`, and keep that spelling supported on every command where the meaning applies.

## Decision questions

- Do two subcommands fetch the same kind of resource detail with different verbs? Prefer one verb such as `get` on every resource, not a mix with `info`.
- Do two commands skip confirmation with differently named flags? Prefer one name such as `--force` rather than `--skip-confirmations` beside it.
- Is a machine-readable mode spelled `--json` on some commands and `--format` on others? See `cli-structured-output-for-agents` and keep `--json` everywhere that mode applies.

## Misuse and limits

- Synonym pairs such as `get`/`info` or `--json`/`--format` break the one-spelling-per-meaning rule.
- This item is about naming consistency inside one CLI; it does not require every vendor CLI to adopt Cloudflare's exact vocabulary.
