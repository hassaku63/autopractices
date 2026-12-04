# ADR 0004: Agents run on GitHub Actions within a fixed budget

- Status: Accepted
- Date: 2026-12-05

## Context

Collection, verification, and translation are done by AI agents. They must run without the owner starting a session, stay within a fixed cost, and be safe in a public repository that reads untrusted web pages.

## Decision

### Where and how often

- Agents run as Claude Code on GitHub Actions.
- Practices do not change often. Updates run at most once a week. Freshness checks run every two weeks or monthly. The owner reviews once a week, and each run opens no more pull requests than one weekly review can handle.
- Jobs that use an LLM run together in one weekly run.

### Budget

- The limit is USD 50 per month.
- Hard stop: the Anthropic Console workspace spend limit.
- Early warning: each run records its cost. When the monthly total passes 80% of the limit, scheduled jobs stop and an issue is opened.
- Light models do triage. Strong models are used only for writing and re-verifying items.

### Security

- Agents that read web content are read-only and return structured JSON. A separate job with write permissions creates issues and pull requests from that output (the "safe outputs" pattern).
- No `pull_request_target`. Since 2026-12-02, GitHub blocks it by default in public repositories. Code from a pull request never runs in a job that holds secrets.
- Secrets live in an Environment and are passed to the single step that needs them.
- Actions are pinned by commit SHA. The default `permissions` is `contents: read`. actionlint and zizmor run in CI.
- The agent action is kept at a version with known vulnerabilities fixed. Configuration from pull requests, such as `.mcp.json`, is not loaded.
- Each run has limits on issues, pull requests, tokens, and cost.
- Model names are set in one place, not in each workflow.

## Consequences

- The owner sets the Console spend limit and the Environment secret by hand.
- Agent jobs cannot browse. They work only on what the fetch job gives them (see ADR 0003).
