"""Minimal, verified migrations: plain SQL files applied in filename order.

Rules that keep the schema a contract:
  * file names match ``NNN_<lowercase_snake>.sql`` — "apply in name order" is
    only deterministic under that convention, and later work packages name
    their files with their own number (``025_audit.sql``);
  * the SHA-256 of every applied file is recorded and re-checked on each open;
    a changed file raises :class:`MigrationChanged` (so ``001`` is never edited);
  * each file runs inside one immediate transaction: either all of its
    statements land or none does, and no record is left behind on failure.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from semantica.workbench.db.connection import immediate
from semantica.workbench.db.hashing import sha256_hex

FILENAME = re.compile(r"^\d{3}_[a-z0-9_]+\.sql$")
MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


class MigrationChanged(RuntimeError):
    """An applied migration file no longer matches its recorded hash."""

    def __init__(self, filename: str) -> None:
        super().__init__(
            f"migration {filename!r} changed after it was applied; "
            "add a new migration instead of editing an applied one"
        )
        self.filename = filename


def _statements(script: str) -> list[str]:
    """Split a script into complete statements.

    ``sqlite3.complete_statement`` understands trigger bodies, so a ``;`` inside
    ``BEGIN … END`` does not end the statement; feeding one character at a time
    also cuts correctly when several statements share a line.
    """
    statements: list[str] = []
    buffer = ""
    for char in script:
        buffer += char
        if char == ";" and sqlite3.complete_statement(buffer):
            statements.append(buffer)
            buffer = ""
    if buffer.strip():
        statements.append(buffer)  # let SQLite judge a trailing partial
    return [s for s in statements if _has_sql(s)]


def _has_sql(statement: str) -> bool:
    """True unless the statement is nothing but comments and blanks."""
    return any(
        line.strip() and not line.strip().startswith("--")
        for line in statement.splitlines()
    )


def _ensure_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        "filename TEXT PRIMARY KEY NOT NULL, sha256 TEXT NOT NULL,"
        " applied_at TEXT NOT NULL)"
    )


def applied_migrations(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    """Return ``(filename, sha256)`` of applied migrations, in name order."""
    if not conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
    ).fetchone():
        return []
    return [
        (row[0], row[1])
        for row in conn.execute(
            "SELECT filename, sha256 FROM schema_migrations ORDER BY filename"
        )
    ]


def migrate(
    conn: sqlite3.Connection,
    migrations_dir: Path,
    *,
    now: Callable[[], datetime],
) -> list[str]:
    """Apply every not-yet-applied migration in ``migrations_dir``.

    Args:
        conn: A :class:`~semantica.workbench.db.connection.Connection`.
        migrations_dir: Directory holding ``NNN_name.sql`` files.
        now: Clock for ``applied_at``; the SQL never reads a clock itself.

    Returns:
        The file names applied by this call.

    Raises:
        ValueError: On a file name that breaks the naming convention.
        MigrationChanged: When an applied file differs from its recorded hash.

    Each file runs in exactly one ``BEGIN IMMEDIATE`` transaction together
    with its own record, so a failing file leaves neither half behind. The
    applied set is read again inside that transaction: a second runner that
    recorded the same file in the meantime is honoured instead of colliding
    (the one-process premise makes this rare, not impossible).
    """

    def verify_applied(applied: dict[str, str]) -> None:
        for filename, digest in applied.items():
            recorded = files.get(filename)
            if recorded is None or sha256_hex(recorded.read_bytes()) != digest:
                raise MigrationChanged(filename)

    files: dict[str, Path] = {}
    for path in sorted(migrations_dir.glob("*.sql")):
        if not FILENAME.match(path.name):
            raise ValueError(
                f"migration file name {path.name!r} must match"
                f" NNN_<lowercase_snake>.sql"
            )
        files[path.name] = path

    with immediate(conn):
        _ensure_table(conn)
    verify_applied(dict(applied_migrations(conn)))

    applied_now: list[str] = []
    for filename in sorted(files):
        script = files[filename].read_text(encoding="utf-8")
        digest = sha256_hex(files[filename].read_bytes())
        statements = _statements(script)
        with immediate(conn):
            applied = dict(applied_migrations(conn))
            if filename in applied:
                if applied[filename] != digest:
                    raise MigrationChanged(filename)
                continue  # recorded by another runner; nothing to do
            for statement in statements:
                conn.execute(statement)
            conn.execute(
                "INSERT INTO schema_migrations (filename, sha256, applied_at) "
                "VALUES (?, ?, ?)",
                (filename, digest, now().isoformat()),
            )
        applied_now.append(filename)
    return applied_now
