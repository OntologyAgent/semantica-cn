"""Shared fixtures for workbench tests.

Tests never touch the developer's real ``~/.semantica/workbench``: every test
gets a throw-away workspace under ``tmp_path`` and settings built explicitly.
"""

from __future__ import annotations

import socket
from collections.abc import Callable
from pathlib import Path

import pytest

from semantica.workbench.settings import Settings


def closed_port() -> int:
    """A loopback port that is free right now (connections are refused instantly)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def make_settings(root: Path, **overrides: object) -> Settings:
    """Settings pinned to a dead decision-model endpoint so health is deterministic."""
    values: dict[str, object] = {
        "decision_model_url": f"http://127.0.0.1:{closed_port()}",
        "open_browser": False,
    }
    values.update(overrides)
    return Settings(root=root, **values)  # type: ignore[arg-type]


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    root.mkdir()
    return root


@pytest.fixture
def settings(workspace_root: Path) -> Settings:
    return make_settings(workspace_root)


@pytest.fixture
def client_factory(settings: Settings) -> Callable[..., object]:
    """Build a TestClient against the real ``create_app`` on a loopback base URL."""
    testclient = pytest.importorskip("fastapi.testclient")

    from semantica.workbench.app import create_app

    def factory(
        app_settings: Settings | None = None,
        *,
        client_kwargs: dict[str, object] | None = None,
        frontend_dir: Path | None = None,
    ) -> object:
        """``frontend_dir`` goes to ``create_app``; ``client_kwargs`` to the client."""
        app = create_app(app_settings or settings, frontend_dir=frontend_dir)
        return testclient.TestClient(
            app, base_url="http://127.0.0.1:8765", **(client_kwargs or {})
        )

    return factory


@pytest.fixture
def client(client_factory: Callable[..., object]) -> object:
    return client_factory()
