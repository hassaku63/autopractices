---
id: api-cap-page-and-batch-size
title: Cap every quantity a client controls on the server, and limit single operations per client, not only call rate
domain: api-design
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption/
    title: "API4:2023 Unrestricted Resource Consumption - OWASP API Security Top 10"
    publisher: OWASP API Security Project team
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-29
    quote: "Add proper server-side validation for query string and request body parameters, specifically the one that controls the number of records to be returned in the response."
    license: CC-BY-SA-4.0
verified_at: 2026-12-29
edited_at: 2026-12-29
review_interval_days: 180
related: [finops-budget-alerts-not-anomaly]
---

## Claim

Give every quantity a client controls a maximum that the server enforces: records per page, operations in one request (such as GraphQL batching), string length, array length, and upload size. A rate limit on calls to the API is not enough: also throttle each single operation per client, and set spending limits on every service provider and API integration. Without these limits, an attacker can exhaust the API's resources until it denies service, or drive up its running costs.

## Decision questions

- Which incoming parameters and payloads have no maximum? OWASP asks for a maximum size on all of them, naming string length, the number of elements in an array, and upload file size, and says the upload limit applies wherever the file ends up, on local disk or in cloud storage.
- Which parameter decides how many records a response returns? OWASP singles it out for server-side validation among the query string and request body parameters. It says the issue can be found by sending requests that set such parameters and analyzing the response status, time, and length, and that the same applies to batched operations.
- Can one request carry many operations? In OWASP's Scenario #2, a GraphQL endpoint limits how often a user can call it and checks each uploaded picture's size, yet one request holding many upload mutations exhausts server memory, because nothing limits how many times the operation can be attempted. Cap the number of operations in one request, and throttle each operation for each client or user.
- Which single operations need a limit of their own? OWASP names providers paid per request for sending email, SMS, or phone calls, and for biometric validation. In its Scenario #1, a script calls a password-reset endpoint tens of thousands of times, each call makes a provider send an SMS at $0.05, and the company loses thousands of dollars within minutes. Its examples of a single operation to throttle per client are validating an OTP and requesting password recovery without visiting the one-time URL.
- Does every service provider and API integration have a spending limit? OWASP asks for one on all of them, and billing alerts where a limit cannot be set. In its Scenario #3, a cloud service had neither cost alerts nor a maximum cost allowance; after a cached file grew past the cache's 15GB limit to 18GB, the monthly bill rose from an average of US$13 to US$8k.
- Are runtime resources limited too? OWASP counts an API as vulnerable when it has no execution timeout, or no maximum for allocable memory, file descriptors, or processes. Its advice is to run the code on a platform where such caps are simple to set, and it names containers and serverless functions.

## Misuse and limits

- Adding a limit is not the end: OWASP counts a limit set inappropriately, too low or too high, the same as a missing one.
- Do not give every endpoint the same rate limit. OWASP ties the right limit to what the business needs, so choose it per endpoint and expect a tighter one for some.
- Billing alerts are the fallback for providers where a spending limit cannot be set, not a replacement for one.
- The page says which limits to set, not their values: it gives no numbers for page size, payload size, or rates.
