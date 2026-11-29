"""SQLite connections with explicit ``BEGIN IMMEDIATE`` transactions.

SQLite opens a transaction implicitly at the first write and lets reads run
outside it, which is exactly how "check, then write" races happen. Here every
connection is opened with ``isolation_level=None`` (no implicit transactions)
and everything that is not a read is refused unless it runs inside
:func:`immediate` — the one way to open a transaction.

The guard has two layers. A cheap check of the statement text gives a clear
error for the common cases; SQLite's own authorizer is the backstop and
decides what a statement really does (it sees the ``PRAGMA`` behind an
``EXPLAIN`` and the pragma behind a table-valued function). Inside
``immediate()`` the block still may not end the transaction or weaken a
constraint check. The connection is the last line of defence: repositories
additionally check the transaction through ``Repository._require_tx`` so that
a misuse fails with a clear name.

What the guard does not cover, on purpose: code that calls the ``sqlite3``
base class directly (``sqlite3.Connection.execute(conn, …)``,
``conn.cursor(factory=sqlite3.Cursor)``) or closes the connection inside a
block steps around it — that is a programming error this module cannot make
impossible in Python, only obvious.

Durability note: ``synchronous`` stays at SQLite's default ``FULL``, so a WAL
commit is fsynced. On macOS ``fsync`` does not force the drive's write cache
(``PRAGMA fullfsync`` is off); a power loss right after an acknowledged commit
can therefore lose that commit there. A process crash cannot: the page cache
survives it, which is what the restart tests exercise.
"""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

try:  # The web stack is an optional extra; keep this module importable without it.
    from starlette.requests import Request
except (
    ModuleNotFoundError
):  # pragma: no cover - dependency injection needs the web stack

    class Request:  # type: ignore[no-redef]
        """Placeholder so that the module still imports without the web stack."""


BUSY_TIMEOUT_MS = 5000
DB_FILENAME = "workspace.db"
_BLOCK_COMMENT = re.compile(r"/\*(?:[^*]|\*(?!/))*\*/", re.S)
_LINE_COMMENT = re.compile(r"--[^\n]*")

# ------------------------------------------------------------------ text classification
#: Statement keywords that only read and may run outside a transaction.
_READ = re.compile(r"^(SELECT|VALUES|EXPLAIN)\b", re.I)
#: ``PRAGMA`` parses as: keyword, optional ``schema.``, a name, then either
#: nothing, an argument in parentheses, or ``= value``.
_PRAGMA = re.compile(
    r"^PRAGMA\s+(?:(?P<schema>[A-Za-z_]\w*)\.)?[\"'`]?(?P<name>[A-Za-z_]\w*)[\"'`]?"
    r"(?:\s*\(\s*(?P<arg>[^()]*)\s*\)|\s*=\s*(?P<value>.+?))?\s*;?\s*"
    r"\s*$",
    re.I | re.S,
)
#: Pragmas that take an argument and still only query (table-valued forms).
_PRAGMA_QUERIES_WITH_ARGUMENT = frozenset(
    {
        "table_info",
        "table_xinfo",
        "table_list",
        "index_list",
        "index_info",
        "index_xinfo",
        "foreign_key_list",
        "foreign_key_check",
        "integrity_check",
        "quick_check",
        "function_list",
        "pragma_list",
        "module_list",
    }
)
#: Bare pragmas that act rather than read.
_PRAGMA_ACTIONS = frozenset(
    {
        "optimize",
        "shrink_memory",
        "wal_checkpoint",
        "incremental_vacuum",
    }
)
#: Transaction-ending words at the start of a statement (``ROLLBACK TO`` is a savepoint
#: rollback and does not count).
_TRANSACTION_END = re.compile(r"^(COMMIT|END|ROLLBACK)\b(?!\s+TO\b)", re.I)


class WriteOutsideTransaction(RuntimeError):
    """A statement other than a read ran outside an immediate transaction."""


class TransactionClosedInsideBlock(RuntimeError):
    """The block ended the immediate transaction itself (or SQLite rolled it back)."""


class WorkspaceError(RuntimeError):
    """The workspace layout on disk is not what the workbench needs."""


def _strip_leading_comments(sql: str) -> str:
    """Drop ``-- …`` lines and ``/* … */`` blocks in front of a statement."""
    text = sql.lstrip()
    while True:
        if text.startswith("--"):
            end = text.find("\n")
            text = "" if end < 0 else text[end + 1 :].lstrip()
        elif text.startswith("/*"):
            match = _BLOCK_COMMENT.match(text)
            text = "" if match is None else text[match.end() :].lstrip()
        else:
            return text


def _is_read(sql: str) -> bool:
    """Return whether the text reads like a read (the authorizer decides for real).

    ``SELECT``/``VALUES``/``EXPLAIN`` read. ``PRAGMA`` reads as a bare name
    (optionally ``schema.``-qualified or quoted with "…", '…' or `…`,
    optionally followed by a trailing comment) and, for the table-valued
    pragmas, with an argument in parentheses. Every other ``PRAGMA`` counts as
    a write. ``WITH`` is refused as well (fail-closed: a CTE may hide a
    write); no query in the workbench uses one.
    """
    text = _strip_all_comments(sql).strip()
    if not text:
        return False
    if text[:6].upper() != "PRAGMA":
        return _READ.match(text) is not None
    match = _PRAGMA.match(text)
    if match is None:
        return False
    name = match["name"].lower()
    if match["value"] is not None or name in _PRAGMA_ACTIONS:
        return False
    if match["arg"] is not None and name not in _PRAGMA_QUERIES_WITH_ARGUMENT:
        return False
    return True


def _strip_all_comments(sql: str) -> str:
    """Drop every ``-- …`` and ``/* … */`` comment, wherever it stands."""
    return _LINE_COMMENT.sub(" ", _BLOCK_COMMENT.sub(" ", sql))


def _is_begin_immediate(sql: str) -> bool:
    words = _strip_leading_comments(sql).upper().split()
    return len(words) >= 2 and words[0] == "BEGIN" and words[1] == "IMMEDIATE"


# ------------------------------------------------------------------ the authorizer
_READ_ACTIONS = frozenset(
    {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_RECURSIVE,
    }
)


class Cursor(sqlite3.Cursor):
    """``sqlite3.Cursor`` whose statements pass through the connection's guard."""

    def execute(self, sql: str, /, parameters: Any = ()) -> "Cursor":
        cast("Connection", self.connection)._guard(sql)
        return super().execute(sql, parameters)

    def executemany(self, sql: str, /, seq: Any) -> "Cursor":
        cast("Connection", self.connection)._guard(sql)
        return super().executemany(sql, seq)

    def executescript(self, sql_script: str, /) -> "Cursor":
        raise WriteOutsideTransaction(
            "executescript is not allowed; run statements one by one in immediate()"
        )


class Connection(sqlite3.Connection):
    """Refuses everything but reads outside :func:`immediate`.

    Every cursor the connection hands out — ``cursor()``, ``execute()``,
    ``executemany()`` — is guarded, so a write cannot slip in through a cursor
    obtained from a read. SQLite's authorizer is installed on every connection
    as the backstop (:meth:`_authorize`).
    """

    in_transaction: bool

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        if (
            kwargs.get("autocommit", sqlite3.LEGACY_TRANSACTION_CONTROL)
            != sqlite3.LEGACY_TRANSACTION_CONTROL
        ):
            raise ValueError(
                "a workbench connection is always in legacy transaction control; "
                "pass no autocommit (or LEGACY_TRANSACTION_CONTROL)"
            )
        super().__init__(*args, **kwargs)
        self._immediate = False
        self._beginning = False
        self._ending = False
        self._setup = False
        self.set_authorizer(self._authorize)

    # -- authorizer ---------------------------------------------------------
    def _authorize(
        self,
        action: int,
        arg1: str | None,
        arg2: str | None,
        dbname: str | None,
        source: str | None,
    ) -> int:
        """SQLite's own classification decides; see the module docstring.

        Allowed at any time: plain reads. ``PRAGMA name`` reads unless it is one
        of the acting pragmas; a ``PRAGMA`` with a value or an argument outside
        the table-valued queries is refused even inside a transaction
        (``ignore_check_constraints`` works inside one). A table-valued
        ``pragma_x()`` function is refused when ``x`` is an acting pragma.
        Transactions may only be opened and ended by :func:`immediate`.
        """
        if self._setup:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_PRAGMA:
            name = (arg1 or "").lower()
            if arg2 is None:
                return (
                    sqlite3.SQLITE_OK
                    if name not in _PRAGMA_ACTIONS
                    else sqlite3.SQLITE_DENY
                )
            return (
                sqlite3.SQLITE_OK
                if name in _PRAGMA_QUERIES_WITH_ARGUMENT
                else sqlite3.SQLITE_DENY
            )
        if (
            action == sqlite3.SQLITE_READ
            and arg1
            and arg1.lower().startswith("pragma_")
        ):
            # A table-valued pragma function reads, unless it is one of the
            # acting pragmas (SQLite lets pragma_optimize() through as a function).
            return (
                sqlite3.SQLITE_DENY
                if arg1[7:].lower() in _PRAGMA_ACTIONS
                else sqlite3.SQLITE_OK
            )
        if action == sqlite3.SQLITE_TRANSACTION:
            # Only immediate() opens a transaction; only it ends one.
            verb = (arg1 or "").upper()
            if self._beginning and verb == "BEGIN":
                return sqlite3.SQLITE_OK
            if self._ending and verb in ("COMMIT", "ROLLBACK"):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        if self.in_immediate:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_OK if action in _READ_ACTIONS else sqlite3.SQLITE_DENY

    # -- text guard ---------------------------------------------------------
    @property
    def autocommit(self) -> int:  # type: ignore[override]
        """Always the legacy transaction control; it cannot be changed.

        ``isolation_level=None`` plus :func:`immediate` is the workbench's
        transaction model; PEP 249-style autocommit would reintroduce the
        implicit transactions this module exists to prevent.
        """
        return sqlite3.LEGACY_TRANSACTION_CONTROL

    @autocommit.setter
    def autocommit(self, value: object) -> None:
        raise AttributeError(
            "the workbench connection is always in legacy transaction control; "
            "use immediate() for transactions"
        )

    @property
    def in_immediate(self) -> bool:
        """Whether :func:`immediate` opened the transaction that is currently open.

        Both halves matter: the flag is set only by ``immediate()`` (a deferred
        ``BEGIN``, a bare ``SAVEPOINT`` or Python's legacy implicit transaction
        never set it) and it only counts while a transaction is really open.
        """
        return self._immediate and self.in_transaction

    def _guard(self, sql: str) -> None:
        """Refuse ``sql`` unless it is a read or an immediate transaction is open.

        Inside ``immediate()`` the block still may not end the transaction
        itself with ``COMMIT``/``END``/``ROLLBACK``: the context manager does.
        """
        text = _strip_leading_comments(sql)
        words = text.split(None, 1)
        keyword = words[0].upper() if words else ""
        if _TRANSACTION_END.match(text) and self._immediate:
            raise WriteOutsideTransaction(
                f"{keyword} inside immediate(): the context manager ends the"
                f" transaction"
            )
        if (
            self.in_immediate
            or _is_read(sql)
            or (self._beginning and _is_begin_immediate(sql))
        ):
            return
        raise WriteOutsideTransaction(
            f"{keyword if keyword else 'empty statement'} outside an immediate"
            f" transaction"
        )

    def execute(self, sql: str, /, parameters: Any = ()) -> Cursor:
        """Execute one statement; reads pass, everything else needs ``immediate()``.

        Raises:
            WriteOutsideTransaction: On a non-read outside an immediate transaction.
        """
        cursor = self.cursor()
        return cursor.execute(sql, parameters)

    def executemany(self, sql: str, /, seq: Any) -> Cursor:
        """Like :meth:`execute` for many parameter sets."""
        cursor = self.cursor()
        return cursor.executemany(sql, seq)

    def executescript(self, sql_script: str, /) -> Cursor:
        """Always refused: it would commit a pending transaction first."""
        raise WriteOutsideTransaction(
            "executescript is not allowed; run statements one by one in immediate()"
        )

    def cursor(self, *args: Any, **kwargs: Any) -> Cursor:  # type: ignore[override]
        kwargs.setdefault("factory", Cursor)
        return super().cursor(*args, **kwargs)  # type: ignore[return-value]

    def commit(self) -> None:
        """Only :func:`immediate` commits; a block cannot end its own transaction."""
        if self._immediate:
            raise WriteOutsideTransaction(
                "commit() inside immediate(): the context manager ends the transaction"
            )
        super().commit()

    def rollback(self) -> None:
        """Only :func:`immediate` rolls back; a block cannot end its own transaction."""
        if self._immediate:
            raise WriteOutsideTransaction(
                "rollback() inside immediate(): the context manager ends the"
                " transaction"
            )
        super().rollback()

    def _begin_immediate(self) -> None:
        """``BEGIN IMMEDIATE`` for :func:`immediate`; nothing else opens one."""
        self._beginning = True
        try:
            self.execute("BEGIN IMMEDIATE")
        finally:
            self._beginning = False

    def _end(self, verb: str) -> None:
        """``commit``/``rollback`` for :func:`immediate`; nothing else may end one."""
        self._ending = True
        try:
            (
                sqlite3.Connection.commit(self)
                if verb == "commit"
                else sqlite3.Connection.rollback(self)
            )
        finally:
            self._ending = False

    def _raw(self, sql: str) -> sqlite3.Cursor:
        """Connection setup only (``connect()``); bypasses both guard layers."""
        self._setup = True
        try:
            return sqlite3.Connection.execute(self, sql)
        finally:
            self._setup = False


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
    conn._raw("PRAGMA journal_mode=WAL")
    conn._raw("PRAGMA foreign_keys=ON")
    conn._raw(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
    return conn


class NestedTransaction(RuntimeError):
    """``immediate()`` was entered while a transaction was already open."""


def _is_ours(conn: sqlite3.Connection) -> bool:
    return isinstance(conn, Connection)


@contextmanager
def immediate(conn: sqlite3.Connection) -> Iterator[None]:
    """Run a block inside ``BEGIN IMMEDIATE``; commit on success, roll back on error.

    Raises:
        NestedTransaction: If a transaction is already open on ``conn``.
        TransactionClosedInsideBlock: If the block (or SQLite) ended the
            transaction before the block finished normally.
    """
    if conn.in_transaction:
        raise NestedTransaction("an immediate transaction is already open")
    ours = _is_ours(conn)
    if ours:
        conn._begin_immediate()  # type: ignore[attr-defined]
        conn._immediate = True  # type: ignore[attr-defined]
    else:
        conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        if ours:
            conn._immediate = False  # type: ignore[attr-defined]
        try:
            if conn.in_transaction:
                if ours:
                    conn._end("rollback")
                else:
                    conn.rollback()
        except sqlite3.Error:
            pass  # closed or broken connection: the block's error is the real one
        raise
    else:
        if ours:
            conn._immediate = False  # type: ignore[attr-defined]
        if not conn.in_transaction:
            raise TransactionClosedInsideBlock(
                "the immediate transaction was ended inside the block; nothing was"
                " committed"
            )
        try:
            conn._end("commit") if ours else conn.commit()
        except sqlite3.Error:
            # The commit failed (busy, I/O): end the transaction so the
            # connection is usable, and let the failure stand.
            try:
                conn._end("rollback") if ours else conn.rollback()
            except sqlite3.Error:
                pass
            raise


@contextmanager
def write_tx(conn: sqlite3.Connection) -> Iterator[None]:
    """Join the open immediate transaction, or open one and commit at the end.

    A joined block gets no savepoint: when the caller catches an error inside a
    joined block, that block's earlier writes stay in the outer transaction.
    Roll back by re-raising, or open your own ``immediate()``.
    """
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
    """Delete everything inside ``tmp_dir`` (crash leftovers); returns the count.

    Handles files, symlinks, directories and the odd FIFO or socket a crashed
    tool may have left. Symlink targets are never touched.
    """
    removed = 0
    if tmp_dir.is_dir():
        for entry in tmp_dir.iterdir():
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()
            removed += 1
    return removed


def open_workspace(root: Path | Any) -> Workspace:
    """Create the workspace layout if needed, run migrations, return the workspace.

    Premise: one process per workspace. Opening clears ``tmp/``, which is only
    safe when nobody else is working in the same root — a second process on the
    same workspace (or a crash of one) is out of scope; two servers must not be
    pointed at the same root. Calling it again in the same process re-opens the
    workspace and clears ``tmp/`` a second time.

    Args:
        root: Workspace root directory (created if missing); a settings object
            with a ``root`` attribute is accepted too (startup hook protocol).

    Returns:
        The workspace, also registered as the process's current one.

    Raises:
        WorkspaceError: If ``tmp/`` is a symlink (clearing it would empty
            whatever it points at).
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
    if workspace.tmp_dir.is_symlink():
        raise WorkspaceError(f"{workspace.tmp_dir} must be a directory, not a symlink")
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
        A connection; closed when the request ends, whether or not it succeeded.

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
