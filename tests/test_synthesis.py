"""Tests for scripts/synthesis.py (ADR 0012 cited_hashes)."""

from __future__ import annotations

import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import synthesis  # noqa: E402
from tests.test_validate import SYNTH_META, VALID_BODY, VALID_META, make_root, write_item, write_synthesis  # noqa: E402


class SynthesisHashTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_root(Path(self._tmp.name))
        write_item(self.root, dict(copy.deepcopy(VALID_META), id="ex-a"))
        write_item(self.root, dict(copy.deepcopy(VALID_META), id="ex-b"))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_date_only_change_keeps_hash(self) -> None:
        path = self.root / "practices/example/ex-a.md"
        before = synthesis.item_content_hash(path)
        write_item(
            self.root,
            dict(
                copy.deepcopy(VALID_META),
                id="ex-a",
                edited_at="2026-12-06",
                verified_at="2026-12-06",
                sources=[dict(VALID_META["sources"][0], retrieved_at="2026-12-06")],
            ),
        )
        self.assertEqual(synthesis.item_content_hash(path), before)

    def test_body_change_changes_hash(self) -> None:
        path = self.root / "practices/example/ex-a.md"
        before = synthesis.item_content_hash(path)
        write_item(self.root, dict(copy.deepcopy(VALID_META), id="ex-a"), body=VALID_BODY + "\nExtra.\n")
        self.assertNotEqual(synthesis.item_content_hash(path), before)

    def test_set_hashes_writes_frontmatter(self) -> None:
        path = write_synthesis(self.root, dict(SYNTH_META))
        self.assertEqual(synthesis.set_hashes(self.root, ["synth-sample"]), 0)
        meta, _ = synthesis.validate.split_frontmatter(path.read_text(encoding="utf-8"))
        self.assertEqual(set(meta["cited_hashes"]), {"ex-a", "ex-b"})
        self.assertEqual(meta["cited_hashes"]["ex-a"], synthesis.item_content_hash(self.root / "practices/example/ex-a.md"))
        self.assertEqual(meta["verified_at"], SYNTH_META["verified_at"])

    def test_set_hashes_keeps_other_frontmatter_text_and_is_idempotent(self) -> None:
        path = write_synthesis(self.root, dict(SYNTH_META))
        before = path.read_text(encoding="utf-8")
        self.assertEqual(synthesis.set_hashes(self.root, ["synth-sample"]), 0)
        once = path.read_text(encoding="utf-8")
        self.assertEqual(synthesis.set_hashes(self.root, ["synth-sample"]), 0)
        self.assertEqual(path.read_text(encoding="utf-8"), once)
        head_before = before.split("\ncited_hashes:")[0]
        self.assertTrue(once.startswith(head_before))
        self.assertEqual(once.count("cited_hashes:"), 1)


if __name__ == "__main__":
    unittest.main()
