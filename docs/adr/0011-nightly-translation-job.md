# ADR 0011: A nightly job translates changed documents into `ja/`

- Status: Accepted
- Date: 2026-12-05

## Context

ADR 0002 makes English the only source and asks for a translation job that writes Japanese for the owner under `ja/`. ADR 0010 asks that every LLM job run in the night window, in small amounts. The owner wants translation as part of P6 (roadmap #1).

## Decision

- **Workflow.** `.github/workflows/translate.yml` translates at most once a night, in the night window (ADR 0010), and on demand. Model: Sonnet (`TRANSLATE_MODEL`). It does no LLM work while an earlier translation pull request is still open.
- **What is translated.** Every tracked Markdown file except `ja/`, `.github/`, `CLAUDE.md`, and `agents/japanese-terms.md`, the list of Japanese words the translator follows. Items are translated as their title and body, without frontmatter, so quotes are never translated (ADR 0003). The job then lists the item's sources after the translated body, from the frontmatter and without an LLM: each source's title, URL, and publisher as written, with no quote and no date (owner decision, #239). A domain README is translated without its generated index, so date-only updates do not cause a new translation.
- **What changed.** Each `ja/` file starts with `<!-- autopractices:translation source=<path> hash=<16 hex> commit=<sha> -->`. The hash is over the English text that is translated and, for an item, its sources list, so a changed source translates the item again but a moved date does not. A document is translated again when that hash differs.
- **How much per night.** Up to 20,000 characters of source text, in a fixed order (README and AGENTS.md, then `docs/`, `agents/`, and `practices/`), passing over a document that would exceed the limit. The first document is taken even if it is larger. The rest waits for the next night, so the first full translation takes several nights.
- **When the word list changes.** A `ja/` file that has a word from the "Never write" column of `agents/japanese-terms.md` is also translated again, after the changed documents and within the same nightly limit. If the new translation fails in one of the three cases under "Compare without an LLM" below, the old one stays, and `terms=<8 hex>` in its header records the words it was tried with. The job then does not try again until those words or the document change (owner decision, #815).
- **Check the meaning.** A checker, a new session with read-only tools and the model of the item verifier (ADR 0005), compares each translation with its source and returns corrections (`agents/translation-checker.md`). A script applies them. If the checker gives no result, as opposed to a result without corrections, nothing is published that night. The pull request says how many corrections each document had (owner decision, #803).
- **Compare without an LLM.** Before a translation is published, `scripts/translate.py` compares it with its source. The headings (which stay in English), inline code spans, and URLs must be the same, as must the counts of list items, table rows, and code fences, and every numeral in the source must appear in the translation. A new or changed document is left for a later night, with a warning in the run, in three cases: the comparison fails; the script cannot place a correction (its passage does not occur exactly once, or overlaps another); or the translation has a word from the "Never write" column of `agents/japanese-terms.md` (owner decisions, #803; for the words, #814).
- **Publish without an LLM.** A separate job builds the `ja/` files, removes `ja/` files whose source is gone, and opens a pull request that changes only `ja/`, with auto-merge (ADR 0002). The job refuses any other path.
- **Summaries are not this job's.** Japanese summaries on pull requests and `needs-decision` issues come from the step that opens them (the writer's and triage's `summary_ja`).

## Consequences

- Pull requests opened with `GITHUB_TOKEN` wait for the owner's approval click before CI runs (ADR 0005). Until a translation pull request merges, no new translation runs.
- A translation can lag its source by days. The header names the source commit, so a reader can tell.
