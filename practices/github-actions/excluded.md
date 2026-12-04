# Excluded from github-actions

Ideas considered and rejected, so they are not proposed again. One line each: the idea, the reason, and the issue or pull request.

- Pin third-party actions by full commit SHA (standalone item): general knowledge models already follow; the non-obvious, date-dependent part (lockfile supersedes SHA pinning since 2026-10-28) is covered by gha-lockfile-over-sha-pinning. (#13)
- Prefer workflow_run over pull_request_target for privilege separation: sources disagree in emphasis (secure-use recommends it, the pull_request_target guide warns it is also a pwn-request vector); folded into the limits of gha-pull-request-target-blocked-public instead of a separate contested item. (#13)
- Verify a pinned SHA is from the action's repository, not a fork (impostor commits): useful but narrow; lockfiles reject fork-only commits at run time and zizmor impostor-commit covers the rest; not enough distinct agent behavior for its own item. (#13)
- Dependabot regenerates lockfile entries in version-update PRs: a feature fact, not a practice an agent gets wrong; mentioned implicitly via "regenerate the lockfile" in gha-lockfile-over-sha-pinning. (#13)
- Require lockfile enforcement policy: an admin setting outside workflow code; agents cannot act on it in a repository change. (#13)
- Use CodeQL / code scanning workflow templates for injection detection: general knowledge and tool promotion rather than a practice. (#13)
- Audit action source code before use: general knowledge. (#13)
- Use a JavaScript action instead of an inline script for untrusted input: valid but rarely the right fix for an agent editing a workflow; env indirection item covers the common case. (#13)
- Avoid secrets: inherit / overprovisioned secrets context: real zizmor audits, but not among the requested topics and not checked against a GitHub source in this session. (#13)
- Treat workflow_run artifacts as untrusted data: covered as a limit inside gha-pull-request-target-blocked-public; too thin alone. (#13)
