---
id: test-no-bare-sleeps
title: Wait on a signal or poll with a timeout instead of fixed sleeps in tests
domain: testing
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://martinfowler.com/articles/nonDeterminism.html
    title: Eradicating Non-Determinism in Tests
    publisher: Martin Fowler
    kind: individual
    tier: 3
    retrieved_at: 2026-12-05
    quote: "Never use bare sleeps to wait for asynchonous responses: use a callback or polling."
    license: unknown
  - url: https://abseil.io/resources/swe-book/html/ch11.html
    title: "Software Engineering at Google, Chapter 11: Testing Overview"
    publisher: Google (Adam Bender, edited by Tom Manshreck)
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-05
    quote: "A better solution is to actively poll for a state transition with a frequency closer to microseconds. You can combine this with a timeout value in case a test fails to reach a stable state."
    license: CC-BY-NC-ND-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
related: [go-testing-synctest]
---

## Claim

Do not make a test wait for asynchronous work with a fixed sleep: any delay long enough to be safe slows the suite, and no delay is always long enough. Wait for a callback or completion signal, or poll the condition at a short interval up to a generous, configurable timeout. Read time through a replaceable clock so tests set it. Treat automatic reruns of flaky tests as a stopgap, not a fix.

## Decision questions

- Can the code under test tell you it has finished (a callback, a future, an event, a "done" hook)? If you own that code, adding such a hook just for tests is usually worth it and is better than polling, because the test never waits longer than needed.
- If you must poll, is the polling interval short and the overall limit high? A short interval bounds the idle time; a high limit makes a timeout mean "something is really broken", not "the machine was slow today".
- Are wait limits and intervals defined in one place (constants or environment settings) rather than as literals scattered across tests, so they can be tuned together for a slower environment?
- When the limit is hit, does the test fail with an error that clearly says it timed out, so the failure is not mistaken for a wrong result?
- Does the code read the system clock directly? Route it through a clock the test can set and freeze; then time-based logic needs no waiting at all. In Go, see `go-testing-synctest` for a standard-library fake clock.
- Can most of the logic be moved out of the asynchronous part so it can be tested synchronously, leaving only a thin asynchronous shell?
- Is a test already flaky? Move it to a separate quarantine suite so the healthy suite stays trusted, and put a limit (a count or a time) on how long tests may stay there before they are fixed.

## Misuse and limits

- Lengthening a sleep, or wrapping a test in retries, to make a timing failure go away hides the cause and slows the suite; it is the pattern this item warns against.
- A polling loop still needs a timeout; an unbounded wait turns a broken dependency into a hung build.
- A poll that itself sleeps between checks is fine: the point is that the sleep is short and repeated until a condition holds, not a single guess at how long the work takes.
- Automatic reruns can be a reasonable trade at very low flake rates, but they only postpone the fix; track rerun counts so rising flakiness stays visible.
- Quarantine without a deadline lets tests be forgotten, which quietly removes regression coverage.
- A frozen or fake clock is shared state; reset it in each test that uses it, or it breaks test isolation.
- Some waits involve real external systems you cannot instrument. Prefer a test double there; if you cannot, a high-limit poll plus an early smoke check that the service responds at all is the fallback.
