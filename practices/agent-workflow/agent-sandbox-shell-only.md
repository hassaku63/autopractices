---
id: agent-sandbox-shell-only
title: "Do not treat Claude Code's sandbox as agent containment: it covers only shell commands and can let them run unsandboxed"
domain: agent-workflow
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://code.claude.com/docs/en/sandboxing.md
    title: Configure the sandboxed Bash tool
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The sandbox covers shell commands only."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
related: [harness-hard-rules-outside-prompts]
---

## Claim

Turning on Claude Code's sandbox does not contain the whole agent. It confines shell commands and their subprocesses; built-in file and web tools answer to permission rules, and hooks and local MCP servers run with full access. Sandboxed commands can still read most of the machine, `~/.ssh` included. If the sandbox is your security gate, set `allowUnsandboxedCommands: false` so failed commands are never retried outside it, and `failIfUnavailable: true` so an unsupported platform or failed dependency check stops the launch.

## Decision questions

- Which of the agent's actions bypass the sandbox here? The built-in tools (Read, Edit, Write, WebFetch, WebSearch) are governed by permission rules, so `denyRead` leaves the Read tool free and `allowedDomains` puts no limit on WebFetch. Command hooks, local MCP servers, LSP servers, plugin monitors, the status line command, and `apiKeyHelper` run unconfined. To enclose all of them too, the page says to place Claude Code as a whole inside a container, a virtual machine, or the sandbox runtime.
- Who approves an unsandboxed retry? Claude may rerun a failed command with `dangerouslyDisableSandbox`. In an interactive terminal session, `bypassPermissions` mode runs it without asking, auto mode leaves it to a classifier, manual and `acceptEdits` modes prompt, and `dontAsk` denies it. A matching allow rule (for example `Bash(curl *)`) also approves it, but an ask rule for `Bash(dangerouslyDisableSandbox:true)` beats that allow rule and forces a prompt on Bash retries even in auto and `bypassPermissions` modes.
- Can the sandbox start on every machine that runs the agent? It runs on macOS, Linux, and WSL2; on Linux and WSL2 it needs `bubblewrap` and `socat`. On native Windows, commands run unsandboxed. Without `failIfUnavailable`, an unsupported platform or a failed startup dependency check also means unsandboxed commands; with it, Claude Code exits at startup, native Windows included. With it set, a session in an Anthropic-hosted environment can still start.
- Which credentials can a sandboxed command see? Reads cover most of the machine, `~/.ssh` and `~/.aws/credentials` among them, and the environment, secrets included, is inherited from Claude Code. No credential is denied unless you list it: add each file and variable under `sandbox.credentials` with `"mode": "deny"`. That protects sandboxed Bash commands only, and the file entries stop applying if filesystem isolation is turned off; the variable entries still apply.
- Where is `allowUnsandboxedCommands: false` set? Placed in user or managed settings, or passed with `--settings`, it wins over a project's `true`. Before v2.1.285, a project's `true` beat a user-settings `false`. Set in managed settings or with `--settings`, it makes the sandbox admin-required, and Claude Code then disregards any sandbox-loosening setting found in the repository's files, including its `excludedCommands`.

## Misuse and limits

- Strict sandbox mode (`allowUnsandboxedCommands: false`) does not cover everything: commands that match `excludedCommands` still run outside, and what you type yourself at the `!` prompt is not confined either, except in background sessions and in Linux sessions with `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` set.
- The sandbox is off by default, and the page says it lowers risk without being a complete isolation boundary. Read its limitations before using it as a hard control.
- Network filtering trusts the hostname the client sends and, by default, does not look inside TLS. An allowed broad domain such as `github.com` can become an exfiltration route, and domain fronting may reach hosts the allowlist does not name. For stronger guarantees the page points to a custom proxy that terminates and inspects TLS.
- Widening the defaults can undo the boundary. Allowing `/var/run/docker.sock` through `allowUnixSockets` effectively opens the host; write access to `$PATH` directories, system configuration, or shell files such as `.bashrc` can lead to code execution elsewhere; `enableWeakerNestedSandbox` considerably weakens the Linux sandbox.
- Filesystem and network isolation depend on each other: without the network side, a compromised agent could send out SSH keys. Before widening either side with an extra `allowWrite` path, `excludedCommands` exception, or broad entry in `allowedDomains`, check that it does not cancel what the other side blocks.
- Subagents share the parent session's sandbox settings. A mod's own processes are not confined, and computer use acts on your real desktop, not in an isolated environment.
