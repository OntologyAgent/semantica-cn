"""Guard 2 (plan I-8): ``semantica.*`` internals are imported only under ``kernel/``.

The workbench is an adapter around the kernel: every import of a Semantica
internal module must live in ``semantica/workbench/kernel/`` so that upstream
changes have exactly one place to land. Lazy (function-level) imports and
``importlib.import_module("semantica.…")`` count too.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

WORKBENCH_PACKAGE = "semantica.workbench"
KERNEL_DIR_NAME = "kernel"
# tests/workbench/guard/<this file> -> guard -> workbench -> tests -> repository root
REPO_ROOT = Path(__file__).resolve().parents[3]
WORKBENCH_ROOT = REPO_ROOT / "semantica" / "workbench"
assert (
    WORKBENCH_ROOT / "app.py"
).is_file(), f"workbench package not found at {WORKBENCH_ROOT}"


def is_internal(module: str) -> bool:
    """True for ``semantica`` itself and every subpackage except the workbench's own."""
    return module == "semantica" or (
        module.startswith("semantica.")
        and module != WORKBENCH_PACKAGE
        and not module.startswith(WORKBENCH_PACKAGE + ".")
    )


def _is_internal_literal(text: str) -> bool:
    return text == "semantica" or (
        text.startswith("semantica.") and not text.startswith(WORKBENCH_PACKAGE)
    )


def forbidden_imports(
    source: str, *, in_kernel: bool, package: str = WORKBENCH_PACKAGE
) -> list[tuple[int, str]]:
    """Return ``(line, what)`` for every import of a Semantica internal module."""
    if in_kernel:
        return []
    found: list[tuple[int, str]] = []
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if is_internal(alias.name):
                    found.append((node.lineno, f"import {alias.name}"))
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                # Resolve the relative import against the file's package: one dot is
                # the current package, so ``level`` dots drop ``level - 1`` parts.
                parts = package.split(".")
                base = ".".join(parts[: len(parts) - (node.level - 1)])
                target = f"{base}.{module}" if module else base
                if module and is_internal(target):
                    found.append(
                        (node.lineno, f"from {'.' * node.level}{module} import …")
                    )
                elif (
                    base == "semantica"
                ):  # ``from ... import ontology`` imports semantica.ontology
                    found.extend(
                        (node.lineno, f"from {'.' * node.level} import {a.name}")
                        for a in node.names
                        if a.name != "workbench"
                    )
            elif module == "semantica":
                found.extend(
                    (node.lineno, f"from semantica import {a.name}")
                    for a in node.names
                    if a.name != "workbench"
                )
            elif is_internal(module):
                found.append((node.lineno, f"from {module} import …"))
        elif isinstance(node, ast.Call):
            func = node.func
            name = (
                func.attr
                if isinstance(func, ast.Attribute)
                else getattr(func, "id", "")
            )
            if name not in {"import_module", "__import__"} or not node.args:
                continue
            arg = node.args[0]
            if (
                isinstance(arg, ast.Constant)
                and isinstance(arg.value, str)
                and _is_internal_literal(arg.value)
            ):
                found.append((node.lineno, f'{name}("{arg.value}")'))
            elif (
                isinstance(arg, ast.JoinedStr)
                and arg.values
                and isinstance(arg.values[0], ast.Constant)
            ):
                first = arg.values[0].value
                if isinstance(first, str) and _is_internal_literal(first):
                    found.append((node.lineno, f'{name}(f"{first}…")'))
    return sorted(found)


def layering_violations(root: Path = WORKBENCH_ROOT) -> list[tuple[str, int, str]]:
    """Check every module under ``root``; allowed only inside ``kernel/``.

    Raises if nothing was scanned: an empty scan must never look like a pass.
    """
    violations: list[tuple[str, int, str]] = []
    scanned = 0
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        scanned += 1
        relative = path.relative_to(root)
        in_kernel = relative.parts[:1] == (KERNEL_DIR_NAME,)
        package = ".".join([WORKBENCH_PACKAGE, *relative.parts[:-1]])
        for line, what in forbidden_imports(
            path.read_text(encoding="utf-8"), in_kernel=in_kernel, package=package
        ):
            violations.append((relative.as_posix(), line, what))
    assert (
        scanned > 0
    ), f"no Python modules found under {root}: the guard would be vacuous"
    return violations


def _python_files(root: Path) -> Iterator[Path]:
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" not in path.parts:
            yield path


def test_real_tree_imports_kernel_internals_only_under_kernel() -> None:
    violations = layering_violations()
    assert violations == [], f"semantica.* imported outside kernel/: {violations}"


def test_forbidden_imports_flags_static_lazy_dynamic_and_relative_forms() -> None:
    samples = {
        "import semantica.ontology": "import semantica.ontology",
        "from semantica.ontology import OWLExporter": (
            "from semantica.ontology import …"
        ),
        "from semantica import ontology": "from semantica import ontology",
        "def f():\n    import semantica.kg": "import semantica.kg",
        "import importlib\nm = importlib.import_module('semantica.kg.builder')": (
            'import_module("semantica.kg.builder")'
        ),
        "m = __import__('semantica.ontology')": '__import__("semantica.ontology")',
        "import importlib\nm = importlib.import_module(f'semantica.{name}')": (
            'import_module(f"semantica.…")'
        ),
        "from ...ontology import x": "from ...ontology import …",
        "from ... import ontology": "from ... import ontology",
    }
    for source, expected in samples.items():
        ((line, what),) = forbidden_imports(
            source, in_kernel=False, package="semantica.workbench.routes"
        )
        assert what == expected, source


def test_forbidden_imports_allows_the_workbench_itself_and_third_party() -> None:
    allowed = [
        "import rdflib, yaml, click",
        "from semantica.workbench.settings import Settings",
        "from semantica.workbench import settings",
        "from semantica import workbench",
        "from ..settings import Settings",
        "from .. import settings",
        "from . import meta",
        "import importlib\n"
        "m = importlib.import_module('semantica.workbench.routes.meta')",
        "import importlib\nm = importlib.import_module(name)",
    ]
    for source in allowed:
        assert (
            forbidden_imports(
                source, in_kernel=False, package="semantica.workbench.routes"
            )
            == []
        ), source


def test_kernel_directory_is_the_single_place_allowed(tmp_path: Path) -> None:
    (tmp_path / "kernel").mkdir()
    (tmp_path / "kernel" / "adapter.py").write_text(
        "import semantica.ontology\n", encoding="utf-8"
    )
    (tmp_path / "app.py").write_text(
        "from semantica.ontology import OWLExporter\n", encoding="utf-8"
    )
    assert forbidden_imports("import semantica.ontology", in_kernel=True) == []
    assert layering_violations(tmp_path) == [
        ("app.py", 1, "from semantica.ontology import …")
    ]
