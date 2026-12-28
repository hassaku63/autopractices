"""Commands for syntheses (ADR 0012).

set-hashes  write `cited_hashes` in a synthesis's frontmatter from the current
            content of each cited item. Does not change `verified_at`; the
            author sets that after checking the principles (AGENTS.md).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate  # noqa: E402

# Date fields left out of the cited-item hash so a date-only edit is not a content change (#731).
ITEM_DATE_KEYS = frozenset({"verified_at", "edited_at"})
SOURCE_DATE_KEYS = frozenset({"retrieved_at"})


def strip_dates(meta: dict) -> dict:
    """Deep-copy frontmatter without verification/edit/retrieval dates."""
    out = copy.deepcopy(meta)
    for key in ITEM_DATE_KEYS:
        out.pop(key, None)
    sources = out.get("sources")
    if isinstance(sources, list):
        cleaned = []
        for source in sources:
            if isinstance(source, dict):
                entry = {k: v for k, v in source.items() if k not in SOURCE_DATE_KEYS}
                cleaned.append(entry)
            else:
                cleaned.append(source)
        out["sources"] = cleaned
    return out


def item_content_hash(path: Path) -> str:
    """SHA-256 of an item's text with date fields removed, truncated like translate.py."""
    meta, body = validate.split_frontmatter(path.read_text(encoding="utf-8"))
    canonical = yaml.safe_dump(strip_dates(meta), sort_keys=True, allow_unicode=True) + "---\n" + body
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


def hashes_for_cites(root: Path, cites: list[str], by_id: dict[str, validate.Item]) -> dict[str, str]:
    missing = [cid for cid in cites if cid not in by_id]
    if missing:
        raise SystemExit(f"cited item not found: {', '.join(missing)}")
    return {cid: item_content_hash(by_id[cid].path) for cid in cites}


def write_cited_hashes(path: Path, cited_hashes: dict[str, str]) -> None:
    """Replace or append the `cited_hashes` block as text, so the rest of the frontmatter keeps its formatting."""
    text = path.read_text(encoding="utf-8")
    meta, _ = validate.split_frontmatter(text)
    end = text.index("\n---\n", 4)
    head, rest = text[:end], text[end:]
    lines = head.split("\n")
    kept: list[str] = []
    skipping = False
    for line in lines:
        if line.startswith("cited_hashes:"):
            skipping = True
            continue
        if skipping and (line.startswith(" ") or not line.strip()):
            continue
        skipping = False
        kept.append(line)
    block = ["cited_hashes:"] + [f"  {k}: {cited_hashes[k]}" for k in meta["cites"]]
    path.write_text("\n".join(kept + block) + rest, encoding="utf-8")


def set_hashes(root: Path, synthesis_ids: list[str] | None) -> int:
    report = validate.Report()
    items = {i.meta["id"]: i for i in validate.load_items(root, report)}
    syntheses = validate.load_syntheses(root, report)
    if report.errors:
        report.print()
        return 1
    wanted = set(synthesis_ids) if synthesis_ids else None
    updated = 0
    for synth in syntheses:
        sid = synth.meta["id"]
        if wanted is not None and sid not in wanted:
            continue
        cited_hashes = hashes_for_cites(root, synth.meta["cites"], items)
        write_cited_hashes(synth.path, cited_hashes)
        print(f"{synth.rel}: wrote {len(cited_hashes)} cited_hashes")
        updated += 1
    if wanted is not None:
        found = {s.meta["id"] for s in syntheses}
        for missing in sorted(wanted - found):
            print(f"synthesis not found: {missing}", file=sys.stderr)
            return 1
    if updated == 0:
        print("no syntheses updated", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("set-hashes", help="write cited_hashes from current cited items")
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    p.add_argument("syntheses", nargs="*", help="synthesis IDs (default: all)")
    args = parser.parse_args(argv)
    if args.command == "set-hashes":
        return set_hashes(args.root, args.syntheses or None)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
