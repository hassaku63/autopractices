---
id: ctr-apt-get-update-same-run
title: Run apt-get update and apt-get install in the same RUN instruction
domain: containers
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://docs.docker.com/build/building/best-practices.md
    title: Building best practices
    publisher: Docker Inc.
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "Always combine `RUN apt-get update` with `apt-get install` in the same `RUN` statement."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

In a Debian-based image, put `apt-get update` and `apt-get install` in one `RUN` instruction, such as `RUN apt-get update && apt-get install -y --no-install-recommends ...`. With the update in a `RUN` of its own, editing the install line later still lets Docker take the update step from the build cache, so the index is not refreshed: the install can fail or pull outdated packages. List the packages one per line, sorted alphanumerically.

## Decision questions

- Does any `RUN` call `apt-get update` with no `apt-get install` in that same instruction? Merge the two, chained with `&&`. Docker's page also shows both commands inside one here-document `RUN <<EOF` block, which is still a single `RUN`.
- Must a package stay at a known version? Pin it in the install line, for example `package-foo=1.3.*`. Docker then retrieves that version even when cached layers exist, and moving the pin to a newer version forces `apt-get update` to run again.
- Should the apt lists stay in the image? Ending the same `RUN` with `rm -rf /var/lib/apt/lists/*` keeps the apt cache out of the layer, so the image is smaller. The lists are still fetched again before every install, since `apt-get update` opens the instruction. Docker notes that `apt-get clean` already runs automatically in official Debian and Ubuntu images, so there is no need to call it.
- Is the package list one name per continuation line, in alphanumeric order? Docker says this prevents a package from being listed twice, makes the list simpler to change, and makes pull requests easier to review. A space before each backslash helps too.

## Misuse and limits

- Combining the commands does not make every build fetch new packages: an unchanged instruction can still come from the build cache. To get current versions, rebuild the image regularly. `docker build --no-cache` re-runs every step and gets the latest versions from `apt-get`; a newer base image needs `--pull` as well.
- The page describes this for `apt-get` in Debian-based images; other package managers are outside this item.
