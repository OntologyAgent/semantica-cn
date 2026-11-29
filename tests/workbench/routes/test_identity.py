"""``GET /api/identity`` (T017 step 6) — and the absence of any identity switching."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from semantica.workbench import auth
from semantica.workbench.db.connection import open_workspace
from semantica.workbench.repositories.identities import IdentityRepository

ROUTES_DIR = Path(__file__).resolve().parents[3] / "semantica" / "workbench" / "routes"


class _Out:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def write(self, text: str) -> None:
        self.lines.extend(line for line in text.splitlines() if line)

    def flush(self) -> None:
        pass


def _bootstrapped(settings, client_factory) -> tuple[TestClient, dict[str, str]]:
    """Bootstrap before the app starts, so the startup hook creates nothing."""
    result = auth.bootstrap(settings, out=_Out())
    return client_factory(settings), result.keys


def _publisher_keys(settings, keys: dict[str, str]) -> tuple[str, str]:
    conn = open_workspace(settings.root).connect()
    try:
        publisher = next(
            i for i in IdentityRepository(conn).list() if "publisher" in i.roles
        )
    finally:
        conn.close()
    return publisher.id, keys[publisher.id]


def test_identity_route_shape(settings, client_factory) -> None:
    client, keys = _bootstrapped(settings, client_factory)
    publisher_id, key = _publisher_keys(settings, keys)
    with client:
        response = client.get("/api/identity", headers={"X-API-Key": key})
        assert response.status_code == 200
        assert response.json() == {
            "id": publisher_id,
            "display_name": "发布者",
            "roles": ["publisher", "reviewer"],
            "assurance": "local",
        }
        assert response.headers["content-type"].startswith("application/json")


def test_identity_route_without_a_key_is_401_in_the_envelope(
    settings, client_factory
) -> None:
    client, _ = _bootstrapped(settings, client_factory)
    with client:
        response = client.get("/api/identity")
        assert response.status_code == 401
        assert set(response.json()) == {"error"}
        assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_identity_route_only_answers_get(settings, client_factory) -> None:
    client, keys = _bootstrapped(settings, client_factory)
    key = next(iter(keys.values()))
    with client:
        for method in ("post", "put", "delete", "patch"):
            response = getattr(client, method)(
                "/api/identity", headers={"X-API-Key": key}
            )
            assert response.status_code == 405, method


def test_no_route_switches_or_impersonates_an_identity(
    settings, client_factory
) -> None:
    client, _ = _bootstrapped(settings, client_factory)
    with client:
        paths = {getattr(route, "path", "") for route in client.app.routes}
    for path in paths:
        assert not re.search(
            r"switch|impersonat|simulat|become|login-as|su/", path, re.I
        ), path
    for source in ROUTES_DIR.glob("*.py"):
        text = source.read_text(encoding="utf-8")
        assert not re.search(r"def \w*(switch|impersonat|simulat)\w*\(", text), source
