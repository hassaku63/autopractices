---
id: go-json-omitzero
title: Use omitzero, not omitempty, to drop zero-valued struct and time fields from JSON
domain: go
kind: version-dependent
strength: official
applies_to:
  go: ">=1.24"
status: active
sources:
  - url: https://go.dev/doc/go1.24
    title: Go 1.24 Release Notes
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The omitzero field tag is clearer and less error-prone than omitempty when the intent is to omit zero values. In particular, unlike omitempty, omitzero omits zero-valued time.Time values, which is a common source of friction."
    pinned: golang/website@eaecc125980d6869aef71e2177a745d3bc8d4c12:_content/doc/go1.24.md
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
related: [go-mod-go-line-is-minimum]
---

## Claim

`omitempty` never drops a struct-typed field, so a zero `time.Time` still encodes as `"0001-01-01T00:00:00Z"` and an empty nested struct as `{}`. Since Go 1.24, `encoding/json` accepts `omitzero`, which drops a field whose value is zero and uses the type's `IsZero() bool` method when there is one. Agents trained on older code keep reaching for `omitempty` plus pointer fields to get this effect.

## Decision questions

- Does the module's `go` line allow 1.24? Older modules cannot use the option.
- Is the field a struct, `time.Time`, or a type with an `IsZero` method? Those are the cases where `omitempty` silently does nothing.
- Was a field made a pointer only so that `omitempty` could drop it? With `omitzero` it can stay a value.
- Should a zero number or `false` really disappear from the output, or does the reader need to see it? `omitzero` drops those too.

## Misuse and limits

- Do not add `omitzero` where a zero value is meaningful to the consumer (for example a count of 0); the field disappears just like with `omitempty`.
- With both options, the field is dropped when it is either empty or zero; do not combine them without meaning that.
- The option only affects encoding; decoding ignores it.
