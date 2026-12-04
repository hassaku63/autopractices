---
id: gha-untrusted-input-via-env
title: Pass untrusted context values to run scripts through env and expand them with shell syntax
domain: github-actions
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/en/actions/reference/security/secure-use
    title: Secure use reference
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "For inline scripts, the preferred approach to handling untrusted input is to set the value of the expression to an intermediate environment variable."
    license: CC-BY-4.0
    pinned: github/docs@ecafe7144a016cab7a88e3e77437f38ce1a4ee73:content/actions/reference/security/secure-use.md
  - url: https://docs.zizmor.sh/audits/
    title: Audit Rules - zizmor
    publisher: zizmor project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "To fully remediate the vulnerability, you should not use ${{ env.VARNAME }}, since that is still a template expansion."
    license: unknown
  - url: https://github.com/rhysd/actionlint/blob/main/docs/checks.md
    title: actionlint checks
    publisher: rhysd/actionlint
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "is potentially untrusted. avoid using it directly in inline scripts. instead, pass it through an environment variable."
    license: MIT
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
enforced_by: [zizmor:template-injection, actionlint:expression]
---

## Claim

A `${{ }}` expression inside `run:` is pasted into the script text before the shell ever starts, so attacker-controlled values such as PR titles, branch names or issue bodies become code.
Bind the value in the step's `env:` block, then read it as a quoted shell variable (`"$TITLE"`).
Rewriting the script to `${{ env.TITLE }}` changes nothing: it is still template substitution.

## Decision questions

- Does any `${{ }}` inside `run:` (or another code-bearing input) reference event data, `github.head_ref`, or step outputs derived from them?
- After moving the value to `env:`, does the script read it as `"$NAME"` (bash/sh) or `$env:NAME` (PowerShell), not as `${{ env.NAME }}`?
- Is the shell variable double-quoted so whitespace and glob characters in the value are not split or expanded?

## Misuse and limits

- The env indirection stops injection into the script text only; if the script then passes the value to `eval`, `sh -c`, or a command that interprets it, the risk returns.
- Windows runners default to PowerShell, whose variable syntax differs; set `shell: bash` or use PowerShell syntax deliberately.
- Expressions in non-code fields (for example `if:` conditions or `with:` inputs of actions that treat them as data) are not the target of this rule.
