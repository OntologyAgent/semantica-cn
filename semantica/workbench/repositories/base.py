"""Repository conventions shared by every aggregate.

A repository:
  * only *holds* a connection — it never calls ``commit``, ``rollback`` or
    ``close``; the caller owns the transaction;
  * runs every write inside the caller's ``write_tx(conn)`` (the connection
    itself refuses writes outside a transaction);
  * names guarded reads ``*_locked``: they require an open immediate
    transaction, so the read and the write that depends on it cannot interleave
    with another writer.
Repositories do no business validation — that belongs to services and
``domain/`` — but the schema makes illegal rows fail anyway.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable
from dataclasses import fields
from typing import TYPE_CHECKING, Any, TypeVar

if TYPE_CHECKING:  # pragma: no cover
    from _typeshed import DataclassInstance

    T = TypeVar("T", bound=DataclassInstance)
else:
    T = TypeVar("T")


class TransactionRequired(RuntimeError):
    """A guarded read or write was attempted outside an immediate transaction."""


class Repository:
    """Base class: holds the connection and the transaction discipline."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    @property
    def conn(self) -> sqlite3.Connection:
        """The connection this repository reads and writes through."""
        return self._conn

    def _require_tx(self, what: str) -> None:
        """Refuse unless the connection is inside ``immediate()``.

        A deferred ``BEGIN`` or a bare ``SAVEPOINT`` opens a transaction as far
        as SQLite is concerned, but it is not the write lock this layer
        promises, so it does not count. Only the workbench's own
        :class:`~semantica.workbench.db.connection.Connection` carries the
        flag; a plain ``sqlite3`` connection (tests, tooling) is judged by
        ``in_transaction`` alone.
        """
        flagged = getattr(self._conn, "in_immediate", None)
        open_ = self._conn.in_transaction if flagged is None else bool(flagged)
        if not open_:
            raise TransactionRequired(f"{what} requires an open immediate transaction")

    @staticmethod
    def _load(value: str | None, default: Any) -> Any:
        return default if value is None else json.loads(value)

    @classmethod
    def _to_dataclass(
        cls,
        datacls: type[T],
        row: sqlite3.Row | None,
        *,
        json_fields: tuple[str, ...] = (),
        bool_fields: tuple[str, ...] = (),
    ) -> T | None:
        """Convert a row (or ``None`` from ``fetchone``) into ``datacls``."""
        if row is None:
            return None
        return cls._from_row(
            datacls, row, json_fields=json_fields, bool_fields=bool_fields
        )

    @classmethod
    def _many(
        cls,
        datacls: type[T],
        rows: Iterable[sqlite3.Row],
        *,
        json_fields: tuple[str, ...] = (),
        bool_fields: tuple[str, ...] = (),
    ) -> list[T]:
        """Convert every row of a ``fetchall`` into ``datacls``."""
        return [
            cls._from_row(
                datacls, row, json_fields=json_fields, bool_fields=bool_fields
            )
            for row in rows
        ]

    @classmethod
    def _from_row(
        cls,
        datacls: type[T],
        row: sqlite3.Row,
        *,
        json_fields: tuple[str, ...] = (),
        bool_fields: tuple[str, ...] = (),
    ) -> T:
        """Convert one row into ``datacls``, decoding JSON and 0/1 columns."""
        values = {f.name: row[f.name] for f in fields(datacls) if f.name in row.keys()}
        for name in json_fields:
            if values.get(name) is not None:
                values[name] = json.loads(values[name])
        for name in bool_fields:
            if values.get(name) is not None:
                values[name] = bool(values[name])
        return datacls(**values)
