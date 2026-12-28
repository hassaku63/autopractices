# ADR 0002: English is the source language; Japanese is generated

- Status: Accepted
- Date: 2026-12-05

## Context

Most primary sources are in English, and agents work well in English. The owner reads Japanese.

## Decision

- All documents written here are in English: items, syntheses, ADRs, README, issues, pull requests, and agent instructions. English is the only source of truth.
- A translation job produces Japanese for the owner. Translations are generated output. Nobody edits them by hand; to change a translation, change the English source, or, when only the Japanese is wrong, open a `translation` issue (ADR 0014).
- Agents never use the Japanese translations as input.
- Quotes are not translated. Translating a quoted work affects the author's rights, so translated quotes are not published.
- Where translations go:
  - Documents: under `ja/` with the same path. Each file records the source path, source commit, and content hash. Only files whose source changed, or whose translation was reported as wrong, are translated again.
  - Pull requests that need owner review, and issues labeled `needs-decision`: a Japanese summary in the pull request or a comment, written by the step that opens them (the writer's and triage's `summary_ja`; ADR 0011). Auto-merged pull requests get none.
- A pull request that changes only `ja/` and was made by the translation job may be merged automatically.
- The owner may comment in Japanese. When an agent records an owner decision, it writes in English.

## Consequences

- Translation cost is bounded by how much English changes.
- Until the translation job exists, Japanese summaries are written by hand in comments.
