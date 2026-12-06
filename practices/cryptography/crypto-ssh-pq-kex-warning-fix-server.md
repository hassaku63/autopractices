---
id: crypto-ssh-pq-kex-warning-fix-server
title: Fix OpenSSH's non-post-quantum key exchange warning at the server; silence it only for named hosts
domain: cryptography
kind: version-dependent
strength: official
applies_to:
  openssh: ">=10.1"
status: active
sources:
  - url: https://www.openssh.org/pq.html
    title: "OpenSSH: Post-Quantum Cryptography"
    publisher: OpenSSH
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "The ideal solution is to update the server to use an SSH implementation that supports at least one of these."
    license: unknown
  - url: https://www.openssh.org/releasenotes.html
    title: "OpenSSH: Release Notes"
    publisher: OpenSSH
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "This option is enabled by default and will log when the client uses a key agreement scheme that is not post-quantum safe."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

Since OpenSSH 10.1, ssh prints a warning whenever the negotiated key agreement is not post-quantum. OpenSSH explains it as the server offering neither of its two hybrid post-quantum algorithms. Fix the cause on the server: upgrade it, or correct a `KexAlgorithms` setting that excludes both. If you turn the warning off with `WarnWeakCrypto`, scope it to named hosts whose risk you accept, for example with `Match host`; never turn it off for all hosts.

## Decision questions

- Which SSH implementation and version does the server run? OpenSSH supports `sntrup761x25519-sha512` from 9.0 and `mlkem768x25519-sha256` from 9.9; a server with neither needs an update.
- Is the server already on one of those versions? Then read its `KexAlgorithms` value: OpenSSH names it as the next place to look. A list that names neither hybrid removes the post-quantum protection and triggers the warning.
- Is the server outside your control, or is the risk accepted on purpose? OpenSSH's own example scopes the opt-out to one host in ssh_config: `Match host unsafe.example.com` followed by `WarnWeakCrypto no-pq-kex`.
- Does the server run OpenSSH 10.6 or later? `sshd_config` then accepts `WarnWeakCrypto` as well, on by default, and sshd records a log entry for each client whose key agreement lacks post-quantum safety.

## Misuse and limits

- Do not wave the warning away because quantum computers do not exist yet. OpenSSH's reason is "store now, decrypt later": an attacker can record sessions today and decrypt them once such a computer is available.
- Dropping the hybrid for a classical-only algorithm gains no strength: each OpenSSH hybrid pairs a post-quantum scheme with a classical one (`mlkem768x25519-sha256` pairs ML-KEM with x25519), so it stays at least as strong as the classical part even if the post-quantum part is broken later.
- The warning is about key agreement only. OpenSSH says signature algorithms carry no "store now, decrypt later" risk for past traffic; classical signature keys only need to be retired before a capable quantum computer appears.
- For signatures, OpenSSH 10.6 enables the hybrid `ssh-mldsa44-ed25519` without the `@openssh.com` suffix that the experimental version from 10.4 carried. Signature keys left over from that 10.4 experiment are not usable as-is: create replacements and retire the old ones. Portable OpenSSH 10.6p2 also lets ssh and sshd accept it as a CA signature algorithm.
- The 10.1 notes expect `WarnWeakCrypto` to govern further weak-crypto warnings later, which is one more reason not to set it for every host.
