---
id: agent-worktree-base-branch
title: Check which commit a new agent worktree starts from before asking the agent to build on local work
domain: agent-workflow
kind: version-dependent
strength: official
applies_to:
  claude-code: "current docs (introducing version not stated)"
  codex-app: "current docs (introducing version not stated)"
status: active
sources:
  - url: https://code.claude.com/docs/en/worktrees.md
    title: Run parallel sessions with worktrees
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "New worktrees branch from the repository's default branch."
    license: unknown
  - url: https://learn.chatgpt.com/docs/environments/git-worktrees.md
    title: Worktrees
    publisher: OpenAI
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "The starting commit is the `HEAD` commit of the branch selected when you start your chat. If you chose a branch with local changes, Codex applies the uncommitted changes to the worktree as well."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 90
---

## Claim

An agent worktree is not automatically a copy of your current work. By default, Claude Code starts new worktrees, including subagent worktrees, from the remote default branch (`worktree.baseRef: "fresh"`). Unpushed commits and feature-branch state are missing unless you set `"head"`. Codex has you pick the starting branch below the composer when a worktree chat begins. Before you hand an agent a task that depends on recent local changes, check which commit its worktree starts from.

## Decision questions

- Does the task rely on commits that exist only locally, or on a feature branch that is not the default branch? Then a `"fresh"` base will not contain them.
- Are you isolating subagents that must continue in-progress work? The Claude Code docs recommend `"head"` for that case, and subagent worktrees use the same base setting as `--worktree`.
- Do you need a specific existing branch? `worktree.baseRef` accepts only `"fresh"` or `"head"`, not a branch name. Create the worktree with `git worktree add` and start the agent inside it.
- In Codex, which branch is selected below the composer? Codex starts from that branch's `HEAD` and carries its uncommitted changes over.
- Does the agent also need gitignored files such as `.env`? Neither base copies them. Both tools read a `.worktreeinclude` file for that.

## Misuse and limits

- `"fresh"` is not always the latest remote state. Claude Code fetches the default branch only when the repository has not been fetched in the last 24 hours. The fetch is capped at a few seconds, and if it fails Claude Code falls back to the locally cached ref.
- If no remote is configured, or `origin/HEAD` is not available, a `"fresh"` worktree falls back to your local `HEAD`. A worktree that happens to match your local work is therefore no proof of the setting.
- Run from inside a worktree, `"head"` means that worktree's `HEAD`, not the main checkout's.
- The Claude Code docs say `"head"` carries commits and branch state. They do not say that uncommitted edits are carried, so commit before you rely on them.
- Starting from local work is not always right. A clean default-branch base keeps an unrelated fix free of half-finished local changes.
