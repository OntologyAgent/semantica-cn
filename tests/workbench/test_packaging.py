"""Packaging (WP01 T003): data files travel from source tree → sdist → wheel.

The release pipeline builds a wheel from the sdist, so a file that is missing
from either step never reaches an installed workbench. The check builds real
artifacts from a temporary copy of the project (with representative workbench
data files planted) and asserts every one of them is present. A mutation run
with the manifest line removed must report the files as missing — otherwise
the assertion would be vacuous.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import tarfile
import zipfile
from collections.abc import Callable
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UV_TOOL_FILE = REPO_ROOT / ".github" / "requirements" / "uv-tool.txt"
MANIFEST_LINE = "recursive-include semantica/workbench "

#: Representative data files of later work packages (WP02 migrations, WP03 policy,
#: WP05/WP11 catalog, WP04 static build) plus the code itself.
PLANTED = {
    "semantica/workbench/static/index.html": "<!doctype html><title>wb</title>",
    "semantica/workbench/static/assets/app.js": "console.log('wb')",
    "semantica/workbench/a2ui/catalog.json": '{"catalogId": "https://x/v1"}',
    "semantica/workbench/a2ui/cards/ProjectCard.json": '{"id": "ProjectCard"}',
    "semantica/workbench/policy/risk_policy.default.yaml": "defaults: {}\n",
    "semantica/workbench/policy/stage_maps/demo.yaml": "stages: []\n",
    "semantica/workbench/db/migrations/001_init.sql": "CREATE TABLE t (id TEXT);\n",
}
EXPECTED_CODE = (
    "semantica/workbench/__init__.py",
    "semantica/workbench/cli.py",
    "semantica/workbench/app.py",
)


def missing_packaged_files(names: set[str], strip_prefix: str = "") -> list[str]:
    """Expected files that are absent from ``names`` (optionally after a prefix)."""
    stripped = {
        (
            name[len(strip_prefix) :]
            if strip_prefix and name.startswith(strip_prefix)
            else name
        )
        for name in names
    }
    expected = set(PLANTED) | set(EXPECTED_CODE)
    return sorted(expected - stripped)


def _pinned_uv() -> str:
    for line in UV_TOOL_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("uv=="):
            return line.split()[0]
    return "uv"


def _builder() -> Callable[[Path, str, Path], None]:
    """Return ``build(project_dir, kind, out_dir)`` for the available tool."""
    if importlib.util.find_spec("build") is not None:
        command = [shutil.which("python") or "python", "-m", "build"]
    else:
        uv = shutil.which("uv")
        command = [uv] if uv else ["uvx", "--from", _pinned_uv(), "uv"]
        command += ["build"]
    command = [uv] if uv else ["uvx", "--from", _pinned_uv(), "uv"]
    command += ["build"]

    def build(src: Path, kind: str, out: Path) -> None:
        flag = (
            "--outdir" if "-m" in command else "--out-dir"
        )  # python -m build vs uv build
        result = subprocess.run(
            [*command, kind, flag, str(out)],
            cwd=src,
            capture_output=True,
            text=True,
            timeout=600,
        )
        assert (
            result.returncode == 0
        ), f"{' '.join(map(str, command))} {kind} failed:\n{result.stderr[-2000:]}"

    return build


PACKAGE_DATA_PREFIX = '"semantica.workbench" = ['


def _project_copy(root: Path, *, with_manifest_line: bool = True) -> Path:
    project = root / "proj"
    project.mkdir()
    for name in ("pyproject.toml", "README.md", "LICENSE"):
        shutil.copy2(REPO_ROOT / name, project / name)
    if not with_manifest_line:
        pyproject = project / "pyproject.toml"
        pyproject.write_text(
            "".join(
                line
                for line in pyproject.read_text(encoding="utf-8").splitlines(
                    keepends=True
                )
                if not line.startswith(PACKAGE_DATA_PREFIX)
            ),
            encoding="utf-8",
        )
    manifest = (
        (REPO_ROOT / "MANIFEST.in")
        .read_text(encoding="utf-8")
        .splitlines(keepends=True)
    )
    if not with_manifest_line:
        manifest = [line for line in manifest if not line.startswith(MANIFEST_LINE)]
    (project / "MANIFEST.in").write_text("".join(manifest), encoding="utf-8")
    shutil.copytree(
        REPO_ROOT / "semantica",
        project / "semantica",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".gitignore"),
    )
    for relpath, content in PLANTED.items():
        target = project / relpath
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return project


def _only(out_dir: Path, suffix: str) -> Path:
    artifacts = [p for p in out_dir.iterdir() if p.name.endswith(suffix)]
    assert (
        len(artifacts) == 1
    ), f"expected exactly one {suffix} in {out_dir}: {artifacts}"
    return artifacts[0]


def _sdist_names(sdist: Path) -> set[str]:
    with tarfile.open(sdist) as archive:
        return set(archive.getnames())


def _wheel_names(wheel: Path) -> set[str]:
    with zipfile.ZipFile(wheel) as archive:
        return set(archive.namelist())


def _entry_points(names: set[str]) -> str:
    found = [name for name in names if name.endswith(".dist-info/entry_points.txt")]
    assert len(found) == 1, found
    return found[0]


def test_sdist_to_wheel_carries_every_workbench_file(tmp_path: Path) -> None:
    build = _builder()
    project = _project_copy(tmp_path)
    sdist_dir, wheel_dir = tmp_path / "dist-sdist", tmp_path / "dist-wheel"
    build(project, "--sdist", sdist_dir)
    sdist = _only(sdist_dir, ".tar.gz")
    assert (
        missing_packaged_files(_sdist_names(sdist), strip_prefix=f"{sdist.name[:-7]}/")
        == []
    )

    unpacked = tmp_path / "unpacked"
    with tarfile.open(sdist) as archive:
        archive.extractall(unpacked, filter="data")
    build(unpacked / sdist.name[:-7], "--wheel", wheel_dir)
    wheel = _only(wheel_dir, ".whl")
    names = _wheel_names(wheel)
    assert (
        missing_packaged_files(names) == []
    ), "a file missing from the wheel never reaches users"
    entry_points = _entry_points(names)
    with zipfile.ZipFile(wheel) as archive:
        assert "semantica-workbench = semantica.workbench.cli:main" in archive.read(
            entry_points
        ).decode("utf-8")


def _build_sdist_and_wheel(
    tmp_path: Path, project: Path
) -> tuple[list[str], list[str]]:
    build = _builder()
    sdist_dir, wheel_dir = tmp_path / "dist-sdist", tmp_path / "dist-wheel"
    build(project, "--sdist", sdist_dir)
    sdist = _only(sdist_dir, ".tar.gz")
    in_sdist = missing_packaged_files(
        _sdist_names(sdist), strip_prefix=f"{sdist.name[:-7]}/"
    )
    unpacked = tmp_path / "unpacked"
    with tarfile.open(sdist) as archive:
        archive.extractall(unpacked, filter="data")
    build(unpacked / sdist.name[:-7], "--wheel", wheel_dir)
    return in_sdist, missing_packaged_files(_wheel_names(_only(wheel_dir, ".whl")))


def test_dropping_the_packaging_declarations_makes_the_same_assertion_fail(
    tmp_path: Path,
) -> None:
    """Mutation: dropping the manifest and package-data lines loses the files."""
    _, in_wheel = _build_sdist_and_wheel(
        tmp_path, _project_copy(tmp_path, with_manifest_line=False)
    )
    assert "semantica/workbench/static/index.html" in in_wheel
    assert "semantica/workbench/db/migrations/001_init.sql" in in_wheel
    assert all(
        path not in in_wheel for path in EXPECTED_CODE
    ), "Python modules ship regardless"


def test_manifest_and_package_data_declare_the_workbench() -> None:
    manifest = (REPO_ROOT / "MANIFEST.in").read_text(encoding="utf-8")
    assert (
        sum(1 for line in manifest.splitlines() if line.startswith(MANIFEST_LINE)) == 1
    ), "exactly one line"
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"semantica.workbench" = [' in pyproject
    assert 'semantica-workbench = "semantica.workbench.cli:main"' in pyproject
    ignore = (
        (REPO_ROOT / "semantica" / "workbench" / ".gitignore")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    assert "static/" in ignore, "the frontend build output must not be committed"


def test_lock_file_declares_the_workbench_extra() -> None:
    lock = (REPO_ROOT / "uv.lock").read_text(encoding="utf-8")
    root_package = next(
        block
        for block in lock.split("[[package]]")
        if block.startswith('\nname = "semantica-cn"')
    )
    assert '\nworkbench = [\n    { name = "fastapi" },' in root_package
    assert "extra == 'workbench'" in root_package
