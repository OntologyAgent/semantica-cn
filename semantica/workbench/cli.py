"""``semantica-workbench`` — start the ontology modeling workbench.

Only ``click`` and :mod:`semantica.workbench.settings` are imported at module
level: ``--help`` must stay fast (charter: CLI under 2 seconds) and the web
stack is an optional extra that may legitimately be absent.
"""

from __future__ import annotations

import threading
import webbrowser
from pathlib import Path
from types import ModuleType

import click

from semantica.workbench.settings import (
    BUILD_INSTRUCTIONS,
    SettingsError,
    load_settings,
)

INSTALL_HINT = (
    'pip install "semantica-cn[workbench]"'
    '   # 开发环境：uv pip install -e ".[workbench]"'
)
_MISSING_FRONTEND = (
    "未找到前端产物：服务以仅接口模式启动（/api/* 可用，页面路径返回 503）。构建前端："
)
BUILD_HINT = "\n".join(
    [_MISSING_FRONTEND, *(f"  {step}" for step in BUILD_INSTRUCTIONS)]
)

_WEB_MODULES = frozenset({"fastapi", "starlette", "uvicorn"})


def web_stack() -> tuple[ModuleType, ModuleType] | None:
    """Return ``(fastapi, uvicorn)``, or ``None`` when the extra is not installed.

    Only a missing web package means "extra not installed"; any other import
    error inside an installed package is real and must surface.
    """
    try:
        import fastapi
        import uvicorn
    except ModuleNotFoundError as exc:
        if (exc.name or "").split(".")[0] in _WEB_MODULES:
            return None
        raise
    return fastapi, uvicorn


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option("--host", default=None, help="监听地址，只允许回环地址（默认取配置）。")
@click.option("--port", type=int, default=None, help="监听端口（默认取配置）。")
@click.option(
    "--workspace",
    "root",
    type=click.Path(path_type=Path),
    default=None,
    help="工作区根目录（默认 ~/.semantica/workbench，或环境变量 SEMANTICA_WORKBENCH_ROOT）。",
)
@click.option(
    "--no-browser", is_flag=True, default=False, help="启动后不在浏览器里打开页面。"
)
def main(
    host: str | None, port: int | None, root: Path | None, no_browser: bool
) -> None:
    """启动 Semantica 本体建模工作台（本地单用户，仅本机可访问）。"""
    try:
        settings = load_settings(
            overrides={
                "host": host,
                "port": port,
                "root": root,
                "open_browser": False if no_browser else None,
            }
        )
        settings.require_loopback()
    except SettingsError as exc:
        click.echo(f"配置错误：{exc}", err=True)
        raise SystemExit(2) from None

    stack = web_stack()
    if stack is None:
        click.echo(
            "工作台需要的可选依赖没有安装。安装后再试：\n  " + INSTALL_HINT, err=True
        )
        raise SystemExit(1)
    _, uvicorn = stack

    from semantica.workbench.app import create_app, frontend_available

    has_frontend = frontend_available()
    if not has_frontend:
        click.echo(BUILD_HINT, err=True)
    app = create_app(settings)
    if settings.open_browser and has_frontend:
        # Nothing to open in API-only mode.
        url = settings.base_url
        # Give the server a moment to bind before the browser asks for the page.
        opener = threading.Timer(1.0, webbrowser.open, args=(url,))
        opener.daemon = True
        opener.start()
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level="info",
        proxy_headers=False,  # local-only tool: there is no trusted proxy
    )


if __name__ == "__main__":  # pragma: no cover
    main()
