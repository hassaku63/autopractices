---
id: secops-prioritize-kev-epss-not-cvss-base
title: Prioritize patching with exploitation evidence (KEV, EPSS), not the CVSS base score alone
domain: secops
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.first.org/cvss/v4.0/specification-document
    title: "CVSS v4.0 Specification Document"
    publisher: FIRST
    kind: standard
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The application of Environmental and Threat metrics is the responsibility of the CVSS consumer. Assessment providers such as product maintainers and other public/private entities such as the National Vulnerability Database (NVD) typically provide only the Base Scores enumerated as CVSS-B."
    license: unknown
  - url: https://www.first.org/epss/
    title: "Exploit Prediction Scoring System (EPSS)"
    publisher: FIRST
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The Exploit Prediction Scoring System (EPSS) is a data-driven machine-learning model that estimates the probability that a published CVE will be exploited in the wild in the next 30 days."
    license: unknown
  - url: https://www.cisa.gov/known-exploited-vulnerabilities-catalog/reducing-significant-risk-known-exploited-vulnerabilities
    title: "Reducing the Significant Risk of Known Exploited Vulnerabilities"
    publisher: CISA
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Organizations should use the KEV catalog as an input to their vulnerability management prioritization framework."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

Do not rank a vulnerability backlog by the CVSS base score (CVSS-B) alone. CVSS-B, which NVD and vendors usually publish, rates intrinsic severity under a reasonable worst case and says nothing about whether anyone is attacking the flaw; adding threat and environmental context is the consumer's job. Put anything in CISA's Known Exploited Vulnerabilities (KEV) catalog first, and use EPSS, a daily estimate of exploitation probability over the next 30 days, alongside severity to order the rest.

## Decision questions

- Which score is the scanner or ticket showing? CVSS v4.0 asks that every number carry its nomenclature (CVSS-B, CVSS-BT, CVSS-BE, CVSS-BTE). A bare "9.8" from NVD or a vendor is almost always CVSS-B.
- Is the CVE in the KEV catalog? CISA adds an entry only when the CVE has an ID, there is reliable evidence of exploitation in the wild (attempted or successful), and there is a clear remediation action. CISA recommends that every organization, not only US federal agencies, make addressing KEV entries an immediate requirement in its vulnerability management plan.
- For CVEs not in KEV, what is the EPSS probability and percentile today? EPSS is recalculated daily for every published CVE and is free to download (CSV, API, GitHub), so a triage job can join it to scanner output without a license.
- Does the affected asset matter to the business, and is the vulnerable component reachable? Those are the environmental questions CVSS-B leaves out; the CVSS Environmental metrics (security requirements, modified base metrics) are where your organization records them.
- Is a fix available? KEV's remediation guidance is to apply the vendor update, or remove the product from the network if it is end-of-life or cannot be updated; mitigations and workarounds are temporary.

## Misuse and limits

- This does not mean ignoring CVSS. Severity still says how bad exploitation would be; the point is not to let it stand in for likelihood. FIRST documents EPSS as something to combine with CVSS and KEV, not a replacement for either.
- Absence from KEV is not evidence of safety. KEV requires a CVE ID, reliable evidence that reached CISA, and a clear remediation, so new, unreported, or unpatchable exploited flaws can be missing.
- A public proof of concept, scanning, or security research is not active exploitation in CISA's sense, and a public proof of concept does not by itself put a CVE in KEV. Do not treat "exploit code exists" as equivalent to a KEV listing.
- EPSS is a probability estimate, not a verdict: it covers published CVEs only, changes daily, and a low score is not a promise. Re-pull it rather than caching a value in a ticket.
- KEV remediation deadlines bind only US federal civilian executive branch agencies under BOD 26-04; for everyone else they are guidance. This item does not restate the BOD 26-04 timelines; check the directive itself for them.
- Vulnerabilities without a CVE (internal code, misconfiguration findings) are outside both KEV and EPSS; posture findings belong to cspm.
