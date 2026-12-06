---
id: secops-cite-sp800-61r3
title: Cite NIST SP 800-61 Rev. 3 for security incident response, not the superseded Rev. 2
domain: secops
kind: version-dependent
strength: official
applies_to:
  nist-sp-800-61: "Rev. 3"
status: active
sources:
  - url: https://csrc.nist.gov/pubs/sp/800/61/r3/final
    title: "SP 800-61 Rev. 3, Incident Response Recommendations and Considerations for Cybersecurity Risk Management: A CSF 2.0 Community Profile"
    publisher: NIST Computer Security Resource Center
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Date Published: April 2025 Supersedes: SP 800-61 Rev. 2 (08/06/2012)"
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

NIST's current incident response guidance is SP 800-61 Rev. 3, published in April 2025; it replaces Rev. 2 from August 2012. Rev. 3 is a Community Profile of the Cybersecurity Framework (CSF) 2.0: it spreads incident response recommendations across all cybersecurity risk management activities, from preparing and reducing the number and impact of incidents to detection, response, and recovery. Plans, runbooks, and policies that name Rev. 2 as current NIST guidance are out of date.

## Decision questions

- Does the incident response plan, policy, or runbook cite "NIST SP 800-61" without a revision, or cite Rev. 2? Name Rev. 3, then check that the document's phases and roles still match Rev. 3 and CSF 2.0.
- Is the organization already using CSF 2.0 for its risk management program? Rev. 3 is written as a CSF 2.0 profile, so incident response work can be mapped to the same framework instead of kept as a separate model.
- Does an auditor, customer contract, or regulation require a specific revision? A requirement written against Rev. 2 may still need to be met as written until it is updated; record which revision each obligation refers to.
- Does the plan cover only what happens after detection? Rev. 3 also expects preparation and work that lowers how often incidents happen and how much damage they do.

## Misuse and limits

- Changing the citation alone does not update a plan. If the plan's phases and roles were copied from Rev. 2, review them against Rev. 3 and CSF 2.0 rather than relabelling the reference.
- Rev. 3 is guidance, not a compliance standard by itself. It does not replace legal or contractual reporting duties, which have their own deadlines and definitions.
- This item covers which NIST revision to cite. It does not say how to run an incident; the general incident process and on-call belong to the sre domain.
- NIST may revise or supplement the document; the publication page links to online resources meant to be used with it. Re-check the page for a newer revision before citing.
