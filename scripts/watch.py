"""Watch registered sources and turn triaged entries into candidate issues (P4, issue #43).

- scan:               (daily, no LLM) read each feed in sources/registry.yaml and queue new entries.
- triage-prepare:     (weekly) fetch the queued entries' pages into .cache/triage (never uploaded; ADR 0003).
- triage-check:       (weekly, no LLM) look for ruled-out words in the Japanese summaries.
- triage-finish:      (weekly) read the triage agent's JSON, drop the entries it saw from the queue,
                      and write .cache/triage-out/triage.json (our text and entry metadata only).
- publish-candidates: (weekly, no LLM) open at most N candidate issues, one per entry.

The state (.cache/watch/state.json) holds entry IDs and metadata (title, link, date, labels), never page text.
"""

from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import hashlib
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import japanese_terms  # noqa: E402
import validate  # noqa: E402
import window  # noqa: E402
import fetcher as fetcher_module  # noqa: E402
from issue_title import issue_title  # noqa: E402
from fetcher import Fetcher  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "sources" / "registry.yaml"
STATE = ROOT / ".cache" / "watch" / "state.json"
TRIAGE = ROOT / ".cache" / "triage"
TRIAGE_OUT = ROOT / ".cache" / "triage-out"
SEED_DAYS = 7  # on a source's first scan, only entries this recent are queued
MAX_SEEN = 1000  # entries remembered after they left the feed; the entries in the feed are always remembered
MAX_AGE_DAYS = 90  # an entry published earlier than this is not queued, and leaves the queue
MAX_TRIAGE = 10  # entries per weekly triage
MAX_CANDIDATES = 3  # candidate issues per weekly run (owner decision on #43)
SOURCE_MARKER = "<!-- autopractices:source={key} -->"
SOURCE_MARKER_RE = re.compile(r"<!-- autopractices:source=([0-9a-f]{16}) -->")
GO_RELEASE_RE = re.compile(r"^go(\d+)\.(\d+)\.0$")


def source_key(link: str) -> str:
    return hashlib.sha256(link.encode()).hexdigest()[:16]


# ---------------------------------------------------------------------------
# registry and feeds


def load_registry(path: Path = REGISTRY) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["sources"]


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child(elem, name: str):
    return next((c for c in elem if _local(c.tag) == name), None)


def _date(text: str | None) -> str | None:
    if not text:
        return None
    text = text.strip()
    try:
        return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        pass
    try:
        return email.utils.parsedate_to_datetime(text).date().isoformat()
    except (TypeError, ValueError):
        return None


def parse_entries(source: dict, body: str) -> list[dict]:
    """Entries as {id, title, link, published, labels}."""
    fmt = source["format"]
    entries = []
    if fmt == "atom":
        for entry in (e for e in ET.fromstring(body).iter() if _local(e.tag) == "entry"):
            link = next((c.get("href") for c in entry if _local(c.tag) == "link" and c.get("rel", "alternate") == "alternate"), None)
            entries.append({
                "id": (_child(entry, "id").text or "").strip(), "title": (_child(entry, "title").text or "").strip(),
                "link": link, "published": _date(getattr(_child(entry, "published"), "text", None)), "labels": [],
            })
    elif fmt == "rss":
        for item in ET.fromstring(body).iter("item"):
            labels = [c.text.strip() for c in item.findall("category") if c.get("domain") == "changelog-label" and c.text]
            entries.append({
                "id": (item.findtext("guid") or item.findtext("link") or "").strip(), "title": (item.findtext("title") or "").strip(),
                "link": (item.findtext("link") or "").strip(), "published": _date(item.findtext("pubDate")), "labels": labels,
            })
    elif fmt == "go-releases":
        for release in json.loads(body):
            match = GO_RELEASE_RE.match(release.get("version", ""))
            if release.get("stable") and match:
                major, minor = match.groups()
                entries.append({
                    "id": release["version"], "title": f"Go {major}.{minor} released",
                    "link": f"https://go.dev/doc/go{major}.{minor}", "published": None, "labels": [],
                })
    else:
        raise ValueError(f"unknown format {fmt!r}")
    return [e for e in entries if e["id"] and e["link"] and e["link"].startswith("https://")]


def wanted(source: dict, entry: dict) -> bool:
    labels = source.get("labels")
    return not labels or bool(set(labels) & set(entry["labels"]))


def current(queue: list[dict], today: dt.date) -> list[dict]:
    """The queue in order, each entry once, without entries that are too old to be news. Undated entries stay."""
    unique = {}
    for entry in queue:
        published = entry["published"]
        if not published or (today - dt.date.fromisoformat(published)).days <= MAX_AGE_DAYS:
            unique.setdefault((entry["source"], entry["id"]), entry)
    return list(unique.values())


def scan(registry: list[dict], fetcher: Fetcher, state: dict, today: dt.date) -> tuple[dict, list[str]]:
    state = json.loads(json.dumps(state or {}))
    state.setdefault("sources", {})
    state.setdefault("queue", [])
    log = []
    for source in registry:
        result = fetcher.fetch(source["url"])
        if result.outcome != "ok":
            log.append(f"{source['id']}: {result.outcome} {result.reason}")
            continue
        try:
            entries = parse_entries(source, result.text or "")
        except (ET.ParseError, json.JSONDecodeError, ValueError) as err:
            log.append(f"{source['id']}: could not parse ({err})")
            continue
        known = state["sources"].get(source["id"])
        seeding = known is None
        seen = set((known or {}).get("seen", []))
        queued = 0
        for entry in entries:
            if entry["id"] in seen:
                continue
            seen.add(entry["id"])
            recent = entry["published"] and (today - dt.date.fromisoformat(entry["published"])).days <= SEED_DAYS
            if wanted(source, entry) and (not seeding or recent):
                state["queue"].append({"source": source["id"], "domain": source["domain"], **entry})
                queued += 1
        in_feed = {e["id"] for e in entries}
        state["sources"][source["id"]] = {"seen": sorted(in_feed) + sorted(seen - in_feed)[-MAX_SEEN:]}
        log.append(f"{source['id']}: {len(entries)} entries, {queued} queued" + (" (first scan)" if seeding else ""))
    before = len(state["queue"])
    state["queue"] = current(state["queue"], today)
    if before != len(state["queue"]):
        log.append(f"removed from the queue as a duplicate or older than {MAX_AGE_DAYS} days: {before - len(state['queue'])}")
    return state, log


# ---------------------------------------------------------------------------
# triage


def readable(raw: str) -> str:
    import agent  # local import: agent imports freshness, which is heavier

    return agent.readable_text(raw)


CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}encoded"


def feed_text(body: str, entry_id: str) -> str | None:
    """The full text a feed carries for one entry (RSS content:encoded or description; Atom content or summary)."""
    root = ET.fromstring(body)
    for item in root.iter("item"):
        if (item.findtext("guid") or item.findtext("link") or "").strip() == entry_id:
            return item.findtext(CONTENT_NS) or item.findtext("description")
    for entry in (e for e in root.iter() if _local(e.tag) == "entry"):
        if (getattr(_child(entry, "id"), "text", "") or "").strip() == entry_id:
            node = _child(entry, "content") if _child(entry, "content") is not None else _child(entry, "summary")
            return getattr(node, "text", None)
    return None


def triage_prepare(state: dict, fetcher: Fetcher, root: Path, out: Path) -> dict:
    """Fetch the oldest queued entries; write entries.json and context for the triage agent.
    When the site rules (ADR 0003) refuse an entry's page, the text comes from the source's feed instead."""
    (out / "pages").mkdir(parents=True, exist_ok=True)
    batch = state.get("queue", [])[:MAX_TRIAGE]
    registry_file = root / "sources" / "registry.yaml"
    sources = {s["id"]: s for s in load_registry(registry_file)} if registry_file.exists() else {}
    feeds: dict[str, str | None] = {}
    entries = []
    for index, entry in enumerate(batch, start=1):
        result = fetcher.fetch(entry["link"])
        text, outcome = (result.text if result.outcome == "ok" else None), result.outcome
        if result.outcome == "not-fetchable" and result.reason.startswith(fetcher_module.SITE_POLICY) and entry["source"] in sources:
            if entry["source"] not in feeds:
                feed = fetcher.fetch(sources[entry["source"]]["url"])
                feeds[entry["source"]] = feed.text if feed.outcome == "ok" else None
            body = feeds[entry["source"]]
            text = feed_text(body, entry["id"]) if body else None
            outcome = "feed" if text else outcome
        text_file = None
        if text:
            path = out / "pages" / f"{index}.txt"
            path.write_text(readable(text), encoding="utf-8")
            text_file = str(path.relative_to(root))
        entries.append({"index": index, **entry, "fetch": outcome, "text_file": text_file})
    report = validate.Report()
    domains = validate.load_domains(root, report)
    items = validate.load_items(root, report)
    context = {
        "domains": {name: {"prefix": d["prefix"], "scope": d["scope"], "cap": d["cap"]} for name, d in domains.items()},
        "items": sorted(({"id": i.meta.get("id"), "domain": i.meta.get("domain"), "title": i.meta.get("title"), "status": i.meta.get("status")}
                         for i in items), key=lambda i: i["id"] or ""),
        "excluded_files": sorted(str(p.relative_to(root)) for p in (root / "practices").glob("*/excluded.md")),
    }
    (out / "entries.json").write_text(json.dumps(entries, indent=2), encoding="utf-8")
    (out / "context.json").write_text(json.dumps(context, indent=2), encoding="utf-8")
    return {"entries": entries}


def summary_errors(decisions: dict) -> list[str]:
    """Words that are ruled out in the Japanese summaries of the candidates."""
    words = japanese_terms.banned()
    return [f"entry {d['entry']}: summary_ja has a word that {japanese_terms.TERMS} rules out: {w}"
            for d in decisions["decisions"] if d["decision"] == "candidate" for w in japanese_terms.found(d["summary_ja"], words)]


def triage_finish(state: dict, entries: list[dict], decisions: dict) -> tuple[dict, list[dict]]:
    """Remove the triaged entries from the queue; return candidates joined with their entry metadata."""
    by_index = {e["index"]: e for e in entries}
    candidates = []
    for decision in decisions.get("decisions", []):
        entry = by_index.get(decision.get("entry"))
        if not entry or decision.get("decision") != "candidate":
            continue
        meta = {k: entry[k] for k in ("source", "domain", "id", "title", "link", "published")}
        candidates.append({"entry": meta, **{k: decision[k] for k in ("item_id", "kind", "title", "claim", "why", "summary_ja", "priority")}})
    done = {(e["source"], e["id"]) for e in entries}
    state = dict(state, queue=[q for q in state.get("queue", []) if (q["source"], q["id"]) not in done])
    return state, candidates


# ---------------------------------------------------------------------------
# candidate issues


def candidate_title(candidate: dict) -> str:
    return issue_title("candidate", candidate["entry"]["domain"], candidate["title"], candidate["item_id"])


def candidate_body(candidate: dict, run_url: str | None) -> str:
    entry = candidate["entry"]
    refused = ("\nThe page above is not fetched under the site rules (ADR 0003); triage read its text from the feed. "
               "Add a source the agent may fetch (for GitHub, a GitHub Docs API URL) before marking `stage:ready`.\n"
               if fetcher_module.site_refusal(entry["link"]) else "")
    return f"""{SOURCE_MARKER.format(key=source_key(entry['link']))}

Proposed by the weekly agent run from a watched source. Mark `stage:ready` to have an item written, or close this issue and add one line to `practices/{entry['domain']}/excluded.md`.

### Proposed item ID

`{candidate['item_id']}`

### Domain

{entry['domain']}

### Kind

{candidate['kind']}

### Claim

{candidate['claim']}

### Sources

- {entry['link']} ({entry['title']}; {entry['published'] or 'no date'}; watched source `{entry['source']}`)
{refused}
### Why this is not general knowledge

{candidate['why']}

Run: {run_url or 'local'}
"""


def plan_candidates(candidates: list[dict], existing_keys: set[str], limit: int = MAX_CANDIDATES) -> tuple[list[dict], list[dict]]:
    fresh = [c for c in candidates if source_key(c["entry"]["link"]) not in existing_keys]
    fresh.sort(key=lambda c: (c["priority"], c["entry"]["published"] or ""))
    return fresh[:limit], fresh[limit:]


def _gh(args: list[str], stdin: str | None = None) -> str:
    return subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, check=True).stdout


def existing_source_keys(repo: str) -> set[str]:
    out = _gh(["api", "--paginate", f"repos/{repo}/issues?state=all&labels=candidate&per_page=100", "--jq", ".[].body"])
    return set(SOURCE_MARKER_RE.findall(out))


# ---------------------------------------------------------------------------


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("scan")
    p.add_argument("--today", default=dt.date.today().isoformat())
    p = sub.add_parser("triage-prepare")
    p.add_argument("--event", default="")
    sub.add_parser("triage-check")
    sub.add_parser("triage-finish")
    p = sub.add_parser("publish-candidates")
    p.add_argument("--repo", required=True)
    p.add_argument("--triage", type=Path, required=True)
    p.add_argument("--run-url")
    args = parser.parse_args(argv)

    if args.command == "scan":
        state, log = scan(load_registry(), Fetcher(), _load(STATE), dt.date.fromisoformat(args.today))
        _save(STATE, state)
        print("\n".join(log) + f"\nqueue: {len(state['queue'])}")
        return 0
    if args.command == "triage-prepare":
        if not window.has_turn(args.event):
            TRIAGE.mkdir(parents=True, exist_ok=True)
            (TRIAGE / "entries.json").write_text("[]", encoding="utf-8")
            return 0
        result = triage_prepare(_load(STATE), Fetcher(), ROOT, TRIAGE)
        print(f"entries to triage: {len(result['entries'])}")
        return 0
    if args.command == "triage-check":
        decisions = json.loads((TRIAGE / "decisions.json").read_text(encoding="utf-8"))
        errors = summary_errors(decisions)
        (TRIAGE / "validation.txt").write_text("".join(f"- {e}\n" for e in errors), encoding="utf-8")
        print("\n".join(errors) or "valid")
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write(f"valid={'false' if errors else 'true'}\n")
        return 0
    if args.command == "triage-finish":
        entries = json.loads((TRIAGE / "entries.json").read_text(encoding="utf-8"))
        decisions = json.loads((TRIAGE / "decisions.json").read_text(encoding="utf-8"))
        state, candidates = triage_finish(_load(STATE), entries, decisions)
        _save(STATE, state)
        _save(TRIAGE_OUT / "triage.json", {"candidates": candidates, "triaged": len(entries)})
        print(f"triaged {len(entries)}, candidates {len(candidates)}, queue left {len(state['queue'])}")
        return 0
    if args.command == "publish-candidates":
        files = list(args.triage.rglob("triage.json")) if args.triage.is_dir() else []
        if not files:
            print("no triage output")
            return 0
        candidates = json.loads(files[0].read_text(encoding="utf-8"))["candidates"]
        chosen, rest = plan_candidates(candidates, existing_source_keys(args.repo))
        for candidate in chosen:
            url = _gh(["issue", "create", "-R", args.repo, "--label", "candidate", "--assignee", args.repo.split("/")[0],
                       "--title", candidate_title(candidate), "--body-file", "-"], candidate_body(candidate, args.run_url)).strip()
            _gh(["issue", "comment", url, "-R", args.repo, "--body-file", "-"], f"## 日本語の要約\n\n{japanese_terms.summary(candidate['summary_ja'])}\n")
            print(f"created {url}")
        for candidate in rest:
            print(f"over the cap, not opened: {candidate['entry']['link']}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
