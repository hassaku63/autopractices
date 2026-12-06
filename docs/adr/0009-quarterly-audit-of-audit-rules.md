# ADR 0009: A quarterly LLM audit checks the `[audit]` rules

- Status: Accepted
- Date: 2026-12-05

## Context

`AGENTS.md` marks some rules `[audit]`: no verification date without opening the source, documents hold the current state only, each fact in one place, and delete what is unused. Review catches some breaches, but nothing checks them across the whole repository. Most need reading, not pattern matching. P5 (#51, part 3, as the owner decided there) asks for a read-only LLM session each quarter.

## Decision

- **Workflow.** `.github/workflows/audit.yml` runs on the 3rd of January, April, July, and October in the night window (ADR 0010), and on demand. Model: Sonnet (`AUDIT_MODEL`).
- **Collect without an LLM.** `scripts/audit.py prepare` lists the merged pull requests of the last 92 days that changed a `verified_at` or `retrieved_at` line in an item, with their bodies and changed lines. It also lists the documents (the files `documents()` in `scripts/audit.py` lists), the workflows, the `github-actions` items, and the `writing` items.
- **Audit.** The auditor (`agents/auditor.md`) has read-only file tools, no shell, and no network tools. It returns findings as JSON (`schema/agent-audit.schema.json`) under five rules:
  - `verified-without-fetch`: a changed date whose source the pull request body does not list as opened;
  - `history-or-plan`: a document passage about the past or about later work;
  - `duplicate-fact`: a fact written out in two documents instead of linked;
  - `workflow-practice`: a workflow that breaks a `github-actions` item;
  - `writing-practice`: a document passage that breaks a `writing` item that applies to it (owner decision, #506).
- **Publish without an LLM.** A separate job with `issues: write` opens one `harness` issue per finding, keyed by rule and location (`<!-- autopractices:audit=<rule>:<location> -->`), at most 3 new per run. A finding whose issue is still open is not opened again.
- **No automatic closing.** An LLM finding can come and go between runs, so the owner closes each issue: fixed, or wrong and why.
- **Counted.** The monthly health report (ADR 0008) counts the audit issues opened per rule, so an audit rule that never finds anything is questioned like any other check.
- The `[audit]` rule "prefer deleting an unused rule, check, or document" is served by the health report's idle-check findings, not by this audit.

## Consequences

- One Sonnet session a quarter on the owner's subscription (ADR 0005).
- Findings are an LLM's reading: each issue says so, and none changes files by itself.
- Pull requests merged more than 92 days ago are not re-read; a missed quarter leaves a gap.
