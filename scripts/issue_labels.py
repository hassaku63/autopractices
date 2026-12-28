"""Label an issue from its title prefix when it was opened without a label (ADR 0014, #684).

GitHub drops labels from a user without push access, so an issue opened by an outside agent or by a tool without
that right arrives unlabeled. The title is the part that arrives intact. This is a fallback, not a check:
it never changes a title, never removes a label, and never touches an issue that is already placed.

Run by .github/workflows/label-issues.yml with REPO, NUMBER, TITLE, and LABELS (a JSON list) in the environment.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable

KINDS = ("candidate", "drift", "stale", "content-fix", "translation", "harness", "rights")
# An issue that carries one of these, or a stage label, is already placed; leave it alone.
PLACED = frozenset(KINDS)
STAGE = "stage:"  # the namespace of the stage labels, which never appear in a title
# Title prefix (a kind) -> labels. Only `stage:observation` and the kind labels can come from a title. `stage:proposal`, `stage:ready`,
# `needs-decision`, and `priority:high` are set by people with write access: the weekly agent run works `stage:ready` issues.
FROM_PREFIX = {
    "candidate": ["candidate"],
    "drift": ["drift"],
    "stale": ["stale"],
    "content-fix": ["stage:observation", "content-fix"],
    "translation": ["translation"],
    "harness": ["harness"],
    "rights": ["rights"],
}
FALLBACK = ["stage:observation"]  # no kind in the title: the first stage of the flow in AGENTS.md; the owner promotes it from there
PREFIX = re.compile(r"\s*([A-Za-z][A-Za-z-]*)\s*[(:]")


def prefix_of(title: str) -> str | None:
    """The text before the first `(` or `:`, in lower case, when it is one word; otherwise None."""
    match = PREFIX.match(title)
    return match.group(1).lower() if match else None


def labels_for(title: str, existing: list[str]) -> list[str]:
    if PLACED & set(existing) or any(label.startswith(STAGE) for label in existing):
        return []
    return list(FROM_PREFIX.get(prefix_of(title) or "", FALLBACK))


def run(env: dict[str, str], gh: Callable[[list[str]], subprocess.CompletedProcess]) -> tuple[int, str]:
    """Label the issue; return the exit code and the one summary line. A failure is a warning, not a failed run."""
    number = env["NUMBER"]
    add = labels_for(env.get("TITLE", ""), json.loads(env.get("LABELS") or "[]"))
    if not add:
        return 0, f"#{number}: already placed, nothing changed."
    args = ["issue", "edit", number, "--repo", env["REPO"]]
    for label in add:
        args += ["--add-label", label]
    result = gh(args)
    if result.returncode != 0:
        print(f"::warning::could not label #{number}: {result.stderr.strip()[:200]}")
        return 0, f"#{number}: could not add {', '.join(add)}."
    return 0, f"#{number}: added {', '.join(add)}."


def main() -> int:
    code, line = run(dict(os.environ), lambda args: subprocess.run(["gh", *args], capture_output=True, text=True))
    print(line)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
