---
id: cli-no-blocking-pager-or-prompt
title: Do not block non-interactive callers on a pager or a confirmation prompt
domain: cli
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-envvars.html
    title: Configuring environment variables for the AWS CLI
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Specifies the pager program used for output. By default, AWS CLI version 2 returns all output through your operating system’s default pager program. To disable all use of an external paging program, set the variable to an empty string."
    license: unknown
  - url: https://docs.aws.amazon.com/cli/latest/userguide/cli-usage-pagination.html
    title: Using the pagination options in the AWS CLI
    publisher: Amazon Web Services
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In order of precedence, you can disable all use of an external paging program in the following ways: + Use the `--no-cli-pager` command line option to disable the pager for a single command use. + Set the `cli_pager` setting or `AWS_PAGER` variable to an empty string."
    license: unknown
  - url: https://docs.cloud.google.com/sdk/docs/scripting-gcloud
    title: Scripting gcloud CLI commands
    publisher: Google
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Some gcloud CLI commands are interactive, prompting users for confirmation of an operation or requesting additional input for an entered command. In most cases, this is not desirable when running commands in a script or other automation. You can disable prompts from gcloud CLI commands by setting the disable_prompts property in your configuration to True or by using the global --quiet or -q flag."
    license: unknown
  - url: https://docs.cloud.google.com/gemini-enterprise-agent-platform/agents/codemender/set-up-environment
    title: Set up your CodeMender environment
    publisher: Google
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "In a non-interactive environment without --bypass-warning , cm fails with warning not acknowledged ."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [cli-no-required-prompt-without-tty]
---

## Claim

Do not leave a non-interactive caller blocked in a pager or at a confirmation prompt. Disable AWS CLI version 2's default pager with `--no-cli-pager` or an empty `AWS_PAGER` / `cli_pager`. Disable script prompts with a documented switch such as `gcloud`'s `--quiet`. If a warning must be acknowledged, fail when the bypass is missing in a non-interactive environment, as CodeMender does without `--bypass-warning`.

## Decision questions

- Does the CLI send long output through the system pager by default, as AWS CLI version 2 does? Document how to disable it for a single command and for the whole session.
- Does the command ask for confirmation or other interactive input? Provide a flag or config that skips the prompt for scripts and agents, such as `gcloud`'s `--quiet` or `disable_prompts`.
- Is there a one-time warning that must be acknowledged? In a non-interactive environment, fail with a clear error when the bypass is missing rather than blocking on the prompt, as CodeMender does without `--bypass-warning`.

## Misuse and limits

- A pager that expects keyboard input hangs agents and CI the same way an unanswered confirmation prompt does; disabling the pager is part of non-interactive use, not only a display preference.
- `cli-no-required-prompt-without-tty` covers skipping prompts when stdin is not a TTY; this item adds pagers and the documented bypass / fail-closed pattern for confirmations and warnings.
- Product-specific flag names differ (`--no-cli-pager`, `--quiet`, `--bypass-warning`); copy the escape your CLI documents rather than inventing a second spelling beside it.
