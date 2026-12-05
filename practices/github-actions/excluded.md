# Excluded from github-actions

Ideas considered and rejected, so they are not proposed again. One line each: the idea, the reason, and the issue or pull request. A line may end with "Reconsider when:" and the condition that reopens it; when the condition holds, remove the line and propose the idea as a candidate. "General knowledge" is a reason only when the line says what shows that models already follow the practice without being told; a bare label is not a reason.

- Pin third-party actions by full commit SHA (standalone item): covered by gha-lockfile-over-sha-pinning, which states when the lockfile supersedes SHA pinning (since 2026-10-28) and when classic SHA pinning still applies (no lockfile, reusable-workflow calls). (#13, #242)
- Prefer workflow_run over pull_request_target for privilege separation: sources disagree in emphasis (secure-use recommends it, the pull_request_target guide warns it is also a pwn-request vector); folded into the limits of gha-pull-request-target-blocked-public instead of a separate contested item. (#13)
- Verify a pinned SHA is from the action's repository, not a fork (impostor commits): useful but narrow; lockfiles reject fork-only commits at run time and zizmor impostor-commit covers the rest; not enough distinct agent behavior for its own item. (#13)
- Dependabot regenerates lockfile entries in version-update PRs: a feature fact, not a practice an agent gets wrong; mentioned implicitly via "regenerate the lockfile" in gha-lockfile-over-sha-pinning. (#13)
- Require lockfile enforcement policy: an admin setting outside workflow code; agents cannot act on it in a repository change. (#13)
- Use CodeQL / code scanning workflow templates for injection detection: the secure-use reference recommends a product here, not a change to workflow code; the injection pattern it detects is covered by gha-untrusted-input-via-env, and enabling default setup is a repository setting outside workflow code. Reconsider when: a source names a workflow mistake that agents make and only code scanning detects. (#13, #242)
- Use a JavaScript action instead of an inline script for untrusted input: valid but rarely the right fix for an agent editing a workflow; env indirection item covers the common case. (#13)
- Treat workflow_run artifacts as untrusted data: covered as a limit inside gha-pull-request-target-blocked-public; too thin alone. (#13)
