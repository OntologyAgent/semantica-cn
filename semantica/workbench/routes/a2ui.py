"""``GET /api/a2ui/catalog`` (contracts/openapi.yaml): the merged domain catalog.

Level L0: any valid key. The response is the merged catalog with its SHA-256;
the frontend compares the hash with the one it built in and refuses to render
when they differ (contracts/a2ui-catalog.md).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from semantica.workbench.a2ui.core import catalog_sha256
from semantica.workbench.a2ui.loader import load_catalog
from semantica.workbench.app import require_identity

router = APIRouter(prefix="/api", tags=["a2ui"])


@router.get("/a2ui/catalog")
def a2ui_catalog(_identity: Any = Depends(require_identity)) -> dict[str, Any]:
    merged = load_catalog()
    return {**merged, "sha256": catalog_sha256(merged)}
