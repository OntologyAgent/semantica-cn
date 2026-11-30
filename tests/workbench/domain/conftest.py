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
the backstop. Coverage note (review round 2, R2-1): CPython raises audit
events for content I/O, directory listings (``os.scandir`` / ``os.listdir``),
processes, sockets, SQLite and ctypes — but NOT for metadata probes
(``Path.exists`` / ``Path.stat`` / ``is_dir`` raise nothing), so those are
pinned by the guard's static call scan instead; the docstring here claims
exactly what this hook sees.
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
        "os.listdir",
        "os.scandir",
        "socket.__new__",
        "socket.connect",
        "socket.bind",
        "sqlite3.connect",
        "ctypes.dlopen",
        "ctypes.dlsym",
    }
)
#: Frame modules an event passes through before the code that caused it. The
#: machinery of the modules an offence would go through (pathlib's iterator
#: frames for ``os.scandir``, subprocess/socket/sqlite3/ctypes internals) is
#: skipped so the walk reaches the *caller* — the domain frame, or the test.
_INTERNAL_ROOTS = frozenset(
    {
        "_frozen_importlib",
        "_io",
        "codecs",
        "collections",
        "contextlib",
        "ctypes",
        "encodings",
        "fnmatch",
        "genericpath",
        "glob",
        "importlib",
        "io",
        "ntpath",
        "os",
        "pathlib",
        "posixpath",
        "shutil",
        "socket",
        "sqlite3",
        "stat",
        "subprocess",
        "tempfile",
        "zipimport",
    }
)

_records: list[tuple[str, str]] = []
_installed = False


def _first_interesting(frame: FrameType | None) -> FrameType | None:
    """The first frame up the stack that is neither this file, the hook, nor
    machinery an event passes through (``_INTERNAL_ROOTS``)."""
    while frame is not None:
        name = frame.f_globals.get("__name__", "")
        if (
            name
            and name != __name__
            and name.split(".")[0] not in _INTERNAL_ROOTS
            and not name.startswith("importlib.")
        ):
            return frame
        frame = frame.f_back
    return None


def _in_domain() -> bool:
    """Whether the event was caused by domain code: any interesting frame on
    the stack belongs to the domain package. Whole-stack, because the
    triggering frame is not always the caller — ``Path.iterdir`` raises
    ``os.scandir`` from pathlib's generator frame. There is no false positive
    to fear from deeper stacks: a domain frame can only be on the stack while
    domain code is executing, and executing domain code must not touch the
    file system — wherever the I/O then happens is exactly the offence."""
    frame = _first_interesting(sys._getframe(2))
    while frame is not None:
        name = frame.f_globals.get("__name__", "")
        if name.startswith(DOMAIN_PACKAGE):
            return True
        frame = _first_interesting(frame.f_back)
    return False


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
