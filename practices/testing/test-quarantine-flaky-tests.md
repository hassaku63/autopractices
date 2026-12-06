---
id: test-quarantine-flaky-tests
title: Quarantine flaky tests with a limit and return them to the main suite after fixing them
domain: testing
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://martinfowler.com/articles/nonDeterminism.html
    title: Eradicating Non-Determinism in Tests
    publisher: Martin Fowler
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "Place any non-deterministic test in a quarantined area. (But fix quarantined tests quickly.)"
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
related: [test-no-bare-sleeps]
---

## Claim

When a test passes and fails with no apparent change to the code, test, or environment, move it to a separate suite so its failures do not fail the main deployment pipeline and that suite's failures stay actionable. Set a maximum stay or a cap on the number of quarantined tests. Fix the cause before returning the test to the main suite.

## Decision questions

- Where will the quarantine suite run so developers still get a clear result from the healthy suite? Could a separate, later pipeline stage keep repairs visible?
- Will you limit each test’s time in quarantine or cap the suite’s size? If the suite hits the cap, who will make time to fix the tests?
- What caused the inconsistent result, and what did the fix change before the test was restored?

## Misuse and limits

- Repeatedly rerunning a failing suite can make the build pass while leaving the cause of the flake in place.
- A quarantined test outside the deployment pipeline cannot block a regression there. Keep the quarantine temporary.
