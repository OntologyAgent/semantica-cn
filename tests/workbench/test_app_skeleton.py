"""Application shell (WP01 T002): local-only guard, CSP, errors, pages, discovery."""

from __future__ import annotations

import asyncio
import dataclasses
import json
import sys
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import ModuleType
from typing import cast

import pytest

pytest.importorskip("fastapi")

from fastapi import Depends, FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from starlette.types import (  # noqa: E402
    ASGIApp,
    Message,
    Receive,
    Scope,
    Send,
)

import semantica.workbench.app as app_module  # noqa: E402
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


def _asgi_call(
    app: ASGIApp,
    headers: list[tuple[bytes, bytes]],
    *,
    scope_type: str = "http",
    method: str = "GET",
    path: str = "/api/health",
) -> list[Message]:
    """Drive the ASGI app directly (fresh event loop); returns what the app sent."""
    sent: list[Message] = []

    async def call() -> None:
        async def receive() -> Message:
            return (
                {"type": "websocket.connect"}
                if scope_type == "websocket"
                else {"type": "http.request", "body": b"", "more_body": False}
            )

        async def send(message: Message) -> None:
            sent.append(message)

        scope: Scope = {
            "type": scope_type,
            "http_version": "1.1",
            "scheme": "http",
            "path": path,
            "raw_path": path.encode(),
            "query_string": b"",
            "root_path": "",
            "headers": headers,
            "client": ("127.0.0.1", 50000),
            "server": ("127.0.0.1", 8765),
        }
        if scope_type == "http":
            scope["method"] = method
        else:
            scope["subprotocols"] = []
        await app(scope, receive, send)

    asyncio.run(call())
    return sent


def _http(app: ASGIApp, headers: list[tuple[bytes, bytes]], **kwargs: object) -> dict:
    sent = _asgi_call(app, headers, **kwargs)  # type: ignore[arg-type]
    start = next(m for m in sent if m["type"] == "http.response.start")
    body = b"".join(
        m.get("body", b"") for m in sent if m["type"] == "http.response.body"
    )
    headers_out = {k.decode().lower(): v.decode() for k, v in start["headers"]}
    return {"status": start["status"], "headers": headers_out, "json": json.loads(body)}


# --------------------------------------------------------------------- health / pages
def test_health_works_without_a_frontend_build(
    settings: Settings, tmp_path: Path, client_factory: Callable[..., TestClient]
) -> None:
    # An empty directory stands in for "nobody ran `npm run build`", so the
    # test means the same thing on a machine that has a build checked out.
    client = client_factory(settings, frontend_dir=tmp_path / "no-frontend")
    with client:
        body = _json(client.get("/api/health"))
    assert body["status"] == "ok" and body["capabilities"]["serialization"] is True
    assert "shacl" in body["capabilities"]
    assert (
        body["identity_configured"] is True
    ), "WP03 is delivered: the start-up bootstrap created the preset identities"
    assert body["frontend_present"] is False
    assert body["decision_model"] is False, "the test settings point at a closed port"
    same_origin = {
        "Origin": "http://127.0.0.1:8765"
    }  # CORS headers appear only with Origin
    health = client.get("/api/health", headers=same_origin)
    assert health.headers["content-type"] == "application/json; charset=utf-8"
    assert "access-control-allow-origin" not in health.headers
    assert (
        "access-control-allow-origin"
        not in client.get("/", headers=same_origin).headers
    )


def test_pages_answer_503_with_build_instructions_in_api_only_mode(
    settings: Settings, tmp_path: Path, client_factory: Callable[..., TestClient]
) -> None:
    client = client_factory(settings, frontend_dir=tmp_path / "no-frontend")
    response = client.get("/projects/123")
    assert response.status_code == 503
    assert response.headers["content-type"] == "application/json; charset=utf-8"
    error = _json(response)["error"]
    assert error["code"] == "FRONTEND_NOT_BUILT"
    assert "npm run build" in " ".join(error["details"]["build"])
    assert client.get("/api/health").status_code == 200, "/api/* keeps working"


#: Pinned on purpose (not imported): a loosened policy must fail here, not follow it.
PINNED_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; "
    "form-action 'self'; frame-ancestors 'none'"
)


def test_every_response_carries_the_content_security_policy(client: TestClient) -> None:
    assert CONTENT_SECURITY_POLICY == PINNED_CSP
    assert "unsafe-inline" not in PINNED_CSP and "unsafe-eval" not in PINNED_CSP
    for path in ("/api/health", "/"):
        response = client.get(path)
        assert response.headers["content-security-policy"] == PINNED_CSP
        assert response.headers["x-content-type-options"] == "nosniff"
    rejected = client.get("/api/health", headers={"Host": "evil.example"})
    assert rejected.status_code == 403
    assert rejected.headers["content-security-policy"] == PINNED_CSP
    assert rejected.headers["x-content-type-options"] == "nosniff"


def test_frontend_mode_serves_pages_and_keeps_api_routes(
    client_factory: Callable[..., TestClient], tmp_path: Path
) -> None:
    frontend = tmp_path / "static"
    (frontend / "assets").mkdir(parents=True)
    (frontend / "index.html").write_text(
        "<!doctype html><title>workbench</title>", encoding="utf-8"
    )
    (frontend / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")
    (frontend / "favicon.ico").write_bytes(b"\x00\x00\x01\x00")
    client = client_factory(frontend_dir=frontend)
    with client:
        index = client.get("/")
        assert index.status_code == 200 and "workbench" in index.text
        assert index.headers["content-security-policy"] == PINNED_CSP
        assert client.get("/assets/app.js").status_code == 200
        favicon = client.get("/favicon.ico")
        assert favicon.status_code == 200 and favicon.content[:4] == b"\x00\x00\x01\x00"
        deep_link = client.get("/runs/01JABC/step/3")
        assert deep_link.status_code == 200 and "workbench" in deep_link.text
        traversal = client.get("/assets/..%2F..%2Fetc/passwd")
        assert "root:" not in traversal.text
        assert _json(client.get("/api/health"))["frontend_present"] is True
        missing = client.get("/assets/missing.js")
        assert missing.status_code == 404
        assert _json(missing)["error"]["code"] == "NOT_FOUND"
        assert (
            client.get("/api/nope").status_code == 404
        ), "no SPA fall-through for /api"
        # Traversal through the page fallback (not the /assets mount): the containment
        # check in spa_fallback is what keeps these from reading outside static/.
        (tmp_path / "outside.txt").write_text("OUTSIDE-SECRET", encoding="utf-8")
        (frontend / "link.txt").symlink_to(tmp_path / "outside.txt")
        (frontend / "dir").mkdir()
        (frontend / "dir" / "link.txt").symlink_to(tmp_path / "outside.txt")
        shell = index.text
        for payload in (
            "/..%2foutside.txt",
            "/%2e%2e/outside.txt",
            "/....//outside.txt",
            "/link.txt",
            "/dir/link.txt",
        ):
            served = client.get(payload)
            assert served.status_code == 200 and served.text == shell, payload
            assert "OUTSIDE-SECRET" not in served.text, payload
        for bad in (
            "/%00",
            "/nested%00/x.txt",
            "/" + "a" * 300,
            "/" + "b" * 200 + "/" + "c" * 200,
        ):
            fallback = client.get(bad)
            assert fallback.status_code == 200 and "workbench" in fallback.text, bad


# --------------------------------------------------------------------------- local only
@pytest.mark.parametrize(
    "host",
    [
        "testserver",
        "example.com",
        "192.168.1.10",
        "127.0.0.1.evil.com",
        "127.0.0.1@evil.com",
        "localhost:8765@evil.com",
        "localhost.",
        "127.1",
        "0177.0.0.1",
        "2130706433",
        "0x7f000001",
        "[::]",
        "0.0.0.0",
        "",
    ],
)
def test_non_local_host_header_is_rejected(client: TestClient, host: str) -> None:
    response = client.get("/api/health", headers={"Host": host})
    assert response.status_code == 403
    assert _json(response)["error"]["code"] == "HOST_NOT_ALLOWED"
    assert response.headers["content-security-policy"] == PINNED_CSP


@pytest.mark.parametrize(
    "host",
    [
        "[::1]:8765:evil",
        "[::1]evil",
        "[::1]:8765@evil.com",
        "[::1",
        "127.0.0.1 :8765",
        "127.0.0.1:8765 ",
        " 127.0.0.1:8765",
        "127.0.0.1:",
        "::1",  # IPv6 literals must be bracketed in a Host header
    ],
)
def test_malformed_host_headers_are_rejected(client: TestClient, host: str) -> None:
    assert client.get("/api/health", headers={"Host": host}).status_code == 403


def test_duplicate_host_headers_are_rejected(settings: Settings) -> None:
    app = create_app(settings)
    dup = _http(
        app,
        [
            (b"host", b"127.0.0.1:8765"),
            (b"host", b"evil.example"),
        ],
    )
    assert dup["status"] == 403 and dup["json"]["error"]["code"] == "HOST_NOT_ALLOWED"
    single = _http(app, [(b"host", b"127.0.0.1:8765")])
    assert single["status"] == 200
    duplicated_origin = _http(
        app,
        [
            (b"host", b"127.0.0.1:8765"),
            (b"origin", b"http://127.0.0.1:8765"),
            (b"origin", b"http://evil.example"),
        ],
    )
    assert duplicated_origin["json"]["error"]["code"] == "ORIGIN_NOT_ALLOWED"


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
    long_loopback = "[0:0:0:0:0:0:0:1]:8765"  # same address as [::1]
    for host in (
        "127.0.0.1:8765",
        "localhost:8765",
        "[::1]:8765",
        long_loopback,
        "127.5.4.3:9000",
    ):
        assert (
            client.get("/api/health", headers={"Host": host}).status_code == 200
        ), host


def test_host_and_origin_helpers() -> None:
    assert split_host("127.0.0.1:8765") == ("127.0.0.1", "8765")
    assert split_host("[::1]:8765") == ("::1", "8765")
    assert split_host("[::1]") == ("::1", None)
    assert split_host("localhost") == ("localhost", None)
    assert split_host("LOCALHOST:8765") == ("localhost", "8765")
    for malformed in (
        "[::1]:8765:evil",
        "[::1]evil",
        "[::1",
        "127.0.0.1 :8765",
        "a@b",
        "",
    ):
        assert split_host(malformed) == ("", None), malformed
    assert is_loopback_host("::1") and is_loopback_host("localhost")
    assert is_loopback_host("127.9.9.9")
    assert not is_loopback_host("example.com") and not is_loopback_host("0.0.0.0")
    assert origin_allowed("http://127.0.0.1:8765", "127.0.0.1:8765", "http")
    assert not origin_allowed("http://127.0.0.1:8765", "127.0.0.1:8766", "http")
    assert not origin_allowed("http://127.0.0.1:8765", "127.0.0.1:8765", "https")
    assert not origin_allowed("file://x", "x", "http")
    assert not origin_allowed("garbage", "x", "http")


def test_framework_404_and_405_use_the_error_envelope(client: TestClient) -> None:
    not_found = client.get("/api/nope")
    assert not_found.status_code == 404
    assert _json(not_found) == {
        "error": {"code": "NOT_FOUND", "message": "Not Found", "details": None}
    }
    assert not_found.headers["content-type"] == "application/json; charset=utf-8"
    method = client.post("/api/health")
    assert method.status_code == 405
    assert _json(method)["error"]["code"] == "METHOD_NOT_ALLOWED"
    assert "allow" in method.headers


def test_middleware_rejects_websockets_from_other_hosts(settings: Settings) -> None:
    seen: list[str] = []

    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        seen.append(scope["type"])

    guarded = LocalOnlyMiddleware(app)
    sent = _asgi_call(guarded, [(b"host", b"evil.example")], scope_type="websocket")
    assert sent == [{"type": "websocket.close", "code": 1008}] and seen == []
    sent = _asgi_call(
        guarded,
        [(b"host", b"127.0.0.1:8765"), (b"origin", b"http://evil.example")],
        scope_type="websocket",
    )
    assert sent == [{"type": "websocket.close", "code": 1008}] and seen == []
    _asgi_call(guarded, [(b"host", b"127.0.0.1:8765")], scope_type="websocket")
    assert seen == ["websocket"]
    asyncio.run(guarded({"type": "lifespan"}, None, None))  # type: ignore[arg-type]
    assert seen == ["websocket", "lifespan"], "lifespan is not a client connection"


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
    assert crashed.headers["content-security-policy"] == PINNED_CSP
    assert crashed.headers["x-content-type-options"] == "nosniff"
    assert (
        crashed.status_code == 500
        and _json(crashed)["error"]["code"] == "INTERNAL_ERROR"
    )
    assert "secret" not in crashed.text


# ---------------------------------------------------------------- discovery and hooks
def test_route_modules_are_discovered_in_name_order(
    settings: Settings, client: TestClient
) -> None:
    assert register_routers(create_app(settings)) == [
        "a2ui",
        "identity",
        "meta",
    ]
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


def _protected(client: TestClient) -> None:
    def protected() -> dict:
        return {"ok": True}

    cast(FastAPI, client.app).add_api_route(
        "/api/__protected", protected, dependencies=[Depends(require_identity)]
    )


def test_require_identity_fails_closed_without_a_usable_key(
    client: TestClient,
) -> None:
    """WP03 delivers the identity module: no key is 401, a wrong key is 401,
    and a delivered module with nothing configured yet answers 503."""
    _protected(client)
    with client:  # startup opens the workspace and bootstraps the identities
        assert client.get("/api/__protected").status_code == 401
        refused = client.get("/api/__protected", headers={"X-API-Key": "nope"})
        assert _json(refused)["error"]["code"] == "UNAUTHORIZED"
        conn = cast(FastAPI, client.app).state.workbench.connect()
        from semantica.workbench.db.connection import immediate

        with immediate(conn):
            conn.execute("DELETE FROM identities")
        conn.close()
        response = client.get("/api/__protected", headers={"X-API-Key": "wbk_x"})
        assert response.status_code == 503
        assert _json(response)["error"]["code"] == "IDENTITY_NOT_CONFIGURED"


def test_require_identity_fails_closed_while_the_module_is_undelivered(
    settings: Settings,
    client_factory: Callable[..., TestClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The lazy wiring point keeps its fail-closed promise for as long as no
    identity module exists (later packages rely on the same mechanism)."""
    monkeypatch.setitem(sys.modules, "semantica.workbench.auth", None)
    monkeypatch.setattr(
        "semantica.workbench.app.STARTUP_HOOKS",
        tuple(h for h in app_module.STARTUP_HOOKS if ".auth." not in h),
    )
    monkeypatch.setattr(
        "semantica.workbench.app.SHUTDOWN_HOOKS",
        tuple(h for h in app_module.SHUTDOWN_HOOKS if ".auth." not in h),
    )
    with client_factory(settings) as client:
        _protected(client)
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


class _Redirect(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        self.send_response(302)
        self.send_header("Location", f"http://127.0.0.1:{TARGET[0]}/health")
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


TARGET = [0]


def _serve(handler: type[BaseHTTPRequestHandler]) -> HTTPServer:
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def test_probe_survives_garbage_and_redirects(settings: Settings) -> None:
    import socket

    # A port that answers with something that is not HTTP.
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)

    def reply_garbage() -> None:
        conn, _ = listener.accept()
        conn.recv(1024)
        conn.sendall(b"not http at all\n")
        conn.close()

    threading.Thread(target=reply_garbage, daemon=True).start()
    try:
        garbage_url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        assert probe_decision_model(garbage_url) is False
    finally:
        listener.close()

    # A redirect to another port must not be followed.
    target = _serve(_Ok)
    redirector = _serve(_Redirect)
    TARGET[0] = target.server_port
    try:
        assert (
            probe_decision_model(f"http://127.0.0.1:{redirector.server_port}") is False
        )
    finally:
        redirector.shutdown()
        target.shutdown()


def test_shutdown_hooks_run_for_delivered_modules(
    settings: Settings,
    client_factory: Callable[..., TestClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    opened = object()  # stands for the workspace the fake module has open
    fake_db = ModuleType("semantica.workbench.db.connection")
    setattr(fake_db, "open_workspace", lambda cfg: calls.append("open"))
    setattr(fake_db, "close_workspace", lambda cfg: calls.append("close"))
    # The same module also answers "which workspace is open" (WP02 contract).
    setattr(fake_db, "current_workspace", lambda root: opened if calls else None)
    fake_auth = ModuleType("semantica.workbench.auth")
    setattr(fake_auth, "bootstrap", lambda cfg: calls.append("bootstrap"))
    monkeypatch.setitem(
        sys.modules, "semantica.workbench.db", ModuleType("semantica.workbench.db")
    )
    monkeypatch.setitem(sys.modules, "semantica.workbench.db.connection", fake_db)
    monkeypatch.setitem(sys.modules, "semantica.workbench.auth", fake_auth)
    with client_factory(settings) as client:
        assert calls == ["open", "bootstrap"]  # workspace first, then identities
        assert client.app.state.workbench is opened
    assert calls == ["open", "bootstrap", "close"]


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
