---
id: authz-object-level-check
title: Check the caller's right to each record a request key selects, not just the session or role
domain: authorization
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://cwe.mitre.org/data/definitions/639.html
    title: "CWE-639: Authorization Bypass Through User-Controlled Key"
    publisher: The MITRE Corporation
    kind: standard
    tier: 2
    retrieved_at: 2026-12-05
    quote: "For each and every data access, ensure that the user has sufficient privilege to access the record that is being requested."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When a handler loads or changes a record by a key taken from the request (URL parameter, form field, cookie), check on the server that the authenticated principal may act on that specific record.
A valid session, or a role that permits the action in general, does not prove this: users at the same privilege level can still reach each other's data.
This weakness is CWE-639, often called IDOR.

## Decision questions

- Which handlers take a record identifier from the path, query, body, a hidden form field, or a cookie? Does each one confirm ownership or an explicit grant for that record before reading or writing it?
- Is the check applied where the data is fetched (for example, the query is scoped to the principal or its tenant), so list, search, export, and bulk endpoints cannot return records the interface would never offer?
- Does the check cover every action on the record (read, update, delete), not only the action the interface exposes?
- Does the server trust any request field that acts as a privilege flag, such as an admin marker? CWE notes that this turns the same flaw into vertical escalation.
- Is the check one shared function or policy, or is it rewritten in each handler where one copy can be forgotten?

## Misuse and limits

- Showing a user only their own identifiers is not a control. CWE's example has the interface list only the user's invoices, yet a crafted request fetches any invoice because the server never checks ownership.
- CWE also lists keys the user cannot control, encrypted keys, and signed keys as mitigations; encryption and signatures make guessing or tampering harder. Treat them as extra layers: a key that leaks or is shared still works unless the server checks the principal's right to the record.
- Scope: CWE-639 covers user-controlled keys. CWE notes that OWASP's IDOR term is broader (it also covers path traversal) and that BOLA overlaps without being identical. Tenant isolation design belongs to the multitenancy domain.
- CWE rates static analysis as able to find some instances. Static analysis does not replace a test that requests another user's record and expects a refusal.
