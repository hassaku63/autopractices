---
id: agent-worktree-setup-ignored-files
title: "Set up each agent worktree: it is a fresh checkout without .env, installed dependencies, or other gitignored files"
domain: agent-workflow
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://code.claude.com/docs/en/worktrees.md
    title: Run parallel sessions with worktrees
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "A worktree is a fresh checkout, so untracked files like `.env` or `.env.local` from your main repository are not present."
    license: unknown
  - url: https://learn.chatgpt.com/docs/environments/git-worktrees.md
    title: Worktrees
    publisher: OpenAI
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Codex only copies ignored files that match `.worktreeinclude`; it doesn't copy other local files that Git doesn't track."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

An agent worktree is a new checkout of tracked files only: `.env`, installed dependencies, and build output from the main checkout are absent. Run the project's setup in each new worktree, and list the gitignored files it needs in `.worktreeinclude`, which Claude Code and the Codex desktop app both read. Before removing a worktree, copy out gitignored files you want to keep: Claude Code does not count them when it decides whether a worktree is clean.

## Decision questions

- What does a fresh clone of this repository need before tests or the app run (dependency install, generated code, local config)? Is that written down as one setup step the agent can run?
- Which gitignored files must exist in every worktree, and are they listed in `.worktreeinclude` at the repository root?
- Should the agent's worktree see those files at all? A secrets file copied in is readable by the agent working there.
- When an agent run fails in a worktree on a missing file or module, is the cause the environment rather than the code it is asked to change?
- Does the worktree hold ignored local files (notes, local databases, `.env` edits) that must be saved before it is removed or swept?

## Misuse and limits

- `.worktreeinclude` copies only files that match a pattern and are also gitignored; tracked files are never copied. It is for small local files, not a substitute for installing dependencies: Claude Code's docs say to install them in the worktree, and Codex offers local environment setup scripts.
- In Claude Code, `.worktreeinclude` applies to worktrees it creates with git (`--worktree`, subagent worktrees, desktop parallel sessions). With a `WorktreeCreate` hook it is not processed; copy the files in the hook instead.
- In Codex, `.worktreeinclude` applies to local managed worktrees in the desktop app, not to remote worktrees or worktrees you create yourself with git. It skips symlinks and does not overwrite files already present.
- Neither Claude Code's exit check nor its periodic sweep of subagent and background-session worktrees counts gitignored files as work, so a worktree holding only ignored files can be removed.
