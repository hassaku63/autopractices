# Item template

Copy into `practices/<domain>/<id>.md`. The schema is `schema/item.schema.json`; `make check` enforces it and the rules in issue #12. Rules for sources and quotes: ADR 0003.

```markdown
---
id: <prefix>-<short-name>          # never changes once merged
title: <one line, imperative>
domain: <domain>
kind: anti-pattern                 # version-dependent | contested | anti-pattern | review-lens
strength: official                 # official | consensus | school
applies_to:                        # required for version-dependent items; any kind may carry it when a source states the bound. A version range or a named revision ("Rev. 3")
  <product>: ">=1.2"
effective_from: YYYY-MM-DD         # instead of applies_to, for a platform that changes by date (YYYY-MM if the source gives no day)
platform: <name>                   # with effective_from, such as github.com
status: draft                      # draft | active | deprecated | retired
sources:
  - url: https://...
    title: <source title>
    publisher: <author or organization>
    kind: official-doc             # standard | official-doc | vendor-blog | individual | paper | preprint
    tier: 2                        # 1 independent evidence | 2 first-party | 3 trustworthy practitioner
    retrieved_at: YYYY-MM-DD
    quote: "<original language, short>"
    pinned: <owner/repo@commit:path, when available>
    license: <SPDX id or unknown>
verified_at: YYYY-MM-DD            # not later than the newest retrieved_at
edited_at: YYYY-MM-DD
review_interval_days: 90
enforced_by: [<tool>:<rule>]       # optional
related: [<id>]                    # optional
---

## Claim

<2-4 lines in our own words.>

## Decision questions

- <Questions a reader asks to apply this to their own situation.>

## Misuse and limits

- <Common misuse, and where the practice does not apply.>
```

After adding or changing items, run `make index` to update the domain README.
