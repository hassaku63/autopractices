---
id: cli-exit-zero-only-on-success
title: Exit 0 only on success; treat any non-zero status as failure
domain: cli
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://pubs.opengroup.org/onlinepubs/9799919799.2024edition/utilities/V3_chap01.html
    title: "POSIX.1-2024: Utility Description Defaults"
    publisher: The Open Group
    kind: standard
    tier: 1
    retrieved_at: 2026-12-16
    quote: "Usually, utilities return zero for successful completion and values greater than zero for various error conditions. If specific numeric values are listed in this section, the system shall use those values for the errors described. In some cases, status values are listed more loosely, such as >0. A strictly conforming application shall not rely on any specific value in the range shown and shall be prepared to receive any value in the range."
    license: unknown
  - url: https://clig.dev/llms.txt
    title: Command Line Interface Guidelines
    publisher: Aanand Prasad, Ben Firshman, Carl Tashian, and Eva Parish
    kind: individual
    tier: 3
    retrieved_at: 2026-12-16
    quote: "Return zero exit code on success, non-zero on failure.** Exit codes are how scripts determine whether a program succeeded or failed, so you should report this correctly. Map the non-zero exit codes to the most important failure modes."
    license: CC-BY-SA-4.0
verified_at: 2026-12-16
edited_at: 2026-12-16
review_interval_days: 180
---

## Claim

Exit with status 0 only when the required work completed successfully, and exit with a non-zero status when it failed. Scripts and other callers should test for success as a zero status rather than depending on one particular non-zero value. When several failure modes matter, map distinct non-zero codes to those modes.

## Decision questions

- Did every required step succeed? Only then is exit status 0 correct.
- Did the run fail for a reason the caller may need to distinguish later? Prefer a documented non-zero code for that mode over a single catch-all, and still treat every non-zero value as failure.
- Does a caller branch on a specific non-zero code from a POSIX utility that lists ranges such as `>0` or `>1`? Test for zero for success; do not require one exact non-zero value when the specification leaves other values open.

## Misuse and limits

- Returning 0 after a failed run hides the failure from shells, CI, and other programs that only check success as zero.
- Relying on one exact non-zero code is brittle when the utility documents a range or when other non-zero values remain allowed.
- Mapping codes beyond the important failure modes is optional; when several modes matter, the guidelines ask that those important modes be distinguishable.
