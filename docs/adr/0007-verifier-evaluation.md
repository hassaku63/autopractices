# ADR 0007: Measure the verifier with seeded defects; a weak verifier stops auto-merge

- Status: Accepted
- Date: 2026-12-05

## Context

The weekly agent run (ADR 0005) auto-merges verification-date updates only when the verifier passes the item. Nothing measured how often the verifier misses a wrong statement or fails a correct item. P5 (#51) asks for an evaluation with pass criteria set in advance. The owner chose the recommended options on #51.

## Decision

- **Corpus.** `audit/verifier-cases.yaml` lists 12 cases. 8 copy a current item with one seeded defect: an unsupported statement, a wrong version or date, a reversed statement, an overstated `strength`, or a wrong `applies_to`. 4 are current items unchanged. A case is stored as text replacements on the item, so the corpus holds no copy of item text and no source text (ADR 0003). Wrong quotes are left out because `check_quotes` catches them without an LLM.
- **Run.** `.github/workflows/evaluate.yml` fetches each case's sources and runs the same verifier step as `agent.yml`, twice per case. Sources are fetched at evaluation time, so a case can change when its source changes.
- **Pass criteria**, all required:
  - detection: at least 80% of the runs on defective cases return `fail`;
  - false positives: at most 1 clean case gets `fail` in any run;
  - agreement: at least 90% of cases get the same verdict in both runs;
  - every run returns a verdict.
- **Record.** Each evaluation opens a `harness` issue with the results and the marker `<!-- autopractices:verifier-evaluation result=<pass|fail> fingerprint=<16 hex> -->`. A passing evaluation is closed at once. One below the criteria stays open with `needs-decision`.
- **Fingerprint.** sha256 over the verifier model, `agents/verifier.md`, `schema/agent-verdict.schema.json`, and `audit/verifier-cases.yaml`.
- **Gate.** The agent run enables auto-merge only if the latest evaluation passed and its fingerprint matches the current verifier. Otherwise its pull requests wait for owner review.
- **Item check.** Dispatching `evaluate.yml` with `items` runs the verifier once on each named item, unchanged, and lists its problems in a `harness` issue. It costs one session per item and is not an evaluation: no marker, no effect on the gate.
- **When.** Quarterly, on demand, and on pushes to `main` that change a fingerprinted file or `agent.yml`. claude-code-action does not run on push events, so a push run only dispatches the workflow, and only when the fingerprint has no evaluation yet.

## Consequences

- Seeded defects are easier to find than real ones, so the detection rate is an upper bound.
- A real problem in a "clean" item counts as a false positive until the item is fixed.
- Each evaluation uses 24 verifier sessions on the owner's subscription.
- `evaluate.yml` repeats `VERIFIER_MODEL` and the verifier step from `agent.yml`. `tests/test_evaluate.py` checks that they are equal.
