"""Guard (WP03): ``domain/`` stays pure — no repository, no database, no files.

The rules of the workbench are only trustworthy if they can be reasoned about
and tested in isolation. This guard pins that in three layers, because the
single spelling-based check of round 1 was shown to miss ordinary Python:

1. **Imports by name.** Every import in ``semantica/workbench/domain/*.py``,
   relative ones resolved against the module's own package, must be on
   ``ALLOWED_MODULES`` — an explicit list, not "any standard library", so
   ``importlib``, ``subprocess``, ``os``, ``sys`` or ``sqlite3`` cannot slip in
   as "standard library".
2. **No I/O, process or dynamic-import names.** Whatever the spelling, a call
   to a file, database, process or dynamic-import entry point is an offence,
   and so is the mere mention of ``__import__``, ``importlib``, ``ctypes``,
   ``__builtins__``, ``eval`` or ``exec``.
3. **At run time** (``tests/workbench/domain/conftest.py``): an audit hook
   records any ``open`` / ``os.*`` / ``socket.*`` / ``subprocess.*`` /
   ``sqlite3.*`` event raised from a domain frame while the domain tests run,
   and any import statement executed from a domain frame that is not on the
   allowlist. A fresh interpreter check (last test) lists what importing the
   whole package really loads.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

# tests/workbench/guard/<this file> -> guard -> workbench -> tests -> repository root
REPO_ROOT = Path(__file__).resolve().parents[3]
DOMAIN_DIR = REPO_ROOT / "semantica" / "workbench" / "domain"
DOMAIN_PACKAGE = "semantica.workbench.domain"

#: Modules a domain module may import — nothing else, by full name.
ALLOWED_MODULES = frozenset(
    {
        "__future__",
        "collections.abc",
        "dataclasses",
        "datetime",
        "enum",
        "hashlib",
        "pathlib",
        "typing",
        "yaml",
        "semantica.workbench.db.hashing",
        "semantica.workbench.db.ids",
    }
)
#: Every member of the domain package itself.
ALLOWED_PREFIXES = (DOMAIN_PACKAGE + ".",)

#: File, database, process and dynamic-import entry points — by call name,
#: whatever object they are called on. Names that are also ordinary string or
#: collection methods (``replace``, ``remove``, ``run``) are deliberately
#: absent: the import allowlist and the runtime hook cover those modules.
IO_CALLS = frozenset(
    {
        "NamedTemporaryFile",
        "TemporaryDirectory",
        "__import__",
        "check_output",
        "connect",
        "copyfile",
        "copytree",
        "cwd",
        "cursor",
        "executemany",
        "execute",
        "exists",
        "fdopen",
        "getatime",
        "getctime",
        "getmtime",
        "getsize",
        "glob",
        "home",
        "import_module",
        "is_block_device",
        "is_char_device",
        "is_dir",
        "is_fifo",
        "is_file",
        "is_mount",
        "is_socket",
        "is_symlink",
        "iterdir",
        "listdir",
        "load_module",
        "lstat",
        "mkdir",
        "mkstemp",
        "open",
        "popen",
        "Popen",
        "read_bytes",
        "read_text",
        "rename",
        "rglob",
        "rmdir",
        "samefile",
        "scandir",
        "stat",
        "system",
        "touch",
        "unlink",
        "walk",
        "write",
        "write_bytes",
        "write_text",
    }
)
#: Names that need not even be called to be an offence.
FORBIDDEN_NAMES = frozenset(
    {
        "__builtins__",
        "__import__",
        "compile",
        "ctypes",
        "eval",
        "exec",
        "importlib",
        "subprocess",
        "sys",
    }
)
#: Modules whose import alone means I/O or a database; flagged in ``io_calls`` too.
IO_MODULES = frozenset({"sqlite3", "socket"})


def imported_modules(source: str, package: str = DOMAIN_PACKAGE) -> list[str]:
    """Every module a file imports, at any level (lazy imports included), with
    relative imports resolved against ``package``."""
    modules: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                if node.module:
                    modules.append(node.module)
                continue
            parts = package.split(".")
            # ``from . import x`` (level 1) names the package itself; every
            # further leading dot goes up one package.
            prefix = ".".join(parts[: len(parts) - (node.level - 1)])
            if node.module:
                modules.append(f"{prefix}.{node.module}")
            else:
                modules += [f"{prefix}.{alias.name}" for alias in node.names]
    return modules


def allowed_module(module: str) -> bool:
    return module in ALLOWED_MODULES or module.startswith(ALLOWED_PREFIXES)


def io_calls(source: str) -> list[str]:
    """Calls of I/O entry points, imports of forbidden modules, forbidden names."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name in IO_CALLS:
                found.add(name)
        elif isinstance(node, ast.Import):
            found.update(
                alias.name
                for alias in node.names
                if alias.name.split(".")[0] in FORBIDDEN_NAMES | IO_MODULES
            )
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in FORBIDDEN_NAMES | IO_MODULES:
                found.add(node.module)
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            found.add(node.id)
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_NAMES:
            found.add(node.attr)
    return sorted(found)


def _domain_files() -> list[Path]:
    return sorted(DOMAIN_DIR.glob("*.py"))


def test_domain_imports_only_pure_helpers() -> None:
    files = _domain_files()
    assert len(files) >= 9, "the domain package should be here"
    offenders = [
        f"{path.name}: {module}"
        for path in files
        for module in imported_modules(path.read_text(encoding="utf-8"))
        if not allowed_module(module)
    ]
    assert offenders == [], offenders


def test_the_import_scan_resolves_relative_imports_and_refuses_dynamic_ones() -> None:
    """Every spelling that survived round 1 is now caught by name."""
    lazy = {
        "def f():\n    from ..repositories.identities import IdentityRepository\n": (
            "semantica.workbench.repositories.identities"
        ),
        "def f():\n    from ..db.connection import immediate\n": (
            "semantica.workbench.db.connection"
        ),
        "def f():\n    from .. import auth\n": "semantica.workbench.auth",
        "def f():\n    from ...workbench.app import ApiError\n": (
            "semantica.workbench.app"
        ),
    }
    for source, resolved in lazy.items():
        assert resolved in imported_modules(source), source
        assert not allowed_module(resolved), resolved
    # The allowed relative spelling resolves into the package and passes.
    allowed = "def f():\n    from . import models\n    from .models import Role\n"
    assert imported_modules(allowed) == [
        "semantica.workbench.domain.models",
        "semantica.workbench.domain.models",
    ]
    assert all(allowed_module(m) for m in imported_modules(allowed))

    dynamic = (
        "import importlib\n"
        "importlib.import_module('semantica.workbench.repositories.identities')\n",
        "def f():\n    return __import__('sqlite3').connect(':memory:')\n",
        "import sys\nx = sys.modules['semantica.workbench.repositories.identities']\n",
        "import os\nopen_ = getattr(__builtins__, 'open')\n",
        "import subprocess\nsubprocess.run(['ls'], capture_output=True)\n",
        "import ctypes\nctypes.CDLL(None)\n",
    )
    for source in dynamic:
        unlisted = [m for m in imported_modules(source) if not allowed_module(m)]
        assert unlisted or "__import__" in source, source
        assert io_calls(source), source


def test_domain_modules_never_touch_files_or_databases() -> None:
    offenders = [
        f"{path.name}: {name}"
        for path in _domain_files()
        for name in io_calls(path.read_text(encoding="utf-8"))
    ]
    assert offenders == [], offenders


def test_the_call_scan_sees_the_atomic_write_idiom_and_every_file_helper() -> None:
    """The repository's own write idiom, and every helper the reviewer used,
    are offences regardless of the function's name; docstrings are not calls."""
    persist = (
        "import tempfile, os, shutil, io\n"
        "def persist(raw, dest):\n"
        "    fd, tmp = tempfile.mkstemp(dir=dest.parent)\n"
        "    os.write(fd, raw)\n"
        "    os.replace(tmp, dest)\n"
        "    shutil.copyfile(dest, dest)\n"
        "    io.FileIO(dest, 'r').read()\n"
        "    dest.mkdir(parents=True)\n"
        "    dest.touch()\n"
        "    os.remove(dest)\n"
    )
    assert {"mkstemp", "write", "copyfile", "mkdir", "touch"} <= set(io_calls(persist))
    assert {m for m in imported_modules(persist) if not allowed_module(m)} == {
        "tempfile",
        "os",
        "shutil",
        "io",
    }
    probe = (
        '"""read_text in a docstring is fine"""\nimport sqlite3\n'
        "def f(p):\n    return p.read_text()\nopen('x')\n"
    )
    assert io_calls(probe) == ["open", "read_text", "sqlite3"]
    clean = (
        "def f(text):\n    return text.replace('a', 'b')\n"
        "items = {1}\nitems.remove(1)\n"
    )
    assert io_calls(clean) == [] and imported_modules(clean) == []


def test_metadata_and_directory_probes_are_call_offences() -> None:
    """The reviewer's R2-1 probe: existence checks, stat, directory listings —
    they raise no runtime audit event in CPython 3.13 (only scandir/listdir
    do), so the static call scan is their only layer. The reviewer probe must
    be refused name by name; a plain `policy.resolve(...)` is not I/O and
    stays allowed."""
    probe = (
        "import pathlib, os\n"
        "def _probe_meta(p):\n"
        "    q = pathlib.Path(p)\n"
        "    q.exists(); q.stat(); q.is_dir(); q.is_file(); q.is_symlink()\n"
        "    list(q.iterdir()); list(q.glob('*')); list(q.rglob('*'))\n"
        "    os.listdir(p); os.scandir(p); os.lstat(p); os.getsize(p); os.walk(p)\n"
        "    pathlib.Path.cwd(); pathlib.Path.home()\n"
    )
    found = set(io_calls(probe))
    assert {
        "exists",
        "stat",
        "is_dir",
        "is_file",
        "is_symlink",
        "iterdir",
        "glob",
        "rglob",
        "listdir",
        "scandir",
        "lstat",
        "getsize",
        "walk",
        "cwd",
        "home",
    } <= found, found
    # and the domain source itself is clean of them (guards against drift)
    for path in _domain_files():
        assert io_calls(path.read_text(encoding="utf-8")) == [], path.name


def test_importing_the_whole_package_loads_nothing_outside_the_allowlist() -> None:
    """A fresh interpreter imports every domain module; what it then holds under
    ``semantica.*`` must be the domain package and the two pure helpers only."""
    modules = ",".join(
        f"semantica.workbench.domain.{name}"
        for name in (
            "delegation",
            "display_state",
            "models",
            "pipeline",
            "proposal_state",
            "recovery",
            "risk_policy",
            "roles",
            "run_state",
        )
    )
    script = (
        "import sys\n"
        f"for name in {modules!r}.split(','):\n"
        "    __import__(name)\n"
        "loaded = sorted(n for n in sys.modules if n.startswith('semantica.'))\n"
        "print('\\n'.join(loaded))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={"PYTHONPATH": str(REPO_ROOT), "PATH": "/usr/bin:/bin"},
        check=True,
    )
    loaded = [line for line in result.stdout.splitlines() if line.strip()]
    # the two packages and the nine modules (the package's __init__ is the package)
    assert "semantica.workbench.domain" in loaded and len(loaded) >= 11, loaded
    packages = {"semantica.workbench", "semantica.workbench.domain"}
    outside = [
        name for name in loaded if name not in packages and not allowed_module(name)
    ]
    assert outside == [], outside
