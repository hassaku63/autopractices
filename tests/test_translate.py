"""Tests for scripts/translate.py. No network access and no gh calls."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import jsonschema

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

    def test_ja_file_header_round_trips(self) -> None:
        text = translate.ja_file("README.md", "0123456789abcdef", "abc", "本文\n")
        m = translate.HEADER_RE.match(text)
        self.assertEqual((m.group(1), m.group(2)), ("README.md", "0123456789abcdef"))
        self.assertIn(translate.NOTICE, text)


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
