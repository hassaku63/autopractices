---
id: ts-node-stream-pipeline-over-pipe
title: Use stream pipeline when a failure must tear down a chain of streams
domain: typescript-node
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://nodejs.org/api/stream.html
    title: "Stream | Node.js Documentation"
    publisher: OpenJS Foundation and Node.js contributors
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "stream.pipeline() will call stream.destroy(err) on all streams except:"
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

When connecting Node.js streams, await `pipeline()` from `node:stream/promises` so a failure tears down the streams still in flight. A readable's error does not automatically close the destination of `.pipe()`. A chain built with `.pipe()` needs its own error handling and cleanup.

## Decision questions

- Can every stage release its resources if another stage fails? If yes, await the pipeline promise at the boundary that handles the operation's success or failure. If a stage must stay open after another fails, keep that stage out of the pipeline and handle its cleanup separately.
- Does the pipeline include an HTTP request or response on a socket needed for an error reply? If failure would destroy the socket before the reply goes out, keep that response out of the pipeline.

## Misuse and limits

- Pipeline teardown skips readable streams that already emitted `end` or `close` and writable streams that already emitted `finish` or `close`.
- A failed pipeline can leave listeners attached. Treat its streams as single-use unless you account for those listeners before reusing them.
