"""SQLite connections with explicit ``BEGIN IMMEDIATE`` transactions.

SQLite opens a transaction implicitly at the first write and lets reads run
outside it, which is exactly how "check, then write" races happen. Here every
connection is opened with ``isolation_level=None`` (no implicit transactions),
write statements are refused unless an immediate transaction is open, and all
guarded work goes through :func:`immediate` or :func:`write_tx`.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:  # The web stack is an optional extra; keep this module importable without it.
    from starlette.requests import Request
except (
    ModuleNotFoundError
):  # pragma: no cover - dependency injection needs the web stack

    class Request:  # type: ignore[no-redef]
        """Placeholder so that the module still imports without the web stack."""


BUSY_TIMEOUT_MS = 5000
_WRITE_PREFIXES = ("INSERT", "UPDATE", "DELETE", "REPLACE")
DB_FILENAME = "workspace.db"


class WriteOutsideTransaction(RuntimeError):
    """A write statement ran without an explicit immediate transaction."""


class Connection(sqlite3.Connection):
    """``sqlite3.Connection`` that refuses writes outside an immediate transaction."""

    in_transaction: bool

    @staticmethod
    def _is_write(sql: str) -> bool:
        return sql.lstrip().upper().startswith(_WRITE_PREFIXES)

    def execute(self, sql: str, /, parameters: Any = ()) -> sqlite3.Cursor:
        """Execute one statement; writes require ``in_transaction``.

        Raises:
            WriteOutsideTransaction: On a write outside a transaction.
        """
        if self._is_write(sql) and not self.in_transaction:
            raise WriteOutsideTransaction("write outside an immediate transaction")
        return super().execute(sql, parameters)

    def executemany(self, sql: str, /, seq: Any) -> sqlite3.Cursor:
        """Like :meth:`execute` for many parameter sets."""
        if self._is_write(sql) and not self.in_transaction:
            raise WriteOutsideTransaction("write outside an immediate transaction")
        return super().executemany(sql, seq)

    def executescript(self, sql_script: str, /) -> sqlite3.Cursor:
        """Always refused: it would commit a pending transaction first."""
        raise WriteOutsideTransaction(
            "executescript is not allowed; run statements one by one in immediate()"
        )


def connect(db_path: str | Path) -> Connection:
    """Open a connection in WAL mode, foreign keys on, no implicit transactions."""
    # check_same_thread=False: the web layer hands a connection from a dependency
    # to a handler that may run on another thread-pool thread. A connection is
    # still owned by one logical unit of work at a time — never shared concurrently.
    conn = sqlite3.connect(
        db_path,
        isolation_level=None,
        factory=Connection,
        timeout=BUSY_TIMEOUT_MS / 1000,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
    return conn


class NestedTransaction(RuntimeError):
    """``immediate()`` was entered while a transaction was already open."""


@contextmanager
def immediate(conn: sqlite3.Connection) -> Iterator[None]:
    """Run a block inside ``BEGIN IMMEDIATE``; commit on success, roll back on error.

    Raises:
        NestedTransaction: If a transaction is already open on ``conn``.
    """
    if conn.in_transaction:
        raise NestedTransaction("an immediate transaction is already open")
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()


@contextmanager
def write_tx(conn: sqlite3.Connection) -> Iterator[None]:
    """Join the open immediate transaction, or open one and commit at the end."""
    if conn.in_transaction:
        yield
        return
    with immediate(conn):
        yield


@dataclass(frozen=True)
class Workspace:
    """The directories and database of one workspace root."""

    root: Path
    db_path: Path
    artifacts_dir: Path
    tmp_dir: Path
    sources_dir: Path

    def connect(self) -> Connection:
        """Open a new connection to the workspace database (caller closes it)."""
        return connect(self.db_path)


_OPEN: dict[Path, Workspace] = {}


def clear_tmp(tmp_dir: Path) -> int:
    """Delete leftover temporary files; returns how many were removed."""
    removed = 0
    if tmp_dir.is_dir():
        for entry in tmp_dir.iterdir():
            if entry.is_file() or entry.is_symlink():
                entry.unlink()
                removed += 1
            else:
                shutil.rmtree(entry)
                removed += 1
    return removed


def open_workspace(root: Path | Any) -> Workspace:
    """Create the workspace layout if needed, run migrations, return the workspace.

    Premise: one process per workspace. Opening clears ``tmp/``, which is only
    safe when nobody else is working in the same root — a second process on the
    same workspace (or a crash of one) is out of scope; two servers must not be
    pointed at the same root.

    Args:
        root: Workspace root directory (created if missing); a settings object
            with a ``root`` attribute is accepted too (startup hook protocol).

    Returns:
        The workspace, also registered as the process's current one.
    """
    # A Path has a `.root` attribute too ("/"), so unwrap settings explicitly.
    root = Path(
        root.root if not isinstance(root, (str, os.PathLike)) else root
    ).expanduser()
    workspace = Workspace(
        root=root,
        db_path=root / DB_FILENAME,
        artifacts_dir=root / "artifacts",
        tmp_dir=root / "tmp",
        sources_dir=root / "sources",
    )
    for directory in (
        workspace.artifacts_dir,
        workspace.tmp_dir,
        workspace.sources_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)
    clear_tmp(workspace.tmp_dir)  # leftovers of a crash; see the premise above
    # Imported here: migrations imports this module for `immediate()`.
    from semantica.workbench.db.migrations import MIGRATIONS_DIR, migrate

    conn = connect(workspace.db_path)
    try:
        migrate(conn, MIGRATIONS_DIR, now=lambda: datetime.now(timezone.utc))
    finally:
        conn.close()
    _OPEN[root.resolve()] = workspace
    return workspace


def current_workspace(root: Path | None = None) -> Workspace | None:
    """Return the workspace opened by this process (for ``root``, or the only one)."""
    if root is not None:
        return _OPEN.get(Path(root).expanduser().resolve())
    return next(iter(_OPEN.values())) if len(_OPEN) == 1 else None


def close_workspace(settings: Any) -> None:
    """Shutdown hook: forget the workspace opened for ``settings.root``."""
    _OPEN.pop(Path(settings.root).expanduser().resolve(), None)


def get_connection(request: Request) -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: a per-request connection to the app's workspace.

    Yields:
        A connection; closed when the request ends.

    Raises:
        ApiError: 503 with the unified error shape when no workspace is open.
    """
    workspace = getattr(request.app.state, "workbench", None)
    if workspace is None:
        from semantica.workbench.app import ApiError

        raise ApiError(503, "WORKSPACE_NOT_OPEN", "工作区尚未打开")
    conn = workspace.connect()
    try:
        yield conn
    finally:
        conn.close()
