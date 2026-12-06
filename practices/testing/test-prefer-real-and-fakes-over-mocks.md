---
id: test-prefer-real-and-fakes-over-mocks
title: Prefer real dependencies, then fakes, over mock stubs, and assert on state rather than on calls
domain: testing
kind: contested
strength: school
status: active
sources:
  - url: https://abseil.io/resources/swe-book/html/ch13.html
    title: "Software Engineering at Google, Chapter 13: Test Doubles"
    publisher: Google (Andrew Trenk, Dillon Bly)
    kind: individual
    tier: 2
    retrieved_at: 2026-12-05
    quote: "A real implementation should be preferred over a test double. A fake is often the ideal solution if a real implementation can’t be used in a test. Overuse of stubbing leads to tests that are unclear and brittle. Interaction testing should be avoided when possible: it leads to tests that are brittle because it exposes implementation details of the system under test."
    license: CC-BY-NC-ND-4.0
  - url: https://martinfowler.com/articles/mocksArentStubs.html
    title: Mocks Aren't Stubs
    publisher: Martin Fowler
    kind: individual
    tier: 3
    retrieved_at: 2026-12-05
    quote: "The classical TDD style is to use real objects if possible and a double if it's awkward to use the real thing. So a classical TDDer would use a real warehouse and a double for the mail service. The kind of double doesn't really matter that much. A mockist TDD practitioner, however, will always use a mock for any object with interesting behavior."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Practitioners split between classical testing, which uses real collaborators where practical, and mockist testing, which mocks any collaborator with behavior. This item takes the classical position as Google states it: use the real dependency when it is fast, deterministic, and has simple dependencies; otherwise use a fake; stub sparingly. Check returned values and resulting state, and verify calls only when the call itself is the behavior under test.

## Decision questions

- Is the real dependency fast and deterministic, with simple dependencies of its own? If so, why not use it directly?
- If not, does a maintained fake exist, ideally owned and tested by the team that owns the real implementation?
- Would this test still pass if the production code reached the same result through different calls? If not, it is checking implementation, not behavior.
- Is the call itself the outcome that matters, for example a side effect such as sending an email or saving a record, or a limit on how many times a slow backend is hit? Only then verify the call.
- When a stub is unavoidable, does it return only what this test needs, without restating the dependency's logic?

## Misuse and limits

- This is one school. Mockist practitioners value outside-in design and failures that point to one class; teams that work that way may reasonably choose otherwise.
- Using real dependencies does not mean using slow or flaky ones in unit tests: networked services and the system clock still need a fake or a controlled substitute.
- A fake without its own tests drifts from the real implementation and gives false confidence; test it against the same contract as the real one.
- Interaction testing is a fallback, not forbidden: use it when neither a real implementation nor a fake can be used, or when the number or order of calls is the behavior. Verify only state-changing calls, and avoid overspecifying which functions and arguments are checked.
- Value objects (money, dates, collections) should never be doubled.
