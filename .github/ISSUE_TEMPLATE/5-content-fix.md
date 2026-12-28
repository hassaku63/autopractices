---
name: Content fix
about: A statement in an item or synthesis does not match what it cites, and the sources did not change.
title: "content-fix(<domain>/<item-id>): <point>"
labels: ["stage:observation", content-fix]
---
<!-- autopractices:item=<id> -->

Replace `<id>` in the line above with the item ID. For a synthesis, write `autopractices:synthesis=<id>` instead. Search for the marker first: one item never has two open issues. Delete this paragraph.

Source: <URL>, opened on <date>.

1. **<Where in the item>.** <What the statement says, and what the source says or does not say.>

State each finding on its own numbered line. If a source changed, open a `drift` or `stale` issue instead.
