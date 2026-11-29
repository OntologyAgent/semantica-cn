"""Guard (WP03): ``domain/`` stays pure — no repository, no database, no files.

The rules of the workbench are only trustworthy if they can be reasoned about
and tested in isolation: a module under ``semantica/workbench/domain/`` may
import the standard library, ``pyyaml`` and the pure helpers of the workbench
(``domain.*``, ``db.ids``, ``db.hashing``), nothing else. Lazy
(function-level) imports count too, and so do file or database calls.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

# tests/workbench/guard/<this file> -> guard -> workbench -> tests -> repository root
REPO_ROOT = Path(__file__).resolve().parents[3]
DOMAIN_DIR = REPO_ROOT / "semantica" / "workbench" / "domain"
ALLOWED = (
    "semantica.workbench.domain.",
    "semantica.workbench.db.ids",
    "semantica.workbench.db.hashing",
)
ALLOWED_ROOTS = ("yaml",)
FILE_CALLS = {"read_text", "read_bytes", "write_text", "write_bytes", "open"}
IO_MODULES = {"sqlite3", "socket"}


def imported_modules(source: str) -> list[str]:
    """Every absolute module a file imports, at any level (lazy imports included)."""
    modules: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.append(node.module)
    return modules


def file_or_database_calls(source: str) -> list[str]:
    """Calls that read or write a file, and imports of sqlite3/socket."""
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name in FILE_CALLS:
                found.append(name)
        elif isinstance(node, ast.Import):
            found += [
                alias.name
                for alias in node.names
                if alias.name.split(".")[0] in IO_MODULES
            ]
        elif (
            isinstance(node, ast.ImportFrom)
            and node.module
            and node.module.split(".")[0] in IO_MODULES
        ):
            found.append(node.module)
    return found


def test_domain_imports_only_pure_helpers() -> None:
    files = sorted(DOMAIN_DIR.glob("*.py"))
    assert len(files) >= 9, "the domain package should be here"
    offenders: list[str] = []
    for path in files:
        for module in imported_modules(path.read_text(encoding="utf-8")):
            root = module.split(".")[0]
            allowed = (
                module.startswith(ALLOWED)
                or root in ALLOWED_ROOTS
                or root in sys.stdlib_module_names
            )
            if not allowed:
                offenders.append(f"{path.name}: {module}")
    assert offenders == [], offenders
    # The scan sees lazy imports too.
    assert "semantica.workbench.repositories.projects" in imported_modules(
        "def f():\n    from semantica.workbench.repositories.projects import Project\n"
    )


def test_domain_modules_never_touch_files_or_databases() -> None:
    offenders = [
        f"{path.name}: {call}"
        for path in sorted(DOMAIN_DIR.glob("*.py"))
        for call in file_or_database_calls(path.read_text(encoding="utf-8"))
    ]
    assert offenders == [], offenders
    # The scan sees real calls, not words in docstrings.
    probe = (
        '"""read_text in a docstring is fine"""\nimport sqlite3\n'
        "def f(p):\n    return p.read_text()\nopen('x')\n"
    )
    assert sorted(file_or_database_calls(probe)) == ["open", "read_text", "sqlite3"]
