---
id: agent-worktree-branch-and-cleanup
title: Do not force an agent worktree's branch into another checkout; hand off, and clean up with git worktree remove
domain: agent-workflow
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://mirrors.edge.kernel.org/pub/software/scm/git/docs/git-worktree.html
    title: git-worktree(1) Manual Page
    publisher: The Git Project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Only clean worktrees (no untracked files and no modification in tracked files) can be removed."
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
    retrieved_at: 2026-12-06
    quote: "To clean up a worktree that the sweep keeps, run `git worktree remove`, adding `--force` if the worktree has uncommitted changes or untracked files."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Git lets a branch be checked out in only one worktree at a time, so `git worktree add` refuses when that branch is already checked out elsewhere unless you override with `--force`. Prefer switching the other worktree off that branch, or use the tool's handoff, rather than forcing a second checkout. When done, remove the worktree with `git worktree remove`, which refuses unclean worktrees; deleting the directory by hand leaves stale records until `git worktree prune` or gc clears them.

## Decision questions

- Does the agent's worktree sit on a named branch, or on a detached HEAD that leaves every branch free for you?
- Do you need the work in your main checkout (your IDE, a single running dev server)? If so, does your tool offer a handoff that moves the work for you?
- Can you test the change inside the worktree instead, so the branch never needs to move?
- Before removing a worktree, does it still hold uncommitted changes, untracked files, unpushed commits, or gitignored files such as `.env` you want to keep?
- Is the worktree locked (for example by the agent tool while a session runs)? Then check why before unlocking it.

## Misuse and limits

- `git worktree add --force` overrides the one-branch safeguard. Do not use it to dodge the error.
- `git worktree remove --force` discards uncommitted and untracked work. Commit, push, or copy out what you need first. Claude Code's exit check and sweep ignore gitignored files such as `.env`, so copy those out before the tool cleans up; that limit is Claude Code's, not git's clean check for `worktree remove`.
- If a directory was already deleted by hand, run `git worktree prune` (try `-n` first to see what it would drop) instead of leaving stale entries; until then, `git worktree add` refuses to reuse that path without `--force`.
- Agent tools may create and clean up their own worktrees automatically, with their own retention rules; this item covers worktrees you manage or clean up yourself.
