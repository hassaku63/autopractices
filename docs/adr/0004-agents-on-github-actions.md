# ADR 0004: Agents run on GitHub Actions within a fixed budget

- Status: Accepted; the "Budget" section is superseded by ADR 0005
- Date: 2026-12-05

## Context

Collection, verification, and translation are done by AI agents. They must run without the owner starting a session, stay within a fixed cost, and be safe in a public repository that reads untrusted web pages.

## Decision

### Where and how often

- Agents run as Claude Code on GitHub Actions.
- Practices do not change often. Updates run at most once a week. Freshness checks run every two weeks or monthly. The owner reviews once a week, and each run opens no more pull requests than one weekly review can handle.
- When LLM jobs run: superseded by ADR 0010 (night window).

### Budget

Superseded by ADR 0005: runs use the owner's Claude subscription, and its usage limits are the cost limit.

### Security

- Agents that read web content are read-only and return structured JSON. A separate job with write permissions creates issues and pull requests from that output (the "safe outputs" pattern).
- Agents have no network tools, with one exception: a vendor channel, where a vendor's own tool reads that vendor's documentation (ADR 0003). The Claude Code channel (#256) may use WebFetch only on the Anthropic hosts listed for that run. It has no shell and no write tools, and it returns JSON that a deterministic step checks.
- No `pull_request_target`. Since 2026-12-02, GitHub blocks it by default in public repositories. Code from a pull request never runs in a job that holds secrets.
- Secrets live in an Environment and are passed to the single step that needs them.
- Actions are locked to commits (`.github/workflows/actions.lock`; see AGENTS.md). The default `permissions` is `contents: read`. actionlint and zizmor run in CI.
- The agent action is kept at a version with known vulnerabilities fixed. Configuration from pull requests, such as `.mcp.json`, is not loaded.
- Each run has limits on issues, pull requests, tokens, and cost.
- Model names are set in one place, not in each workflow.

### Dependabot updates

- Dependabot (`.github/dependabot.yml`) proposes updates of actions and Python packages once a week, seven days after a release at the earliest.
- `scripts/dependencies.py` merges a Dependabot pull request without the owner when every commit is a verified Dependabot commit, it changes only `uv.lock`, CI passed, no package is added or removed, and each changed package keeps its source and its major version (below 1.0, also its minor version). It runs daily in `.github/workflows/watch.yml`, reads the pull request through the GitHub API, and never runs its code.
- The owner merges every other Dependabot pull request, including all updates of actions, because actions run in jobs that hold secrets, and because the `GITHUB_TOKEN` of the merge job cannot change workflow files.

## Consequences

- The owner sets the Environment secret by hand (ADR 0005).
- Agent jobs cannot browse. They work only on what the fetch job gives them (see ADR 0003). The vendor channel above is the only exception.
