"""Meta endpoints: ``GET /api/health`` (no authentication; contract rest-api.md)."""

from __future__ import annotations

import importlib.util

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from semantica.workbench.app import (
    frontend_present,
    get_app_settings,
    identity_configured,
    probe_decision_model,
)
from semantica.workbench.settings import Settings

router = APIRouter(prefix="/api", tags=["meta"])


class Capabilities(BaseModel):
    serialization: bool
    shacl: bool


class Health(BaseModel):
    status: str
    capabilities: Capabilities
    identity_configured: bool
    frontend_present: bool
    decision_model: bool


def _importable(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


@router.get("/health")
def health(
    settings: Settings = Depends(get_app_settings),
    has_frontend: bool = Depends(frontend_present),
) -> Health:
    """Liveness and capability probe. Never authenticated, never audited."""
    serialization = _importable("rdflib")
    return Health(
        status="ok" if serialization else "degraded",
        capabilities=Capabilities(
            serialization=serialization, shacl=_importable("pyshacl")
        ),
        identity_configured=identity_configured(settings),
        frontend_present=has_frontend,
        decision_model=probe_decision_model(settings.decision_model_url),
    )
