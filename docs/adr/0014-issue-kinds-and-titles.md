# ADR 0014: Issue titles start with their label, and `content-fix` covers statements that no longer match their sources

- Status: Accepted
- Date: 2026-12-06

## Context

`AGENTS.md` named five issue kinds: `candidate`, `drift`, `stale`, `harness`, and `rights`. None fits an issue that reports a statement in an item that does not match the source it cites, when that source did not change. The statement may be unsupported by the source, overstate it, or contradict it, or it may restate a sentence of the source with only synonyms swapped. Twenty such issues (#533 to #618) carried only the stage label `observation` (now `stage:observation`), took three title forms, and were never picked up by the weekly agent run. Titles also varied across all other kinds, so an agent that opened an issue had no form to follow. The owner decided the kind and its name on 2026-12-06 (#675), and the title form the same day (#679).

## Decision

### Terms

The meaning of a label or a title never depends on who or what picks the issue up (owner decision, #732). How the weekly agent run selects issues is in ADR 0005.

- **Kind**: what the issue is about, as one of the labels listed under `<kind>` below. An issue has at most one kind. It does not change, except that the freshness job switches an open issue between `stale` and `drift` when its findings change. The prefix of the label's description (`AGENTS.md`) groups the kinds: `Content:` for items, syntheses, and the translations in `ja/`, `Repository:` for this repository's own mechanisms, `External:` for contact from outside. Among the `Content:` kinds, `candidate` proposes a new item, `drift` means that a quote is no longer found in its source, `stale` covers the other findings of the freshness job, `content-fix` is defined below, and `translation` reports a wrong translation.
- **Stage**: where the issue is in the flow, as one of the labels `stage:observation`, `stage:proposal`, and `stage:ready`. An open issue has at most one stage: whoever adds the next stage label removes the previous one. No check enforces this (owner decision, #732).
- **Label names**: a kind label has the same name as its title prefix. A label that holds one value of a group starts with the group's name as a namespace, such as `stage:` or `priority:`. `needs-decision` belongs to no group, so it has no namespace (owner decision, #732).
- **Area**: the part of a title that says where the subject belongs (`<area>` below). A synthesis is not a domain, so `synthesis` is an area of its own.
- **Finding**: one problem that a scheduled job reports, such as `overdue` from the freshness job. A finding is not a kind: one `stale` issue can list several findings.
- **Title prefix**: the kind at the start of a title. It is unrelated to the item ID prefix, which `practices/domains.yaml` sets for each domain.
- **`harness`**: the kind for this repository's own mechanisms. The domain `harness-upkeep` (item ID prefix `harness`) is about AI coding harnesses in general, so an issue about one of its items has a `Content:` kind or none.

### Kinds and titles

The stage changes as the owner moves the issue on, so it is a label only and never part of a title (owner decision, #686). An issue with a kind starts its title with the kind label, in the form of a Conventional Commits header (https://www.conventionalcommits.org/):

`<kind>(<area>[/<id>]): <subject>`

An issue with no kind is titled `<area>[/<id>]: <subject>`, or `<subject>` when it is about no single area.

- `<kind>`: `candidate`, `drift`, `stale`, `content-fix`, `translation`, `harness`, or `rights`.
- `<area>`: a domain name from `practices/domains.yaml`, or `synthesis` when the issue is about one synthesis, because a synthesis has no domain and may span several. A title with a kind requires it, with three exceptions:
  - a `harness` title has no area and no parentheses, even when the work covers one domain's items: `harness: <subject>` (owner decision, #732). Name the script, workflow, or documents in the subject when the rest of it does not show which one the issue is about;
  - a `translation` title has none when the document is not an item or synthesis: `translation: <subject>`;
  - a `rights` title has none until the owner or an agent adds it.
- `/<id>`: an item or synthesis ID, or a proposed item ID. Required for `content-fix`, `drift`, and `stale`, which are about one item or synthesis. Optional otherwise.
- `<subject>`: what the issue is about, in English, with no period at the end.
- The label fallback below matches the text before the first `(` or `:` against the kind labels, so no domain may be named like a kind. `harness-upkeep` is a domain; `harness` is a kind. `tests/test_issue_labels.py` checks the domain names in `practices/domains.yaml`.
- `harness` is only for a change to one of this repository's own mechanisms, or for a report that one of them writes about itself, such as the monthly health report. An issue about running a mechanism by hand has no kind. Items and syntheses are content, not mechanisms.
- A new synthesis is an issue with no kind (title `synthesis: <subject>`, label `stage:proposal`): `candidate` proposes a new item, and a synthesis is not an item (ADR 0012). A change to an existing synthesis that is neither `stale`, `drift`, nor `content-fix` also has no kind and is titled `synthesis/<id>: <subject>`.
- `translation` is for a wrong translation in `ja/` whose English source did not change (owner decision, #732). The nightly job translates a document again only when its English text changes (ADR 0011), so the error stays until then. To fix it, translate the whole document again as `agents/translator.md` says, in a pull request that changes only `ja/`; do not edit the Japanese text by hand (ADR 0002). The issue carries no item or synthesis marker, because it is about the file in `ja/`: the item can have a `stale`, `drift`, or `content-fix` issue at the same time.
- Do not open an issue to report that `ja/` is behind the English documents (owner decision, #732). The hashes in `ja/` record it, and the nightly job works through it (ADR 0011). If the backlog itself becomes a problem, open a `harness` issue about the job's limit per night.
- A rights holder cannot know the domain names, so the `rights` template asks only for `rights: `. The owner or an agent adds the area when it reads the issue.

| Issue | Title |
|---|---|
| A statement in an item does not match its source | `content-fix(github-actions/gha-lockfile-over-sha-pinning): effective_from date not stated by the sources` |
| A candidate | `candidate(cli/cli-exit-zero-only-on-success): exit with 0 only on success` |
| A defect in the fetcher | `harness: the fetcher's robots.txt matching departs from RFC 9309` |
| A wrong translation of an item | `translation(cli/cli-exit-zero-only-on-success): the claim drops "only"` |
| Writing a new synthesis (no kind) | `synthesis: principles across the cli items` |
| A proposal for a domain (no kind) | `cli: a domain for command-line interface design` |
| Something noticed in one item (no kind) | `cli/cli-exit-zero-only-on-success: the example omits the shell it was run in` |

The issue template for each label sets the label and a title to complete; the `stage:observation` and `stage:proposal` templates set `<area>: `. The jobs that open issues build their titles with `scripts/issue_title.py`:

- the freshness job: `stale(<area>/<id>): <finding kinds>` or `drift(<area>/<id>): <finding kinds>`, where the finding kinds are those the issue body lists (such as `overdue`, `broken`, `moved`, or `quote missing`), separated by commas. It updates the title when the label or the findings change;
- the watch job (ADR 0006): `candidate(<domain>/<proposed-id>): <the practice as an instruction>`;
- the audit job (ADR 0009): `harness: <finding>`;
- the health report (ADR 0008): `harness: monthly health report`, and `harness: <finding>` for each finding;
- the evaluation job (ADR 0007): `harness: verifier evaluation <date>: <result>`, and `harness: verifier check of items <date>: <result>` when it checks named items.

The rule applies to issues opened after this ADR; earlier issues keep their titles, such as `harness(fetcher): ...`. No check runs on titles; the owner reads them (owner decision, #679).

### Labels from the title

GitHub drops the labels that a user without push access passes when opening an issue (REST API, "Create an issue", `labels`: https://docs.github.com/en/rest/issues/issues#create-an-issue). An agent outside this repository, or a tool whose token cannot label, opens an issue with a title in the form above and no label. `.github/workflows/label-issues.yml` (`scripts/issue_labels.py`) labels such an issue from its title. It is a fallback, not a check (owner decision, #684):

- It runs when an issue is opened, with `issues: write`, no LLM, and no secrets. It reads the title only as data, from an environment variable.
- It does nothing when the issue already carries a stage label (`stage:observation`, `stage:proposal`, or `stage:ready`) or a kind label.
- The prefix is the text before the first `(` or `:`, in any letter case. `candidate`, `drift`, `stale`, `translation`, `harness`, and `rights` give only their own label. `content-fix` gives `stage:observation` and `content-fix`, as its template does.
- Any other title gets `stage:observation` only, the first stage label in the flow of `AGENTS.md`. This covers a title with no kind such as `cli: ...`, a title in no form, and a title that starts with the name of a stage, such as `observation(` or `proposal(`: the stage is never read from a title. The owner moves the issue to `stage:proposal` or `stage:ready` by changing its label.
- It never adds `stage:proposal`, `stage:ready`, `needs-decision`, or `priority:high`. The weekly agent run works `stage:ready` issues, and the other three record the owner's decisions and priorities, so only people with push access set these labels.
- It does not change a title, remove a label, or comment on the issue. It writes one line to the job summary. A failure to label is logged as a job warning and does not fail the job. Whether to also comment on the issue stays open until the owner has read the summaries and judged how often titles miss the form.

### `content-fix`

- Use it when all three hold:
  1. The issue is about one existing item or synthesis, and its body starts with the item marker (`<!-- autopractices:item=<id> -->`) or, for a synthesis, `<!-- autopractices:synthesis=<id> -->`.
  2. The sources did not change. If one did, the kind is `drift` or `stale`.
  3. A statement must change because of what the source it cites says: the source does not state it, the statement overstates the source, contradicts it, or drops a condition of it, or the statement restates a sentence of the source with only synonyms swapped, outside a quote (ADR 0003, own words).
- A statement that is only unclear, with no problem against its source, belongs to the prose review, not to `content-fix`.
- The issue starts as `stage:observation`. The owner may mark it `stage:ready` without a `stage:proposal`: the finding is the proposal.
- The weekly agent run handles a `content-fix` issue about an item through the same re-verification and merge steps as a `stale` or `drift` issue (ADR 0005). The writer checks each finding against the fetched sources and rewrites only the statements it names. When the writer makes no change, the run does not close the issue as up to date, which it does for a `stale` or `drift` issue when nothing changes and the verifier passes. The verifier is a separate agent session that checks the item against the sources; it can flag a sentence on one run and pass it on the next, so a pass does not show that the finding was wrong. The issue goes to the owner with `needs-decision`.
- The weekly agent run does not handle an issue about a synthesis; the fix is made and checked outside that run (ADR 0012).
- An item with an open `content-fix` issue gets no `stale` or `drift` issue (`AGENTS.md`: one open issue per item). The freshness scan logs the skip in its run output and checks the item again on its next scheduled run after the `content-fix` issue closes.

## Consequences

- `AGENTS.md` names the kind and the title form; this ADR holds the details of both.
- A new kind needs an ADR change, an `AGENTS.md` change, an issue template, its name in the list of issue kinds in `agents/japanese-terms.md`, a label, and entries in `scripts/issue_labels.py` and `scripts/health.py`.
