"""Sources (data-model Entity 2). Path validation happens in the service layer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from semantica.workbench.repositories.base import Repository
from semantica.workbench.repositories.projects import json_dumps


@dataclass(frozen=True)
class Source:
    id: str
    project_id: str
    kind: str
    allowed_root: str
    location: str
    declared_format: str | None
    detected_format: str | None
    status: str
    content_hash: str | None
    probe: dict[str, Any] | None
    created_at: str


_COLUMNS = (
    "id, project_id, kind, allowed_root, location, declared_format, detected_format, "
    "status, content_hash, probe, created_at"
)
_PROBE = ("probe",)


class SourceRepository(Repository):
    def insert(self, source: Source) -> Source:
        self._require_tx("sources.insert")
        self._conn.execute(
            f"INSERT INTO sources ({_COLUMNS}) VALUES ({', '.join('?' * 11)})",
            (
                source.id,
                source.project_id,
                source.kind,
                source.allowed_root,
                source.location,
                source.declared_format,
                source.detected_format,
                source.status,
                source.content_hash,
                None if source.probe is None else json_dumps(source.probe),
                source.created_at,
            ),
        )
        return source

    def get(self, source_id: str) -> Source | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM sources WHERE id = ?", (source_id,)
        ).fetchone()
        return self._to_dataclass(Source, row, json_fields=_PROBE)

    def list(self, project_id: str) -> list[Source]:
        rows = self._conn.execute(
            f"SELECT {_COLUMNS} FROM sources WHERE project_id = ? ORDER BY created_at,"
            f" id",
            (project_id,),
        ).fetchall()
        return self._many(Source, rows, json_fields=_PROBE)

    def record_probe(self, source_id: str, **fields: Any) -> None:
        """Store a fresh probe: any of detected_format, status, content_hash, probe."""
        self._require_tx("sources.record_probe")
        allowed = {"detected_format", "status", "content_hash", "probe"}
        if not fields or not set(fields) <= allowed:
            raise ValueError(f"not probe fields: {sorted(fields)}")
        assignments, values = [], []
        for name, value in fields.items():
            if name == "probe" and value is not None:
                value = json_dumps(value)
            assignments.append(f"{name} = ?")
            values.append(value)
        self._conn.execute(
            f"UPDATE sources SET {', '.join(assignments)} WHERE id = ?",
            (*values, source_id),
        )
