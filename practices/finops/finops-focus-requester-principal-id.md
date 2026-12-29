---
id: finops-focus-requester-principal-id
title: In FOCUS 1.5 data, group spend by requester with Principal ID, not Credential ID
domain: finops
kind: version-dependent
strength: consensus
applies_to:
  focus: ">=1.5"
status: draft
sources:
  - url: https://www.finops.org/insights/introducing-focus-1-5/
    title: "Introducing FOCUS 1.5: AI Model Billing, Requester Attribution, and a Price Catalog Preview"
    publisher: FinOps Foundation
    kind: vendor-blog
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Principal ID identifies the user or service account that was granted access. It stays the same as credentials rotate, so it is the column to group by. Credential ID identifies the credential the request carried, such as an API key or session."
    license: CC-BY-4.0
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 180
---

## Claim

In FOCUS 1.5 cost and usage data, group spend by requester with Principal ID, the user or service account that was granted access, because its value does not change when credentials rotate. Use Credential ID, the API key or session a request carried, for audit and for joins to the provider's own logs. Do not assume the requester is the party that benefits, and treat Requester Details and Tags as columns that can hold personal data.

## Decision questions

- Is the report about which users and service accounts drive spend, or about which API keys or sessions they used? Group by Principal ID for the first and use Credential ID for the second; the announcement names both uses, especially for AI and API services.
- Does every provider in the dataset already deliver 1.5 data? Each provider adopts a FOCUS version on its own schedule, so 1.5 data arrives one provider at a time next to data from earlier versions, and the requester columns are new in 1.5.
- Do requests reach the provider through a gateway or a shared assistant? The announcement warns that such a requester can act for people who never appear in the billing data.
- Where will values from Requester Details or Tags be stored or shown? Both can hold personal data, and the Cost and Usage dataset in 1.5 carries a note on handling it; follow that note.
- How does a provider fill these columns in your environment? The specification adds a Requester Attribution appendix entry that walks through common environments.

## Misuse and limits

- Grouping by Credential ID splits one principal's spend across each key or session it used, because the credential changes when it rotates and the principal does not.
- A charge attributed to a requester is not proof of who benefited. Showback or chargeback by Principal ID alone can bill a gateway or shared assistant for requests it made on behalf of others.
- The requester columns add to the existing ways of attributing spend: tags, allocated columns, and data generator-calculated split cost allocation. For shared platforms, 1.5 also adds Allocated Service Name, which names the service that received an allocated cost.
- This item is based on the FinOps Foundation's announcement of FOCUS 1.5 and covers only data that uses its columns.
