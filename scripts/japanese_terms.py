"""Look for the words that agents/japanese-terms.md rules out (#814). No LLM.

The "Never write" column of its table is the only list of these words. A word that is wrong only in some contexts does
not belong in that column: this script cannot tell the contexts apart.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TERMS = Path("agents") / "japanese-terms.md"
COLUMN = "Never write"
JAPANESE = re.compile(r"[ぁ-んァ-ヶ一-龥]")
NOT_PROSE = re.compile(r"^\s*```.*?^\s*```|(?<!`)`[^`\n]+`(?!`)|https?://\S+|<!--.*?-->", re.M | re.S)


def banned(root: Path = ROOT) -> list[str]:
    """The words of the column, in the order of the table."""
    words, column = [], None
    for line in (root / TERMS).read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if not cells:
            column = None
        elif COLUMN in cells:
            column = cells.index(COLUMN)
        elif column is not None and not set(line) <= set("|-: "):
            words += [w.strip() for w in cells[column].split(",") if w.strip()]
    if not words:
        raise SystemExit(f"{TERMS} has no table with a '{COLUMN}' column")
    return list(dict.fromkeys(words))


def version(words: list[str]) -> str:
    return hashlib.sha256("\n".join(sorted(words)).encode()).hexdigest()[:8]


def found(text: str, words: list[str]) -> list[str]:
    """The ruled-out words in the text, outside code, URLs, and comments. サーバ does not match サーバー."""
    prose = NOT_PROSE.sub(" ", text)
    return [w for w in words if re.search(re.escape(w) + "(?!ー)", prose)]


def summary(text: str, words: list[str] | None = None) -> str:
    """A Japanese summary for the owner, or, if it has a ruled-out word, a note in its place."""
    hits = found(text, banned() if words is None else words)
    return f"(Left out: it uses words that `{TERMS}` rules out: {', '.join(hits)}.)" if hits else text
