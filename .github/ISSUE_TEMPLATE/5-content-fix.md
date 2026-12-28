---
name: Content fix
about: A statement in an item or synthesis does not match what it cites, and the sources did not change.
title: "content-fix(<domain>/<item-id>): <point>"
labels: ["stage:observation", content-fix]
---
<!-- autopractices:item=<id> -->

The title and the marker above are for an item. For a synthesis, use these instead:

- Title: `content-fix(synthesis/<synthesis-id>): <point>`
- Marker: `<!-- autopractices:synthesis=<id> -->`

Replace `<id>` in the marker. Search for the marker first: one item or synthesis never has two open issues. Delete everything between the marker and "Source:".

Source: <URL>, opened on <date>. For a synthesis: the cited items, read on <date> at `main` <commit>.

1. **<Where in the item or synthesis>.** <What the statement says, and what the source or cited item says or does not say.>

State each finding on its own numbered line. If a source changed, open a `drift` or `stale` issue instead.
