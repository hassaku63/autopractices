# ADR 0014: Issue kinds carry one title prefix each, and `content-fix` covers statements that no longer match their sources

- Status: Accepted
- Date: 2026-12-06

## Context

`AGENTS.md` named five issue kinds: `candidate`, `drift`, `stale`, `harness`, and `rights`. None fits an issue that reports a statement in an item that does not match the source it cites, when that source did not change. The statement may be unsupported by the source, overstate it, or contradict it, or it may restate a sentence of the source with only synonyms swapped. Twenty such issues (#533 to #618) carried only `observation`, took three title forms, and were never picked up by the weekly agent run. Titles also varied across all other kinds, so an agent that opened an issue had no form to follow. The owner decided the kind, its name, and the title rule on 2026-12-06 (#675).

## Decision

### Kinds and title forms

One kind label per issue, and one title prefix per kind. The issue template for the kind sets both.

| Kind label | Title | Opened by |
|---|---|---|
| `candidate` | `Candidate: <item-id>` | a person or agent |
| `drift`, `stale` | `Freshness: <id>`, where `<id>` is an item or synthesis ID | the freshness job |
| `content-fix` | `Content fix: <id>: <point>` | a person or agent |
| `harness` | `Harness: <point>` | a person or agent |
| `rights` | `Rights: <point>` | a rights holder |
| none, workflow label `observation` | `Observation: <point>` | a person or agent |
| none, workflow label `proposal` | `Proposal: <point>` | a person or agent |

A `harness` issue about a defined kind of work may use that work's prefix instead of `Harness:`: `Synthesis:` (write or change one synthesis), `Translate:` (the `ja/` translation), `Review:` (a prose review of items or documents against the writing items), `Goal:` (the plan and progress of one long agent run).

The jobs that open issues from code keep their own titles: `Freshness: <id>` (the freshness job), `Candidate:` followed by the practice as an instruction (the watch job, ADR 0006), `Audit:` (ADR 0009), and the monthly health report and its findings (ADR 0008). None of them changes for this ADR.

The rule applies to issues opened after this ADR.

### `content-fix`

- Use it when all three hold:
  1. The issue is about one existing item or synthesis, and its body starts with the item marker (`<!-- autopractices:item=<id> -->`) or, for a synthesis, `<!-- autopractices:synthesis=<id> -->`.
  2. The sources did not change. If one did, the kind is `drift` or `stale`.
  3. A statement must change because of what the source it cites says: the source does not state it, the statement overstates the source, contradicts it, or drops a condition of it, or the statement restates a sentence of the source with only synonyms swapped, outside a quote (ADR 0003, own words).
- A statement that is only unclear, with no problem against its source, belongs to the prose review, not to `content-fix`.
- The issue starts as `observation`. The owner may mark it `ready` without a `proposal`: the finding is the proposal.
- The weekly agent run handles a `ready` `content-fix` issue about an item through the same re-verification and merge steps as a `stale` or `drift` issue (ADR 0005). The writer checks each finding against the fetched sources and rewrites only the statements it names. When the writer makes no change, the run does not close the issue as up to date, which it does for a `stale` or `drift` issue when nothing changes and the verifier passes. The verifier is a separate agent session that checks the item against the sources; it can flag a sentence on one run and pass it on the next, so a pass does not show that the finding was wrong. The issue goes to the owner with `needs-decision`.
- The agent run skips a `content-fix` issue about a synthesis (ADR 0012); a person fixes the synthesis by hand.
- An item with an open `content-fix` issue gets no `Freshness:` issue (`AGENTS.md`: one open issue per item). The freshness scan logs the skip in its run output and checks the item again on its next scheduled run after the `content-fix` issue closes.

## Consequences

- `AGENTS.md` names the kind and the rules; this ADR holds the title table and the conditions.
- A new kind needs an ADR change, an `AGENTS.md` change, an issue template, and a line in `agents/translator.md`.
