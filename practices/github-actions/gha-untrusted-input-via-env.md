---
id: gha-untrusted-input-via-env
title: Pass untrusted context values to run scripts through env and expand them with shell syntax
domain: github-actions
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/reference/security/secure-use
    title: Secure use reference
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "For inline scripts, the preferred approach to handling untrusted input is to set the value of the expression to an intermediate environment variable."
    license: CC-BY-4.0
    pinned: github/docs@ecafe7144a016cab7a88e3e77437f38ce1a4ee73:content/actions/reference/security/secure-use.md
  - url: https://docs.zizmor.sh/audits/
    title: Audit Rules - zizmor
    publisher: zizmor project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "To fully remediate the vulnerability, you should not use ${{ env.VARNAME }}, since that is still a template expansion."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
enforced_by: [zizmor:template-injection]
---

## Claim

A `${{ }}` expression inside `run:` is pasted into the script text before the shell ever starts, so attacker-controlled values such as pull request titles or issue titles become code.
Bind the value in the step's `env:` block, then read it as a quoted shell variable (`"$TITLE"`).
Rewriting the script to `${{ env.TITLE }}` changes nothing: it is still template substitution.

## Decision questions

- Does any `${{ }}` inside `run:` (or another code-bearing input) reference attacker-controllable event fields such as a pull request title or issue title?
- After moving the value to `env:`, does the script read it as `"$NAME"` (bash/sh) or `$env:NAME` (PowerShell), not as `${{ env.NAME }}`?
- Is the shell variable double-quoted so whitespace in the value is not word-split?

## Misuse and limits

- The indirection protects script generation: the value stays in memory as a variable instead of becoming part of the script text. Keep it a variable inside the script as well.
- Windows runners default to PowerShell, whose variable syntax differs; set `shell: bash` or use PowerShell syntax deliberately.
- Passing the value to an action as a `with:` input, instead of building an inline script from it, is the other approach the Secure use reference recommends.
