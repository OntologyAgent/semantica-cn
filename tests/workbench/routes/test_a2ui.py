"""``GET /api/a2ui/catalog`` (T024 step 5): L0, needs a valid key, serves the
merged catalog and its hash."""

from __future__ import annotations

import re

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402

from semantica.workbench import auth  # noqa: E402
from semantica.workbench.a2ui.core import (  # noqa: E402
    CATALOG_ID,
    PROTOCOL_VERSION,
    catalog_sha256,
)
from semantica.workbench.a2ui.loader import load_catalog  # noqa: E402

HEX64 = re.compile(r"^[0-9a-f]{64}$")


class _Keys:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def write(self, text: str) -> None:
        self.lines.extend(line for line in text.splitlines() if line)

    def flush(self) -> None:
        pass


def _client(settings, client_factory) -> tuple[TestClient, str]:
    out = _Keys()
    auth.bootstrap(settings, out=out)
    key = out.lines[0].split("\t")[2]
    client = client_factory(settings, client_kwargs={"raise_server_exceptions": False})
    return client, key


def test_catalog_with_a_key_is_the_merged_catalog_and_its_hash(
    settings, client_factory
) -> None:
    client, key = _client(settings, client_factory)
    with client:
        response = client.get("/api/a2ui/catalog", headers={"X-API-Key": key})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json; charset=utf-8"
    body = response.json()
    merged = load_catalog()
    assert set(body) == {
        "catalogId",
        "protocolVersion",
        "sha256",
        "components",
        "functions",
        "messages",
    }
    assert body["catalogId"] == CATALOG_ID
    assert body["protocolVersion"] == PROTOCOL_VERSION == "1.0"
    assert HEX64.match(body["sha256"]) and body["sha256"] == catalog_sha256(merged)
    assert body["components"] == merged["components"] == []
    assert [f["name"] for f in body["functions"]] == [
        f["name"] for f in merged["functions"]
    ]
    assert body["messages"] == merged["messages"]
    assert set(body["messages"]["a2ui.card.sampleData"]) == {"en", "zh"}


def test_catalog_without_a_key_is_401_in_the_envelope(settings, client_factory) -> None:
    client, _ = _client(settings, client_factory)
    with client:
        response = client.get("/api/a2ui/catalog")
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"
        assert (
            client.get("/api/a2ui/catalog", headers={"X-API-Key": "wbk_x"}).status_code
            == 401
        )
