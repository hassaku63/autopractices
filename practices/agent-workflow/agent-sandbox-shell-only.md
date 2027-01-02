---
id: agent-sandbox-shell-only
title: "Do not treat Claude Code's sandbox as agent containment: it covers only shell commands and can let them run unsandboxed"
domain: agent-workflow
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://code.claude.com/docs/en/sandboxing.md
    title: Bash sandboxing overview
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2027-01-02
    quote: "Bash sandboxing isn't a security boundary."
    license: unknown
  - url: https://code.claude.com/docs/en/sandbox-reference.md
    title: Bash sandboxing reference
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2027-01-02
    quote: "The list applies only to sandboxed commands."
    license: unknown
  - url: https://code.claude.com/docs/en/sandbox-setup.md
    title: Set up Bash sandboxing
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2027-01-02
    quote: "Sandboxed commands can read your other credential files and see secrets you exported as environment variables."
    license: unknown
  - url: https://code.claude.com/docs/en/sandbox-admin-config.md
    title: Require Bash sandboxing for your organization
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2027-01-02
    quote: "On Windows, Bash sandboxing runs only in WSL2."
    license: unknown
verified_at: 2027-01-02
edited_at: 2027-01-02
review_interval_days: 90
related: [harness-hard-rules-outside-prompts]
---

## Claim

Turning on Claude Code's sandbox does not contain the agent. It limits the commands that Claude starts through Bash, PowerShell, and Monitor. File and web tools answer to permission rules, and command hooks and local MCP servers keep your full access. To contain Claude Code itself, put it in a container or virtual machine. Where you rely on the sandbox, set `allowUnsandboxedCommands: false` to stop retries outside it, and `failIfUnavailable: true` so that Claude Code does not start without it.

## Decision questions

- Which of the agent's actions bypass the sandbox here? Read, Edit, Write, WebFetch, and WebSearch are governed by permission rules, so a path that the sandbox hides stays open to the Read tool until a Read deny rule covers it. Command hooks, local MCP servers, plugin LSP servers and monitors, mods, the status line command, and the `apiKeyHelper` script run unconfined, and so do apps driven through computer use.
- Who approves an unsandboxed retry? Manual and `acceptEdits` modes ask you, auto mode leaves it to a classifier, `dontAsk` denies it, and `bypassPermissions` can let it run without a prompt. An allow rule that matches the command, such as `Bash(curl *)`, can also skip the prompt.
- Can the sandbox start on every machine that runs the agent? It needs macOS, Linux, or WSL2, and on the last two also `bubblewrap` and `socat`. If it cannot start, Bash commands run unsandboxed by default; with the sandbox enabled and `failIfUnavailable: true`, Claude Code exits at startup instead, native Windows included. A session in an Anthropic-hosted environment is the exception: it can start without the dependencies and then ignores your sandbox rules.
- Which credentials can a sandboxed command see? Since v2.1.341 a default list hides `~/.aws` and most of `~/.ssh`, but not everywhere: for example, not in some Claude Desktop sessions, and not where filesystem isolation is off. Do not take that list as complete: it leaves out what some everyday tools log in with, such as `~/.npmrc` and `~/.kube/config`, and every exported variable. Add what you want to withhold to `sandbox.credentials` with `"mode": "deny"`.
- Can a repository loosen your sandbox? Its `.claude/settings.json` can hold entries that do. From v2.1.285 you can make Claude Code ignore some of them. Managed settings must turn the sandbox on (`enabled: true` under `sandbox`) and also set `network.allowManagedDomainsOnly: true` or `allowUnsandboxedCommands: false`. The second key also works through `--settings`, unless managed settings set it to `true`.

## Misuse and limits

- Strict sandbox mode (`allowUnsandboxedCommands: false`) stops the retries, but it is not a full lock. Commands that match `excludedCommands`, and what you type after `!`, can still run outside the sandbox. Before you exclude a command, check whether it runs files that Claude can edit: such an exclusion can let Claude run its own code unsandboxed.
- The sandbox is off by default.
- An allowed host is a way out for whatever a command can read, so do not allow a host as broad as `github.com`. The proxy judges hostnames only, which domain fronting can exploit.
- Extra write access can defeat the sandbox later: a program placed in a folder on `$PATH`, or a changed shell startup file such as `~/.bashrc`, may run outside it.
- Treat `.git` as an open route even with the default access. The sandbox leaves part of that folder writable, so a later git run, yours or CI's, can execute what a sandboxed command put there, and no sandbox limits that run.
- Subagents run their commands in the same sandbox.
