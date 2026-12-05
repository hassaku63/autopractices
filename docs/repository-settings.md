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

Publish jobs open pull requests with this App's installation token, so CI starts without the owner's approval click (#164, ADR 0005). The App is `autopractices-bot`.

Setup, once, by the owner:

1. Settings > Developer settings > GitHub Apps > New GitHub App. Homepage URL: the repository URL. Webhook: off.
2. Repository permissions: Contents: Read and write; Pull requests: Read and write; Issues: Read and write; Metadata: Read-only (default). Nothing else. Where can it be installed: only this account.
3. Install the App on `hassaku63/autopractices` only.
4. Generate a private key on the App's settings page; GitHub creates it (RSA) and the browser downloads `<app>.<date>.private-key.pem`.
5. Run `bash tools/publish-app-key.sh` (or pass the `.pem` path). It asks for the App's Client ID if `gh` cannot read it, proves with a short-lived JWT that the key and Client ID belong to the App, that the owner is `hassaku63`, and that the App is installed here, then creates the environment `publish` (`main` only), sets the variable `PUBLISH_APP_CLIENT_ID` and the secret `PUBLISH_APP_PRIVATE_KEY`, and offers to delete the local key.

Key rotation, every 180 days and at once on any suspicion of a leak: generate a new key (step 4), run step 5 with it, then delete the old key on the App's settings page. The script records the date in the repository variable `PUBLISH_APP_KEY_SET_AT`; the monthly health report opens an issue assigned to the owner once the key is 180 days old. GitHub has no API to create or delete App keys, so these two clicks stay manual. An App can hold up to 25 keys, so nothing stops in between. The keys are RSA and the transport is not post-quantum (GitHub offers neither choice), so rotation limits what recorded traffic could reveal later; installation tokens expire after one hour.

To revoke: delete the private key in the App settings, or uninstall the App. The jobs fall back to `GITHUB_TOKEN` once the variable is removed.

## How to read the live values

```sh
gh api repos/hassaku63/autopractices/rulesets
gh api repos/hassaku63/autopractices --jq '{visibility, allow_merge_commit, allow_rebase_merge, allow_squash_merge, allow_auto_merge, delete_branch_on_merge}'
gh api repos/hassaku63/autopractices/actions/permissions
gh api repos/hassaku63/autopractices/environments --jq '.environments[] | {name, deployment_branch_policy}'
```
