"""Issue titles (ADR 0014): `<kind>(<area>[/<id>]): <subject>`.

`<kind>` is the kind label the issue carries. An issue with no kind has no prefix; the stage is a label and never in a title.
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
