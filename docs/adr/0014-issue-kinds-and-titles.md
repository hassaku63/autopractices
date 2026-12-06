# ADR 0014: Issue titles start with their label, and `content-fix` covers statements that no longer match their sources

- Status: Accepted
- Date: 2026-12-06

## Context

`AGENTS.md` named five issue kinds: `candidate`, `drift`, `stale`, `harness`, and `rights`. None fits an issue that reports a statement in an item that does not match the source it cites, when that source did not change. The statement may be unsupported by the source, overstate it, or contradict it, or it may restate a sentence of the source with only synonyms swapped. Twenty such issues (#533 to #618) carried only `observation`, took three title forms, and were never picked up by the weekly agent run. Titles also varied across all other kinds, so an agent that opened an issue had no form to follow. The owner decided the kind and its name on 2026-12-06 (#675), and the title form the same day (#679).

## Decision

### Kinds and titles

One kind label per issue. The kind says what the issue is about and does not change. The stage (`observation`, `proposal`, `ready`) says where the issue is in the flow and changes as the owner moves it on, so it is a label only and never part of a title (owner decision, #686). An issue with a kind starts its title with the kind label, in the form of a Conventional Commits header (https://www.conventionalcommits.org/):

`<kind>(<area>[/<id>]): <subject>`

An issue with no kind is titled `<area>[/<id>]: <subject>`, or `<subject>` when it is about no single area.

- `<kind>`: `candidate`, `drift`, `stale`, `content-fix`, `harness`, or `rights`.
- `<area>`: required for a title with a kind, except for a `rights` issue until the owner or an agent adds the area. It is a domain name from `practices/domains.yaml`, or one of these:
  - `synthesis`, when the issue is about one synthesis, because a synthesis has no domain and may span several;
  - for `harness`, a short name of the script, workflow, or document set the issue is about. The set is open. Examples: `fetcher`, `agent`, `audit`, `health`, `issues`, `translate` (the `ja/` translation), `writing` (the prose review of #506), `goal` (one long agent run). Name the mechanism even when the work covers one domain's items.
- `/<id>`: an item or synthesis ID, or a proposed item ID. Required for `content-fix`, `drift`, and `stale`, which are about one item or synthesis. Optional otherwise.
- `<subject>`: what the issue is about, in English, with no period at the end.
- The label fallback below matches the text before the first `(` or `:` against the kind labels, so no domain may be named like a kind. `harness-upkeep` is a domain; `harness` is a kind. `tests/test_issue_labels.py` checks the domain names in `practices/domains.yaml`.
- `harness` is for this repository's own mechanisms, including running one by hand, such as a translation catch-up or a prose review. Items and syntheses are content, not mechanisms. A new synthesis is an issue with no kind (title `synthesis: <subject>`, label `proposal`), because the weekly agent run writes every `ready` `candidate` as an item, and syntheses are written by hand (ADR 0012). A change to an existing synthesis that is neither `stale` nor `content-fix` is titled `synthesis/<id>: <subject>`.
- A rights holder cannot know the domain names, so the `rights` template asks only for `rights: `. The owner or an agent adds the area when it reads the issue.

| Issue | Title |
|---|---|
| A statement in an item does not match its source | `content-fix(github-actions/gha-lockfile-over-sha-pinning): effective_from date not stated by the sources` |
| A candidate | `candidate(cli/cli-exit-zero-only-on-success): exit with 0 only on success` |
| A defect in the fetcher | `harness(fetcher): robots.txt matching departs from RFC 9309` |
| Writing a new synthesis (no kind) | `synthesis: principles across the cli items` |
| A proposal for a domain (no kind) | `cli: a domain for command-line interface design` |
| Something noticed in one item (no kind) | `cli/cli-exit-zero-only-on-success: the example omits the shell it was run in` |

The issue template for each label sets the label and a title to complete; the `observation` and `proposal` templates set `<area>: `. The jobs that open issues build their titles with `scripts/issue_title.py`:

- the freshness job: `stale(<area>/<id>): <finding kinds>` or `drift(<area>/<id>): <finding kinds>`, where the finding kinds are those the issue body lists (such as `overdue`, `broken`, `moved`, or `quote missing`), separated by commas. It updates the title when the label or the findings change;
- the watch job (ADR 0006): `candidate(<domain>/<proposed-id>): <the practice as an instruction>`;
- the audit job (ADR 0009): `harness(audit): <finding>`;
- the health report (ADR 0008): `harness(health): monthly health report`, and `harness(health): <finding>` for each finding.

The rule applies to issues opened after this ADR. No check runs on titles; the owner reads them (owner decision, #679).

### Labels from the title

GitHub drops the labels that a user without push access passes when opening an issue (REST API, "Create an issue", `labels`: https://docs.github.com/en/rest/issues/issues#create-an-issue). An agent outside this repository, or a tool whose token cannot label, opens an issue with a title in the form above and no label. `.github/workflows/label-issues.yml` (`scripts/issue_labels.py`) labels such an issue from its title. It is a fallback, not a check (owner decision, #684):

- It runs when an issue is opened, with `issues: write`, no LLM, and no secrets. It reads the title only as data, from an environment variable.
- It does nothing when the issue already carries a stage label (`observation`, `proposal`, or `ready`) or a kind label.
- The prefix is the text before the first `(` or `:`, in any letter case. `candidate`, `drift`, `stale`, `harness`, and `rights` give only their own label. `content-fix` gives `observation` and `content-fix`, as its template does.
- Any other title gets `observation` only, the first stage label in the flow of `AGENTS.md`. This covers a title with no kind such as `cli: ...`, a title in no form, and a title that starts with `observation(` or `proposal(`: the stage is never read from a title. The owner moves the issue to `proposal` or `ready` by changing its label.
- It never adds `proposal`, `ready`, `needs-decision`, or `priority:high`. The weekly agent run works `ready` issues, and the other three record the owner's decisions and priorities, so only people with push access set these labels.
- It does not change a title, remove a label, or comment on the issue. It writes one line to the job summary. A failure to label is logged as a job warning and does not fail the job. Whether to also comment on the issue stays open until the owner has read the summaries and judged how often titles miss the form.

### `content-fix`

- Use it when all three hold:
  1. The issue is about one existing item or synthesis, and its body starts with the item marker (`<!-- autopractices:item=<id> -->`) or, for a synthesis, `<!-- autopractices:synthesis=<id> -->`.
  2. The sources did not change. If one did, the kind is `drift` or `stale`.
  3. A statement must change because of what the source it cites says: the source does not state it, the statement overstates the source, contradicts it, or drops a condition of it, or the statement restates a sentence of the source with only synonyms swapped, outside a quote (ADR 0003, own words).
- A statement that is only unclear, with no problem against its source, belongs to the prose review, not to `content-fix`.
- The issue starts as `observation`. The owner may mark it `ready` without a `proposal`: the finding is the proposal.
- The weekly agent run handles a `ready` `content-fix` issue about an item through the same re-verification and merge steps as a `stale` or `drift` issue (ADR 0005). The writer checks each finding against the fetched sources and rewrites only the statements it names. When the writer makes no change, the run does not close the issue as up to date, which it does for a `stale` or `drift` issue when nothing changes and the verifier passes. The verifier is a separate agent session that checks the item against the sources; it can flag a sentence on one run and pass it on the next, so a pass does not show that the finding was wrong. The issue goes to the owner with `needs-decision`.
- The agent run skips a `content-fix` issue about a synthesis (ADR 0012); a person fixes the synthesis by hand.
- An item with an open `content-fix` issue gets no `stale` or `drift` issue (`AGENTS.md`: one open issue per item). The freshness scan logs the skip in its run output and checks the item again on its next scheduled run after the `content-fix` issue closes.

## Consequences

- `AGENTS.md` names the kind and the title form; this ADR holds the details of both.
- A new kind needs an ADR change, an `AGENTS.md` change, an issue template, and a line in `agents/translator.md`.
