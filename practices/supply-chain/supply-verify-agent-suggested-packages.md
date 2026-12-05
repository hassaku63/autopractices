---
id: supply-verify-agent-suggested-packages
title: Verify a package a coding assistant suggests before you add it; a name that resolves may be an attacker's
domain: supply-chain
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://genai.owasp.org/llmrisk/llm092025-misinformation/
    title: "LLM09:2025 Misinformation"
    publisher: OWASP Gen AI Security Project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Attackers experiment with popular coding assistants to find commonly hallucinated package names. Once they identify these frequently suggested but nonexistent libraries, they publish malicious packages with those names to widely used repositories."
    license: CC-BY-SA-4.0
  - url: https://docs.github.com/api/article/body?pathname=/en/code-security/concepts/supply-chain-security/about-dependency-review
    title: Dependency review
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "By default, the dependency review action check will fail if it discovers any vulnerable packages."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

A coding assistant can suggest a library that does not exist. Attackers collect the package names assistants often hallucinate and publish malicious packages under them, so a suggested name that resolves on a registry may be the attacker's. Before you add a dependency taken from assistant output, check it against a trusted source instead of trusting the suggestion. Separately, on a GitHub pull request, dependency review shows each added dependency's age, usage, and known vulnerabilities.

## Decision questions

- Did the dependency name come from an assistant's output? OWASP lists suggestions of insecure or non-existent libraries among the misinformation risks of LLM output.
- The name exists on the registry: is that enough? No. In OWASP's attack scenario the malicious package exists under the hallucinated name, and developers who follow the suggestion pull it into their software, giving the attackers access or a backdoor.
- Does the pull request touch a package manifest or lock file in a GitHub repository? The review lists added, removed, and updated packages, including indirect ones from lock files, with age, usage, and known vulnerabilities. Enabling the dependency graph makes it available, for the ecosystems the graph supports.
- Should a pull request fail when it adds a vulnerable version? Out of the box the dependency review action fails on any vulnerable package; make it a required status check to stop such a pull request from merging, and pick the severity that triggers failure. Private repositories need Code Security or Advanced Security to use the action; public ones do not.

## Misuse and limits

- GitHub describes the action's check as failing on vulnerable packages, and the release dates and usage counts as information shown in the review. Do not cite GitHub for dependency review catching a hallucinated or malicious package that has no known vulnerability.
- A reviewer who waves the suggestion through does not remove the risk: OWASP treats overreliance, trusting LLM output without verifying it, as a factor that makes misinformation more harmful, and asks that human reviewers be trained to avoid it.
