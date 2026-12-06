---
id: sre-incident-command-roles
title: Run incidents with separate roles and one place of command, and declare incidents early
domain: sre
kind: review-lens
strength: school
status: active
sources:
  - url: https://sre.google/sre-book/managing-incidents/
    title: "Site Reliability Engineering, Chapter 14: Managing Incidents"
    publisher: Andrew Stribblehill (Google), edited by Kavita Guliani
    kind: individual
    tier: 2
    retrieved_at: 2026-12-06
    quote: "It is better to declare an incident early and then find a simple fix and close out the incident than to have to spin up the incident management framework hours into a burgeoning problem."
    license: CC-BY-NC-ND-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Give each incident responder one role instead of letting everyone fix things at once. An incident commander holds the overall state, delegates, and keeps the live incident document; an operations lead's team is the only group that changes the system; a communication lead sends periodic updates to responders and stakeholders; a planning lead files bugs, arranges handoffs, and tracks deviations to revert. Decide in advance what counts as an incident, and declare early.

## Decision questions

- Who is the incident commander right now, and does everyone working on the incident know it?
- Is anyone outside the operations team changing the system during this incident, even with good intentions?
- Who sends periodic updates to stakeholders, so that the person changing the system is not also answering them?
- Where can interested parties reach the incident commander: a designated room, or a shared channel that also serves as a log?
- Is there a live incident document that several people can edit at once, built from a template, with the most important information at the top?
- When command passes to someone else, does the outgoing commander state the handoff explicitly, wait for acknowledgment, and tell everyone else working on the incident?
- Do our conditions for declaring an incident cover cases such as: a second team is needed, customers can see the outage, or the issue is still unsolved after an hour of concentrated analysis?
- When a role holder is overloaded, do they ask the planning lead for more staff and delegate, possibly through subincidents?

## Misuse and limits

- When asked to write a runbook or incident procedure, do not produce only a list of debugging steps; name the roles, where command sits, how handoff works, and when to declare an incident.
- Separate roles do not need a separate person each: the commander holds every position not delegated.
- Declaring an incident that turns out to have a simple fix is preferable to starting the process hours into a growing problem; it is not a failure of the process.
- Do not keep the incident document or communication on the system being fixed; the chapter warns that using that same software as part of incident management tends to fail when you need it most.
- Incident management skills fade without use. The chapter suggests using the same framework for operational changes that span teams or time zones, including it in disaster-recovery tests, and rotating roles between incidents.
- The declaration conditions above are one team's broad guidelines; set your own. The process is one company's adaptation of the Incident Command System, so it is a school of thought, not a standard.
