"""Tests for scripts/validate.py. Each rule has a case that must fail."""

from __future__ import annotations

import copy
import datetime as dt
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
        yaml.safe_dump({"domains": [{"name": "example", "prefix": "ex", "cap": cap, "scope": "Tests."}]}),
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


if __name__ == "__main__":
    unittest.main()
