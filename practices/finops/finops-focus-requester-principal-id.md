---
id: finops-focus-requester-principal-id
title: In FOCUS 1.5 data, group spend by requester with Principal ID, not Credential ID
domain: finops
kind: version-dependent
strength: official
applies_to:
  focus: ">=1.5"
status: active
sources:
  - url: https://www.finops.org/insights/introducing-focus-1-5/
    title: "Introducing FOCUS 1.5: AI Model Billing, Requester Attribution, and a Price Catalog Preview"
    publisher: FinOps Foundation (Matt Cowsert)
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Principal ID identifies the user or service account that was granted access. It stays the same as credentials rotate, so it is the column to group by."
    license: CC-BY-4.0
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 180
related: [finops-focus-effective-vs-billed]
---

## Claim

In FOCUS 1.5 data, total spend per requester by Principal ID, the identity that holds the access grant (a user or service account): its value does not change when that account's keys or sessions rotate. Keep Credential ID, which identifies the API key or session behind each request, for audits and for joins to the provider's own logs. When a gateway or shared assistant sends requests for other people, requester totals do not show whom they served.

## Decision questions

- Has this provider's export moved to FOCUS 1.5? Each provider picks its own adoption date, so one dataset can mix 1.5 rows from one provider with older-version rows from another; plan requester reports provider by provider as each one adopts the new columns.
- Is the report about which identities drive spend, or about which credential a charge used? Group by Principal ID for the first. Use Credential ID for the second, for example when security or audit teams trace spend to a credential or match charges to the provider's logs.
- Does the report need a readable name or the kind of principal next to each ID? Requester Details holds such attributes when the provider publishes them, but it can also hold personal data.
- How does your environment fill the requester columns? The Requester Attribution appendix entry in FOCUS 1.5 walks through common environments; read it before charging spend back to the identity that sent the requests.

## Misuse and limits

- A requester total is not a beneficiary total. The people a gateway or shared assistant acts for may be absent from the billing data, so these columns alone cannot always say whom to charge for those requests.
- Before sharing a report that includes Requester Details or Tags, check it for personal data; the FOCUS 1.5 Cost and Usage dataset carries a note on handling such data.
- For spend by team, project, or workload, keep using Tags, the allocated columns, and split cost allocation calculated by the data generator; the requester columns record which identity made each request.
- This item covers FOCUS 1.5, which the FOCUS Steering Committee ratified on December 3, 2026. Data from earlier versions does not carry these columns.
