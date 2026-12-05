---
id: finops-focus-effective-vs-billed
title: In FOCUS data, compare and allocate consumption with EffectiveCost, not BilledCost
domain: finops
kind: anti-pattern
strength: official
status: draft
sources:
  - url: https://focus.finops.org/docs/specification/v1-4/columns/cost-and-usage/effective-cost/
    title: Effective Cost | FOCUS Specification 1.4
    publisher: FinOps Open Cost and Usage Specification (FOCUS)
    kind: standard
    tier: 2
    retrieved_at: 2026-12-05
    quote: 'EffectiveCost MUST be 0 when ChargeCategory is "Purchase" and the purchase is intended to cover related eligible charges'
    license: CC-BY-4.0
  - url: https://focus.finops.org/docs/specification/v1-4/columns/cost-and-usage/billed-cost/
    title: Billed Cost | FOCUS Specification 1.4
    publisher: FinOps Open Cost and Usage Specification (FOCUS)
    kind: standard
    tier: 2
    retrieved_at: 2026-12-05
    quote: "BilledCost MUST be 0 for charges that are fully covered by one or more covering charges"
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

In FOCUS cost data, BilledCost is what the invoice issuer charged in a billing period; EffectiveCost is the cost recognized in the charge period.
A commitment purchase meant to cover other charges carries its full price in BilledCost but zero EffectiveCost, while the usage it covers has zero BilledCost and picks up the amortized share in EffectiveCost.
Compare and allocate consumption with EffectiveCost; reconcile invoices and plan cash with BilledCost.

## Decision questions

- Is the report about how much each team, service, or resource consumed (use EffectiveCost), or about what was invoiced and must be paid (use BilledCost)?
- Does the dataset contain commitment purchases, prepayments, or marketplace drawdowns? Without covering charges the two columns are equal for usage and the choice matters less.
- Does a month-over-month chart show a spike in the month a commitment was bought, or workloads that cost zero? That is BilledCost being read as consumption.
- Are the covering purchase and the usage it covers both present in the dataset instance? Only then does the specification require their EffectiveCost and BilledCost sums to match over the commitment's charge period.

## Misuse and limits

- BilledCost is not wrong data. The specification lists cost allocation among the uses of both columns; cash-basis chargeback and budgeting against invoices are legitimate uses of BilledCost.
- Summing EffectiveCost for a billing period need not equal the invoice total when covering and covered charges span billing periods or billing accounts, or when only one side is in the dataset. Do not "fix" that gap; reconcile invoices with BilledCost.
- Both columns already reflect negotiated and commitment discounts. To measure savings, compare against list or contracted cost columns, not one of these against the other.
- Tax and credit rows have equal values in both columns; adjustment rows may differ.
- This item follows FOCUS 1.4. Provider-native exports (for example unblended or amortized cost fields) have their own definitions; map them to FOCUS before applying this.
