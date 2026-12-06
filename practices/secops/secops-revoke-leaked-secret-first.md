---
id: secops-revoke-leaked-secret-first
title: When a secret leaks into a repository, revoke it with its provider first; clean Git history last
domain: secops
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/code-security/tutorials/remediate-leaked-secrets/remediating-a-leaked-secret
    title: Remediating a leaked secret in your repository
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "It is not sufficient to simply remove the secret from your codebase. The most important remediation step is revoking the secret with the secret's provider."
    license: CC-BY-4.0
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Treat a secret committed to a repository as compromised. Deleting it in a new commit, or deleting and recreating the repository, does not stop anyone from using it; revoking it with the provider does. For a high-risk leak (still active, in a public repository, or a production credential), revoke it at once. Then move dependent services to a replacement and check audit logs for misuse. Cleaning Git history comes last and is a judgment call.

## Decision questions

- Is the leak high risk? GitHub's guide counts a secret as high risk when it is still active, exposed in a public repository, or a production credential. Revoke those immediately; plan revocation together with the owning team for inactive, private-repository, or test credentials, but still revoke them.
- Will revoking break a running service? If downtime is the concern, GitHub's guide allows the reverse order: issue a replacement with the same permissions, switch the service to it, and only then revoke the old secret, without letting this become a reason to delay.
- Who owns the secret and where is it managed? `CODEOWNERS`, `git log -S`, and the secret scanning alert can identify the type, provider, owner, and location. If you cannot reach the provider's portal, contact the owner instead of stopping at a code change.
- What else uses the secret? Search code, issues, and pull requests across the organization, and check repository secrets, deploy keys, and installed apps, so every consumer gets the new value.
- Was it used while exposed? Review GitHub's security or audit logs and the provider's own logs (for example AWS CloudTrail) for access you cannot account for.
- Is a history rewrite worth it? Weigh compliance or security obligations against the disruption of a force push, together with the repository's security leads.

## Misuse and limits

- If an agent asked to "remove the leaked key" only edits the file, or only rewrites history with a tool such as `git filter-repo`, it has not remediated the leak. Revocation needs the provider and usually a person with access to it; say so explicitly rather than reporting the fix as done.
- Rewriting history does not undo exposure: automated scanners can find a public secret within minutes. It is cleanup after revocation, not a substitute for it.
- Do not treat a secret scanning validity status of "inactive" or "unknown" as proof that the secret no longer works; the provider is the most reliable source on whether a secret still works.
- GitHub revokes leaked GitHub personal access tokens in public repositories on its own, and reports some partner secret types to their providers, who may revoke them. Do not rely on this for other secret types or private repositories; confirm with the provider.
- The steps assume a secret in a GitHub repository. Secrets leaked through logs, chat, or images need the same revoke-first order, but the search and cleanup steps differ.
- Prevention (push protection, secrets stored outside the code, regular rotation) is a separate practice; this item covers the response once a leak has happened.
