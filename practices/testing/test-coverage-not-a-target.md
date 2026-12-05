---
id: test-coverage-not-a-target
title: Do not make a coverage percentage the goal; judge tests by whether they would catch faults
domain: testing
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://abseil.io/resources/swe-book/html/ch11.html
    title: "Software Engineering at Google, Chapter 11: Testing Overview (A Note on Code Coverage)"
    publisher: Adam Bender (Google), edited by Tom Manshreck
    kind: individual
    tier: 2
    retrieved_at: 2026-12-05
    quote: "code coverage only measures that a line was invoked, not what happened as a result."
    license: CC-BY-NC-ND-4.0
  - url: https://arxiv.org/abs/2102.11378
    title: Practical Mutation Testing at Scale
    publisher: Goran Petrović, Marko Ivanković, Gordon Fraser, René Just
    kind: preprint
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Mutation testing is done incrementally, mutating only changed code during code review, rather than the entire code base"
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

Coverage shows that a line ran, not that a test checked its result, so a suite can reach a high percentage while asserting little. A fixed coverage bar also becomes the goal: teams stop at it instead of treating it as a floor. Use coverage only to find untested code. To judge whether tests catch faults, ask which behaviors they verify, or run mutation testing, which the cited work applies incrementally to changed code during review.

## Decision questions

- If this test's assertions were deleted, would the coverage number change? If not, what does the number tell us about this test?
- Is a coverage threshold the only quality gate on a change? What would stop a change that meets it with tests that check nothing?
- Which behaviors that users rely on are verified by an assertion, and which are only executed?
- Would the tests fail if a small fault were seeded into the changed lines (an inverted condition, an off-by-one, a removed call)?
- Can mutation testing be limited to the lines a change touches, so its cost fits the review loop?

## Misuse and limits

- When asked to "raise coverage", do not add tests that only call code; each new test should assert an outcome that a plausible bug would change.
- Low coverage is still a useful signal: code that never runs under any test is certainly untested. The limit is in reading high coverage as proof of quality.
- The chapter recommends measuring coverage from small tests, because larger tests execute many lines incidentally and inflate the number.
- Mutation testing over a whole codebase is expensive; the cited work keeps it practical by mutating only changed code and filtering mutants that developers are unlikely to act on. Expect noise without such filtering.
- This rests on one company's practice and one preprint; it is a school of thought, not a standard.
