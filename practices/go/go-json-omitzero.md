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
  - url: https://pkg.go.dev/encoding/json
    title: json package - encoding/json
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The \"omitempty\" option specifies that the field should be omitted from the encoding if the field has an empty value, defined as false, 0, a nil pointer, a nil interface value, and any array, slice, map, or string of length zero."
    pinned: golang/go@98ba8d04f16d421937ffac310e62af4faef1dae3:src/encoding/json/encode.go
    license: BSD-3-Clause
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
related: [go-mod-go-line-is-minimum]
---

## Claim

`omitempty` drops only `false`, `0`, nil pointers and interfaces, and empty arrays, slices, maps, and strings. A struct-typed field, such as a `time.Time`, is therefore always encoded, even when it holds its zero value. Since Go 1.24, `encoding/json` accepts `omitzero`, which drops a field whose value is zero when marshaling, and uses the type's `IsZero() bool` method when the type has one.

## Decision questions

- Does the module require Go 1.24 or later? `omitzero` arrived in Go 1.24.
- Is the field a struct, such as `time.Time`? Those are the fields that `omitempty` never drops.
- Was a struct field made a pointer only so that `omitempty`, which drops nil pointers, would drop it? With `omitzero` it can stay a value.
- Should a zero number or `false` really disappear from the output? `omitzero` drops those too.

## Misuse and limits

- Do not add `omitzero` where a zero value means something to the reader (for example a count of 0); the field disappears just as it does with `omitempty`.
- With both options set, the field is dropped when it is either empty or zero; combine them only when the field should be dropped in either case.
