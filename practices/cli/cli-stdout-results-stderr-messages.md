---
id: cli-stdout-results-stderr-messages
title: Put primary and machine-readable results on stdout; put messages on stderr
domain: cli
kind: anti-pattern
strength: consensus
status: active
sources:
  - url: https://clig.dev/llms.txt
    title: Command Line Interface Guidelines
    publisher: Aanand Prasad, Ben Firshman, Carl Tashian, and Eva Parish
    kind: individual
    tier: 3
    retrieved_at: 2026-12-06
    quote: "The primary output for your command should go to `stdout`. Anything that is machine readable should also go to `stdout`—this is where piping sends things by default. Log messages, errors, and so on should all be sent to `stderr`. This means that when commands are piped together, these messages are displayed to the user and not fed into the next command."
    license: CC-BY-SA-4.0
  - url: https://pubs.opengroup.org/onlinepubs/9799919799.2024edition/utilities/V3_chap01.html
    title: "POSIX.1-2024: Utility Description Defaults"
    publisher: The Open Group
    kind: standard
    tier: 1
    retrieved_at: 2026-12-06
    quote: "When this section is listed as \"The standard error shall be used only for diagnostic messages.\", it means that, unless otherwise stated, the diagnostic messages shall be sent to the standard error only when the exit status indicates that an error occurred and the utility is used as described by this volume of POSIX.1-2024."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

Send the command's primary result, and any machine-readable output, on stdout so a pipe receives that stream by default. Send logs, errors, and similar messaging on stderr so they stay visible and do not enter the next program in the pipe. Separately, when a POSIX.1-2024 utility's STDERR section limits standard error to diagnostic messages, those diagnostics go there on an error exit; that limit applies only to that POSIX wording for standard utilities, not to the general logs-on-stderr rule.

## Decision questions

- What is the primary result of this invocation? That result, and any machine-readable form of it, belongs on stdout, which is where pipes read by default.
- Is the line a log, an error, a warning, or other messaging rather than the result itself? Send it on stderr so a pipe does not treat it as data.
- Are you documenting a POSIX-style utility whose STDERR section says diagnostic messages only? Then diagnostics belong on standard error when the exit status shows an error, unless that utility's description says otherwise.

## Misuse and limits

- Mixing progress or error text into stdout breaks consumers that parse or pipe the primary result; the guidelines put that messaging on stderr for that reason.
- The POSIX quote above is the default meaning of one STDERR wording for standard utilities. It does not by itself require every custom CLI to copy POSIX utility sections, and it ties those diagnostics to an error exit unless the utility says otherwise.
- Full-screen terminal programs are outside this domain's scope.
