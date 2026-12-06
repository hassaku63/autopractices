---
id: ts-node-util-parseargs-styletext
title: Use Node.js built-ins for option parsing and terminal styling in small command-line tools
domain: typescript-node
kind: version-dependent
strength: official
applies_to:
  node: ">=22.13"
status: active
sources:
  - url: https://nodejs.org/api/util.html
    title: "Util | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "styleText is now stable."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

For a Node.js command-line tool that needs typed options, aliases, and positionals without subcommand routing or generated help, use `util.parseArgs()` for those arguments and `util.styleText()` for terminal color. The former is stable from Node.js 20.0. For the latter, the stability boundary is 22.13 on the 22 line and 23.5 on the 23 line.

## Decision questions

- Does the tool just need typed options, aliases, and positionals? Check `parseArgs()` before introducing a command-line framework.
- Which stream receives the text? Pass that stream to `styleText()` when styling output for a destination other than the default `stdout`, such as `stderr`.

## Misuse and limits

- `styleText()` checks the stream's terminal capabilities and honors `NO_COLOR`, `NODE_DISABLE_COLORS`, and `FORCE_COLOR`. Keep its stream validation enabled when the formatting should follow the output destination.
- The documented `parseArgs()` API parses arguments. A CLI that needs subcommand routing or generated help must supply those features separately.
