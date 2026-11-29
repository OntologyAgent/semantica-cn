"""Guard 1 (plan I-7): nothing outside the allow-list changed relative to the baseline.

The comparison is between two *committed* trees (the hard-coded upstream baseline
and ``HEAD``): new files count as soon as they are committed, and a developer's
uncommitted or untracked work never turns this guard red. Re-pin the baseline in
``baseline.json`` after merging upstream and note it in the tracer.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import cast

import pytest

# tests/workbench/guard/<this file> -> guard -> workbench -> tests -> repository root
REPO_ROOT = Path(__file__).resolve().parents[3]
BASELINE_FILE = Path(__file__).resolve().parent / "baseline.json"


def load_baseline() -> dict[str, object]:
    data = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    assert (
        isinstance(data["baseline_commit"], str) and len(data["baseline_commit"]) == 40
    )
    assert (
        isinstance(data["allowlist"], list) and data["allowlist"]
    ), "an empty allow-list guards nothing"
    return data


def is_allowed(path: str, allowlist: Iterable[str]) -> bool:
    """A trailing slash in the allow-list means "everything below this directory"."""
    return any(
        path == entry or (entry.endswith("/") and path.startswith(entry))
        for entry in allowlist
    )


def violating_paths(changed: Iterable[str], allowlist: Iterable[str]) -> list[str]:
    return sorted(path for path in changed if not is_allowed(path, allowlist))


def committed_changes(baseline: str, repo_root: Path = REPO_ROOT) -> list[str]:
    """Paths that differ between ``baseline`` and ``HEAD``; renames count twice."""
    output = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", baseline, "HEAD"],
        cwd=repo_root,
        check=True,
        capture_output=True,
    ).stdout
    return sorted({part.decode("utf-8") for part in output.split(b"\0") if part})


def test_baseline_commit_is_reachable() -> None:
    baseline = str(load_baseline()["baseline_commit"])
    subprocess.run(
        ["git", "cat-file", "-e", baseline + "^{commit}"], cwd=REPO_ROOT, check=True
    )


def test_nothing_outside_the_allowlist_changed() -> None:
    data = load_baseline()
    changed = committed_changes(str(data["baseline_commit"]))
    assert (
        changed
    ), "the guard compares two commits; an empty diff means the baseline is HEAD itself"
    allowlist = cast("list[str]", data["allowlist"])
    violations = violating_paths(changed, allowlist)
    assert (
        violations == []
    ), f"upstream files changed outside the allow-list: {violations}"


def test_mutation_violations_are_reported() -> None:
    allowed = ["pyproject.toml", "semantica/workbench/", ".kittify/config.yaml"]
    sample = [
        "pyproject.toml",
        "semantica/workbench/app.py",
        "semantica/workbench/static/index.html",
        "semantica/ontology/core.py",
        "semantica/cli.py",
        "tests/test_cli_commands.py",
        ".kittify/config.yaml",
    ]
    assert violating_paths(sample, allowed) == [
        "semantica/cli.py",
        "semantica/ontology/core.py",
        "tests/test_cli_commands.py",
    ]
    assert violating_paths(["semantica/workbenchx/a.py"], allowed) == [
        "semantica/workbenchx/a.py"
    ], "prefix must match a path segment"


def test_empty_allow_list_makes_the_real_check_fail() -> None:
    """Proves the check is not vacuous: with no allow-list it must go red."""
    changed = committed_changes(str(load_baseline()["baseline_commit"]))
    violations = violating_paths(changed, [])
    assert (
        violations
    ), "the real diff produced no violations with an empty allow-list — it never fires"
    assert any(path.startswith("kitty-specs/") for path in violations), violations


@pytest.mark.parametrize(
    "path",
    [
        "semantica/workbench/app.py",
        "workbench/src/main.tsx",
        "kitty-specs/ontology-workbench-01M8K940/x.md",
    ],
)
def test_is_allowed_matches_directories_only_below_their_root(path: str) -> None:
    assert is_allowed(path, load_baseline()["allowlist"])  # type: ignore[arg-type]
