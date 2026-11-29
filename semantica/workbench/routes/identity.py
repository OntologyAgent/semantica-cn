"""``GET /api/identity`` — who the request's key belongs to, nothing else.

There is deliberately no way to switch, impersonate or simulate an identity:
who you are is decided by the key on each request.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from semantica.workbench.auth import current_identity
from semantica.workbench.domain.models import Identity
from semantica.workbench.domain.roles import ASSURANCE

router = APIRouter(prefix="/api", tags=["identity"])


@router.get("/identity")
def get_identity(identity: Identity = Depends(current_identity)) -> dict[str, object]:
    """The identity behind ``X-API-Key`` (``Identity`` in the OpenAPI contract)."""
    return {
        "id": identity.id,
        "display_name": identity.display_name,
        "roles": sorted(role.value for role in identity.roles),
        "assurance": ASSURANCE,
    }
