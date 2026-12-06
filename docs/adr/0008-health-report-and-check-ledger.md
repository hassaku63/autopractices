# ADR 0008: A monthly health report counts what each check caught

- Status: Accepted
- Date: 2026-12-05

## Context

ADR 0001 principle 8 says the mechanisms themselves go stale. A check that never catches anything costs reading time and upkeep. Detections that pile up without action break principle 6. P5 (#51, part 2, as the owner decided there) asks for a check ledger and a monthly health report without an LLM.

## Decision

- **Ledger.** `audit/checks.yaml` lists every check, what it prevents, and where its detections are counted. Validation errors and merge-gate reasons carry stable codes in brackets (`[claim-length]`), so logs can be counted. `tests/test_health.py` fails when the code and the ledger disagree.
- **Report.** `.github/workflows/health.yml` runs on the 2nd of each month for the previous month, with read access to runs and write access to issues only. It counts:
  - checks that fired, per run: failed CI runs, agent run logs, freshness reports; and audit finding issues opened (ADR 0009);
  - issues opened and closed by label, median days to close, open now;
  - sources not fetchable in the last 3 freshness runs;
  - LLM usage per workflow step: calls, turns, minutes, and the API-equivalent cost the CLI reports. The agent and evaluate workflows keep these numbers in their artifacts. They keep no model text.
- **One tracking issue.** Each month adds a comment to the `harness` issue `harness(health): monthly health report` (title form: ADR 0014). The comment holds a machine-readable block of the month's counts. Earlier months are never overwritten.
- **One issue per finding**, at most 3 new per run, closed when the finding goes away:
  - a counted check that caught nothing in 6 months: delete it or record why it stays;
  - a source not fetchable in 3 freshness runs in a row;
  - `stale` or `drift` issues open over 30 days (one issue lists them).

## Consequences

- Runs of `make check` on a local machine are not counted, so an idle check is a question for the owner, not a verdict.
- Run logs expire after 90 days and artifacts after their retention. The report must run monthly, or a month is lost. Freshness reports are kept 90 days so the last three are always there.
- Under the subscription (ADR 0005) the cost figure is not billed. It shows relative weight between steps.
