---
id: cspm-prioritize-by-exposure
title: Triage posture findings by attack paths to critical resources, not by count or severity alone
domain: cspm
kind: review-lens
strength: official
status: active
sources:
  - url: https://docs.cloud.google.com/security-command-center/docs/attack-exposure-learn
    title: "Overview of attack exposure scores and attack paths"
    publisher: Google Cloud
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Generally, place the highest priority on the remediation of the findings that have the highest scores and that most effectively block the attack paths to your high-value resources."
    license: CC-BY-4.0
  - url: https://learn.microsoft.com/en-us/azure/defender-for-cloud/concept-attack-path
    title: "Security explorer and attack paths in Microsoft Defender for Cloud"
    publisher: Microsoft
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "You can also remediate any found issue based on the highest risk first. Risk is based on factors such as internet exposure, permissions, and lateral movement."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
related: [secops-prioritize-kev-epss-not-cvss-base]
---

## Claim

Do not work through a posture backlog by how many times a rule fires or by each rule's severity label. Many findings sit where no attacker can reach them. Rank each finding by whether it lies on a path that runs from internet exposure, through vulnerabilities, misconfigurations, and permissions, to a resource you have marked as critical. Fix first the findings that cut the most paths to the most valuable resources.

## Decision questions

- Have you said which resources are critical? Path-based ranking needs that input. Google's documentation warns that scores do not reflect your priorities until you define a high-value resource set. Until then, the default set covers every supported resource type across the organization; heuristics on tags, labels, and resource names only set the order of scoring, with non-production resources scored later. Mark the resources that store or process sensitive data or run business-critical workloads. Do not mark the stepping stones next to them, such as a jump server: the path model already counts those, and marking them makes the scores less reliable.
- Does your tool model paths, or only list findings? Graph-based features such as Security Command Center Risk Engine and Defender CSPM attack path analysis combine exposure, network reachability, identities and permissions, and vulnerabilities. If you have no such feature, ask the same questions by hand: can this resource be reached from the internet, and what can its identity reach next?
- Is the finding on any path at all? In Google's model, any finding with a score above zero exposes a high-value resource and comes before findings that score zero.
- Does one fix break many paths? Prefer chokepoints and toxic combinations, where several weaknesses together form a complete route. At roughly equal scores, Google advises fixing the toxic combination or chokepoint first.
- For a vulnerability finding, can it be used from where an attacker would stand? Google's scoring looks at the CVE's attack vector, attack complexity, and evidence of real exploitation. A flaw that needs physical access does not help an attacker who only has network access.
- If the top finding cannot be fixed soon, which other part of the path can you close? The path view shows the other nodes where a mitigation would cut the same route.

## Misuse and limits

- An attack path shows what could happen, not evidence of an attack in progress. Look for real attacks in threat detection output, which belongs to secops.
- A score of zero, or no score at all, does not mean no risk. The simulations start from the public internet only, so insiders, zero-day flaws, and third-party infrastructure are outside them. Unsupported resource types and finding categories get no score, and neither do findings created after the latest run.
- Scores are snapshots. Google's simulations produce new results at most every 48 hours, and a fix or a new resource shows up only after the next run.
- Do not mute findings to quiet the ranking. In Security Command Center, a muted vulnerability finding is treated as not exploitable, so muting a finding that can still be exploited hides a real path.
- A high-value set that is too broad dilutes the ranking. Google caps the set at 1,000 resources per cloud provider and drops the lowest-valued ones first when the cap is exceeded.
- This orders remediation work. It does not by itself justify closing low-ranked findings that a compliance framework requires you to fix.
- The named products are examples, and each has prerequisites. Google's feature needs the Premium or Enterprise tier activated at the organization level, and the Enterprise tier is scheduled to shut down on 2027-05-21. Microsoft's needs the Defender CSPM plan plus agentless VM scanning or Defender for Servers vulnerability assessment.
