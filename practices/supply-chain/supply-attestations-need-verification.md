---
id: supply-attestations-need-verification
title: Pair every artifact attestation with a place where it is verified; attesting alone adds no security
domain: supply-chain
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/concepts/security/artifact-attestations
    title: Artifact attestations
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Generating attestations alone doesn't provide any security benefit, the attestations must be verified for the benefit to be realized."
    license: CC-BY-4.0
  - url: https://docs.github.com/api/article/body?pathname=/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
    title: Using artifact attestations to establish provenance for builds
    publisher: GitHub
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "You can validate artifact attestations for binaries and container images and validate SBOM attestations using the GitHub CLI."
    license: CC-BY-4.0
  - url: https://slsa.dev/spec/v1.0/levels
    title: Security levels (SLSA v1.0)
    publisher: The Linux Foundation (SLSA)
    kind: standard
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The primary purpose of the build track is to enable verification that the artifact was built as expected."
    license: Community-Spec-1.0
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

An artifact attestation protects nothing until someone verifies it: GitHub says generating attestations alone gives no security benefit. For each artifact you attest, decide where its consumers verify it, for example with `gh attestation verify <artifact> -R <owner>/<repo>`. Attest releases that people download or run, not frequent test-only builds or single project files (source, docs, embedded images). A valid attestation shows where and how the artifact was built, not that it is secure.

## Decision questions

- Who verifies the attestation, and how? For a binary, GitHub's command is `gh attestation verify <path> -R <organization>/<repository>`. For a container image, pass the fully qualified image name prefixed with `oci://` instead of a path. For an SBOM attestation, add `--predicate-type` with the SBOM's predicate, such as `https://spdx.dev/Document/v2.3` for SPDX. GitHub documents offline verification separately for air-gapped environments.
- Is the artifact worth attesting? GitHub aims attestations at what you ship to others, which they then verify: executables, downloadable packages, and manifests that carry content hashes. It advises against attesting test-only builds that run often, or single files within a project.
- What does the producing workflow need? A step that uses the `attest` action, and the permissions `id-token: write`, `contents: read`, and `attestations: write`; container images also need `packages: write`.
- When does verification happen, and what happens when it fails? SLSA v1.0 leaves this to each ecosystem or organization, together with how expected provenance is defined and how provenance is distributed.
- Which SLSA level is the goal? GitHub places attestations alone at SLSA v1.0 Build Level 2. For Build Level 3, GitHub suggests building in a reusable workflow shared across the organization, which can isolate the build from the calling workflow. SLSA v1.0 leaves the mechanics of verification to each ecosystem or organization, but its Build L2 requires that the consumer's verification check that the provenance is genuine.

## Misuse and limits

- Do not report a passing verification as proof that an artifact is secure. GitHub warns that attestations only tie an artifact to the code and build instructions behind it; deciding whether to trust the artifact stays with whoever consumes it.
- The SLSA page cited here is v1.0, which slsa.dev marks as retired, naming v1.2 as the current version. GitHub's statement about Build Level 2 refers to v1.0.
