"""Issue titles (ADR 0014): `<label>(<area>[/<id>]): <subject>`.

`<label>` is the label the issue carries: its kind, or `observation` or `proposal` when it has no kind.
`<area>` is a domain name from practices/domains.yaml, `synthesis` for a synthesis, or, for `harness`,
a component of this repository. `<id>` names one item or synthesis.
"""

from __future__ import annotations

from pathlib import PurePosixPath


def issue_title(label: str, area: str, subject: str, item: str | None = None) -> str:
    scope = f"{area}/{item}" if item else area
    return f"{label}({scope}): {subject}"


def area_of(path: str) -> str:
    """The area of an item or synthesis file: practices/<domain>/<id>.md gives the domain, syntheses/<id>.md gives `synthesis`."""
    parts = PurePosixPath(path).parts
    if len(parts) == 3 and parts[0] == "practices":
        return parts[1]
    if len(parts) == 2 and parts[0] == "syntheses":
        return "synthesis"
    raise ValueError(f"not an item or synthesis path: {path!r}")
