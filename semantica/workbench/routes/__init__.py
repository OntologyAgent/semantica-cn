"""Route modules are discovered, never registered by hand.

Every ``*.py`` next to this file that defines ``router`` (an ``APIRouter``) is
included in the application in module-name order. Names starting with ``_`` are
private helpers. A module that fails to import or lacks ``router`` aborts
start-up: a route that silently disappears is worse than a loud failure.
"""

from __future__ import annotations

import importlib
from pathlib import Path

from fastapi import APIRouter, FastAPI

ROUTER_ATTRIBUTE = "router"


def route_module_names(package_dir: Path | None = None) -> list[str]:
    """Sorted public module names in the routes package."""
    directory = Path(__file__).resolve().parent if package_dir is None else package_dir
    return sorted(p.stem for p in directory.glob("*.py") if not p.stem.startswith("_"))


def load_router(module_name: str, package: str | None = None) -> APIRouter:
    module = importlib.import_module(f"{package or __name__}.{module_name}")
    router = getattr(module, ROUTER_ATTRIBUTE, None)
    if not isinstance(router, APIRouter):
        raise RuntimeError(
            f"route module {module.__name__} does not define `router` (APIRouter)"
        )
    return router


def register_routers(
    app: FastAPI, package_dir: Path | None = None, package: str | None = None
) -> list[str]:
    """Include every route module; returns the registered module names."""
    registered: list[str] = []
    for name in route_module_names(package_dir):
        app.include_router(load_router(name, package))
        registered.append(name)
    return registered
