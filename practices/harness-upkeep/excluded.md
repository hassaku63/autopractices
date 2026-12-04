# Excluded from harness-upkeep

Ideas considered and rejected, so they are not proposed again. One line each: the idea, the reason, and the issue or pull request.

- Separate the generator agent from the evaluator agent (harness-design-long-running-apps): a harness design choice rather than upkeep, and only one vendor says it; may fit a future harness-design domain. (#14)
- Grade what the agent produced, not the path it took (demystifying-evals): eval-design guidance, not harness upkeep; folded into the limits of harness-prove-checks-fail. (#14)
- Start an eval suite from 20-50 tasks drawn from real failures (demystifying-evals): about building an eval suite, outside this domain's scope; the "use real failures" part is folded into harness-prove-checks-fail. (#14)
- Keep the set of enforced hooks and deny rules small (best-practices): folded into the limits of harness-hard-rules-outside-prompts rather than a separate item. (#14)
- Drop old prompt habits such as "think harder", "don't be lazy", or aggressive context-window management (best-practices "What you can stop doing"): Claude-specific and version-dependent product advice; the general lesson is covered by harness-review-stale-assumptions. (#14)
- Use /doctor prompt-audit to find stale or contradictory instructions (best-practices): a single product feature; the review lens it implements is covered by harness-review-stale-assumptions. (#14)
- Put personal preferences in CLAUDE.local.md and gitignore it: general product knowledge, not a practice agents commonly get wrong. (#14)
- Encyclopedia-style AGENTS.md as a separate item from "do not auto-generate context files": the two overlap; split as harness-instructions-map-not-manual (anti-pattern) and harness-context-file-generation (contested) so neither repeats the other's claim. (#14)
- Use evals to adopt new models faster (demystifying-evals): too general and one vendor; the upkeep angle is covered by harness-review-stale-assumptions. (#14)
