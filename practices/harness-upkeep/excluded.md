# Excluded from harness-upkeep

Ideas considered and rejected, so they are not proposed again. One line each: the idea, the reason, and the issue or pull request. A line may end with "Reconsider when:" and the condition that reopens it; when the condition holds, remove the line and propose the idea as a candidate. "General knowledge" is a reason only when the line says what shows that models already follow the practice without being told; a bare label is not a reason.

- Grade what the agent produced, not the path it took (demystifying-evals): eval-design guidance, not harness upkeep; folded into the limits of harness-prove-checks-fail. (#14)
- Start an eval suite from 20-50 tasks drawn from real failures (demystifying-evals): about building an eval suite, outside this domain's scope; the "use real failures" part is folded into harness-prove-checks-fail. (#14)
- Keep the set of enforced hooks and deny rules small (best-practices): folded into the limits of harness-hard-rules-outside-prompts rather than a separate item. (#14)
- Drop old prompt habits such as "think harder", "don't be lazy", or aggressive context-window management (best-practices "What you can stop doing"): Claude-specific and version-dependent product advice; the general lesson is covered by harness-review-stale-assumptions. (#14)
- Use /doctor prompt-audit to find stale or contradictory instructions (best-practices): a single product feature; the review lens it implements is covered by harness-review-stale-assumptions. (#14)
- Put personal preferences in CLAUDE.local.md and gitignore it: the Claude Code memory page presents it as a setup option and names no mistake that agents make; nothing observed in this repository shows agents committing personal preferences to shared instructions. Reconsider when: a source or an observed agent run shows that mistake. (#14, #242)
- Treat an LLM-generated context file as a draft to prune and measure (harness-context-file-generation, retired): its contested position rested on an arXiv study, and arXiv cannot be fetched; the rest is covered by harness-instructions-map-not-manual. Reconsider when: the study or an equivalent result is available from a fetchable source. (#14, #420)
- Use evals to adopt new models faster (demystifying-evals): too general and one vendor; the upkeep angle is covered by harness-review-stale-assumptions. (#14)
