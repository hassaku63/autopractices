"""Tests for scripts/validate.py. Each rule has a case that must fail."""

from __future__ import annotations

import copy
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import validate  # noqa: E402

TODAY = dt.date(2026, 12, 5)

VALID_META = {
    "id": "ex-sample-item",
    "title": "Sample item used by the tests",
    "domain": "example",
    "kind": "anti-pattern",
    "strength": "official",
    "status": "active",
    "sources": [
        {
            "url": "https://example.com/doc",
            "title": "Example documentation",
            "publisher": "Example Org",
            "kind": "official-doc",
            "tier": 2,
            "retrieved_at": "2026-12-05",
            "quote": "Always do the safe thing.",
            "license": "CC-BY-4.0",
        }
    ],
    "verified_at": "2026-12-05",
    "edited_at": "2026-12-05",
    "review_interval_days": 90,
}

VALID_BODY = """
## Claim

Do the safe thing, because the unsafe thing fails in a specific and costly way that agents tend to miss.

## Decision questions

- Does this code path handle untrusted input?

## Misuse and limits

- Not needed for throwaway scripts that never run in CI.
"""


def write_item(root: Path, meta: dict, body: str = VALID_BODY, name: str | None = None) -> Path:
    domain_dir = root / "practices" / meta.get("domain", "example")
    domain_dir.mkdir(parents=True, exist_ok=True)
    path = domain_dir / f"{name or meta['id']}.md"
    path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---\n" + body, encoding="utf-8")
    return path


def make_root(tmp: Path, cap: int = 5) -> Path:
    (tmp / "practices" / "example").mkdir(parents=True)
    (tmp / "practices" / "domains.yaml").write_text(
        yaml.safe_dump({"domains": [{"name": "example", "prefix": "ex", "cap": cap, "scope": "Tests.", "use_when": "Use when testing."}]}),
        encoding="utf-8",
    )
    (tmp / "practices" / "example" / "README.md").write_text(
        f"# example\n\n{validate.INDEX_BEGIN}\nNo items yet.\n{validate.INDEX_END}\n", encoding="utf-8"
    )
    return tmp


def run(root: Path, write_index: bool = True) -> list[str]:
    # Regenerate the index first so that index freshness does not mask other errors.
    if write_index:
        validate.run(root, None, True, TODAY)
    return [msg for _, msg in validate.run(root, None, False, TODAY).errors]


class ValidateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def meta(self) -> dict:
        return copy.deepcopy(VALID_META)

    def assert_fails(self, meta: dict, expected: str, body: str = VALID_BODY, name: str | None = None) -> None:
        write_item(self.root, meta, body, name)
        errors = run(self.root)
        self.assertTrue(any(expected in e for e in errors), f"expected {expected!r} in {errors}")

    def test_valid_item_passes(self) -> None:
        write_item(self.root, self.meta())
        self.assertEqual(run(self.root), [])

    def test_schema_error(self) -> None:
        meta = self.meta()
        meta["kind"] = "best-practice"
        self.assert_fails(meta, "schema: kind")

    def test_unknown_field(self) -> None:
        meta = self.meta()
        meta["owner"] = "someone"
        self.assert_fails(meta, "Additional properties")

    def test_id_must_match_file_name(self) -> None:
        self.assert_fails(self.meta(), "does not match file name", name="ex-other-name")

    def test_id_prefix(self) -> None:
        meta = self.meta()
        meta["id"] = "zz-sample-item"
        self.assert_fails(meta, "domain prefix")

    def test_unknown_domain_directory(self) -> None:
        meta = self.meta()
        meta["domain"] = "unlisted"
        self.assert_fails(meta, "is not a domain")

    def test_duplicate_id(self) -> None:
        meta = self.meta()
        write_item(self.root, meta)
        other = self.root / "practices" / "example" / "ex-copy.md"
        other.write_text((self.root / "practices" / "example" / "ex-sample-item.md").read_text(), encoding="utf-8")
        errors = run(self.root)
        self.assertTrue(any("duplicate id" in e or "does not match file name" in e for e in errors), errors)

    def test_missing_section(self) -> None:
        self.assert_fails(self.meta(), "missing section '## Misuse and limits'", body=VALID_BODY.split("## Misuse")[0])

    def test_sections_out_of_order(self) -> None:
        parts = VALID_BODY.split("## Decision questions")
        body = "\n## Decision questions" + parts[1].split("## Misuse")[0] + parts[0] + "## Misuse" + parts[1].split("## Misuse")[1]
        self.assert_fails(self.meta(), "must appear in this order", body=body)

    def test_claim_too_long(self) -> None:
        body = VALID_BODY.replace("Do the safe thing,", "word " * 90)
        self.assert_fails(self.meta(), "claim is longer", body=body)

    def test_quote_word_limit(self) -> None:
        meta = self.meta()
        meta["sources"][0]["quote"] = "word " * 101
        self.assert_fails(meta, "the limit is 100")

    def test_quote_cjk_limit(self) -> None:
        meta = self.meta()
        meta["sources"][0]["quote"] = "安" * 401
        self.assert_fails(meta, "CJK characters")

    def test_quotes_must_be_shorter_than_own_text(self) -> None:
        meta = self.meta()
        meta["sources"][0]["quote"] = "word " * 95
        self.assert_fails(meta, "must be shorter than our own text")

    def test_active_item_needs_quotes(self) -> None:
        meta = self.meta()
        del meta["sources"][0]["quote"]
        self.assert_fails(meta, "needs a quote")

    def test_draft_item_may_lack_quotes(self) -> None:
        meta = self.meta()
        meta["status"] = "draft"
        del meta["sources"][0]["quote"]
        write_item(self.root, meta)
        self.assertEqual(run(self.root), [])

    def test_verified_after_retrieval(self) -> None:
        meta = self.meta()
        meta["sources"][0]["retrieved_at"] = "2026-11-01"
        self.assert_fails(meta, "open a source before updating it")

    def test_future_date(self) -> None:
        meta = self.meta()
        meta["edited_at"] = "2027-01-01"
        self.assert_fails(meta, "edited_at is in the future")

    def test_tier3_cannot_support_consensus(self) -> None:
        meta = self.meta()
        meta["strength"] = "consensus"
        meta["sources"][0]["tier"] = 3
        meta["sources"][0]["kind"] = "individual"
        self.assert_fails(meta, "needs a tier 1 or tier 2 source")

    def test_official_needs_official_source(self) -> None:
        meta = self.meta()
        meta["sources"][0]["kind"] = "vendor-blog"
        self.assert_fails(meta, "needs a source of kind 'standard' or 'official-doc'")

    def test_version_dependent_needs_applies_to(self) -> None:
        meta = self.meta()
        meta["kind"] = "version-dependent"
        self.assert_fails(meta, "needs applies_to")

    def test_version_dependent_accepts_effective_from(self) -> None:
        meta = self.meta()
        meta["kind"] = "version-dependent"
        meta["effective_from"] = "2026-12"
        meta["platform"] = "github.com"
        write_item(self.root, meta)
        self.assertEqual(run(self.root), [])

    def test_effective_from_needs_platform(self) -> None:
        meta = self.meta()
        meta["kind"] = "version-dependent"
        meta["effective_from"] = "2026-12-02"
        self.assert_fails(meta, "effective_from and platform go together")

    def test_applies_to_values(self) -> None:
        meta = self.meta()
        meta["kind"] = "version-dependent"
        meta["applies_to"] = {"go": ">=1.24", "helm": ">=4.0.0", "kubernetes": ">=1.29, <1.35", "spec": "Rev. 3"}
        write_item(self.root, meta)
        self.assertEqual(run(self.root), [])

    def test_applies_to_rejects_a_date(self) -> None:
        meta = self.meta()
        meta["kind"] = "version-dependent"
        meta["applies_to"] = {"github.com": ">=2026-10-28"}
        self.assert_fails(meta, "put a date-based change in effective_from and platform")

    def test_applies_to_rejects_free_text(self) -> None:
        meta = self.meta()
        meta["kind"] = "version-dependent"
        meta["applies_to"] = {"tool": "current docs"}
        self.assert_fails(meta, "is neither a version range")

    def test_related_must_exist(self) -> None:
        meta = self.meta()
        meta["related"] = ["ex-missing"]
        self.assert_fails(meta, "related id 'ex-missing' does not exist")

    def test_domain_cap(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = make_root(Path(tmp.name), cap=1)
        for suffix in ("a", "b"):
            meta = self.meta()
            meta["id"] = f"ex-item-{suffix}"
            write_item(root, meta)
        self.assertTrue(any("the cap is 1" in e for e in run(root)))

    def test_retired_items_do_not_count_toward_cap(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = make_root(Path(tmp.name), cap=1)
        for suffix, status in (("a", "active"), ("b", "retired")):
            meta = self.meta()
            meta["id"] = f"ex-item-{suffix}"
            meta["status"] = status
            write_item(root, meta)
        self.assertEqual(run(root), [])

    def test_plugin_skill_lists_active_and_deprecated_items(self) -> None:
        write_item(self.root, self.meta())
        old = self.meta()
        old.update(id="ex-old-item", status="deprecated")
        write_item(self.root, old)
        draft = self.meta()
        draft.update(id="ex-draft-item", status="draft")
        write_item(self.root, draft)
        self.assertEqual(run(self.root), [])
        skill = (self.root / "practices" / "example" / "skills" / "practices" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f'description: "Tests. Use when testing. {validate.SKILL_NUDGE} Items: {VALID_META["id"]}."', skill)
        active, deprecated = skill.split("### Deprecated: do not apply")
        self.assertIn(f"**{VALID_META['id']}**", active)
        self.assertIn("**ex-old-item**", deprecated)
        self.assertNotIn("ex-draft-item", skill)
        marketplace = json.loads((self.root / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(marketplace["plugins"], [{"name": "example", "source": "./practices/example", "description": "Tests."}])

    def test_stale_plugin_skill(self) -> None:
        write_item(self.root, self.meta())
        run(self.root)
        skill = self.root / "practices" / "example" / "skills" / "practices" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "edited\n", encoding="utf-8")
        errors = run(self.root, write_index=False)
        self.assertTrue(any("[plugin]" in e and "out of date" in e for e in errors), errors)

    def test_long_skill_description(self) -> None:
        (self.root / "practices" / "domains.yaml").write_text(
            yaml.safe_dump({"domains": [{"name": "example", "prefix": "ex", "cap": 5, "scope": "x" * 1500, "use_when": "Use when testing."}]}),
            encoding="utf-8",
        )
        errors = run(self.root)
        self.assertTrue(any("[plugin]" in e and "over 1536" in e for e in errors), errors)

    def test_domain_needs_use_when(self) -> None:
        (self.root / "practices" / "domains.yaml").write_text(
            yaml.safe_dump({"domains": [{"name": "example", "prefix": "ex", "cap": 5, "scope": "Tests."}]}), encoding="utf-8"
        )
        errors = run(self.root, write_index=False)
        self.assertTrue(any("use_when" in e for e in errors), errors)

    def test_stale_index(self) -> None:
        write_item(self.root, self.meta())
        errors = run(self.root, write_index=False)
        self.assertTrue(any("index is out of date" in e for e in errors), errors)

    def test_removed_ids(self) -> None:
        self.assertEqual(validate.removed_ids({"a", "b"}, {"a", "c"}), {"b"})

    def test_base_ids_come_from_the_merge_base(self) -> None:
        import subprocess
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            def git(*args: str) -> str:
                return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=root,
                                      capture_output=True, text=True, check=True).stdout.strip()
            def item(name: str) -> None:
                (root / "practices" / "d").mkdir(parents=True, exist_ok=True)
                (root / "practices" / "d" / f"{name}.md").write_text(f"---\nid: {name}\n---\n", encoding="utf-8")
            git("init", "-q", "-b", "main")
            item("d-a")
            git("add", "."); git("commit", "-q", "-m", "a")
            git("switch", "-q", "-c", "feature")
            item("d-b")
            git("add", "."); git("commit", "-q", "-m", "b")
            git("switch", "-q", "main")
            item("d-c")
            git("add", "."); git("commit", "-q", "-m", "c")
            git("switch", "-q", "feature")
            base = validate.merge_base(root, "main")
            self.assertEqual(validate.ids_at_ref(root, base), {"d-a"})
            self.assertEqual(validate.ids_at_ref(root, "main"), {"d-a", "d-c"})


class TextUnitsTest(unittest.TestCase):
    def test_english_words(self) -> None:
        self.assertEqual(validate.text_units("Pin actions to a full commit SHA."), 7)

    def test_cjk_counts_quarter_word(self) -> None:
        self.assertEqual(validate.text_units("安全安全"), 1)



SYNTH_META = {
    "id": "synth-sample",
    "title": "Sample synthesis used by the tests",
    "status": "active",
    "cites": ["ex-a", "ex-b"],
    "verified_at": "2026-12-05",
    "edited_at": "2026-12-05",
    "review_interval_days": 180,
    "cited_hashes": {"ex-a": "0123456789abcdef", "ex-b": "0123456789abcdef"},
}

SYNTH_BODY = f"""
## Question and scope

What do the sample items share?

## Evidence

{validate.EVIDENCE_BEGIN}
{validate.EVIDENCE_END}

## Principles

### Both items say the same thing

- Label: stated
- Items: `ex-a`, `ex-b`

Each item says it.

### A pattern across the items

- Label: inferred
- Items: `ex-a`, `ex-b`

Neither item says it alone.

## Applying it

- Does the pattern hold here?

## What cannot be said

- Anything outside the two items.
"""


def write_synthesis(root: Path, meta: dict, body: str = SYNTH_BODY) -> Path:
    folder = root / "syntheses"
    folder.mkdir(exist_ok=True)
    path = folder / f"{meta['id']}.md"
    path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n" + body, encoding="utf-8")
    return path


class SynthesisTest(unittest.TestCase):
    """ADR 0012. Each check has a seeded case that must fail."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))
        for item_id in ("ex-a", "ex-b"):
            write_item(self.root, dict(copy.deepcopy(VALID_META), id=item_id))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def assert_fails(self, expected: str, meta: dict | None = None, body: str = SYNTH_BODY) -> None:
        write_synthesis(self.root, meta or dict(SYNTH_META), body)
        errors = run(self.root)
        self.assertTrue(any(expected in e for e in errors), f"expected {expected!r} in {errors}")

    def test_valid_synthesis_passes_and_evidence_is_generated(self) -> None:
        path = write_synthesis(self.root, dict(SYNTH_META))
        self.assertEqual(run(self.root), [])
        text = path.read_text(encoding="utf-8")
        self.assertIn("| [`ex-a`](../practices/example/ex-a.md) | anti-pattern | official | 0 | 1 | 0 |", text)
        self.assertIn("| 2 items | | | 0 | 2 | 0 |", text)

    def test_evidence_written_by_hand_fails(self) -> None:
        path = write_synthesis(self.root, dict(SYNTH_META))
        run(self.root)
        path.write_text(path.read_text(encoding="utf-8").replace("| 2 items |", "| 3 items |"), encoding="utf-8")
        errors = run(self.root, write_index=False)
        self.assertTrue(any("[synthesis-evidence]" in e for e in errors), errors)

    def test_evidence_markers_required(self) -> None:
        body = SYNTH_BODY.replace(validate.EVIDENCE_BEGIN + "\n" + validate.EVIDENCE_END, "| hand | table |")
        self.assert_fails("[synthesis-evidence]", body=body)

    def test_id_needs_synth_prefix(self) -> None:
        self.assert_fails("schema: id", dict(SYNTH_META, id="sample"))

    def test_cites_missing_item(self) -> None:
        body = SYNTH_BODY.replace("`ex-a`, `ex-b`", "`ex-a`, `ex-b`, `ex-gone`")
        self.assert_fails("cites 'ex-gone', which is not an item", dict(SYNTH_META, cites=["ex-a", "ex-b", "ex-gone"]), body)

    def test_cites_inactive_item(self) -> None:
        write_item(self.root, dict(copy.deepcopy(VALID_META), id="ex-b", status="deprecated"))
        self.assert_fails("cites 'ex-b', whose status is 'deprecated'")

    def test_label_required(self) -> None:
        self.assert_fails("needs exactly one line '- Label", body=SYNTH_BODY.replace("- Label: stated\n", ""))

    def test_label_value(self) -> None:
        self.assert_fails("needs exactly one line '- Label", body=SYNTH_BODY.replace("- Label: stated", "- Label: obvious"))

    def test_inferred_needs_two_items(self) -> None:
        body = SYNTH_BODY.replace("- Label: inferred\n- Items: `ex-a`, `ex-b`", "- Label: inferred\n- Items: `ex-a`")
        self.assert_fails("is inferred and needs at least two items", body=body)

    def test_principle_items_must_be_cited(self) -> None:
        self.assert_fails("rests on 'ex-b', which is not in cites", dict(SYNTH_META, cites=["ex-a"]))

    def test_every_cite_is_used(self) -> None:
        body = SYNTH_BODY.replace("`ex-a`, `ex-b`", "`ex-a`, `ex-c`")
        write_item(self.root, dict(copy.deepcopy(VALID_META), id="ex-c"))
        self.assert_fails("cites 'ex-b', but no principle rests on it", dict(SYNTH_META, cites=["ex-a", "ex-b", "ex-c"]), body)

    def test_needs_a_principle(self) -> None:
        start, end = SYNTH_BODY.index("### Both"), SYNTH_BODY.index("## Applying it")
        self.assert_fails("needs at least one '### ' principle", body=SYNTH_BODY[:start] + SYNTH_BODY[end:])

    def test_missing_section(self) -> None:
        self.assert_fails("missing section '## What cannot be said'", body=SYNTH_BODY.replace("## What cannot be said", "## Limits"))

    def test_optional_disagreements_in_place(self) -> None:
        body = SYNTH_BODY.replace("## What cannot be said", "## Disagreements\n\n- None seen.\n\n## What cannot be said")
        write_synthesis(self.root, dict(SYNTH_META), body)
        self.assertEqual(run(self.root), [])

    def test_disagreements_out_of_order(self) -> None:
        body = SYNTH_BODY.replace("## Applying it", "## Disagreements\n\n- None.\n\n## Applying it")
        self.assert_fails("sections must appear in this order", body=body)

    def test_cited_hashes_matching_cites_passes(self) -> None:
        import synthesis as synthesis_mod

        write_item(self.root, dict(copy.deepcopy(VALID_META), id="ex-a"))
        write_item(self.root, dict(copy.deepcopy(VALID_META), id="ex-b"))
        hashes = {
            "ex-a": synthesis_mod.item_content_hash(self.root / "practices/example/ex-a.md"),
            "ex-b": synthesis_mod.item_content_hash(self.root / "practices/example/ex-b.md"),
        }
        write_synthesis(self.root, dict(SYNTH_META, cited_hashes=hashes))
        self.assertEqual(run(self.root), [])

    def test_cited_hashes_required(self) -> None:
        meta = dict(SYNTH_META)
        del meta["cited_hashes"]
        self.assert_fails("cited_hashes", meta)

    def test_cited_hashes_must_match_cites(self) -> None:
        self.assert_fails(
            "cited_hashes is missing 'ex-b'",
            dict(SYNTH_META, cited_hashes={"ex-a": "0123456789abcdef"}),
        )
        self.assert_fails(
            "cited_hashes has 'ex-extra'",
            dict(SYNTH_META, cited_hashes={"ex-a": "0123456789abcdef", "ex-b": "0123456789abcdef", "ex-extra": "0123456789abcdef"}),
        )


if __name__ == "__main__":
    unittest.main()
