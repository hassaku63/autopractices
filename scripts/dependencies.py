"""Merge Dependabot's pull requests that only move Python packages to a compatible version (ADR 0004). No LLM.

Runs on main and never checks out the pull request: it compares uv.lock on both sides through the GitHub API.
Everything else is left for the owner, with the reason in the log.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tomllib

BOT = "dependabot[bot]"
LOCK = "uv.lock"
CHECK = "check"  # the required status check (docs/repository-settings.md)


def compatible(old: str, new: str) -> bool:
    """A newer version with the same major version. Under 0.x a minor version may break, so it must be the same too."""
    a, b = (re.fullmatch(r"(\d+)\.(\d+)((?:\.\d+)*)", v) for v in (old, new))
    if not a or not b:
        return False
    numbers = [[int(n) for n in v.split(".")] for v in (old, new)]
    same = 2 if numbers[0][0] == 0 else 1
    return numbers[0][:same] == numbers[1][:same] and numbers[1] > numbers[0]


def lock_reasons(old: str, new: str) -> list[str]:
    """Why the change of uv.lock needs the owner. Empty: only compatible updates of packages that were there."""
    before, after = tomllib.loads(old), tomllib.loads(new)
    packages = [{(p["name"], json.dumps(p["source"], sort_keys=True)): p["version"] for p in lock.pop("package")} for lock in (before, after)]
    reasons = [] if before == after else ["the settings of uv.lock changed"]
    if packages[0].keys() != packages[1].keys():
        changed = sorted({name for name, _ in packages[0].keys() ^ packages[1].keys()})
        return [*reasons, f"packages were added, removed, or moved to another source: {', '.join(changed)}"]
    for key, version in packages[0].items():
        if packages[1][key] != version and not compatible(version, packages[1][key]):
            reasons.append(f"{key[0]} {version} -> {packages[1][key]} is not a patch or minor update")
    return reasons


def pull_reasons(repo: str, pull: dict, commits: list[dict], files: list[dict], checks: list[dict]) -> list[str]:
    """Why the pull request itself cannot be merged by this script."""
    reasons = []
    if (pull["head"]["repo"] or {}).get("full_name") != repo or pull["base"]["ref"] != "main" or pull["draft"]:
        reasons.append("it is a draft, comes from another repository, or does not target main")
    if not commits or any((c["author"] or {}).get("login") != BOT or not c["commit"]["verification"]["verified"] for c in commits):
        reasons.append(f"it has a commit that is not a verified commit of {BOT}")
    if [(f["filename"], f["status"]) for f in files] != [(LOCK, "modified")]:
        reasons.append(f"it changes more than {LOCK}")
    if not any(c["name"] == CHECK and c["app"]["slug"] == "github-actions" and c["conclusion"] == "success" for c in checks):
        reasons.append(f"the check `{CHECK}` has not passed")
    return reasons


def _api(path: str, *args: str) -> str:
    return subprocess.run(["gh", "api", path, *args], capture_output=True, text=True, check=True).stdout


def _lock(repo: str, ref: str) -> str:
    return _api(f"repos/{repo}/contents/{LOCK}?ref={ref}", "-H", "Accept: application/vnd.github.raw+json")


def merge(repo: str) -> list[str]:
    log = []
    for pull in json.loads(_api(f"repos/{repo}/pulls?state=open&per_page=100")):
        if pull["user"]["login"] != BOT:
            continue
        path, sha = f"repos/{repo}/pulls/{pull['number']}", pull["head"]["sha"]
        reasons = pull_reasons(repo, pull, json.loads(_api(f"{path}/commits?per_page=100")), json.loads(_api(f"{path}/files?per_page=100")),
                               json.loads(_api(f"repos/{repo}/commits/{sha}/check-runs?per_page=100"))["check_runs"])
        if not reasons:
            base = json.loads(_api(f"repos/{repo}/compare/main...{sha}"))["merge_base_commit"]["sha"]
            reasons = lock_reasons(_lock(repo, base), _lock(repo, sha))
        if not reasons:
            try:
                _api(f"{path}/merge", "-X", "PUT", "-f", "merge_method=squash", "-f", f"sha={sha}")
            except subprocess.CalledProcessError as err:
                reasons = [f"GitHub refused the merge: {err.stderr.strip()}"]
        log.append(f"#{pull['number']} {pull['title']}: " + ("left for the owner: " + "; ".join(reasons) if reasons else "merged"))
    return log or ["no open Dependabot pull request"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    print("\n".join(merge(parser.parse_args(argv).repo)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
