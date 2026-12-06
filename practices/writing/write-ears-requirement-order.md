---
id: write-ears-requirement-order
title: Write each requirement with its clauses in a fixed order, one trigger at most, using the EARS patterns
domain: writing
kind: review-lens
strength: school
status: active
sources:
  - url: https://alistairmavin.com/ears/
    title: EARS (Easy Approach to Requirements Syntax)
    publisher: Alistair Mavin
    kind: individual
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The EARS ruleset states that a requirement must have: Zero or many preconditions; Zero or one trigger; One system name; One or many system responses."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 365
---

## Claim

When an agent writes or reviews requirements, check each one against the EARS ruleset: any number of preconditions, at most one trigger, exactly one system, and one or more responses, always in the order precondition ("While"), trigger ("When"), system, "shall", response. EARS came from its author's observation that requirements read best when every one of them puts its clauses in one consistent sequence. A requirement with two triggers breaks the ruleset; split it.

## Decision questions

- Is the requirement always active? Then it takes no keyword: the system shall do something.
- Does it hold only while a state is true? Start it with "While".
- Is it a response to an event? Start it with "When", and keep to one event.
- Does it apply only to products that include a feature? Start it with "Where".
- Does it say how the system handles an undesired situation? Name the situation after "If", then continue with "then the system shall" and the response.
- Does it need both a state and an event? Combine them in the fixed order, the state first and then the event; EARS calls these complex requirements.

## Misuse and limits

- EARS constrains how requirements are worded; it does not say which requirements a system needs.
- The case for EARS on its page, including the list of companies and universities said to use or teach it, is the author's own account.
