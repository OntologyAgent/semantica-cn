"""Diffs between two snapshots (data-model Entity 7)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from semantica.workbench.repositories.base import Repository
from semantica.workbench.repositories.projects import json_dumps


@dataclass(frozen=True)
class Diff:
    id: str
    project_id: str
    base_snapshot_id: str | None
    target_snapshot_id: str
    summary: dict[str, Any]
    detail: list[dict[str, Any]]
    created_at: str


_COLUMNS = (
    "id, project_id, base_snapshot_id, target_snapshot_id, summary, detail, created_at"
)
_JSON = ("summary", "detail")


class DiffRepository(Repository):
    def insert(self, diff: Diff) -> Diff:
        self._require_tx("diffs.insert")
        self._conn.execute(
            f"INSERT INTO diffs ({_COLUMNS}) VALUES ({', '.join('?' * 7)})",
            (
                diff.id,
                diff.project_id,
                diff.base_snapshot_id,
                diff.target_snapshot_id,
                json_dumps(diff.summary),
                json_dumps(diff.detail),
                diff.created_at,
            ),
        )
        return diff

    def get(self, diff_id: str) -> Diff | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM diffs WHERE id = ?", (diff_id,)
        ).fetchone()
        return self._to_dataclass(Diff, row, json_fields=_JSON)
