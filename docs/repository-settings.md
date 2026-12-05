# Repository settings

Settings that live on GitHub, not in files. The self-audit (roadmap #1, P5) compares this list with the live settings.

## Ruleset `protect-main`

Applies to the default branch. Enforcement: active. No bypass actors; to work around it in an emergency, disable the ruleset.

| Rule | Setting |
|---|---|
| Deletion | blocked |
| Non-fast-forward (force push) | blocked |
| Pull request | required; 0 approvals; code owner review not required (`.github/CODEOWNERS` only requests the owner's review); merge method: squash only |
| Required status checks | `check` from GitHub Actions (the job in `.github/workflows/ci.yml`); branches need not be up to date |

## Repository

| Setting | Value |
|---|---|
| Visibility | public |
| Merge methods | squash only (merge commits and rebase merging disabled) |
| Auto-merge | allowed |
| Delete head branches after merge | on |

## Actions

| Setting | Value |
|---|---|
| Allowed actions | all |
| Require actions pinned to a full commit SHA | on (workflows onboarded to `.github/workflows/actions.lock` satisfy it with tag references) |
| Require lockfile | off (not needed while SHA pinning is required; see #22) |
| Workflow permissions | read; "Allow GitHub Actions to create and approve pull requests" on (`agent.yml` publish opens pull requests with `GITHUB_TOKEN`; no ruleset requires approvals, so approving grants nothing) |

## Environments

| Environment | Deployment branches | Secrets | Used by |
|---|---|---|---|
| `agent` | `main` only | `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`, owner's subscription; ADR 0005) | `agent.yml` jobs `work` and `triage`; `evaluate.yml` job `run`; `audit.yml` job `audit`; `translate.yml` job `translate` |

## How to read the live values

```sh
gh api repos/hassaku63/autopractices/rulesets
gh api repos/hassaku63/autopractices --jq '{visibility, allow_merge_commit, allow_rebase_merge, allow_squash_merge, allow_auto_merge, delete_branch_on_merge}'
gh api repos/hassaku63/autopractices/actions/permissions
gh api repos/hassaku63/autopractices/environments --jq '.environments[] | {name, deployment_branch_policy}'
```
