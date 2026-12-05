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
| Workflow permissions | read; "Allow GitHub Actions to create and approve pull requests" on (publish jobs fall back to `GITHUB_TOKEN` when the publishing App is not configured; no ruleset requires approvals, so approving grants nothing) |

## Environments

| Environment | Deployment branches | Secrets | Used by |
|---|---|---|---|
| `agent` | `main` only | `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`, owner's subscription; ADR 0005) | `agent.yml` jobs `work` and `triage`; `evaluate.yml` job `run`; `audit.yml` job `audit`; `translate.yml` job `translate` |
| `publish` | `main` only | `PUBLISH_APP_PRIVATE_KEY` (secret) and `PUBLISH_APP_CLIENT_ID` (variable) of the publishing GitHub App | `agent.yml` job `publish`; `translate.yml` job `publish`. Without the variable, these jobs fall back to `GITHUB_TOKEN` and CI waits for the owner's approval |

## Publishing GitHub App

Publish jobs open pull requests with this App's installation token, so CI starts without the owner's approval click (#164, ADR 0005). Setup, once, by the owner:

1. Settings > Developer settings > GitHub Apps > New GitHub App. Name: any (for example `autopractices-publisher`). Homepage URL: the repository URL. Webhook: off.
2. Repository permissions: Contents: Read and write; Pull requests: Read and write; Issues: Read and write; Metadata: Read-only (default). Nothing else. Where can it be installed: only this account.
3. Create the App, note its Client ID, and generate a private key (a `.pem` file).
4. Install the App on `hassaku63/autopractices` only.
5. Repository Settings > Environments > `publish` (create it if missing): deployment branches `main` only; add the variable `PUBLISH_APP_CLIENT_ID` (the Client ID) and the secret `PUBLISH_APP_PRIVATE_KEY` (the whole `.pem` content). Then delete the local `.pem` file.

To revoke: delete the private key in the App settings, or uninstall the App. The jobs then fall back to `GITHUB_TOKEN` once the variable is removed.

## How to read the live values

```sh
gh api repos/hassaku63/autopractices/rulesets
gh api repos/hassaku63/autopractices --jq '{visibility, allow_merge_commit, allow_rebase_merge, allow_squash_merge, allow_auto_merge, delete_branch_on_merge}'
gh api repos/hassaku63/autopractices/actions/permissions
gh api repos/hassaku63/autopractices/environments --jq '.environments[] | {name, deployment_branch_policy}'
```
