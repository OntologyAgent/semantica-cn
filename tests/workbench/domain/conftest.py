"""Runtime half of the domain-purity guard.

The static half and the rules live in ``tests/workbench/guard/test_domain_purity.py``.

A ``sys.addaudithook`` hook records, for the duration of each test under this
directory, every file / directory / socket / subprocess / SQLite event raised
from a frame of ``semantica.workbench.domain.*`` and every import statement
executed from such a frame whose module is not on the allowlist. This does
not depend on spelling: ``getattr(builtins, 'open')``, ``importlib``,
``__import__`` and ``os.open`` all raise the same events as the plain calls.

The hook cannot be uninstalled, so it is installed once per process and
records at all times; only tests under ``tests/workbench/domain/`` assert on
the records, and only on those made during their own run. CPython raises the
``import`` event only for a module's first load in the process, so for imports
the static allowlist in the guard remains the primary check and this hook is
the backstop; the I/O events have no such gap.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from types import FrameType

import pytest

DOMAIN_PACKAGE = "semantica.workbench.domain"
#: Modules a domain frame may import at run time (mirrors the static allowlist).
ALLOWED_IMPORTS = frozenset(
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
#: Events that mean a file, a process, the network or a database was touched.
IO_EVENTS = frozenset(
    {
        "open",
        "os.remove",
        "os.rename",
        "os.rmdir",
        "os.mkdir",
        "os.chmod",
        "os.chown",
        "os.link",
        "os.symlink",
        "os.truncate",
        "os.system",
        "os.exec",
        "os.fork",
        "os.spawn",
        "os.posix_spawn",
        "subprocess.Popen",
        "socket.__new__",
        "socket.connect",
        "socket.bind",
        "sqlite3.connect",
        "ctypes.dlopen",
        "ctypes.dlsym",
    }
)
#: Frame modules an event passes through before the code that caused it.
_INTERNAL_ROOTS = frozenset(
    {
        "_frozen_importlib",
        "_io",
        "codecs",
        "collections",
        "encodings",
        "genericpath",
        "importlib",
        "io",
        "ntpath",
        "os",
        "posixpath",
        "zipimport",
    }
)

_records: list[tuple[str, str]] = []
_installed = False


def _interesting_module(frame: FrameType | None) -> str:
    """The module of the first frame up the stack that is neither this file,
    the hook, nor machinery an event passes through."""
    while frame is not None:
        name = frame.f_globals.get("__name__", "")
        if (
            name
            and name != __name__
            and name.split(".")[0] not in _INTERNAL_ROOTS
            and not name.startswith("importlib.")
        ):
            return name
        frame = frame.f_back
    return ""


def _in_domain() -> bool:
    # _in_domain <- _audit <- (machinery) <- the code that caused the event
    return _interesting_module(sys._getframe(2)).startswith(DOMAIN_PACKAGE)


def _audit(event: str, args: tuple[object, ...]) -> None:
    if event == "import":
        if _in_domain():
            name = str(args[0]) if args else ""
            if name not in ALLOWED_IMPORTS and not name.startswith(
                DOMAIN_PACKAGE + "."
            ):
                _records.append((event, name))
    elif event in IO_EVENTS and _in_domain():
        _records.append((event, str(args[0]) if args else ""))


@pytest.fixture(scope="session", autouse=True)
def _install_audit_hook() -> Iterator[None]:
    global _installed
    if not _installed:
        sys.addaudithook(_audit)
        _installed = True
    yield


@pytest.fixture(autouse=True)
def _domain_tests_touch_nothing(request: pytest.FixtureRequest) -> Iterator[None]:
    start = len(_records)
    yield
    if request.node.get_closest_marker("purity_probe"):
        return  # the self-checks record on purpose
    mine = _records[start:]
    assert (
        mine == []
    ), f"domain code touched files, processes, the network or a database: {mine}"


def record_count() -> int:
    return len(_records)


def records_since(start: int) -> list[tuple[str, str]]:
    return _records[start:]
