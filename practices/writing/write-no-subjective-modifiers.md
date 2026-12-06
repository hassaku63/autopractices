---
id: write-no-subjective-modifiers
title: Replace words that judge a task, such as simply, easily, or properly, with the concrete step or check
domain: writing
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://developers.google.com/style/inclusive-documentation
    title: Write inclusive documentation
    publisher: Google
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Use precise, objective language so that all readers can gather the same information from your writing."
    license: CC-BY-4.0
  - url: https://developers.google.com/style/translation
    title: Write for a global audience
    publisher: Google
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Subjective words can be vague."
    license: CC-BY-4.0
  - url: https://developers.google.com/style/whats-new
    title: What's new in the guide
    publisher: Google
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Added generalized guidance about avoiding subjective language, including words like simply, quickly, properly, and carefully."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

In documentation and instructions, leave out words that grade a task for the reader: simple or simply, easy or easily, quick or quickly, careful or carefully, thorough or thoroughly, proper or properly. Google's developer documentation style guide says they assert an opinion the reader may not share, or say nothing about what to actually do. Write the step, command, or observable result instead.

## Decision questions

- Does "properly" stand where a check belongs? In the guide's example, a vague instruction to ensure that a daemon is properly installed and running becomes a `systemctl status` command plus the output line that shows it is active.
- Who is the reader? The guide's reason is that how hard or how long a task feels depends on how well the reader already knows the product.
- Does "carefully" or "thoroughly" hide what to look for? The guide's example drops the adverbs and names the thing to check, such as whether user accounts have multi-factor authentication enabled.
- Is the sentence meant for a global audience? The guide repeats the advice there because subjective words are vague, and asks for precise technical terms.

## Misuse and limits

- The guidance names three groups: words that rate ease or speed, words that urge care, and words like properly, which the guide calls unclear and able to suggest superiority.
- Google generalized this guidance across its inclusive-documentation page, its global-audience page, and its word list on October 16, 2026, according to the guide's change log.
