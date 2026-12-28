"""Tests for scripts/japanese_terms.py. No network access and no gh calls."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import japanese_terms  # noqa: E402

TABLE = """# T

| Not this | table |
|---|---|
| 甲 | 乙 |

| English | Japanese | Never write |
|---|---|---|
| server | サーバー | サーバ |
| scope | スコープ | |
| credential | 認証情報 | 資格情報, クレデンシャル |
"""


class TermsTest(unittest.TestCase):
    def root(self, table: str) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "agents").mkdir()
        (Path(tmp.name) / japanese_terms.TERMS).write_text(table, encoding="utf-8")
        return Path(tmp.name)

    def test_words_come_from_the_column(self) -> None:
        self.assertEqual(japanese_terms.banned(self.root(TABLE)), ["サーバ", "資格情報", "クレデンシャル"])

    def test_a_missing_column_is_an_error(self) -> None:
        with self.assertRaises(SystemExit):
            japanese_terms.banned(self.root(TABLE.replace("Never write", "Avoid")))

    def test_found_only_in_prose(self) -> None:
        words = ["サーバ", "資格情報"]
        self.assertEqual(japanese_terms.found("サーバーの認証情報。`サーバ`\n```\n資格情報\n```\nhttps://example.com/サーバ", words), [])
        self.assertEqual(japanese_terms.found("サーバーとサーバ。", words), ["サーバ"])

    def test_a_summary_with_a_ruled_out_word_is_left_out(self) -> None:
        self.assertEqual(japanese_terms.summary("サーバーを直した。", ["サーバ"]), "サーバーを直した。")
        note = japanese_terms.summary("このサーバを直した。", ["サーバ"])
        self.assertNotIn("直した", note)
        self.assertIn("rules out: サーバ", note)

    def test_the_right_words_of_the_list_are_not_ruled_out(self) -> None:
        words = japanese_terms.banned()
        for line in (ROOT / japanese_terms.TERMS).read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip("|").split("|")]
            if line.startswith("| ") and len(cells) == 3:
                self.assertEqual(japanese_terms.found(cells[1], words) if cells[1] != "Japanese" else [], [], line)

    def test_japanese_in_scripts(self) -> None:
        for path in sorted((ROOT / "scripts").glob("*.py")):
            if path.name != "japanese_terms.py":  # its docstring names a word as an example
                self.assertEqual(japanese_terms.found(path.read_text(encoding="utf-8"), japanese_terms.banned()), [], path.name)


if __name__ == "__main__":
    unittest.main()
