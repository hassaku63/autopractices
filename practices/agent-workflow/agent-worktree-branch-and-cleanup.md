---
id: agent-worktree-branch-and-cleanup
title: Do not force an agent worktree's branch into another checkout; hand off, and clean up with git worktree remove
domain: agent-workflow
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.kernel.org/pub/software/scm/git/docs/git-worktree.html
    title: git-worktree(1) Manual Page
    publisher: The Git Project
    kind: official-doc
    tier: 2
    retrieved_at: 2027-01-02
    quote: "The worktree has untracked files or modifications in tracked files."
    license: unknown
  - url: https://learn.chatgpt.com/docs/environments/git-worktrees.md
    title: Worktrees
    publisher: OpenAI
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "If you plan on checking out the branch locally, use Handoff to move the chat into Local instead of trying to keep the same branch checked out in both places at once."
    license: unknown
  - url: https://code.claude.com/docs/en/worktrees.md
    title: Run parallel sessions with worktrees
    publisher: Anthropic
    kind: official-doc
    tier: 2
    retrieved_at: 2027-01-02
    quote: "To clean up a worktree that the sweep keeps, run `git worktree remove`, adding `--force` if the worktree has uncommitted changes or untracked files."
    license: unknown
verified_at: 2026-12-06
edited_at: 2027-01-02
review_interval_days: 90
---

## Claim

By default, `git worktree add` refuses a branch that another worktree has checked out. Do not force it: switch the other worktree off that branch or, if your tool has one, use its handoff. Clean up with `git worktree remove` instead of deleting the directory. It refuses while the worktree has uncommitted or untracked files, contains submodules, or is mid-operation, as in a rebase. A directory deleted by hand leaves stale records until `git worktree prune` or gc clears them.

## Decision questions

- Does the agent's worktree sit on a named branch, or on a detached HEAD, which holds no branch?
- Do you need the work in your main checkout (your IDE, a single running dev server)? If so, does your tool offer a handoff that moves the work for you?
- Can you test the change inside the worktree instead, so the branch never needs to move?
- Before removing a worktree, does it still hold uncommitted changes, untracked files, unpushed commits, or gitignored files such as `.env` you want to keep?
- Is the worktree locked (for example by the agent tool while a session runs)? Then check why before unlocking it.

## Misuse and limits

- `git worktree add --force` overrides the one-branch safeguard. Do not use it to dodge the error.
- `git worktree remove --force` discards uncommitted and untracked work. A refusal can have other causes: submodules alone, or an unfinished rebase, am, bisect, cherry-pick, or revert, whose state the forced removal throws away. Run `git status` in the worktree before you force it. Commit, push, or copy out what you need first. Claude Code's exit check and sweep ignore gitignored files such as `.env`, so copy those out before the tool cleans up. Do the same before `git worktree remove`: git's page does not list ignored files among the reasons to refuse.
- If a directory was already deleted by hand, run `git worktree prune` (try `-n` first to see what it would drop) instead of leaving stale entries; until then, `git worktree add` refuses to reuse that path without `--force`. A locked entry is not pruned.
- Agent tools may create and clean up their own worktrees automatically, with their own retention rules; this item covers worktrees you manage or clean up yourself.
