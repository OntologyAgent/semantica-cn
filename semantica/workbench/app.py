"""FastAPI application shell for the workbench.

This is the one place that owns cross-cutting HTTP behaviour (contract:
``contracts/rest-api.md`` §约定): host and origin checks, the content security
policy, the unified error envelope, static mounting with the "API only" fall-back,
and router discovery. Business routes live in :mod:`semantica.workbench.routes`.
Later work packages plug in through named hooks instead of editing this file.
"""

from __future__ import annotations

import http.client
import importlib
import ipaddress
import logging
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from pathlib import Path
from types import ModuleType
from typing import Any
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler
from urllib.request import Request as UrlRequest
from urllib.request import build_opener

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.convertors import CONVERTOR_TYPES, Convertor
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from semantica.workbench import __version__
from semantica.workbench.settings import BUILD_INSTRUCTIONS, Settings, load_settings

logger = logging.getLogger(__name__)

#: Same-origin scripts, styles and connections only; no remote resource at all.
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
JSON_MEDIA_TYPE = "application/json; charset=utf-8"  # contract: 内容类型
#: Set on responses that bypass LocalOnlyMiddleware (unhandled 500s).
SECURITY_HEADERS = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "X-Content-Type-Options": "nosniff",
}

#: Startup/shutdown hooks delivered by later work packages. They are resolved by
#: name so that this file never changes while the mission progresses (WP01 T002).
STARTUP_HOOKS = (
    "semantica.workbench.db.connection.open_workspace",  # WP02
    "semantica.workbench.auth.bootstrap",  # WP03
)
SHUTDOWN_HOOKS = ("semantica.workbench.db.connection.close_workspace",)  # WP02
_AUTH_MODULE = "semantica.workbench.auth"  # WP03

_DEFAULT_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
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
    """Return the single error shape: ``{"error": {"code", "message", "details"}}``."""
    return {"error": {"code": code, "message": message, "details": details}}


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """Return a JSON response carrying the unified error envelope.

    Args:
        status_code: HTTP status to answer with.
        code: Stable machine-readable error code (``EVIDENCE_CHANGED`` …).
        message: Human-readable explanation, safe to show in the UI.
        details: Optional structured details (never secrets).
        headers: Optional extra response headers.
    """
    return JSONResponse(
        status_code=status_code,
        content=error_body(code, message, details),
        headers=dict(headers) if headers else None,
        media_type=JSON_MEDIA_TYPE,
    )


class CharsetJSONResponse(JSONResponse):
    """JSON with the content type the contract requires (``charset=utf-8``)."""

    media_type = JSON_MEDIA_TYPE


class ApiError(HTTPException):
    """Raise this from routes/handlers to answer with the unified error envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(
            status_code=status_code,
            detail={"code": code, "message": message, "details": details},
            headers=dict(headers) if headers else None,
        )


def install_error_handlers(app: FastAPI) -> None:
    """Route every failure through the unified envelope, framework 404/405 included."""

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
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
            status_code=exc.status_code,
            content=body,
            headers=dict(exc.headers) if exc.headers else None,
            media_type=JSON_MEDIA_TYPE,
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
        # Produced by the outer ServerErrorMiddleware, outside LocalOnlyMiddleware,
        # so the policy headers are set here explicitly.
        return error_response(
            500,
            "INTERNAL_ERROR",
            "服务端错误",
            headers=SECURITY_HEADERS,
        )


# --------------------------------------------------------------------------- local only
def split_host(value: str) -> tuple[str, str | None]:
    """Parse a ``Host`` header strictly into ``(hostname, port)``.

    Anything a browser would never send — userinfo, several colons, stray text
    after ``]``, whitespace, a missing port — is malformed and yields
    ``("", None)`` so that the caller rejects it.

    Args:
        value: Raw ``Host`` header value.

    Returns:
        Lower-cased hostname and port (``None`` when absent), or ``("", None)``.
    """
    text = value.lower()
    if not text or text != text.strip() or any(ch.isspace() for ch in text):
        return "", None
    if text.startswith("["):
        hostname, bracket, rest = text[1:].partition("]")
        if not bracket or not hostname or any(c in hostname for c in "[] \t@/\\"):
            return "", None
        if rest == "":
            return hostname, None
        if rest.startswith(":") and rest[1:].isascii() and rest[1:].isdigit():
            return hostname, rest[1:]
        return "", None
    if any(c in text for c in "[]@/\\#?"):
        return "", None
    hostname, sep, port = text.rpartition(":")
    if sep:
        if not hostname or not port.isascii() or not port.isdigit():
            return "", None
        return hostname, port
    return text, None


def is_loopback_host(hostname: str) -> bool:
    """Return whether ``hostname`` is ``localhost`` or a loopback IP literal."""
    candidate = hostname.lower()
    if candidate == "localhost":
        return True
    try:
        return ipaddress.ip_address(candidate).is_loopback
    except ValueError:
        return False


def origin_allowed(origin: str, host_header: str, scheme: str) -> bool:
    """Return whether ``origin`` is exactly the request's own scheme and host."""
    parts = urlsplit(origin)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return False
    return parts.scheme == scheme and parts.netloc.lower() == host_header.lower()


def _request_origin_scheme(scope: Scope) -> str:
    scheme = str(scope.get("scheme", "http"))
    return {"ws": "http", "wss": "https"}.get(scheme, scheme)


def _header_values(scope: Scope, name: str) -> list[str]:
    return [
        value.decode("latin-1")
        for key, value in scope.get("headers", ())
        if key.decode("latin-1").lower() == name
    ]


class LocalOnlyMiddleware:
    """Reject non-local ``Host``/``Origin`` and add the content security policy.

    Pure ASGI (no ``BaseHTTPMiddleware``) so it also wraps static files, the
    event streams and any WebSocket route added by later work packages. Every
    HTTP response carries the policy: application responses and the rejections
    raised here via this wrapper, unhandled 500s via the error handler.
    Rejections are not audited: the request has not been authenticated yet
    (plan I-6).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        hosts = _header_values(scope, "host")
        origins = _header_values(scope, "origin")
        host = hosts[0] if len(hosts) == 1 else ""
        hostname, _ = split_host(host)
        rejection: tuple[str, str] | None = None
        if not hostname or not is_loopback_host(hostname):
            rejection = ("HOST_NOT_ALLOWED", "Host 不是本机的回环地址")
        elif origins and not (
            len(origins) == 1
            and origin_allowed(origins[0], host, _request_origin_scheme(scope))
        ):
            rejection = ("ORIGIN_NOT_ALLOWED", "跨源请求被拒绝")

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                mutable = MutableHeaders(scope=message)
                if "content-security-policy" not in mutable:
                    mutable["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
                mutable["X-Content-Type-Options"] = "nosniff"
            await send(message)

        if rejection is not None:
            if scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": 1008})
            else:
                await error_response(403, *rejection)(scope, receive, send_wrapper)
            return
        await self.app(scope, receive, send_wrapper)


# --------------------------------------------------------------------------- hooks
def _not_delivered(module_name: str, exc: ModuleNotFoundError) -> bool:
    """Return whether ``exc`` means "this (sub)package does not exist yet".

    A missing parent package reports the parent's name; a broken transitive
    import inside an existing module must never be mistaken for "not delivered".
    """
    missing = exc.name or ""
    return module_name == missing or module_name.startswith(missing + ".")


def _optional_module(module_name: str) -> ModuleType | None:
    """Import ``module_name``; ``None`` when its work package is not delivered."""
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if _not_delivered(module_name, exc):
            return None
        raise


def call_hook(dotted: str, settings: Settings) -> bool:
    """Call ``package.module.attribute(settings)``.

    Args:
        dotted: Fully qualified callable name.
        settings: Resolved settings handed to the hook.

    Returns:
        ``False`` when the owning work package is not delivered yet.

    Raises:
        AttributeError: The module exists but lacks the hook (a programming error).
    """
    module_name, _, attribute = dotted.rpartition(".")
    module = _optional_module(module_name)
    if module is None:
        return False
    getattr(module, attribute)(settings)
    return True


def _current_workspace(settings: Settings) -> object | None:
    """The workspace ``open_workspace`` registered for ``settings.root``.

    ``None`` while WP02's module is not delivered; the module itself decides
    what is open (one process, one workspace).
    """
    module = _optional_module("semantica.workbench.db.connection")
    if module is None:
        return None
    return module.current_workspace(settings.root)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    for hook in STARTUP_HOOKS:
        call_hook(hook, app.state.settings)
    app.state.workbench = _current_workspace(app.state.settings)
    try:
        yield
    finally:
        app.state.workbench = None  # no request may open a connection after this
        for hook in SHUTDOWN_HOOKS:
            call_hook(hook, app.state.settings)


def require_identity(
    request: Request, x_api_key: str | None = Header(default=None, alias="X-API-Key")
) -> object:
    """FastAPI dependency: the identity bound to the request's ``X-API-Key`` (WP03).

    Fail-closed: while the identity module is not delivered, every protected
    route answers 503 instead of letting requests through unauthenticated.

    Raises:
        ApiError: 503 when no identity module is configured yet.
    """
    auth = _optional_module(_AUTH_MODULE)
    if auth is None:
        raise ApiError(503, "IDENTITY_NOT_CONFIGURED", "服务端尚未配置任何身份")
    return auth.current_identity(request, x_api_key)


def identity_configured(settings: Settings) -> bool:
    """Return whether WP03's identity module is delivered and reports identities."""
    auth = _optional_module(_AUTH_MODULE)
    checker: Callable[[Settings], bool] | None = (
        getattr(auth, "is_configured", None) if auth is not None else None
    )
    return bool(checker(settings)) if checker is not None else False


# ---------------------------------------------------------------------- static pages
def default_frontend_dir() -> Path:
    return Path(__file__).resolve().parent / "static"


def frontend_available(frontend_dir: Path | None = None) -> bool:
    """Return whether the sibling frontend has been built into ``frontend_dir``."""
    return ((frontend_dir or default_frontend_dir()) / "index.html").is_file()


class _NonApiPath(Convertor):
    """Path segment converter that never matches ``api`` or ``api/…``."""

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
    root = frontend_dir.resolve()

    def no_cache(path: Path) -> FileResponse:
        return FileResponse(path, headers={"Cache-Control": "no-cache"})

    async def index_page() -> FileResponse:
        return no_cache(index)

    async def spa_fallback(path: str) -> FileResponse:
        # A real file at the static root (favicon, robots…) is served as is;
        # anything else is a deep link (e.g. /runs/<id>) for the frontend router.
        try:
            candidate = (root / path).resolve()
            if root in candidate.parents and candidate.is_file():
                return no_cache(candidate)
        except (OSError, ValueError):
            # NUL bytes, overlong names: a bad URL is a deep link, never an error.
            pass
        return no_cache(index)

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

    Returns:
        The configured FastAPI application.
    """
    settings = settings if settings is not None else load_settings()
    app = FastAPI(
        title="Semantica Workbench",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=_lifespan,
        default_response_class=CharsetJSONResponse,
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
    """Dependency: the resolved settings of this application."""
    return request.app.state.settings


def frontend_present(request: Request) -> bool:
    """Dependency: whether the frontend was built into the directory this app serves."""
    return frontend_available(request.app.state.frontend_dir)


class _NoRedirect(HTTPRedirectHandler):
    """The probe must talk to the configured endpoint only, never follow a redirect."""

    def redirect_request(  # type: ignore[override]
        self, req: UrlRequest, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        return None


_PROBE_OPENER = build_opener(ProxyHandler({}), _NoRedirect())


def probe_decision_model(base_url: str, timeout: float = 0.5) -> bool:
    """Ask the local decision model's ``/health``.

    Args:
        base_url: Configured endpoint (``decision_model_url``).
        timeout: Seconds to wait before calling it unavailable.

    Returns:
        ``True`` only when the endpoint answers 2xx. Never raises: no proxy,
        no redirects, and anything unreachable or malformed is "unavailable".
    """
    try:
        with _PROBE_OPENER.open(
            UrlRequest(base_url + "/health", method="GET"), timeout=timeout
        ) as response:
            return 200 <= response.status < 300
    except (OSError, http.client.HTTPException, ValueError):
        return False
