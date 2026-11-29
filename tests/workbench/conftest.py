"""Shared fixtures and helpers for workbench tests.

Tests never touch the developer's real ``~/.semantica/workbench``: the
``SEMANTICA_WORKBENCH_*`` variables are wiped for every test, and every test
gets a throw-away workspace under ``tmp_path`` with settings built explicitly.

Subprocess helpers (``child_env`` / ``start_child`` / ``wait_for_line``) exist
for the restart tests of later work packages: a child announces that it reached
an injection point by printing a known line, then the parent kills it.
"""

from __future__ import annotations

import contextlib
import io
import os
import socket
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from semantica.workbench.settings import ENV_PREFIX, Settings

if TYPE_CHECKING:  # pragma: no cover
    from fastapi.testclient import TestClient

# tests/workbench/<this file> -> workbench -> tests -> repository root
REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def isolated_workbench_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """No ``SEMANTICA_WORKBENCH_*`` leaks in from the developer's shell."""
    for name in list(os.environ):
        if name.startswith(ENV_PREFIX):
            monkeypatch.delenv(name)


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
    return tmp_path / "workspace"


@pytest.fixture
def settings(workspace_root: Path) -> Settings:
    workspace_root.mkdir(exist_ok=True)
    return make_settings(workspace_root)


@pytest.fixture
def client_factory(settings: Settings) -> Callable[..., TestClient]:
    """Build a TestClient against the real ``create_app`` on a loopback base URL.

    Skips (never fails) the tests that need the web stack when the optional
    ``workbench`` extra is absent; the standard-library-only guard tests still run.
    """
    testclient = pytest.importorskip("fastapi.testclient")
    from semantica.workbench.app import create_app

    class QuietClient(testclient.TestClient):
        """A ``TestClient`` whose app-start output (the keys bootstrap prints once)
        is captured in ``boot_output`` instead of the test runner's stdout."""

        boot_output: io.StringIO

        def __enter__(self) -> "QuietClient":
            self.boot_output = io.StringIO()
            self._redirect = contextlib.redirect_stdout(self.boot_output)
            self._redirect.__enter__()
            try:
                return super().__enter__()
            except BaseException:
                self._redirect.__exit__(None, None, None)
                raise

        def __exit__(self, *args: object) -> None:
            try:
                super().__exit__(*args)
            finally:
                self._redirect.__exit__(None, None, None)

    def factory(
        app_settings: Settings | None = None,
        *,
        client_kwargs: Mapping[str, object] | None = None,
        frontend_dir: Path | None = None,
    ) -> TestClient:
        """``frontend_dir`` goes to ``create_app``; ``client_kwargs`` to the client."""
        app = create_app(app_settings or settings, frontend_dir=frontend_dir)
        return QuietClient(
            app, base_url="http://127.0.0.1:8765", **dict(client_kwargs or {})
        )

    return factory


@pytest.fixture
def client(client_factory: Callable[..., TestClient]) -> TestClient:
    return client_factory()


# ----------------------------------------------------------------- subprocess helpers
def child_env(**extra: str) -> dict[str, str]:
    """Child environment: isolated like the tests, repo on ``PYTHONPATH``."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(ENV_PREFIX)}
    env["PYTHONPATH"] = str(REPO_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env.update(extra)
    return env


def start_child(script: str, *args: str) -> subprocess.Popen[str]:
    """Run ``python -c script args`` with stdout/stderr captured as text pipes."""
    return subprocess.Popen(
        [sys.executable, "-c", script, *args],
        cwd=REPO_ROOT,
        env=child_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def wait_for_line(
    proc: subprocess.Popen[str], needle: str, timeout: float = 60.0
) -> str:
    """Return the first stdout line containing ``needle``; fail loudly otherwise.

    stderr is drained concurrently so a chatty child cannot block on a full pipe;
    a child that exits before printing the needle fails immediately.

    Raises:
        AssertionError: If the child exited or ``timeout`` elapsed first; the
            child is killed and its stderr is included.
    """
    import threading

    found: list[str] = []
    errors: list[str] = []
    stop = threading.Event()

    def read_stdout() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            if needle in line:
                found.append(line)
                stop.set()
                return

    def drain_stderr() -> None:
        assert proc.stderr is not None
        read1 = getattr(proc.stderr, "read1", proc.stderr.read)
        while not stop.is_set():
            chunk = read1(4096)
            if not chunk:
                return
            errors.append(chunk)

    stdout_thread = threading.Thread(target=read_stdout, daemon=True)
    stderr_thread = threading.Thread(target=drain_stderr, daemon=True)
    stdout_thread.start()
    stderr_thread.start()
    deadline = time.monotonic() + timeout
    while not found and stdout_thread.is_alive() and time.monotonic() < deadline:
        time.sleep(0.02)
    stop.set()
    if not found:
        proc.kill()
        stderr_thread.join(1.0)
        raise AssertionError(
            f"child never printed {needle!r}; stderr:\n{''.join(errors)[-2000:]}"
        )
    return found[0]
