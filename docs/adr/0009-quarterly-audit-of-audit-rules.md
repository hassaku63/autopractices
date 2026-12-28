# ADR 0009: A quarterly LLM audit checks the `[audit]` rules

- Status: Accepted
- Date: 2026-12-05

## Context

`AGENTS.md` marks some rules `[audit]`: no verification date without opening the source, documents hold the current state only, each fact in one place, and delete what is unused. Review catches some breaches, but nothing checks them across the whole repository. Most need reading, not pattern matching. P5 (#51, part 3, as the owner decided there) asks for a read-only LLM session each quarter.

## Decision

- **Workflow.** `.github/workflows/audit.yml` runs on the 3rd of January, April, July, and October in the night window (ADR 0010), and on demand. Models: Sonnet (`AUDIT_MODEL`) for the auditor, and the item verifier's model (ADR 0005) for the Japanese auditor.
- **Collect without an LLM.** `scripts/audit.py prepare` lists the merged pull requests of the last 92 days that changed a `verified_at` or `retrieved_at` line in an item, with their bodies and changed lines. It also lists the documents (the files `documents()` in `scripts/audit.py` lists), the workflows, the `github-actions` items, and the `writing` items. For the Japanese auditor it draws a random sample of 12 translations and collects the Japanese summaries that workflows and the owner's sessions posted in the same 92 days, newest first, up to a size limit (`MAX_SUMMARY_CHARS` in `scripts/audit.py`).
- **Audit.** The auditor (`agents/auditor.md`) has read-only file tools, no shell, and no network tools. It returns findings as JSON (`schema/agent-audit.schema.json`) under five rules:
  - `verified-without-fetch`: a changed date whose source the pull request body does not list as opened;
  - `history-or-plan`: a document passage about the past or about later work;
  - `duplicate-fact`: a fact written out in two documents instead of linked;
  - `workflow-practice`: a workflow that breaks a `github-actions` item;
  - `writing-practice`: a document passage that breaks a `writing` item that applies to it (owner decision, #506).
- **Audit the Japanese terms.** A second session, the Japanese auditor (`agents/japanese-auditor.md`), has the same tools and output schema and one rule, `japanese-terms`: terms that Japanese engineers do not use, one English term with several Japanese forms, and rows of `agents/japanese-terms.md` that nothing uses or that cannot be followed. It returns at most one finding, which proposes changes to that list. It is separate because the first session already reads every document, and because the translator's own model is unlikely to notice the words it invents (owner decision, #816).
- **Publish without an LLM.** A separate job with `issues: write` opens one `harness` issue per finding, keyed by rule and location (`<!-- autopractices:audit=<rule>:<location> -->`), at most 3 new per run, the one about Japanese terms first, so that the cap never drops it. A finding whose issue is still open is not opened again.
- **No automatic closing.** An LLM finding can come and go between runs, so the owner closes each issue: fixed, or wrong and why.
- **Counted.** The monthly health report (ADR 0008) counts the audit issues opened per rule, so an audit rule that never finds anything is questioned like any other check.
- The `[audit]` rule "prefer deleting an unused rule, check, or document" is served by the health report's idle-check findings, not by this audit.

## Consequences

- One Sonnet session and one session of the verifier's model a quarter on the owner's subscription (ADR 0005).
- Findings are an LLM's reading: each issue says so, and none changes files by itself.
- Pull requests merged more than 92 days ago are not re-read; a missed quarter leaves a gap.
