# ADR 0005: Agent jobs run claude-code-action with the owner's subscription

- Status: Accepted
- Date: 2026-12-05
- Supersedes: the "Budget" section of ADR 0004

## Context

The owner requires agent jobs to run without the owner's computer, started by a schedule or a GitHub event, with their definition in this repository. The owner prefers not to issue a separate API key. Writer and verifier must not share context; a different provider is welcome but not required.

Options compared on 2026-12-05 (#32, #31):

- Claude Code cloud scheduled tasks need no secret, but their definition lives in the owner's claude.ai account, outside this repository.
- GitHub Copilot automations are not available in public repositories.
- GitHub Agentic Workflows accept only an Anthropic API key for Claude, and keyless Copilot only in organization-owned repositories.
- Cursor (now documented as Grok Build) is evaluated in #31.

## Decision

- Agent jobs run in `.github/workflows/agent.yml` with `anthropics/claude-code-action`, authenticated with `CLAUDE_CODE_OAUTH_TOKEN`. The owner creates it once with `claude setup-token`; runs use the owner's Claude subscription, not API billing.
- **Issue selection.** The weekly run works on `stage:ready` issues of four kinds (ADR 0014). It writes a new item for a `candidate`, and re-verifies the item for a `stale`, `drift`, or `content-fix` issue. It skips an issue about a synthesis, an issue with `needs-decision`, one that is blocked, and one that already has an open agent pull request. All four kinds share one order, given in `AGENTS.md`.
- The secret lives in the Environment `agent`, which only `main` may deploy to.
- **Cost limit**: the subscription's usage limits. When they are reached, the run fails and the issues are picked again the next week. Each run works on at most three issues (open agent pull requests count against the three). A run the owner dispatches with a list of issues works on exactly those, without this limit, and does not triage.
- **Writer and verifier** are separate sessions. The verifier sees only the proposed item and the fetched sources, not the writer's reasoning. When the verifier fails a new or changed item, the writer gets the verdict and corrects the item once, and a new verifier session checks the result without seeing the first verdict. The last verdict decides whether the pull request can auto-merge; after a second fail it waits for the owner. The pull request shows the problems from both verdicts. When the writer proposed no change, a failed verdict goes to the owner without a correction. Instructions live in `agents/writer.md` and `agents/verifier.md`.
- **LLM steps** get `Read`, `Grep`, and `Glob` only, with `--permission-mode default` and no shell, edit, or network tools. They return JSON validated by `--json-schema` (`schema/agent-*.schema.json`), and receive a read-only `GITHUB_TOKEN`.
- **Sources** are fetched before the LLM steps by `scripts/fetcher.py`. Page text stays in the job and is never uploaded (ADR 0003).
- **Publishing** is done by a job without an LLM (`scripts/agent.py publish`):
  - It applies the proposal, sets dates, and runs the validator.
  - It commits through the GitHub API and opens the pull request with `GITHUB_TOKEN`.
  - It enables auto-merge when the verifier passed, every quote was found, and the latest verifier evaluation passed (ADR 0007). This covers new items and changed text. A pull request still waits for owner review when it deprecates or retires an item, raises its strength, or changes its id or domain (owner decision, 2026-12-05).
  - The owner reviews auto-merged items after the fact: the monthly health report lists the agent pull requests that auto-merged that month.
- **CI on agent pull requests**: publish jobs open pull requests with the installation token of a dedicated GitHub App (#164), so the `pull_request` CI run starts without approval. The App's key lives in the Environment `publish` (`main` only) and only LLM-free publish jobs receive it. Without the App, pull requests opened with `GITHUB_TOKEN` start CI only after the owner approves it; a dispatched CI run does not satisfy the required check (tested in #34).

## Consequences

- The token is tied to the owner's subscription. If the subscription ends, agent runs fail; the freshness scan (no LLM) keeps working.
- The 80% early warning of ADR 0004 is dropped: subscription usage is not reported per run.
- Adding another provider (#31) changes only the work job; pick, publish, and the merge gate stay the same.
