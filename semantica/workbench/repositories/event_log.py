"""Event log (data-model Entity 15) and its per-project counter.

Numbers come from ``event_counters`` and never from the retained rows, so
pruning old events can never make a number go backwards.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from semantica.workbench.repositories.base import Repository


@dataclass(frozen=True)
class Event:
    project_id: str
    seq: int
    stream_id: str | None
    event_type: str
    payload: dict[str, Any]
    created_at: str


_COLUMNS = "project_id, seq, stream_id, event_type, payload, created_at"


class EventLogRepository(Repository):
    def append(
        self,
        *,
        project_id: str,
        event_type: str,
        payload: dict[str, Any],
        created_at: str,
        stream_id: str | None = None,
    ) -> int:
        """Append an event inside the open transaction; returns its project-wide number.

        Raises:
            TransactionRequired: Outside an immediate transaction.
        """
        self._require_tx("event_log.append")
        self._conn.execute(
            "INSERT INTO event_counters (project_id, last_seq) VALUES (?, 1) "
            "ON CONFLICT(project_id) DO UPDATE SET last_seq = last_seq + 1",
            (project_id,),
        )
        seq = int(
            self._conn.execute(
                "SELECT last_seq FROM event_counters WHERE project_id = ?",
                (project_id,),
            ).fetchone()[0]
        )
        self._conn.execute(
            f"INSERT INTO event_log ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?)",
            (
                project_id,
                seq,
                stream_id,
                event_type,
                json.dumps(payload, ensure_ascii=False, sort_keys=True),
                created_at,
            ),
        )
        return seq

    def _row(self, row: Any) -> Event:
        return Event(
            project_id=row["project_id"],
            seq=int(row["seq"]),
            stream_id=row["stream_id"],
            event_type=row["event_type"],
            payload=json.loads(row["payload"]),
            created_at=row["created_at"],
        )

    def since(
        self,
        project_id: str,
        after_seq: int,
        *,
        stream_id: str | None = None,
        limit: int | None = None,
    ) -> list[Event]:
        """Events with ``seq > after_seq`` in ascending order, optionally one stream."""
        sql = f"SELECT {_COLUMNS} FROM event_log WHERE project_id = ? AND seq > ?"
        params: list[Any] = [project_id, after_seq]
        if stream_id is not None:
            sql += " AND stream_id = ?"
            params.append(stream_id)
        sql += " ORDER BY seq"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        return [self._row(r) for r in self._conn.execute(sql, params).fetchall()]

    def latest_seq(self, project_id: str) -> int:
        row = self._conn.execute(
            "SELECT last_seq FROM event_counters WHERE project_id = ?", (project_id,)
        ).fetchone()
        return 0 if row is None else int(row[0])

    def counter(self, project_id: str) -> int:
        """The persisted counter value (equals :meth:`latest_seq`)."""
        return self.latest_seq(project_id)

    def earliest_seq(self, project_id: str, stream_id: str | None = None) -> int | None:
        """Lowest retained number for the project (or one stream); ``None`` if empty."""
        sql = "SELECT MIN(seq) FROM event_log WHERE project_id = ?"
        params: list[Any] = [project_id]
        if stream_id is not None:
            sql += " AND stream_id = ?"
            params.append(stream_id)
        value = self._conn.execute(sql, params).fetchone()[0]
        return None if value is None else int(value)

    def prune(
        self,
        project_id: str,
        *,
        up_to_seq: int | None = None,
        older_than: str | None = None,
    ) -> int:
        """Delete retained event rows only; the counter is never touched.

        Args:
            project_id: Project whose events are pruned.
            up_to_seq: Delete events with ``seq <= up_to_seq``.
            older_than: Delete events created before this ISO timestamp.

        Returns:
            Number of rows deleted. Requires an open immediate transaction.
        """
        self._require_tx("event_log.prune")
        clauses: list[str] = ["project_id = ?"]
        params: list[Any] = [project_id]
        if up_to_seq is not None:
            clauses.append("seq <= ?")
            params.append(up_to_seq)
        if older_than is not None:
            clauses.append("created_at < ?")
            params.append(older_than)
        cursor = self._conn.execute(
            "DELETE FROM event_log WHERE " + " AND ".join(clauses), params
        )
        return int(cursor.rowcount)
