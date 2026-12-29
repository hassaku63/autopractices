"""Tests for scripts/agent.py. No network access and no gh calls."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import agent  # noqa: E402
from tests.test_freshness import PAGE, FakeResponse, make_fetcher  # noqa: E402
from tests.test_validate import VALID_BODY, VALID_META, make_root, write_item  # noqa: E402

MARKER = "<!-- autopractices:item={} -->"


def issue(number, labels, created="2026-12-01T00:00:00Z", body=None, item="ex-a"):
    return {"number": number, "labels": labels, "created_at": created, "body": body if body is not None else MARKER.format(item)}


class ChooseTest(unittest.TestCase):
    def pick(self, issues, prs=(), open_issues=(), limit=3):
        return agent.choose(list(issues), list(prs), lambda n: n in open_issues, limit)

    def test_requires_ready_and_kind(self) -> None:
        picked = self.pick([issue(1, ["stale"]), issue(2, ["stage:ready", "stage:observation"]), issue(3, ["stage:ready", "drift"])])
        self.assertEqual([p["issue"] for p in picked], [3])

    def test_synthesis_issues_are_not_picked(self) -> None:
        # ADR 0012: stale synthesis issues are worked by hand, so the weekly run must skip them.
        body = "<!-- autopractices:synthesis=synth-go-x -->\nSynthesis: `syntheses/synth-go-x.md`"
        self.assertEqual(self.pick([issue(6, ["stage:ready", "stale"], body=body)]), [])

    def test_content_fix_is_picked_when_it_names_an_item(self) -> None:
        picked = self.pick([issue(1, ["stage:ready", "content-fix"]), issue(2, ["content-fix"]), issue(3, ["stage:ready", "content-fix"], body="no marker")])
        self.assertEqual(picked, [{"issue": 1, "item": "ex-a"}])

    def test_content_fix_on_a_synthesis_is_not_picked(self) -> None:
        body = "<!-- autopractices:synthesis=synth-go-x -->\nthe synthesis"
        self.assertEqual(self.pick([issue(6, ["stage:ready", "content-fix"], body=body)]), [])

    def test_ready_candidate_uses_proposed_id(self) -> None:
        body = "### Proposed item ID\n\n`go-new-thing`\n\n### Sources\n\n- https://go.dev/doc/x"
        picked = self.pick([issue(4, ["stage:ready", "candidate"], body=body)])
        self.assertEqual(picked, [{"issue": 4, "item": "go-new-thing"}])

    def test_candidate_without_proposed_id(self) -> None:
        picked = self.pick([issue(5, ["stage:ready", "candidate"], body="see https://go.dev/doc/x")])
        self.assertEqual(picked, [{"issue": 5, "item": ""}])

    def test_priority_then_oldest(self) -> None:
        picked = self.pick([
            issue(1, ["stage:ready", "stale"], "2026-11-01T00:00:00Z"),
            issue(2, ["stage:ready", "stale", "priority:high"], "2026-11-20T00:00:00Z"),
            issue(3, ["stage:ready", "stale"], "2026-10-01T00:00:00Z"),
        ])
        self.assertEqual([p["issue"] for p in picked], [2, 3, 1])

    def test_open_pull_requests_use_slots(self) -> None:
        issues = [issue(n, ["stage:ready", "stale"], item=f"ex-{n}") for n in (1, 2, 3)]
        picked = self.pick(issues, prs=[{"body": "Closes #9"}, {"body": "Closes #8"}])
        self.assertEqual(len(picked), 1)

    def test_issue_with_open_pull_request_is_skipped(self) -> None:
        picked = self.pick([issue(1, ["stage:ready", "stale"])], prs=[{"body": "Closes #1"}])
        self.assertEqual(picked, [])

    def test_blocked_issue_is_skipped_while_blocker_is_open(self) -> None:
        blocked = issue(1, ["stage:ready", "stale"], body=MARKER.format("ex-a") + "\nBlocked by #5")
        self.assertEqual(self.pick([blocked], open_issues={5}), [])
        self.assertEqual(len(self.pick([blocked], open_issues=set())), 1)

    def test_needs_decision_and_missing_marker_are_skipped(self) -> None:
        self.assertEqual(self.pick([issue(1, ["stage:ready", "stale", "needs-decision"]), issue(2, ["stage:ready", "stale"], body="no marker")]), [])

    def test_listed_issues_ignore_the_open_pull_request_limit(self) -> None:
        issues = [issue(n, ["stage:ready", "stale"], item=f"ex-{n}") for n in (1, 2, 3, 4, 5)]
        prs = [{"body": f"Closes #{n}"} for n in (7, 8, 9)]
        picked = agent.choose(issues, prs, lambda n: False, only=[2, 4, 5, 6])
        self.assertEqual([p["issue"] for p in picked], [2, 4, 5])

    def test_listed_issues_keep_the_other_rules(self) -> None:
        issues = [issue(1, ["stage:ready", "stale"]), issue(2, ["stage:ready", "stale", "needs-decision"]), issue(3, ["stage:ready", "stale"])]
        picked = agent.choose(issues, [{"body": "Closes #3"}], lambda n: False, only=[1, 2, 3])
        self.assertEqual([p["issue"] for p in picked], [1])

    def test_parse_issues(self) -> None:
        self.assertEqual(agent.parse_issues(""), [])
        self.assertEqual(agent.parse_issues("105, 106 #107,105"), [105, 106, 107])
        with self.assertRaises(SystemExit):
            agent.parse_issues("105; rm -rf")


class UsageSectionTest(unittest.TestCase):
    def test_rows_per_step(self) -> None:
        usage = [
            {"step": "writer", "num_turns": 12, "duration_ms": 90000, "total_cost_usd": 1.234,
             "input_tokens": 50, "output_tokens": 4200, "cache_read_input_tokens": 123456},
            {"step": "verifier", "num_turns": 5, "duration_ms": None, "total_cost_usd": 0.5,
             "input_tokens": 10, "output_tokens": 900, "cache_read_input_tokens": None},
        ]
        text = agent.usage_section(usage)
        self.assertIn("| writer | 1.5 | 12 | 1.23 | 50 | 4,200 | 123,456 |", text)
        self.assertIn("| verifier | - | 5 | 0.50 | 10 | 900 | - |", text)

    def test_no_records(self) -> None:
        self.assertIn("No usage records", agent.usage_section([]))

    def test_pr_body_has_agent_run_section(self) -> None:
        body = agent.pr_body(4, manifest(), {"summary_en": "s"}, PASS, FOUND, [], "2026-12-07", None,
                             [{"step": "verifier", "num_turns": 1}])
        self.assertIn("## Agent run", body)
        self.assertIn("| verifier | - | 1 |", body)
        self.assertNotIn("second verdict", body)

    def test_pr_body_shows_the_problems_of_the_first_verdict(self) -> None:
        first = {"verdict": "fail", "claims": [], "problems": ["Bullet 2 copies the source."]}
        body = agent.pr_body(4, manifest(), {"summary_en": "s"}, PASS, FOUND, [], "2026-12-07", None, [], first)
        self.assertIn("Verdict: **pass**", body)
        self.assertIn("- Bullet 2 copies the source.", body)


def item_text(meta=None, body=VALID_BODY) -> str:
    import yaml

    return "---\n" + yaml.safe_dump(meta or VALID_META, sort_keys=False, allow_unicode=True) + "---\n" + body


def manifest(outcome="ok", moved=False, final_url="https://example.com/doc", text_file=None):
    return {"item": "ex-sample-item", "path": "practices/example/ex-sample-item.md", "sources": [{
        "index": 1, "url": "https://example.com/doc", "final_url": final_url, "outcome": outcome,
        "reason": "", "moved": moved, "text_file": text_file,
    }]}


PASS = {"verdict": "pass", "claims": [], "problems": []}
FOUND = [{"source": 1, "status": "found"}]


def old_meta():
    meta = copy.deepcopy(VALID_META)
    meta["verified_at"] = meta["edited_at"] = meta["sources"][0]["retrieved_at"] = "2026-06-01"
    return meta


class FinalizeTest(unittest.TestCase):
    def test_dates_only_when_unchanged(self) -> None:
        old = item_text(old_meta())
        new = agent.finalize(old, old, manifest(), "2026-12-07", verified=True)
        self.assertIn("verified_at: '2026-12-07'".replace("'", ""), new.replace("'", ""))
        self.assertIn("retrieved_at: 2026-12-07", new.replace("'", ""))
        self.assertIn("edited_at: 2026-06-01", new.replace("'", ""))

    def test_not_verified_keeps_verified_at(self) -> None:
        old = item_text(old_meta())
        new = agent.finalize(old, old, manifest(), "2026-12-07", verified=False)
        self.assertIn("verified_at: 2026-06-01", new.replace("'", ""))

    def test_unfetched_source_keeps_retrieved_at(self) -> None:
        old = item_text(old_meta())
        new = agent.finalize(old, old, manifest(outcome="not-fetchable"), "2026-12-07", verified=True)
        self.assertIn("retrieved_at: 2026-06-01", new.replace("'", ""))

    def test_dates_never_move_backwards(self) -> None:
        old = item_text(old_meta())
        new = agent.finalize(old, old, manifest(), "2026-05-01", verified=True)
        meta, _ = agent.validate.split_frontmatter(new)
        self.assertEqual((meta["verified_at"], meta["sources"][0]["retrieved_at"]), ("2026-06-01", "2026-06-01"))

    def test_text_change_sets_edited_at(self) -> None:
        old = item_text(old_meta())
        new = agent.finalize(old, old.replace("costly way", "expensive way"), manifest(), "2026-12-07", verified=True)
        self.assertIn("edited_at: 2026-12-07", new.replace("'", ""))


class MergeGateTest(unittest.TestCase):
    def test_dates_only_merges(self) -> None:
        old = item_text(old_meta())
        new = agent.finalize(old, old, manifest(), "2026-12-07", verified=True)
        self.assertEqual(agent.merge_gate(old, new, manifest(), PASS, FOUND), [])

    def test_failed_verdict_blocks(self) -> None:
        old = item_text(old_meta())
        self.assertTrue(agent.merge_gate(old, old, manifest(), {"verdict": "fail", "claims": [], "problems": ["x"]}, FOUND))
        self.assertTrue(agent.merge_gate(old, old, manifest(), None, FOUND))

    def test_missing_quote_blocks(self) -> None:
        old = item_text(old_meta())
        self.assertTrue(agent.merge_gate(old, old, manifest(), PASS, [{"source": 1, "status": "missing"}]))

    def test_verified_text_and_quote_changes_merge(self) -> None:
        old = item_text(old_meta())
        self.assertEqual(agent.merge_gate(old, old.replace("costly", "expensive"), manifest(), PASS, FOUND), [])
        meta = old_meta()
        meta["sources"][0]["quote"] = "Do the safe thing."
        self.assertEqual(agent.merge_gate(old, item_text(meta), manifest(), PASS, FOUND), [])

    def test_retiring_and_renaming_block(self) -> None:
        old = item_text(old_meta())
        meta = old_meta()
        meta["status"] = "retired"
        self.assertTrue(any(r.startswith("[retired]") for r in agent.merge_gate(old, item_text(meta), manifest(), PASS, FOUND)))
        meta = old_meta()
        meta["domain"] = "elsewhere"
        self.assertTrue(any(r.startswith("[identity-changed]") for r in agent.merge_gate(old, item_text(meta), manifest(), PASS, FOUND)))

    def test_url_to_permanent_redirect_merges(self) -> None:
        meta = old_meta()
        meta["sources"][0]["url"] = "https://example.com/new"
        m = manifest(moved=True, final_url="https://example.com/new")
        self.assertEqual(agent.merge_gate(item_text(old_meta()), item_text(meta), m, PASS, FOUND), [])

    def test_strength_raise_blocks_and_lowering_merges(self) -> None:
        old = old_meta()
        old["strength"] = "consensus"
        for strength, blocked in (("official", True), ("school", False)):
            meta = old_meta()
            meta["strength"] = strength
            reasons = agent.merge_gate(item_text(old), item_text(meta), manifest(), PASS, FOUND)
            self.assertEqual(any(r.startswith("[strength-raised]") for r in reasons), blocked, (strength, reasons))


class NewItemTest(unittest.TestCase):
    def test_candidate_urls_skip_own_repo_and_cap(self) -> None:
        body = ("https://go.dev/doc/a. https://github.com/hassaku63/autopractices/issues/1 "
                "(https://go.dev/doc/b) https://go.dev/doc/a https://c.example/x https://d.example/y")
        self.assertEqual(agent.candidate_urls(body), ["https://go.dev/doc/a", "https://go.dev/doc/b", "https://c.example/x"])

    def test_verified_new_item_auto_merges(self) -> None:
        new = agent.finalize(None, item_text(old_meta()), manifest(), "2026-12-07", verified=True)
        self.assertEqual(agent.merge_gate(None, new, manifest(), PASS, FOUND), [])

    def test_new_item_gets_todays_dates(self) -> None:
        new = agent.finalize(None, item_text(old_meta()), manifest(), "2026-12-07", verified=True)
        meta, _ = agent.validate.split_frontmatter(new)
        self.assertEqual((meta["verified_at"], meta["edited_at"], meta["sources"][0]["retrieved_at"]), ("2026-12-07",) * 3)

    def test_unverified_new_item_becomes_draft(self) -> None:
        new = agent.finalize(None, item_text(old_meta()), manifest(), "2026-12-07", verified=False)
        meta, _ = agent.validate.split_frontmatter(new)
        self.assertEqual((meta["status"], meta["verified_at"]), ("draft", "2026-12-07"))
        reasons = agent.merge_gate(None, new, manifest(), {"verdict": "fail", "claims": [], "problems": ["x"]}, FOUND)
        self.assertTrue(any("draft" in r for r in reasons), reasons)

    def test_verified_new_item_stays_active(self) -> None:
        new = agent.finalize(None, item_text(old_meta()), manifest(), "2026-12-07", verified=True)
        self.assertEqual(agent.validate.split_frontmatter(new)[0]["status"], "active")

    def test_try_item_commits_generated_files_and_restores_them(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            write_item(root, copy.deepcopy(VALID_META))
            agent.validate.run(root, None, True, agent.dt.date(2026, 12, 7))
            skill = agent.validate.skill_path(root, "example")
            before = skill.read_text(encoding="utf-8")
            meta = dict(copy.deepcopy(VALID_META), id="ex-new-item", title="A new item title for the test")
            text = "---\n" + agent.validate.yaml.safe_dump(meta, sort_keys=False) + "---\n" + VALID_BODY
            errors, files = agent.try_item(root, "practices/example/ex-new-item.md", text, "2026-12-07")
            self.assertEqual(errors, [])
            self.assertEqual(set(files), {"practices/example/ex-new-item.md", "practices/example/README.md",
                                          "practices/example/skills/practices/SKILL.md"})
            self.assertIn("ex-new-item", files["practices/example/skills/practices/SKILL.md"])
            self.assertEqual(skill.read_text(encoding="utf-8"), before)
            self.assertFalse((root / "practices" / "example" / "ex-new-item.md").exists())

    def test_prepare_new_fetches_issue_urls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            f, _ = make_fetcher({"https://example.com/doc": FakeResponse(200, PAGE)})
            m = agent.prepare(root, "ex-new", {"issue": 2, "title": "t", "body": "Source: https://example.com/doc"}, f, root / ".cache" / "agent", new=True)
            self.assertEqual((m["mode"], m["path"], m["sources"][0]["outcome"]), ("new", None, "ok"))
            self.assertFalse((root / ".cache" / "agent" / "item.md").exists())


class ContentFixPublishTest(unittest.TestCase):
    """publish_one without network: gh calls are recorded."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))
        write_item(self.root, copy.deepcopy(VALID_META))
        self.art = Path(self._tmp.name) / "art"
        self.art.mkdir()
        self.calls: list[list[str]] = []
        self._gh = agent._gh
        agent._gh = lambda args, stdin=None: (self.calls.append(args) or "")

    def tearDown(self) -> None:
        agent._gh = self._gh
        self._tmp.cleanup()

    def publish(self, mode, outcome):
        files = {"issue.json": {"issue": 5, "title": "t", "body": "b"}, "manifest.json": dict(manifest(), mode=mode),
                 "proposal.json": {"outcome": outcome, "item_markdown": "", "summary_en": "s", "summary_ja": "s"}}
        for name, value in files.items():
            (self.art / name).write_text(json.dumps(value), encoding="utf-8")
        return agent.publish_one("o/r", self.art, self.root, "2026-12-07", None)

    def test_content_fix_without_a_change_goes_to_the_owner(self) -> None:
        result = self.publish("content-fix", "unchanged")
        self.assertIn("needs owner decision", result)
        self.assertEqual([c[:2] for c in self.calls], [["issue", "comment"], ["issue", "edit"]])
        self.assertIn("needs-decision", self.calls[1])
        self.assertFalse(any(c[0] in ("pr", "api") or c[:2] == ["issue", "close"] for c in self.calls))


class CheckProposalTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))
        agent.validate.run(self.root, None, True, agent.dt.date(2026, 12, 7))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def proposal(self, body=VALID_BODY):
        return {"outcome": "update", "item_markdown": item_text(old_meta(), body), "summary_en": "s", "summary_ja": "s"}

    def new_manifest(self):
        return dict(manifest(), mode="new", path=None)

    def test_valid_new_item(self) -> None:
        self.assertEqual(agent.check_proposal(self.root, self.new_manifest(), self.proposal(), "2026-12-07"), [])
        self.assertFalse((self.root / "practices" / "example" / "ex-sample-item.md").exists())

    def test_long_claim_is_reported(self) -> None:
        body = VALID_BODY.replace("Do the safe thing,", "word " * 90)
        errors = agent.check_proposal(self.root, self.new_manifest(), self.proposal(body), "2026-12-07")
        self.assertTrue(any("claim is longer" in e for e in errors), errors)

    def test_existing_id_is_reported(self) -> None:
        write_item(self.root, copy.deepcopy(VALID_META))
        errors = agent.check_proposal(self.root, self.new_manifest(), self.proposal(), "2026-12-07")
        self.assertTrue(any("already exists" in e for e in errors), errors)

    def test_a_ruled_out_word_in_the_summary_is_reported_for_every_outcome(self) -> None:
        for proposal in (dict(self.proposal(), summary_ja="鍵を包む。"), {"outcome": "unchanged", "item_markdown": "", "summary_ja": "鍵を包む。"}):
            errors = agent.check_proposal(self.root, self.new_manifest(), proposal, "2026-12-07")
            self.assertEqual(errors, ["summary_ja has a word that agents/japanese-terms.md rules out: 包む"])

    def test_needs_owner_is_not_checked(self) -> None:
        self.assertEqual(agent.check_proposal(self.root, self.new_manifest(), {"outcome": "needs-owner", "item_markdown": ""}, "2026-12-07"), [])


class AcceptFixTest(unittest.TestCase):
    """After a failed verification: the correction replaces the first proposal only when it is usable (ADR 0005)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))
        agent.validate.run(self.root, None, True, agent.dt.date(2026, 12, 7))
        self.work = self.root / ".cache" / "agent"
        self.work.mkdir(parents=True)
        for name, data in (("manifest.json", dict(manifest(), mode="new", path=None)), ("proposal.json", {"first": True}), ("verdict.json", {"verdict": "fail"})):
            (self.work / name).write_text(json.dumps(data), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def accept(self, **change):
        proposal = {"outcome": "update", "item_markdown": item_text(old_meta()), "summary_en": "s", "summary_ja": "s", **change}
        return agent.accept_fix(self.root, self.work, json.dumps(proposal), "2026-12-07")

    def test_usable_correction_replaces_the_proposal_and_drops_the_verdict(self) -> None:
        self.assertEqual(self.accept(), [])
        self.assertEqual((self.work / "proposed.md").read_text(encoding="utf-8"), item_text(old_meta()))
        self.assertEqual(json.loads((self.work / "proposal.json").read_text(encoding="utf-8"))["outcome"], "update")
        self.assertTrue((self.work / "quotes.json").exists())
        self.assertFalse((self.work / "verdict.json").exists())

    def test_unusable_correction_keeps_the_first_proposal_and_verdict(self) -> None:
        too_long = item_text(old_meta(), VALID_BODY.replace("Do the safe thing,", "word " * 90))
        self.assertTrue(self.accept(item_markdown=too_long))
        self.assertTrue(self.accept(outcome="needs-owner", item_markdown=""))
        self.assertTrue(agent.accept_fix(self.root, self.work, "", "2026-12-07"))
        self.assertEqual(json.loads((self.work / "proposal.json").read_text(encoding="utf-8")), {"first": True})
        self.assertTrue((self.work / "verdict.json").exists())


class PrepareAndQuotesTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))
        write_item(self.root, copy.deepcopy(VALID_META))
        self.work = self.root / ".cache" / "agent"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def prepare(self, routes):
        f, _ = make_fetcher(routes)
        return agent.prepare(self.root, "ex-sample-item", {"issue": 1, "title": "t", "body": "b"}, f, self.work)

    def test_page_text_stays_out_of_artifact_files(self) -> None:
        m = self.prepare({"https://example.com/doc": FakeResponse(200, PAGE)})
        self.assertEqual(m["sources"][0]["text_file"], ".cache/agent/sources/1.txt")
        self.assertIn("Always do the safe thing.", (self.root / m["sources"][0]["text_file"]).read_text())
        self.assertNotIn("sources", agent.ARTIFACT_FILES)
        for name in ("manifest.json", "issue.json"):
            self.assertNotIn("Always do the", (self.work / name).read_text())

    def test_quote_found_and_missing(self) -> None:
        m = self.prepare({"https://example.com/doc": FakeResponse(200, PAGE)})
        text = (self.work / "item.md").read_text()
        self.assertEqual(agent.check_quotes(text, m, self.root), [{"source": 1, "status": "found"}])
        self.assertEqual(agent.check_quotes(text.replace("Always do the safe thing.", "Never do it."), m, self.root),
                         [{"source": 1, "status": "missing"}])

    def test_content_fix_mode_is_recorded(self) -> None:
        f, _ = make_fetcher({"https://example.com/doc": FakeResponse(200, PAGE)})
        m = agent.prepare(self.root, "ex-sample-item", {"issue": 1, "title": "t", "body": "b"}, f, self.work, fix=True)
        self.assertEqual((m["mode"], m["path"]), ("content-fix", "practices/example/ex-sample-item.md"))
        self.assertTrue((self.work / "item.md").exists())
        self.assertFalse(agent.overdue_only({"labels": ["stale"], "body": "- **overdue** x"}, m))

    def test_unfetched_source_is_unavailable(self) -> None:
        m = self.prepare({"https://example.com/doc": FakeResponse(403)})
        self.assertIsNone(m["sources"][0]["text_file"])
        text = (self.work / "item.md").read_text()
        self.assertEqual(agent.check_quotes(text, m, self.root), [{"source": 1, "status": "unavailable"}])

    def test_invalid_item_id_is_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            agent.item_path(self.root, "../etc/passwd")


class ReadableTextTest(unittest.TestCase):
    def test_keeps_case_and_drops_scripts(self) -> None:
        text = agent.readable_text(PAGE)
        self.assertIn("Always do the safe thing.", text)
        self.assertNotIn("ignored", text)

    def test_markdown_keeps_text_after_a_script_example(self) -> None:
        page = "```vue-html\n<div>x</div>\n```\n\nDo not render a `<script>` tag.\n\nNever mount Vue on such nodes."
        self.assertIn("Never mount Vue on such nodes.", agent.readable_text(page, "text/markdown"))
        self.assertNotIn("Never mount Vue", agent.readable_text(page))


class SchemaTest(unittest.TestCase):
    def test_schemas_have_no_single_quotes(self) -> None:
        # agent.yml passes each schema inside single quotes in claude_args.
        for name in ("agent-proposal", "agent-verdict"):
            raw = (Path(__file__).resolve().parent.parent / "schema" / f"{name}.schema.json").read_text()
            json.loads(raw)
            self.assertNotIn("'", raw)


if __name__ == "__main__":
    unittest.main()


class OverdueOnlyTest(unittest.TestCase):
    def test_skips_writer_only_for_plain_overdue(self) -> None:
        ok = {"mode": "reverify", "sources": [{"outcome": "ok", "moved": False}]}
        stale = {"labels": ["stale", "stage:ready"], "body": "- **overdue**: verified 2026-01-01, due 2026-04-01"}
        self.assertTrue(agent.overdue_only(stale, ok))
        self.assertFalse(agent.overdue_only({**stale, "body": stale["body"] + "\n- **pinned-changed** (source 1): x"}, ok))
        self.assertFalse(agent.overdue_only({**stale, "labels": ["drift", "stage:ready"]}, ok))
        self.assertFalse(agent.overdue_only(stale, {"mode": "reverify", "sources": [{"outcome": "ok", "moved": True}]}))
        self.assertFalse(agent.overdue_only(stale, {"mode": "reverify", "sources": [{"outcome": "not-fetchable", "moved": False}]}))
        self.assertFalse(agent.overdue_only(stale, {"mode": "new", "sources": []}))
        self.assertEqual(agent.OVERDUE_ONLY["outcome"], "unchanged")
