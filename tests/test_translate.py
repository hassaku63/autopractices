"""Tests for scripts/translate.py. No network access and no gh calls."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import jsonschema
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import translate  # noqa: E402
import validate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class SourceTextTest(unittest.TestCase):
    def test_scope(self) -> None:
        self.assertTrue(translate.in_scope("docs/adr/0001-scope-and-principles.md"))
        self.assertTrue(translate.in_scope("practices/go/go-json-omitzero.md"))
        for path in ("ja/README.md", "CLAUDE.md", "agents/japanese-terms.md", ".github/pull_request_template.md", "practices/domains.yaml",
                     "practices/go/skills/practices/SKILL.md"):
            self.assertFalse(translate.in_scope(path), path)

    def test_item_drops_frontmatter_and_quotes(self) -> None:
        path = "practices/go/go-json-omitzero.md"
        raw = (ROOT / path).read_text(encoding="utf-8")
        meta, _ = validate.split_frontmatter(raw)
        text = translate.source_text(path, raw)
        self.assertTrue(text.startswith(f"# {meta['title']}\n\n"))
        self.assertNotIn("verified_at", text)
        for source in meta["sources"]:
            if source.get("quote"):
                self.assertNotIn(source["quote"], text)

    def test_synthesis_drops_frontmatter_and_evidence(self) -> None:
        path = "syntheses/synth-go-declared-version-governs.md"
        raw = (ROOT / path).read_text(encoding="utf-8")
        meta, _ = validate.split_frontmatter(raw)
        text = translate.source_text(path, raw)
        self.assertTrue(text.startswith(f"# {meta['title']}\n\n"))
        self.assertNotIn("verified_at", text)
        self.assertNotIn(validate.EVIDENCE_BEGIN, text)
        self.assertIn(translate.EVIDENCE_NOTE, text)
        self.assertIn("## Principles", text)

    def test_item_sources_section_has_no_quotes_or_dates(self) -> None:
        path = "practices/go/go-json-omitzero.md"
        raw = (ROOT / path).read_text(encoding="utf-8")
        meta, _ = validate.split_frontmatter(raw)
        section = translate.sources_section(path, raw)
        self.assertTrue(section.startswith("## Sources\n\n"))
        for source in meta["sources"]:
            self.assertIn(f"({source['url']}) ({source['publisher']})", section)
            if source.get("quote"):
                self.assertNotIn(source["quote"], section)
        self.assertNotIn(str(meta["sources"][0]["retrieved_at"]), section)
        self.assertEqual(translate.sources_section("practices/go/README.md", "# Go\n"), "")

    def test_readme_drops_generated_index(self) -> None:
        path = "practices/go/README.md"
        text = translate.source_text(path, (ROOT / path).read_text(encoding="utf-8"))
        self.assertNotIn(validate.INDEX_BEGIN, text)
        self.assertIn(translate.INDEX_NOTE, text)


class PlanTest(unittest.TestCase):
    def test_plan_picks_changed_in_order_within_the_cap(self) -> None:
        sources = {"practices/go/go-a.md": "a" * 50, "docs/x.md": "x" * 50, "README.md": "r" * 50, "agents/w.md": "w" * 50}
        done = translate.ja_file("docs/x.md", translate.text_hash("x" * 50), "c", "訳")
        translations = {"ja/docs/x.md": done, "ja/docs/old.md": translate.ja_file("docs/old.md", "0" * 16, "c", "古い")}
        picked, gone = translate.plan(sources, translations, max_chars=100)
        self.assertEqual([d["path"] for d in picked], ["README.md", "agents/w.md"])
        self.assertEqual(gone, ["ja/docs/old.md"])

    def test_first_document_is_taken_even_if_large(self) -> None:
        picked, _ = translate.plan({"README.md": "r" * 500, "docs/x.md": "x"}, {}, max_chars=100)
        self.assertEqual([d["path"] for d in picked], ["README.md"])

    def test_appendix_is_hashed_but_not_counted(self) -> None:
        text, appendix = "body", "## Sources\n\n- [T](https://example.com) (P)"
        done = translate.ja_file("practices/go/go-a.md", translate.text_hash(text), "c", "訳")
        picked, _ = translate.plan({"practices/go/go-a.md": text}, {"ja/practices/go/go-a.md": done},
                                   appendices={"practices/go/go-a.md": appendix})
        self.assertEqual(len(picked), 1)
        self.assertEqual((picked[0]["chars"], picked[0]["appendix"]), (len(text), appendix))
        self.assertEqual(picked[0]["hash"], translate.text_hash(text + appendix))
        updated = translate.ja_file("practices/go/go-a.md", picked[0]["hash"], "c", "訳\n", appendix)
        self.assertTrue(updated.endswith(f"訳\n\n{appendix}\n"))
        picked, _ = translate.plan({"practices/go/go-a.md": text}, {"ja/practices/go/go-a.md": updated},
                                   appendices={"practices/go/go-a.md": appendix})
        self.assertEqual(picked, [])

    def test_a_ruled_out_word_is_translated_again_once_per_word_list(self) -> None:
        sources = {"README.md": "changed", "docs/a.md": "a", "docs/b.md": "b", "docs/c.md": "c"}
        appendix = "## Sources\n\n- [サーバの設定](https://example.com/) (E)"
        ja = {"docs/a.md": "鍵を包む", "docs/b.md": "鍵を暗号化する", "docs/c.md": "c"}
        done = {f"ja/{p}": translate.ja_file(p, translate.text_hash(sources[p] + (appendix if p == "docs/c.md" else "")), "c", t,
                                             appendix if p == "docs/c.md" else "") for p, t in ja.items()}

        def picked(words, translations=done):
            docs, _ = translate.plan(sources, translations, appendices={"docs/c.md": appendix}, words=words)
            return [(d["path"], "refresh" in d) for d in docs]
        self.assertEqual(picked(["包む", "サーバ"]), [("README.md", False), ("docs/a.md", True)])
        self.assertEqual(picked([]), [("README.md", False)])
        tried = {**done, "ja/docs/a.md": translate.mark_tried(done["ja/docs/a.md"], translate.japanese_terms.version(["包む"]))}
        self.assertEqual(picked(["包む"], tried), [("README.md", False)])
        self.assertEqual(picked(["包む", "露出"], tried), [("README.md", False), ("docs/a.md", True)])
        again = translate.mark_tried(tried["ja/docs/a.md"], "0" * 8)
        self.assertEqual((again.count("terms="), again.split("\n", 1)[1]), (1, done["ja/docs/a.md"].split("\n", 1)[1]))

    def test_ja_file_header_round_trips(self) -> None:
        text = translate.ja_file("README.md", "0123456789abcdef", "abc", "本文\n")
        m = translate.HEADER_RE.match(text)
        self.assertEqual((m.group(1), m.group(2)), ("README.md", "0123456789abcdef"))
        self.assertIn(translate.NOTICE, text)


class DifferencesTest(unittest.TestCase):
    SOURCE = "# Title\n\n- Use `a` from https://example.com/x (since 1.25).\n- Wait 5 minutes.\n\n| A | B |\n"
    GOOD = "# Title\n\n- `a` を使う。`a` は https://example.com/x にある（1.25 以降）。\n- 5 分待つ。\n\n| A | B |\n"

    def test_faithful(self) -> None:
        self.assertEqual(translate.differences(self.SOURCE, self.GOOD), [])

    def test_each_difference(self) -> None:
        for old, new, expected in (
            ("# Title", "# 題", ["heading lost: # Title", "heading added: # 題"]),
            ("- 5 分", "-5 分", ["list items: 2 in the source, 1 in the translation"]),
            ("| A | B |", "", ["table rows: 1 in the source, 0 in the translation"]),
            ("`a`", "`b`", ["inline code lost: `a`", "inline code added: `b`"]),
            ("/x", "/y", ["URL lost: https://example.com/x", "URL added: https://example.com/y"]),
            ("1.25", "1.2", ["number lost: 1.25"]),
        ):
            self.assertEqual(translate.differences(self.SOURCE, self.GOOD.replace(old, new)), expected, old)


class CorrectTest(unittest.TestCase):
    @staticmethod
    def fix(old: str, new: str) -> dict:
        return {"old": old, "new": new, "kind": "meaning", "reason": "r"}

    def test_places_each_correction_in_the_draft(self) -> None:
        # The first replacement contains the second passage; it must not count as a second occurrence.
        self.assertEqual(translate.correct("甲は乙", [self.fix("甲", "乙乙"), self.fix("乙", "丙")]), ("乙乙は丙", []))

    def test_refuses_what_it_cannot_place(self) -> None:
        for draft, fixes, error in (("甲", [self.fix("乙", "丙")], "occurs 0 times"), ("甲甲", [self.fix("甲", "丙")], "occurs 2 times"),
                                    ("甲乙丙", [self.fix("甲乙", "x"), self.fix("乙丙", "y")], "overlap")):
            text, errors = translate.correct(draft, fixes)
            self.assertEqual(text, draft)
            self.assertEqual(len(errors), 1)
            self.assertIn(error, errors[0])


class DraftAndSaveTest(unittest.TestCase):
    NAMES = ("good", "broken", "misplaced", "worded", "unchecked", "gone")

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        work = self.root / translate.WORK
        work.mkdir(parents=True)
        (self.root / "schema").symlink_to(ROOT / "schema")
        docs = []
        for name in self.NAMES:
            (work / f"{name}.md").write_text("# T\n\nUse `a`.\n", encoding="utf-8")
            docs.append({"path": f"docs/{name}.md", "hash": "0" * 16, "file": str(translate.WORK / f"{name}.md")})
        (work / "plan.json").write_text(json.dumps({"documents": docs, "gone": ["ja/docs/old.md"]}), encoding="utf-8")

    def run_step(self, command: str, **env: object) -> str:
        out = io.StringIO()
        values = {k: json.dumps(v) for k, v in env.items()}
        with (mock.patch.object(translate, "ROOT", self.root), mock.patch.dict(os.environ, {"GITHUB_OUTPUT": "", **values}),
              contextlib.redirect_stdout(out)):
            self.assertEqual(translate.main([command]), 0)
        return out.getvalue()

    def draft(self) -> None:
        self.run_step("draft", TRANSLATION={"files": [{"path": f"docs/{n}.md", "markdown": "# T\n\n`a` を使わない。"}
                                                      for n in self.NAMES if n != "gone"]})

    def test_corrections_are_applied_and_the_rest_is_left(self) -> None:
        self.draft()
        check = json.loads((self.root / translate.WORK / "check.json").read_text(encoding="utf-8"))["documents"]
        self.assertEqual([d["path"] for d in check], [f"docs/{n}.md" for n in self.NAMES if n != "gone"])
        self.assertTrue(all((self.root / d["file"]).is_file() and (self.root / d["draft"]).is_file() for d in check))
        fix = CorrectTest.fix
        log = self.run_step("save", CHECK={"documents": [
            {"path": "docs/good.md", "corrections": [fix("使わない", "使う")]},
            {"path": "docs/broken.md", "corrections": [fix("`a` を", "`b` を")]},
            {"path": "docs/misplaced.md", "corrections": [fix("ない言葉", "使う")]},
            {"path": "docs/worded.md", "corrections": [fix("を使わない", "を包む")]}]})
        saved = json.loads((self.root / translate.OUT / "translation.json").read_text(encoding="utf-8"))
        self.assertEqual([f["path"] for f in saved["files"]], ["ja/docs/good.md"])
        self.assertTrue(saved["files"][0]["content"].endswith("`a` を使う。\n"))
        self.assertEqual(saved["corrected"], {"ja/docs/good.md": {"meaning": 1, "wording": 0}})
        self.assertEqual(saved["remove"], ["ja/docs/old.md"])
        for line in ("docs/broken.md left for a later night: inline code lost: `a`; inline code added: `b`",
                     "docs/misplaced.md left for a later night: a correction's passage occurs 0 times: ない言葉",
                     "docs/worded.md left for a later night: ruled-out word: 包む",
                     "docs/unchecked.md left for a later night: not checked", "docs/gone.md left for a later night: not translated"):
            self.assertIn(f"::warning::{line}", log)

    def test_the_checker_gets_the_ruled_out_words(self) -> None:
        self.run_step("draft", TRANSLATION={"files": [{"path": "docs/good.md", "markdown": "# T\n\n`a` を包む。"}]})
        check = json.loads((self.root / translate.WORK / "check.json").read_text(encoding="utf-8"))["documents"]
        self.assertEqual(check[0]["ruled_out"], ["包む"])

    def test_a_failed_refresh_keeps_the_old_translation(self) -> None:
        plan_file = self.root / translate.WORK / "plan.json"
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        plan["documents"] = [dict(d, refresh="ab" * 4) for d in plan["documents"] if d["path"] in ("docs/worded.md", "docs/gone.md")]
        plan_file.write_text(json.dumps(plan), encoding="utf-8")
        (self.root / "ja" / "docs").mkdir(parents=True)
        old = translate.ja_file("docs/worded.md", "0" * 16, "c", "# T\n\n`a` を包む。")
        (self.root / "ja" / "docs" / "worded.md").write_text(old, encoding="utf-8")
        self.run_step("draft", TRANSLATION={"files": [{"path": "docs/worded.md", "markdown": "# T\n\n`a` を包む。"}]})
        log = self.run_step("save", CHECK={"documents": [{"path": "docs/worded.md", "corrections": []}]})
        saved = json.loads((self.root / translate.OUT / "translation.json").read_text(encoding="utf-8"))
        self.assertEqual((saved["kept"], saved["corrected"]), (["ja/docs/worded.md"], {}))
        self.assertEqual([f["content"] for f in saved["files"]], [old.replace("commit=c -->", "commit=c terms=abababab -->")])
        self.assertIn("docs/worded.md left until the ruled-out words change: ruled-out word: 包む", log)
        self.assertIn("docs/gone.md left for a later night: not translated", log)

    def test_nothing_is_published_without_the_checker(self) -> None:
        self.draft()
        with mock.patch.dict(os.environ), self.assertRaisesRegex(SystemExit, "the checker returned no structured output"):
            os.environ.pop("CHECK", None)
            self.run_step("save")
        self.assertFalse((self.root / translate.OUT / "translation.json").exists())


class WorkflowTest(unittest.TestCase):
    def test_checker_step(self) -> None:
        load = lambda name: yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))  # noqa: E731
        workflow = load("translate.yml")
        self.assertEqual(workflow["env"]["CHECK_MODEL"], load("agent.yml")["env"]["VERIFIER_MODEL"])
        steps = {s["id"]: s for s in workflow["jobs"]["translate"]["steps"] if "id" in s}
        args = {k: steps[k]["with"]["claude_args"].split("--json-schema")[0].replace("CHECK_MODEL", "TRANSLATE_MODEL")
                for k in ("translator", "checker")}
        self.assertEqual(args["checker"], args["translator"])


class ResultTest(unittest.TestCase):
    def test_schema_and_check(self) -> None:
        schema = json.loads((ROOT / translate.SCHEMA).read_text(encoding="utf-8"))
        result = {"files": [{"path": "README.md", "markdown": "本文"}, {"path": "README.md", "markdown": "本文"},
                            {"path": "docs/x.md", "markdown": "本文"}]}
        jsonschema.Draft202012Validator(schema).validate(result)
        errors = translate.check_result(result, [{"path": "README.md"}])
        self.assertEqual(errors, ["not planned: docs/x.md", "returned twice: README.md"])


if __name__ == "__main__":
    unittest.main()
