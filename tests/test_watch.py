"""Tests for scripts/watch.py. No network access and no gh calls."""

from __future__ import annotations

import datetime as dt
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import jsonschema
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import agent  # noqa: E402
import watch  # noqa: E402
from tests.test_freshness import FakeResponse, make_fetcher  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TODAY = dt.date(2026, 12, 7)

ATOM = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>New thing</title><id>tag:x,1</id><link rel="alternate" href="https://go.dev/blog/new"></link><published>2026-12-03T00:00:00+00:00</published></entry>
<entry><title>Old thing</title><id>tag:x,2</id><link rel="alternate" href="https://go.dev/blog/old"></link><published>2026-10-01T00:00:00+00:00</published></entry>
</feed>"""

RSS = """<?xml version="1.0"?><rss><channel>
<item><title>Actions change</title><link>https://github.blog/changelog/a</link><pubDate>Fri, 04 Dec 2026 18:06:45 +0000</pubDate>
<category domain="changelog-type">Release</category><category domain="changelog-label">Actions</category><guid>g-a</guid></item>
<item><title>Copilot change</title><link>https://github.blog/changelog/b</link><pubDate>Fri, 04 Dec 2026 18:00:00 +0000</pubDate>
<category domain="changelog-label">Copilot</category><guid>g-b</guid></item>
</channel></rss>"""

RELEASES = json.dumps([{"version": "go1.28.0", "stable": True}, {"version": "go1.27.4", "stable": True}, {"version": "go1.29rc1", "stable": False}])

ATOM_SRC = {"id": "go-blog", "domain": "go", "url": "https://go.dev/blog/feed.atom", "format": "atom"}
RSS_SRC = {"id": "gh", "domain": "github-actions", "url": "https://github.blog/changelog/feed/", "format": "rss", "labels": ["Actions"]}
REL_SRC = {"id": "go-rel", "domain": "go", "url": "https://go.dev/dl/?mode=json", "format": "go-releases"}


class ParseTest(unittest.TestCase):
    def test_atom(self) -> None:
        entries = watch.parse_entries(ATOM_SRC, ATOM)
        self.assertEqual([(e["id"], e["link"], e["published"]) for e in entries],
                         [("tag:x,1", "https://go.dev/blog/new", "2026-12-03"), ("tag:x,2", "https://go.dev/blog/old", "2026-10-01")])

    def test_rss_labels(self) -> None:
        entries = watch.parse_entries(RSS_SRC, RSS)
        self.assertEqual(entries[0]["labels"], ["Actions"])
        self.assertEqual(entries[0]["published"], "2026-12-04")
        self.assertEqual([watch.wanted(RSS_SRC, e) for e in entries], [True, False])

    def test_go_releases_only_new_minor_versions(self) -> None:
        entries = watch.parse_entries(REL_SRC, RELEASES)
        self.assertEqual([(e["id"], e["link"]) for e in entries], [("go1.28.0", "https://go.dev/doc/go1.28")])


class ScanTest(unittest.TestCase):
    def scan(self, state=None, sources=(ATOM_SRC,), routes=None):
        f, _ = make_fetcher(routes or {ATOM_SRC["url"]: FakeResponse(200, ATOM), RSS_SRC["url"]: FakeResponse(200, RSS),
                                       REL_SRC["url"]: FakeResponse(200, RELEASES)})
        return watch.scan(list(sources), f, state or {}, TODAY)

    def test_first_scan_queues_only_recent_entries(self) -> None:
        state, _ = self.scan()
        self.assertEqual([q["id"] for q in state["queue"]], ["tag:x,1"])
        self.assertEqual(set(state["sources"]["go-blog"]["seen"]), {"tag:x,1", "tag:x,2"})

    def test_first_scan_of_undated_source_queues_nothing(self) -> None:
        state, _ = self.scan(sources=(REL_SRC,))
        self.assertEqual(state["queue"], [])

    def test_later_scan_queues_new_entries_once(self) -> None:
        state, _ = self.scan(sources=(REL_SRC,))
        state["sources"]["go-rel"]["seen"] = []
        state, _ = self.scan(state, sources=(REL_SRC,))
        self.assertEqual([q["id"] for q in state["queue"]], ["go1.28.0"])
        state, _ = self.scan(state, sources=(REL_SRC,))
        self.assertEqual(len(state["queue"]), 1)

    def test_a_feed_longer_than_the_memory_is_queued_once(self) -> None:
        with mock.patch.object(watch, "MAX_SEEN", 1):
            state, _ = self.scan()
            queue = state["queue"]
            for _ in range(2):
                state, log = self.scan(state)
                self.assertEqual(state["queue"], queue)
                self.assertIn("0 queued", log[0])

    def test_entries_that_left_the_feed_are_remembered_up_to_the_limit(self) -> None:
        state = {"sources": {"go-blog": {"seen": ["a", "b", "c"]}}, "queue": []}
        with mock.patch.object(watch, "MAX_SEEN", 2):
            state, _ = self.scan(state)
        self.assertEqual(set(state["sources"]["go-blog"]["seen"]), {"tag:x,1", "tag:x,2", "b", "c"})

    def test_scan_removes_duplicates_and_old_entries_from_the_queue(self) -> None:
        def entry(id_, published):
            return {"source": "go-blog", "domain": "go", "id": id_, "published": published}

        seen = {"sources": {"go-blog": {"seen": ["tag:x,1", "tag:x,2"]}}}
        kept = [entry("a", "2026-09-08"), entry("b", None)]  # 90 days before TODAY; undated
        state, log = self.scan({**seen, "queue": [kept[0], entry("old", "2026-09-07"), kept[1], kept[0]]})
        self.assertEqual(state["queue"], kept)
        self.assertEqual(log[-1], "removed from the queue as a duplicate or older than 90 days: 2")

    def test_label_filter(self) -> None:
        state, _ = self.scan(sources=(RSS_SRC,))
        self.assertEqual([q["id"] for q in state["queue"]], ["g-a"])

    def test_unfetchable_source_keeps_state(self) -> None:
        state, log = self.scan({"sources": {"go-blog": {"seen": ["x"]}}, "queue": []}, routes={ATOM_SRC["url"]: FakeResponse(403)})
        self.assertEqual(state["sources"]["go-blog"]["seen"], ["x"])
        self.assertIn("not-fetchable", log[0])


def decision(entry, decision="candidate", priority=1):
    return {"entry": entry, "decision": decision, "reason": "", "item_id": f"go-x{entry}", "kind": "version-dependent",
            "title": f"T{entry}", "claim": "c", "why": "w", "summary_ja": "j", "priority": priority}


class SummaryErrorsTest(unittest.TestCase):
    def test_only_candidates_are_checked(self) -> None:
        decisions = [{"entry": 1, "decision": "candidate", "summary_ja": "鍵を包む。"}, {"entry": 2, "decision": "skip", "summary_ja": "包む"},
                     {"entry": 3, "decision": "candidate", "summary_ja": "鍵を暗号化する。"}]
        self.assertEqual(watch.summary_errors({"decisions": decisions}),
                         ["entry 1: summary_ja has a word that agents/japanese-terms.md rules out: 包む"])


class TriageTest(unittest.TestCase):
    def entries(self):
        return [{"index": i, "source": "go-blog", "domain": "go", "id": f"e{i}", "title": f"E{i}", "link": f"https://go.dev/blog/{i}",
                 "published": f"2026-12-0{i}", "labels": [], "fetch": "ok", "text_file": None} for i in (1, 2)]

    def test_finish_removes_triaged_and_keeps_rest(self) -> None:
        state = {"queue": [{"source": "go-blog", "id": "e1"}, {"source": "go-blog", "id": "e2"}, {"source": "go-blog", "id": "e3"}]}
        state, candidates = watch.triage_finish(state, self.entries(), {"decisions": [decision(1), decision(2, "skip")]})
        self.assertEqual([q["id"] for q in state["queue"]], ["e3"])
        self.assertEqual([c["item_id"] for c in candidates], ["go-x1"])
        self.assertNotIn("text_file", candidates[0]["entry"])

    def test_unknown_entry_index_is_ignored(self) -> None:
        _, candidates = watch.triage_finish({"queue": []}, self.entries(), {"decisions": [decision(9)]})
        self.assertEqual(candidates, [])

    def test_plan_dedups_and_caps(self) -> None:
        _, candidates = watch.triage_finish({"queue": []}, self.entries(), {"decisions": [decision(1, priority=2), decision(2, priority=1)]})
        existing = {watch.source_key("https://go.dev/blog/1")}
        chosen, rest = watch.plan_candidates(candidates, existing, limit=3)
        self.assertEqual([c["item_id"] for c in chosen], ["go-x2"])
        chosen, rest = watch.plan_candidates(candidates, set(), limit=1)
        self.assertEqual(([c["item_id"] for c in chosen], [c["item_id"] for c in rest]), (["go-x2"], ["go-x1"]))

    def test_candidate_body_round_trips_to_agent(self) -> None:
        _, candidates = watch.triage_finish({"queue": []}, self.entries(), {"decisions": [decision(1)]})
        body = watch.candidate_body(candidates[0], None)
        self.assertEqual(watch.SOURCE_MARKER_RE.findall(body), [watch.source_key("https://go.dev/blog/1")])
        self.assertEqual(agent.PROPOSED_ID_RE.search(body).group(1), "go-x1")
        self.assertEqual(agent.candidate_urls(body), ["https://go.dev/blog/1"])
        self.assertTrue(watch.candidate_title(candidates[0]).startswith(f"candidate({candidates[0]['entry']['domain']}/go-x1): "))


class RegistryTest(unittest.TestCase):
    def test_registry_is_valid(self) -> None:
        schema = json.loads((ROOT / "schema" / "registry.schema.json").read_text())
        registry = yaml.safe_load((ROOT / "sources" / "registry.yaml").read_text())
        jsonschema.validate(registry, schema)
        domains = {d["name"] for d in yaml.safe_load((ROOT / "practices" / "domains.yaml").read_text())["domains"]}
        ids = [s["id"] for s in registry["sources"]]
        self.assertEqual(len(ids), len(set(ids)))
        for source in registry["sources"]:
            self.assertIn(source["domain"], domains)

    def test_triage_schema_has_no_single_quotes(self) -> None:
        raw = (ROOT / "schema" / "agent-triage.schema.json").read_text()
        json.loads(raw)
        self.assertNotIn("'", raw)


if __name__ == "__main__":
    unittest.main()


class FeedTextTest(unittest.TestCase):
    FEED = """<?xml version="1.0"?><rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<item><title>A</title><link>https://github.blog/changelog/a</link><guid>g-a</guid>
<description>short</description><content:encoded><![CDATA[<p>Full text of A.</p>]]></content:encoded></item>
<item><title>B</title><link>https://github.blog/changelog/b</link><guid>g-b</guid><description>Only B summary.</description></item>
</channel></rss>"""

    def test_feed_text(self) -> None:
        self.assertEqual(watch.feed_text(self.FEED, "g-a"), "<p>Full text of A.</p>")
        self.assertEqual(watch.feed_text(self.FEED, "g-b"), "Only B summary.")
        self.assertIsNone(watch.feed_text(self.FEED, "g-c"))

    def test_triage_reads_refused_pages_from_the_feed(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory(dir=ROOT / ".cache") as raw:
            root = Path(raw)
            (root / "sources").mkdir()
            (root / "sources" / "registry.yaml").write_text(
                "sources:\n  - {id: gh, domain: github-actions, url: https://blog.github.com/changelog/feed/, format: rss, "
                "publisher: GitHub, tier: 2, license: unknown}\n", encoding="utf-8")
            (root / "practices").mkdir()
            (root / "practices" / "domains.yaml").write_text("domains: []\n", encoding="utf-8")
            f, _ = make_fetcher({"https://blog.github.com/changelog/feed/": FakeResponse(200, self.FEED)})
            state = {"queue": [{"source": "gh", "domain": "github-actions", "id": "g-a", "title": "A",
                                "link": "https://github.blog/changelog/a", "published": "2026-12-04", "labels": []}]}
            result = watch.triage_prepare(state, f, root, root / "out")
            entry = result["entries"][0]
            self.assertEqual(entry["fetch"], "feed")
            self.assertIn("Full text of A.", (root / entry["text_file"]).read_text(encoding="utf-8"))
