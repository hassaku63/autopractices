---
id: write-ai-signs-fix-the-cause
title: Treat signs of AI writing as pointers to a content problem, not as wording to scrub
domain: writing
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
    title: "Wikipedia:Signs of AI writing"
    publisher: WikiProject AI Cleanup (Wikipedia)
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "The patterns listed here are also only potential signs of a problem, not the problem itself."
    license: CC-BY-SA-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

When prose an agent wrote shows a listed sign of AI writing, find and fix the problem behind it instead of rewording the sign away. Wikipedia's AI Cleanup project says the signs only point to problems, and that treating them as the thing to fix just makes detection harder. A tacked-on remark about something's significance, for example, is usually synthesis or an opinion nobody sourced: remove it or support it.

## Decision questions

- What does the flagged sentence claim? For a superficial analysis of significance or impact, the guide says the remark is usually synthesis or an unattributed opinion; check whether any source states it.
- If a named source is attached to such a remark, does that source say anything close to it? The guide warns that chatbots with web search attach these remarks to named sources whether or not the sources support them.
- Is the sign still current? The guide keeps a separate list of historical indicators, with approximate dates, that newer models produce much less often.
- Did suppressing one sign create another? The guide reports that models hard-coded to avoid em dashes now use so little other punctuation that the lack of variety has become a sign of its own.

## Misuse and limits

- The list describes observations; it is not a style manual. The guide itself sends readers to Wikipedia's policies and Manual of Style for advice on what to avoid.
- It is a field guide for Wikipedia content, and the guide says some signs may not apply elsewhere.
- A sign does not prove that a machine wrote the text: models learned from human writing, and the guide lists indicators that do not work, such as perfect grammar.
