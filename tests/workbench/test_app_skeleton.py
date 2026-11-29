"""Application shell (WP01 T002): local-only guard, CSP, errors, pages, discovery."""

from __future__ import annotations

import asyncio
import dataclasses
import sys
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import cast

import pytest
from click.testing import CliRunner
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

pytest.importorskip("fastapi")

from semantica.workbench.app import (  # noqa: E402
    CONTENT_SECURITY_POLICY,
    ApiError,
    LocalOnlyMiddleware,
    create_app,
    is_loopback_host,
    origin_allowed,
    probe_decision_model,
    require_identity,
    split_host,
)
from semantica.workbench.routes import register_routers  # noqa: E402
from semantica.workbench.settings import Settings  # noqa: E402


def _json(response: object) -> dict:
    return response.json()  # type: ignore[attr-defined,no-any-return]


# --------------------------------------------------------------------- health / pages
def test_health_works_without_frontend_and_without_later_packages(
    client: TestClient,
) -> None:
    with client:
        body = _json(client.get("/api/health"))
    assert body["status"] == "ok" and body["capabilities"]["serialization"] is True
    assert "shacl" in body["capabilities"]
    assert (
        body["identity_configured"] is False
    ), "WP03 is not delivered yet: fail closed, do not pretend"
    assert body["frontend_present"] is False
    assert body["decision_model"] is False, "the test settings point at a closed port"


def test_pages_answer_503_with_build_instructions_in_api_only_mode(
    client: TestClient,
) -> None:
    response = client.get("/projects/123")
    assert response.status_code == 503
    error = _json(response)["error"]
    assert error["code"] == "FRONTEND_NOT_BUILT"
    assert "npm run build" in " ".join(error["details"]["build"])
    assert client.get("/api/health").status_code == 200, "/api/* keeps working"
    assert client.get("/api/nope").status_code == 404


def test_every_response_carries_the_content_security_policy(client: TestClient) -> None:
    for path in ("/api/health", "/"):
        response = client.get(path)
        assert response.headers["content-security-policy"] == CONTENT_SECURITY_POLICY
        assert response.headers["x-content-type-options"] == "nosniff"
    assert "default-src 'self'" in CONTENT_SECURITY_POLICY
    assert (
        "http://" not in CONTENT_SECURITY_POLICY
        and "https://" not in CONTENT_SECURITY_POLICY
    )


def test_frontend_mode_serves_pages_and_keeps_api_routes(
    client_factory: Callable[..., TestClient], tmp_path: Path
) -> None:
    frontend = tmp_path / "static"
    (frontend / "assets").mkdir(parents=True)
    (frontend / "index.html").write_text(
        "<!doctype html><title>workbench</title>", encoding="utf-8"
    )
    (frontend / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")
    client = client_factory(frontend_dir=frontend)
    with client:
        index = client.get("/")
        assert index.status_code == 200 and "workbench" in index.text
        assert index.headers["content-security-policy"] == CONTENT_SECURITY_POLICY
        assert client.get("/assets/app.js").status_code == 200
        deep_link = client.get("/runs/01JABC/step/3")
        assert deep_link.status_code == 200 and "workbench" in deep_link.text
        assert _json(client.get("/api/health"))["frontend_present"] is True
        assert (
            client.get("/api/nope").status_code == 404
        ), "API 404s must not fall through to the SPA shell"


# --------------------------------------------------------------------------- local only
@pytest.mark.parametrize(
    "host", ["testserver", "example.com", "192.168.1.10", "127.0.0.1.evil.com", ""]
)
def test_non_local_host_header_is_rejected(client: TestClient, host: str) -> None:
    response = client.get("/api/health", headers={"Host": host})
    assert response.status_code == 403
    assert _json(response)["error"]["code"] == "HOST_NOT_ALLOWED"


@pytest.mark.parametrize(
    "origin",
    ["http://evil.com", "https://127.0.0.1:8765", "http://127.0.0.1:9999", "null"],
)
def test_cross_origin_requests_are_rejected(client: TestClient, origin: str) -> None:
    response = client.get("/api/health", headers={"Origin": origin})
    assert response.status_code == 403
    assert _json(response)["error"]["code"] == "ORIGIN_NOT_ALLOWED"


def test_same_origin_and_loopback_hosts_pass(client: TestClient) -> None:
    assert (
        client.get(
            "/api/health", headers={"Origin": "http://127.0.0.1:8765"}
        ).status_code
        == 200
    )
    for host in ("127.0.0.1:8765", "localhost:8765", "[::1]:8765", "127.5.4.3:9000"):
        assert (
            client.get("/api/health", headers={"Host": host}).status_code == 200
        ), host


def test_host_and_origin_helpers() -> None:
    assert split_host("127.0.0.1:8765") == ("127.0.0.1", "8765")
    assert split_host("[::1]:8765") == ("::1", "8765")
    assert split_host("localhost") == ("localhost", None)
    assert (
        is_loopback_host("::1")
        and is_loopback_host("localhost")
        and is_loopback_host("127.9.9.9")
    )
    assert not is_loopback_host("example.com") and not is_loopback_host("0.0.0.0")
    assert origin_allowed("http://127.0.0.1:8765", "127.0.0.1:8765", "http")
    assert not origin_allowed("http://127.0.0.1:8765", "127.0.0.1:8766", "http")
    assert not origin_allowed("http://127.0.0.1:8765", "127.0.0.1:8765", "https")
    assert not origin_allowed("file://x", "x", "http") and not origin_allowed(
        "garbage", "x", "http"
    )


def test_middleware_passes_non_http_scopes_through() -> None:
    seen: list[str] = []

    async def app(scope: dict, receive: object, send: object) -> None:
        seen.append(scope["type"])

    scope = {"type": "websocket", "headers": []}
    asyncio.run(LocalOnlyMiddleware(app)(scope, None, None))  # type: ignore[arg-type]
    assert seen == ["websocket"]


# --------------------------------------------------------------------------- errors
def test_error_envelope_for_http_validation_and_unhandled_errors(
    client_factory: Callable[..., TestClient],
) -> None:
    # TestClient re-raises server errors unless told otherwise; we want the envelope.
    client = client_factory(client_kwargs={"raise_server_exceptions": False})

    def boom() -> None:
        raise RuntimeError("secret internals")

    def validated(q: int) -> dict:
        return {"q": q}

    def forbidden() -> None:
        raise ApiError(
            403, "FORBIDDEN_ROLE", "需要发布者角色", {"required": "publisher"}
        )

    cast(FastAPI, client.app).add_api_route("/api/__boom", boom)
    cast(FastAPI, client.app).add_api_route(
        "/api/__validated", validated, methods=["GET"]
    )
    cast(FastAPI, client.app).add_api_route("/api/__forbidden", forbidden)
    assert _json(client.get("/api/__forbidden")) == {
        "error": {
            "code": "FORBIDDEN_ROLE",
            "message": "需要发布者角色",
            "details": {"required": "publisher"},
        }
    }
    unvalidated = _json(client.get("/api/__validated?q=abc"))["error"]
    assert unvalidated["code"] == "VALIDATION_ERROR"
    assert unvalidated["details"]["errors"][0]["loc"] == ["query", "q"]
    crashed = client.get("/api/__boom")
    assert (
        crashed.status_code == 500
        and _json(crashed)["error"]["code"] == "INTERNAL_ERROR"
    )
    assert "secret" not in crashed.text


# ---------------------------------------------------------------- discovery and hooks
def test_route_modules_are_discovered_in_name_order(
    settings: Settings, client: TestClient
) -> None:
    assert register_routers(create_app(settings)) == ["meta"]
    assert client.get("/api/health").status_code == 200


def test_discovery_fails_loudly_when_a_module_has_no_router(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = ModuleType("semantica.workbench.routes.broken")
    monkeypatch.setitem(sys.modules, fake.__name__, fake)
    monkeypatch.setattr(
        "semantica.workbench.routes.route_module_names",
        lambda directory=None: ["broken"],
    )
    with pytest.raises(RuntimeError, match="does not define `router`"):
        register_routers(FastAPI())


def test_startup_hooks_run_only_for_delivered_modules(
    settings: Settings,
    client_factory: Callable[..., TestClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    fake_auth = ModuleType("semantica.workbench.auth")
    setattr(fake_auth, "bootstrap", lambda cfg: calls.append("bootstrap"))
    setattr(fake_auth, "is_configured", lambda cfg: True)
    setattr(fake_auth, "current_identity", lambda: {"id": "01J"})
    monkeypatch.setitem(sys.modules, "semantica.workbench.auth", fake_auth)
    client = client_factory(settings)
    with client:
        assert calls == ["bootstrap"]
        assert _json(client.get("/api/health"))["identity_configured"] is True


def test_require_identity_fails_closed_until_wp03_lands(client: TestClient) -> None:
    def protected() -> dict:
        return {"ok": True}

    cast(FastAPI, client.app).add_api_route(
        "/api/__protected", protected, dependencies=[Depends(require_identity)]
    )
    response = client.get("/api/__protected")
    assert response.status_code == 503
    assert _json(response)["error"]["code"] == "IDENTITY_NOT_CONFIGURED"


# --------------------------------------------------------------------- probes and CLI
class _Ok(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self.send_response(200)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def test_decision_model_probe_only_trusts_a_healthy_endpoint(
    settings: Settings, client_factory: Callable[..., TestClient]
) -> None:
    assert probe_decision_model(settings.decision_model_url) is False
    server = HTTPServer(("127.0.0.1", 0), _Ok)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_port}"
        assert probe_decision_model(url) is True
        client = client_factory(dataclasses.replace(settings, decision_model_url=url))
        with client:
            assert _json(client.get("/api/health"))["decision_model"] is True
    finally:
        server.shutdown()


def test_cli_reports_api_only_mode_and_serves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from semantica.workbench import cli

    events: list[str] = []
    fake_uvicorn = SimpleNamespace(run=lambda *args, **kwargs: events.append("served"))
    monkeypatch.setattr(cli, "web_stack", lambda: (object(), fake_uvicorn))
    monkeypatch.setattr(
        cli.webbrowser, "open", lambda url: events.append(f"opened {url}")
    )
    result = CliRunner().invoke(cli.main, ["--workspace", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert cli.BUILD_HINT.splitlines()[0] in result.output
    assert events[-1] == "served", "uvicorn.run must be called with the app"
