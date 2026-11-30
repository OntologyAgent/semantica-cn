"""Snapshots (data-model Entity 4): immutable, unique per (project, content hash)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from semantica.workbench.repositories.base import Repository
from semantica.workbench.repositories.projects import json_dumps


@dataclass(frozen=True)
class Snapshot:
    id: str
    project_id: str
    content_hash: str
    parent_snapshot_id: str | None
    created_by_run_id: str | None
    origin: str
    kernel_version: str
    adapter_version: str
    params: dict[str, Any]
    source_fingerprints: list[dict[str, str]]
    term_map_hash: str
    source_artifact_hash: str | None
    created_at: str


_COLUMNS = (
    "id, project_id, content_hash, parent_snapshot_id, created_by_run_id, origin, "
    "kernel_version, adapter_version, params, source_fingerprints, term_map_hash, "
    "source_artifact_hash, created_at"
)
_JSON = ("params", "source_fingerprints")


class SnapshotRepository(Repository):
    def insert_if_absent(self, snapshot: Snapshot) -> Snapshot:
        """Insert, or return the existing row when the hash is already stored.

        Requires an open immediate transaction: the lookup and the insert must
        not interleave with another writer (the unique index is the backstop).
        A plain ``INSERT`` is used on purpose — ``OR IGNORE`` would also swallow
        CHECK and NOT NULL violations and hand back a snapshot that was never
        stored.

        Raises:
            sqlite3.IntegrityError: When the row violates a constraint.
        """
        self._require_tx("snapshots.insert_if_absent")
        existing = self.get_by_hash(snapshot.project_id, snapshot.content_hash)
        if existing is not None:
            return existing
        self._conn.execute(
            f"INSERT INTO snapshots ({_COLUMNS}) VALUES ({', '.join('?' * 13)})",
            (
                snapshot.id,
                snapshot.project_id,
                snapshot.content_hash,
                snapshot.parent_snapshot_id,
                snapshot.created_by_run_id,
                snapshot.origin,
                snapshot.kernel_version,
                snapshot.adapter_version,
                json_dumps(snapshot.params),
                json_dumps(snapshot.source_fingerprints),
                snapshot.term_map_hash,
                snapshot.source_artifact_hash,
                snapshot.created_at,
            ),
        )
        return self.get_by_hash(snapshot.project_id, snapshot.content_hash) or snapshot

    def get(self, snapshot_id: str) -> Snapshot | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM snapshots WHERE id = ?", (snapshot_id,)
        ).fetchone()
        return self._to_dataclass(Snapshot, row, json_fields=_JSON)

    def get_by_hash(self, project_id: str, content_hash: str) -> Snapshot | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM snapshots WHERE project_id = ? AND content_hash ="
            f" ?",
            (project_id, content_hash),
        ).fetchone()
        return self._to_dataclass(Snapshot, row, json_fields=_JSON)

    def list(self, project_id: str, *, limit: int = 50) -> list[Snapshot]:
        rows = self._conn.execute(
            f"SELECT {_COLUMNS} FROM snapshots WHERE project_id = ? "
            "ORDER BY created_at DESC, id LIMIT ?",
            (project_id, limit),
        ).fetchall()
        return self._many(Snapshot, rows, json_fields=_JSON)
