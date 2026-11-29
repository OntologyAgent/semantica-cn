"""FastAPI application shell for the workbench.

This is the one place that owns cross-cutting HTTP behaviour (contract:
``contracts/rest-api.md`` §约定): host and origin checks, the content security
policy, the unified error envelope, static mounting with the "API only" fall-back,
and router discovery. Business routes live in :mod:`semantica.workbench.routes`.
"""

from __future__ import annotations

import importlib
import ipaddress
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import ProxyHandler
from urllib.request import Request as UrlRequest
from urllib.request import build_opener

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.convertors import CONVERTOR_TYPES, Convertor
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Receive, Scope, Send

from semantica.workbench import __version__
from semantica.workbench.settings import Settings, load_settings

logger = logging.getLogger(__name__)

CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
)

#: Startup/shutdown hooks delivered by later work packages. They are resolved by
#: name so that this file never changes while the mission progresses (WP01 T002).
STARTUP_HOOKS = (
    "semantica.workbench.db.connection.open_workspace",  # WP02
    "semantica.workbench.auth.bootstrap",  # WP03
)
SHUTDOWN_HOOKS = ("semantica.workbench.db.connection.close_workspace",)  # WP02
_AUTH_MODULE = "semantica.workbench.auth"  # WP03

BUILD_INSTRUCTIONS = [
    "cd workbench && npm ci && npm run build",
    "产物写入 semantica/workbench/static/；重新启动 semantica-workbench 即可访问页面。",
]

_DEFAULT_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    410: "GONE",
    413: "PAYLOAD_TOO_LARGE",
    422: "VALIDATION_ERROR",
    429: "TOO_MANY_REQUESTS",
    500: "INTERNAL_ERROR",
    503: "UNAVAILABLE",
}


# --------------------------------------------------------------------------- errors
def error_body(code: str, message: str, details: Any = None) -> dict[str, Any]:
    """The single error shape: ``{"error": {"code", "message", "details"}}``."""
    return {"error": {"code": code, "message": message, "details": details}}


def error_response(
    status_code: int, code: str, message: str, details: Any = None, headers: Any = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_body(code, message, details),
        headers=headers,
    )


class ApiError(HTTPException):
    """Raise this from routes/handlers to answer with the unified error envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Any = None,
        headers: Any = None,
    ) -> None:
        super().__init__(
            status_code=status_code,
            detail={"code": code, "message": message, "details": details},
            headers=headers,
        )


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def _http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict) and "code" in detail:
            body = error_body(
                detail["code"], detail.get("message", ""), detail.get("details")
            )
        else:
            body = error_body(
                _DEFAULT_CODES.get(exc.status_code, f"HTTP_{exc.status_code}"),
                str(detail),
            )
        return JSONResponse(
            status_code=exc.status_code, content=body, headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = [
            {
                "loc": [str(p) for p in e.get("loc", ())],
                "msg": e.get("msg"),
                "type": e.get("type"),
            }
            for e in exc.errors()
        ]
        return error_response(
            422, "VALIDATION_ERROR", "请求体不符合 schema", {"errors": errors}
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        # The message is generic on purpose: internals never leak to the client.
        logger.exception("unhandled error on %s %s", request.method, request.url.path)
        return error_response(500, "INTERNAL_ERROR", "服务端错误")


# --------------------------------------------------------------------------- local only
def split_host(value: str) -> tuple[str, str | None]:
    """Split a ``Host`` header into ``(hostname, port)``; understands ``[::1]:80``."""
    text = value.strip().lower()
    if text.startswith("["):
        hostname, _, rest = text[1:].partition("]")
        port = rest[1:] if rest.startswith(":") else ""
        return hostname, (port or None)
    hostname, sep, port = text.rpartition(":")
    if sep and port.isdigit():
        return hostname, port
    return text, None


def is_loopback_host(hostname: str) -> bool:
    candidate = hostname.strip().lower()
    if candidate == "localhost":
        return True
    try:
        return ipaddress.ip_address(candidate).is_loopback
    except ValueError:
        return False


def origin_allowed(origin: str, host_header: str, scheme: str) -> bool:
    """An ``Origin`` is fine only when it equals the request's own scheme and host."""
    parts = urlsplit(origin)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return False
    return (
        parts.scheme == scheme and parts.netloc.lower() == host_header.strip().lower()
    )


class LocalOnlyMiddleware:
    """Reject non-local ``Host``/``Origin`` and add the content security policy.

    Pure ASGI (no ``BaseHTTPMiddleware``) so it also wraps static files and the
    event streams added by later work packages. Rejections here are not audited:
    the request has not been authenticated yet (plan I-6).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers: dict[str, str] = {}
        for key, value in scope.get("headers", ()):
            name = key.decode("latin-1").lower()
            headers.setdefault(name, value.decode("latin-1"))
        host = headers.get("host", "")
        hostname, _ = split_host(host)
        if not hostname or not is_loopback_host(hostname):
            await error_response(403, "HOST_NOT_ALLOWED", "Host 不是本机的回环地址")(
                scope, receive, send
            )
            return
        origin = headers.get("origin")
        if origin is not None and not origin_allowed(
            origin, host, scope.get("scheme", "http")
        ):
            await error_response(403, "ORIGIN_NOT_ALLOWED", "跨源请求被拒绝")(
                scope, receive, send
            )
            return

        async def send_wrapper(message: Any) -> None:
            if message["type"] == "http.response.start":
                mutable = MutableHeaders(scope=message)
                if "content-security-policy" not in mutable:
                    mutable["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
                mutable["X-Content-Type-Options"] = "nosniff"
            await send(message)

        await self.app(scope, receive, send_wrapper)


# --------------------------------------------------------------------------- hooks
def _not_delivered(module_name: str, exc: ModuleNotFoundError) -> bool:
    """True when ``exc`` means "this (sub)package does not exist yet".

    A missing parent package reports the parent's name, and a module delivered
    later must never mask a broken transitive import inside an existing one.
    """
    missing = exc.name or ""
    return module_name == missing or module_name.startswith(missing + ".")


def call_hook(dotted: str, settings: Settings) -> bool:
    """Call ``package.module.attribute(settings)``; ``False`` when not delivered yet."""
    module_name, _, attribute = dotted.rpartition(".")
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if _not_delivered(module_name, exc):
            return False
        raise
    getattr(module, attribute)(settings)
    return True


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    for hook in STARTUP_HOOKS:
        call_hook(hook, app.state.settings)
    yield
    for hook in SHUTDOWN_HOOKS:
        call_hook(hook, app.state.settings)


def require_identity() -> Any:
    """FastAPI dependency: the identity bound to the request's ``X-API-Key`` (WP03).

    Fail-closed: while the identity module is not delivered, every protected
    route answers 503 instead of letting requests through unauthenticated.
    """
    try:
        auth = importlib.import_module(_AUTH_MODULE)
    except ModuleNotFoundError as exc:
        if _not_delivered(_AUTH_MODULE, exc):
            raise ApiError(
                503, "IDENTITY_NOT_CONFIGURED", "服务端尚未配置任何身份"
            ) from None
        raise
    return auth.current_identity()


def identity_configured(settings: Settings) -> bool:
    try:
        auth = importlib.import_module(_AUTH_MODULE)
    except ModuleNotFoundError as exc:
        if _not_delivered(_AUTH_MODULE, exc):
            return False
        raise
    checker: Callable[[Settings], bool] | None = getattr(auth, "is_configured", None)
    return bool(checker(settings)) if checker is not None else False


# ---------------------------------------------------------------------- static pages
def default_frontend_dir() -> Path:
    return Path(__file__).resolve().parent / "static"


def frontend_available(frontend_dir: Path | None = None) -> bool:
    """True when the sibling frontend has been built into the package."""
    return ((frontend_dir or default_frontend_dir()) / "index.html").is_file()


class _NonApiPath(Convertor):
    """Path segment converter that never matches ``api/…`` (look-ahead at the start)."""

    regex = r"(?!api(?:/|$)).*"

    def convert(self, value: str) -> str:
        return value

    def to_string(self, value: str) -> str:
        return value


# Registered through the table itself: the helper's name differs by Starlette version.
CONVERTOR_TYPES["nonapi"] = _NonApiPath()


def _serve_pages(app: FastAPI, frontend_dir: Path) -> None:
    index = frontend_dir / "index.html"
    assets = frontend_dir / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    async def index_page() -> FileResponse:
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    async def spa_fallback(path: str) -> FileResponse:
        # Deep links such as /runs/<id> are resolved by the frontend router.
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    app.add_api_route("/", index_page, methods=["GET"], include_in_schema=False)
    app.add_api_route(
        "/{path:nonapi}", spa_fallback, methods=["GET"], include_in_schema=False
    )


def _serve_api_only(app: FastAPI) -> None:
    async def no_frontend(path: str) -> JSONResponse:
        return error_response(
            503,
            "FRONTEND_NOT_BUILT",
            "前端产物缺失，服务以仅接口模式运行",
            {"frontend": "missing", "build": BUILD_INSTRUCTIONS},
        )

    # Unknown /api/* paths never reach this route: they fall through to the
    # router's 404 and come back through the unified error envelope.
    app.add_api_route(
        "/{path:nonapi}", no_frontend, methods=["GET"], include_in_schema=False
    )


# --------------------------------------------------------------------------- factory
def create_app(
    settings: Settings | None = None, *, frontend_dir: Path | None = None
) -> FastAPI:
    """Build the workbench application.

    Args:
        settings: Resolved settings; ``None`` reads the process environment.
        frontend_dir: Where to look for the built frontend; defaults to the
            package-internal ``static/`` directory (tests pass a temporary one).
    """
    settings = settings if settings is not None else load_settings()
    app = FastAPI(
        title="Semantica Workbench",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=_lifespan,
    )
    app.state.settings = settings
    app.state.frontend_dir = frontend_dir or default_frontend_dir()
    app.add_middleware(LocalOnlyMiddleware)
    install_error_handlers(app)

    from semantica.workbench.routes import register_routers

    register_routers(app)

    if frontend_available(app.state.frontend_dir):
        _serve_pages(app, app.state.frontend_dir)
    else:
        _serve_api_only(app)
    return app


def get_app_settings(request: Request) -> Settings:
    """Dependency for routes that need the resolved settings."""
    return request.app.state.settings


def frontend_present(request: Request) -> bool:
    """Dependency: whether the frontend was built into the directory this app serves."""
    return frontend_available(request.app.state.frontend_dir)


def probe_decision_model(base_url: str, timeout: float = 0.5) -> bool:
    """Ask the local decision model's ``/health``; never routes through a proxy."""
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(
            UrlRequest(base_url + "/health", method="GET"), timeout=timeout
        ) as response:
            return 200 <= response.status < 300
    except OSError:  # refused, timeout, DNS — anything unreachable is "not available"
        return False
    except ValueError:
        return False
