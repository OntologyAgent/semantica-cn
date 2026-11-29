"""Projects and their two pointers (data-model Entity 1)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from semantica.workbench.repositories.base import Repository

#: Fields a plain ``update_fields`` may change — never the two pointers.
EDITABLE = frozenset(
    {
        "name",
        "description",
        "base_uri",
        "version_label",
        "default_min_occurrences",
        "default_thresholds",
        "pipeline_stage",
        "archived",
    }
)


@dataclass(frozen=True)
class Project:
    id: str
    name: str
    description: str | None
    base_uri: str
    version_label: str
    default_min_occurrences: int
    default_thresholds: dict[str, Any]
    pipeline_stage: int
    draft_head_snapshot_id: str | None
    published_head_version_id: str | None
    archived: bool
    created_by: str
    created_at: str
    updated_at: str

    @property
    def pointers(self) -> tuple[str | None, str | None]:
        return (self.draft_head_snapshot_id, self.published_head_version_id)


_COLUMNS = (
    "id, name, description, base_uri, version_label, default_min_occurrences, "
    "default_thresholds, pipeline_stage, draft_head_snapshot_id, "
    "published_head_version_id, archived, created_by, created_at, updated_at"
)
_JSON = ("default_thresholds",)
_BOOL = ("archived",)


class ProjectRepository(Repository):
    def insert(self, project: Project) -> Project:
        """Insert a project; requires an open immediate transaction."""
        self._require_tx("projects.insert")
        self._conn.execute(
            f"INSERT INTO projects ({_COLUMNS}) VALUES ({', '.join('?' * 14)})",
            (
                project.id,
                project.name,
                project.description,
                project.base_uri,
                project.version_label,
                project.default_min_occurrences,
                json_dumps(project.default_thresholds),
                project.pipeline_stage,
                project.draft_head_snapshot_id,
                project.published_head_version_id,
                int(project.archived),
                project.created_by,
                project.created_at,
                project.updated_at,
            ),
        )
        return project

    def get(self, project_id: str) -> Project | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        return self._to_dataclass(Project, row, json_fields=_JSON, bool_fields=_BOOL)

    def get_locked(self, project_id: str) -> Project | None:
        """Read inside the open transaction, so guards see the latest pointers."""
        self._require_tx("projects.get_locked")
        return self.get(project_id)

    def list(
        self, *, include_archived: bool = False, offset: int = 0, limit: int = 50
    ) -> list[Project]:
        sql = f"SELECT {_COLUMNS} FROM projects"
        if not include_archived:
            sql += " WHERE archived = 0"
        sql += " ORDER BY created_at DESC, id LIMIT ? OFFSET ?"
        rows = self._conn.execute(sql, (limit, offset)).fetchall()
        return self._many(Project, rows, json_fields=_JSON, bool_fields=_BOOL)

    def update_fields(self, project_id: str, *, now: str, **fields: Any) -> None:
        """Change editable columns (never the pointers) and stamp ``updated_at``.

        Args:
            project_id: The project.
            now: ISO 8601 UTC timestamp for ``updated_at`` (from the caller's clock).
            fields: Any subset of :data:`EDITABLE`.

        Raises:
            ValueError: On an empty change or a column outside :data:`EDITABLE`.
        """
        self._require_tx("projects.update_fields")
        if not fields or not set(fields) <= EDITABLE:
            raise ValueError(f"not editable via update_fields: {sorted(fields)}")
        assignments, values = ["updated_at = ?"], [now]
        for name, value in fields.items():
            if name == "default_thresholds":
                value = json_dumps(value)
            elif name == "archived":
                value = int(bool(value))
            assignments.append(f"{name} = ?")
            values.append(value)
        self._conn.execute(
            f"UPDATE projects SET {', '.join(assignments)} WHERE id = ?",
            (*values, project_id),
        )

    def set_draft_head(
        self, project_id: str, snapshot_id: str | None, *, now: str
    ) -> None:
        """Move the draft pointer; only "save draft / generate" may call this."""
        self._require_tx("projects.set_draft_head")
        self._conn.execute(
            "UPDATE projects SET draft_head_snapshot_id = ?, updated_at = ? WHERE id ="
            " ?",
            (snapshot_id, now, project_id),
        )

    def set_published_head(
        self, project_id: str, version_id: str | None, *, now: str
    ) -> None:
        """Move the published pointer; only "publish" may call this."""
        self._require_tx("projects.set_published_head")
        self._conn.execute(
            "UPDATE projects SET published_head_version_id = ?, updated_at = ? WHERE"
            " id = ?",
            (version_id, now, project_id),
        )


def json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)
