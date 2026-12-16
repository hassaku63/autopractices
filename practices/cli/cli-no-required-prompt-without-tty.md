---
id: cli-no-required-prompt-without-tty
title: Do not require an interactive prompt; use flags when stdin is not a TTY
domain: cli
kind: anti-pattern
strength: school
status: active
sources:
  - url: https://clig.dev/llms.txt
    title: Command Line Interface Guidelines
    publisher: Aanand Prasad, Ben Firshman, Carl Tashian, and Eva Parish
    kind: individual
    tier: 3
    retrieved_at: 2026-12-16
    quote: "Never _require_ a prompt.** Always provide a way of passing input with flags or arguments. If `stdin` is not an interactive terminal, skip prompting and just require those flags/args."
    license: CC-BY-SA-4.0
verified_at: 2026-12-16
edited_at: 2026-12-16
review_interval_days: 180
---

## Claim

Never make an interactive prompt the only way to supply required input: always accept the same information through flags or arguments. On a non-TTY stdin, do not prompt; take the value from those flags or arguments only. When the CLI offers a no-input mode such as `--no-input`, honor it by skipping prompts and interactive behavior, and if input is still required, fail with guidance on which flag to pass.

## Decision questions

- Is this value required to finish the command? Expose a flag or argument for it so a prompt is never the only path.
- Is stdin an interactive terminal (a TTY)? Only then may you offer a prompt; otherwise skip prompting and require the flag or argument form.
- Did the user pass `--no-input` or another documented no-input mode? Skip every prompt and other interactive behavior; if the command still needs input, exit with an error that names the flag to use.

## Misuse and limits

- Blocking on a prompt when stdin is a pipe or a script leaves the process waiting with no way for the caller to answer.
- Offering a prompt without a flag or argument alternative forces interactive use even when the caller could have passed the value non-interactively.
- Sole source support is the Command Line Interface Guidelines (`clig.dev` `/llms.txt`), so this item is school strength until a tier 1 or tier 2 source states the same rule.
