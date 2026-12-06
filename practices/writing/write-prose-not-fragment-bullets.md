---
id: write-prose-not-fragment-bullets
title: Keep reasoning in paragraphs; do not break it into short bullets, inline-header lists, or bolded phrases
domain: writing
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices.md
    title: Prompting best practices
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "When writing reports, documents, technical explanations, analyses, or any long-form content, write in clear, flowing prose using complete paragraphs and sentences."
    license: unknown
  - url: https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
    title: "Wikipedia:Signs of AI writing"
    publisher: WikiProject AI Cleanup (Wikipedia)
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "Frequently presenting information in inline-header vertical lists."
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [write-ai-signs-fix-the-cause]
---

## Claim

In reports, documents, and explanations an agent writes, keep the reasoning in complete sentences and paragraphs. Do not chop it into runs of very short bullets or inline-header lists, or bold words inside sentences. List only truly discrete items, or when the reader asks. Anthropic's prompting guide offers this as a sample instruction; Wikipedia's AI Cleanup project lists two of these habits, inline-header lists and heavy boldface in prose, among AI style signs.

## Decision questions

- Do the items depend on each other, as reasons or caveats do? Work them into sentences; Anthropic's sample instruction asks for that instead of bullets or numbers.
- Are the items separate and parallel, so that a list is the best format, or did the reader request a list or a ranking? Those are the two cases where the sample instruction allows a list.
- What gives the text its shape? Let paragraphs and a few headings do that work instead of markup; the sample instruction leaves markdown mainly to code and headings.
- Do bold or italics appear in running text? The sample instruction avoids both, and Wikipedia's guide counts heavy boldface in prose as a style sign.

## Misuse and limits

- The guidance applies to long-form content, not to content that really is a set of discrete items.
- Anthropic warns that one of its models already formats less than earlier ones, so a strong instruction against formatting can strip structure the content needs; check the output, not only the instruction.
- A style sign is not proof that a model wrote the text, and rewording it away is not the goal; see `write-ai-signs-fix-the-cause`.
