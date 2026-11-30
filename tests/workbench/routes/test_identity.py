"""``GET /api/identity`` (T017 step 6) — and the absence of any identity switching."""

from __future__ import annotations

import ast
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


#: Words that make a path an identity concern: the DoD says the server has exactly
#: one identity endpoint, so anything matching is held to the exact set below.
IDENTITY_WORDS = (
    "identit",
    "token",
    "key",
    "auth",
    "login",
    "session",
    "switch",
    "impersonat",
    "become",
)
#: Decorator / registration calls that declare a route: the attribute is the method.
ROUTE_METHODS = frozenset(
    {
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "head",
        "options",
        "api_route",
        "websocket",
    }
)
PACKAGE_DIR = ROUTES_DIR.parent


def _declared_routes(tree: ast.AST) -> set[tuple[str, str]]:
    """(method, path) of every route declaration in ``tree``: a call whose
    attribute is an HTTP method (or ``add_api_route``) with a path literal."""
    found: set[tuple[str, str]] = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        if not (
            node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            continue
        path = node.args[0].value
        if not path.startswith("/"):
            continue
        if node.func.attr in ROUTE_METHODS:
            found.add((node.func.attr.upper(), path))
        elif node.func.attr == "add_api_route":
            found.add(("add_api_route", path))
    return found


def _identity_concern(path: str) -> bool:
    return any(word in path.lower() for word in IDENTITY_WORDS)


def _all_routes(app: object) -> list[tuple[str, frozenset[str]]]:
    """Every (path, methods) the app serves, included routers flattened (FastAPI
    >= 0.130 keeps an included router as an ``_IncludedRouter`` whose
    ``original_router`` holds the routes)."""
    found: list[tuple[str, frozenset[str]]] = []
    for route in getattr(app, "routes", []):
        methods = getattr(route, "methods", None)
        if methods and getattr(route, "path", None):
            found.append((route.path, frozenset(methods)))
        for nested in ("original_router", "router", "app", "routes"):
            inner = getattr(route, nested, None)
            if inner is not None and (
                isinstance(inner, list | tuple) or hasattr(inner, "routes")
            ):
                found.extend(_all_routes(inner))
    return found


def test_the_whole_package_registers_exactly_one_identity_endpoint(
    settings, client_factory
) -> None:
    """DoD: 服务端只有 `GET /api/identity` 一个身份端点 — asserted as the exact
    set on the running app, and as every route declaration in the package."""
    client, _ = _bootstrapped(settings, client_factory)
    with client:
        every = _all_routes(client.app)
    assert ("/api/identity", frozenset({"GET"})) in every, every
    routes = {route for route in every if _identity_concern(route[0])}
    assert routes == {("/api/identity", frozenset({"GET"}))}

    declared: set[tuple[str, str, str]] = set()
    for source in sorted(PACKAGE_DIR.rglob("*.py")):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for method, path in _declared_routes(tree):
            if _identity_concern(path):
                declared.add((str(source.relative_to(PACKAGE_DIR)), method, path))
    assert declared == {("routes/identity.py", "GET", "/identity")}


def test_the_endpoint_set_scan_sees_every_registration_spelling() -> None:
    """Self-check: the spellings that survived round 1 all count as declared routes."""
    probe = ast.parse(
        "router = APIRouter()\n"
        '@router.post("/identity/keys")\ndef issue(): ...\n'
        '@router.post("/identities/{target_id}/token")\ndef token(): ...\n'
        '@router.get("/identity/as/{target_id}")\ndef as_any(): ...\n'
        '@router.get("/projects")\ndef projects(): ...\n'
        'router.add_api_route("/api/identity/switch", switch, methods=["POST"])\n'
        'document.get("identities")\n'
        'conn.execute("SELECT COUNT(*) FROM identities")\n'
    )
    found = _declared_routes(probe)
    assert found == {
        ("POST", "/identity/keys"),
        ("POST", "/identities/{target_id}/token"),
        ("GET", "/identity/as/{target_id}"),
        ("GET", "/projects"),
        ("add_api_route", "/api/identity/switch"),
    }
