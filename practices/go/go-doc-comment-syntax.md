---
id: go-doc-comment-syntax
title: Write Go doc comments in Go's reduced Markdown-like syntax, and watch what indentation turns into
domain: go
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://go.dev/doc/comment
    title: Go Doc Comments
    publisher: The Go Authors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "To keep comments lightweight and readable in source files, there is no support for complex features like font changes or raw HTML."
    license: CC-BY-4.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Go doc comments use a cut-down Markdown, not the full language: paragraphs, `# ` headings, links (`[Name]` for exported identifiers), lists, and code blocks, with no bold, italics, or HTML. Mention a function's parameters by plain name, with no backquotes around them. Indentation carries meaning: an indented run of lines that does not begin a list renders as preformatted code, so an indented second line of a wrapped sentence or list item shows up as a stray code block.

## Decision questions

- Does a comment wrap identifiers in backquotes or use Markdown emphasis? Write names plainly, and use `[Name]` or `[pkg.Name]` when a link to an exported identifier helps.
- Does a hand-written list or a long shell command wrap onto an indented line? Indent all of it, so the renderer reads one list or one code block. For an ordinary sentence that wraps, keep every line unindented.
- Is the comment meant to have a section title? Use a single unindented `# Title` line with blank lines around it.
- Has gofmt inserted blank lines into a comment? It uses them to set off code blocks and the end of lists, so check that each block it marked is one you meant.

## Misuse and limits

- The `#` heading syntax and gofmt's reformatting of doc comments both arrived in Go 1.19; older toolchains render some of these forms differently.
- When unindented lines sit next to an indented list or code block, gofmt may guess that they belong to it and fold them in. If that guess is wrong, a blank line between the paragraph and the block settles it.
