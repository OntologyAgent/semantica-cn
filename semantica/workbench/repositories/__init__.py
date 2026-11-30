"""Repositories — one class per aggregate, all following :mod:`.base`.

Importing this package loads nothing; import the module you need, e.g.
``from semantica.workbench.repositories.projects import ProjectRepository``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from semantica.workbench.repositories.audit_events import AuditEventRepository
    from semantica.workbench.repositories.diffs import DiffRepository
    from semantica.workbench.repositories.event_log import EventLogRepository
    from semantica.workbench.repositories.identities import IdentityRepository
    from semantica.workbench.repositories.projects import ProjectRepository
    from semantica.workbench.repositories.quality_reports import (
        QualityReportRepository,
    )
    from semantica.workbench.repositories.snapshots import SnapshotRepository
    from semantica.workbench.repositories.sources import SourceRepository

__all__ = [
    "AuditEventRepository",
    "DiffRepository",
    "EventLogRepository",
    "IdentityRepository",
    "ProjectRepository",
    "QualityReportRepository",
    "SnapshotRepository",
    "SourceRepository",
]

_EXPORTS = {
    "AuditEventRepository": "audit_events",
    "DiffRepository": "diffs",
    "EventLogRepository": "event_log",
    "IdentityRepository": "identities",
    "ProjectRepository": "projects",
    "QualityReportRepository": "quality_reports",
    "SnapshotRepository": "snapshots",
    "SourceRepository": "sources",
}


def __getattr__(name: str) -> type:
    if name in _EXPORTS:
        import importlib

        module = importlib.import_module(f"{__name__}.{_EXPORTS[name]}")
        return getattr(module, name)  # type: ignore[no-any-return]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
