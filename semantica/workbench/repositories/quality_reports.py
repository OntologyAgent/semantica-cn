"""Quality reports (data-model Entity 6): bound to one snapshot."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from semantica.workbench.repositories.base import Repository
from semantica.workbench.repositories.projects import json_dumps


@dataclass(frozen=True)
class QualityReport:
    id: str
    snapshot_id: str
    thresholds: dict[str, Any]
    passed: bool
    checks: list[dict[str, Any]]
    kernel_report: dict[str, Any]
    created_by_run_id: str
    created_at: str


_COLUMNS = (
    "id, snapshot_id, thresholds, passed, checks, kernel_report, "
    "created_by_run_id, created_at"
)
_JSON = ("thresholds", "checks", "kernel_report")
_BOOL = ("passed",)


class QualityReportRepository(Repository):
    def insert(self, report: QualityReport) -> QualityReport:
        self._require_tx("quality_reports.insert")
        self._conn.execute(
            f"INSERT INTO quality_reports ({_COLUMNS}) VALUES ({', '.join('?' * 8)})",
            (
                report.id,
                report.snapshot_id,
                json_dumps(report.thresholds),
                int(report.passed),
                json_dumps(report.checks),
                json_dumps(report.kernel_report),
                report.created_by_run_id,
                report.created_at,
            ),
        )
        return report

    def get(self, report_id: str) -> QualityReport | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM quality_reports WHERE id = ?", (report_id,)
        ).fetchone()
        return self._to_dataclass(
            QualityReport, row, json_fields=_JSON, bool_fields=_BOOL
        )

    def latest_for_snapshot(self, snapshot_id: str) -> QualityReport | None:
        row = self._conn.execute(
            f"SELECT {_COLUMNS} FROM quality_reports WHERE snapshot_id = ? "
            "ORDER BY created_at DESC, id DESC LIMIT 1",
            (snapshot_id,),
        ).fetchone()
        return self._to_dataclass(
            QualityReport, row, json_fields=_JSON, bool_fields=_BOOL
        )
