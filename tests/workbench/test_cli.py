"""Entry point and settings (WP01 T001): lazy CLI, guarded web stack, strict config."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import click
import pytest

if TYPE_CHECKING:  # pragma: no cover
    from fastapi import FastAPI
from click.testing import CliRunner

from semantica.workbench import settings as settings_module
from semantica.workbench.cli import main
from semantica.workbench.settings import (
    DEFAULT_PORT,
    Settings,
    SettingsError,
    load_settings,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
#: Modules the CLI must not import at module level (web stack + heavy kernel parts).
HEAVY_MODULES = (
    "fastapi",
    "uvicorn",
    "pydantic",
    "torch",
    "transformers",
    "numpy",
    "pandas",
)

#: Chartered CLI budget (``.kittify/charter``: CLI operations under 2 seconds).
CLI_BUDGET_SECONDS = 2.0


def _run(code: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _loaded_heavy_modules() -> list[str]:
    code = (
        "import sys, json\n"
        "import semantica.workbench.cli, semantica.workbench.settings\n"
        f"loaded = [m for m in sys.modules if m.split('.')[0] in {HEAVY_MODULES!r}]\n"
        "print(json.dumps(sorted(loaded)))\n"
    )
    proc = _run(code)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_importing_the_cli_loads_no_web_stack_and_no_kernel() -> None:
    assert (
        _loaded_heavy_modules() == []
    ), "the CLI must stay lazy: web stack loads only when serving"


def test_help_is_fast_and_lists_the_options() -> None:
    start = time.perf_counter()
    proc = _run(
        "import sys\n"
        "from click.testing import CliRunner\n"
        "from semantica.workbench.cli import main\n"
        "result = CliRunner().invoke(main, ['--help'])\n"
        "sys.stdout.write(result.output)\n"
        "sys.exit(result.exit_code)\n"
    )
    elapsed = time.perf_counter() - start
    assert proc.returncode == 0, proc.stderr + proc.stdout
    for option in ("--host", "--port", "--workspace", "--no-browser"):
        assert option in proc.stdout
    assert (
        elapsed < CLI_BUDGET_SECONDS
    ), f"--help took {elapsed:.2f}s (charter budget {CLI_BUDGET_SECONDS}s)"


def test_missing_web_stack_gives_an_install_hint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("semantica.workbench.cli.web_stack", lambda: None)
    result = CliRunner().invoke(main, ["--workspace", str(tmp_path), "--no-browser"])
    assert result.exit_code == 1
    assert "[workbench]" in result.output
    assert "Traceback" not in result.output


def test_non_loopback_bind_is_refused_before_serving(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Guard against a regression of the guard: never really bind 0.0.0.0.
    monkeypatch.setattr("semantica.workbench.cli.web_stack", lambda: None)
    result = CliRunner().invoke(
        main, ["--workspace", str(tmp_path), "--host", "0.0.0.0"]
    )
    assert result.exit_code == 2
    assert "回环" in result.output


# --------------------------------------------------------------------------- settings
def test_defaults_come_from_defaults_then_file_then_env(tmp_path: Path) -> None:
    (tmp_path / "workspace.yaml").write_text(
        "port: 9000\ncurrency: USD\npricing:\n  demo-model:\n"
        '    input: "1.5"\n    output: "2"\n',
        encoding="utf-8",
    )
    from_file = load_settings({}, overrides={"root": tmp_path})
    assert from_file.port == 9000 and from_file.currency == "USD"
    assert from_file.pricing["demo-model"]["input"] == Decimal("1.5")
    assert from_file.budget_cap is None and from_file.decision_model_url.endswith(
        ":8090"
    )
    from_env = load_settings(
        {"SEMANTICA_WORKBENCH_PORT": "9100"}, overrides={"root": tmp_path}
    )
    assert from_env.port == 9100, "environment must win over workspace.yaml"
    defaults = load_settings({}, overrides={"root": tmp_path / "elsewhere"})
    assert defaults.port == DEFAULT_PORT and defaults.currency == "CNY"


def test_unknown_keys_are_rejected(tmp_path: Path) -> None:
    (tmp_path / "workspace.yaml").write_text("por t: 1\n", encoding="utf-8")
    with pytest.raises(SettingsError, match="未知键"):
        load_settings({}, overrides={"root": tmp_path})
    (tmp_path / "workspace.yaml").unlink()
    with pytest.raises(SettingsError, match="SEMANTICA_WORKBENCH_TYPO"):
        load_settings({"SEMANTICA_WORKBENCH_TYPO": "1"}, overrides={"root": tmp_path})
    with pytest.raises(SettingsError, match="未知的配置项"):
        load_settings({}, overrides={"root": tmp_path, "nope": 1})


@pytest.mark.parametrize(
    ("content", "fragment"),
    [
        ("port: 70000\n", "port 超出范围"),
        ("budget_cap: -1\n", "budget_cap 不能为负"),
        ("decision_model_url: ftp://x\n", "http"),
        ("pricing:\n  m:\n    other: 1\n", "pricing.m 含未知键"),
        ("chat_model:\n  api_key: sk-live\n", "chat_model 含未知键"),
        ("- just\n- a list\n", "顶层必须是映射"),
        ("allowed_source_roots: relative/path\n", "绝对路径"),
    ],
)
def test_malformed_values_are_rejected(
    tmp_path: Path, content: str, fragment: str
) -> None:
    (tmp_path / "workspace.yaml").write_text(content, encoding="utf-8")
    with pytest.raises(SettingsError, match=fragment):
        load_settings({}, overrides={"root": tmp_path})


def test_zero_budget_is_a_budget_and_loopback_is_enforced(tmp_path: Path) -> None:
    zero = load_settings(
        {"SEMANTICA_WORKBENCH_BUDGET_CAP": "0"}, overrides={"root": tmp_path}
    )
    assert zero.budget_cap == Decimal(0), "0 must not be confused with 'no budget'"
    assert zero.is_loopback and zero.base_url == "http://127.0.0.1:8765"
    zero.require_loopback()
    public = load_settings({}, overrides={"root": tmp_path, "host": "0.0.0.0"})
    assert not public.is_loopback
    with pytest.raises(SettingsError, match="C-007"):
        public.require_loopback()


def _fake_server(
    events: list[tuple[Settings, dict[str, object]]],
) -> tuple[object, object]:
    def run(app: FastAPI, **kwargs: object) -> None:
        events.append((app.state.settings, kwargs))

    import types

    return object(), types.SimpleNamespace(run=run)


def test_workspace_root_env_var_is_honoured_by_the_entry_point(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regression (review cycle 1): a None CLI flag used to hide the env var."""
    pytest.importorskip("fastapi")
    from semantica.workbench import cli

    events: list[tuple[Settings, dict[str, object]]] = []
    monkeypatch.setenv("SEMANTICA_WORKBENCH_ROOT", str(tmp_path / "from-env"))
    monkeypatch.setattr(cli, "web_stack", lambda: _fake_server(events))
    result = CliRunner().invoke(cli.main, ["--no-browser"])
    assert result.exit_code == 0, result.output
    assert events[0][0].root == tmp_path / "from-env"
    assert events[0][1]["proxy_headers"] is False
    explicit = CliRunner().invoke(
        cli.main, ["--no-browser", "--workspace", str(tmp_path / "flag")]
    )
    assert explicit.exit_code == 0
    assert events[1][0].root == tmp_path / "flag", "the flag outranks the env var"


def test_web_stack_only_swallows_a_missing_web_package(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import builtins

    from semantica.workbench import cli

    real_import = builtins.__import__

    def broken_inner(name: str, *args: Any, **kwargs: Any) -> object:
        if name == "fastapi":
            raise ModuleNotFoundError("inner_missing", name="inner_missing")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", broken_inner)
    with pytest.raises(ModuleNotFoundError, match="inner_missing"):
        cli.web_stack()

    monkeypatch.setitem(sys.modules, "uvicorn", None)
    monkeypatch.setattr(builtins, "__import__", real_import)
    assert cli.web_stack() is None, "a missing uvicorn means the extra is not installed"


class _SyncTimer:
    """Runs the browser opener immediately: no assertion may race a 1-second timer."""

    instances: list[_SyncTimer] = []

    def __init__(self, interval: float, function: object, args: tuple = ()) -> None:
        self.function, self.args = function, args
        _SyncTimer.instances.append(self)

    daemon = False

    def start(self) -> None:
        self.function(*self.args)  # type: ignore[operator]


def _run_main(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *args: str
) -> tuple[click.testing.Result, list[dict]]:
    """Invoke the entry point without a server.

    Returns:
        The click result (stdout/stderr captured) and what the stubs recorded:
        uvicorn.run's keyword arguments plus any ``{"opened": url}``.
    """
    pytest.importorskip("fastapi")
    from semantica.workbench import cli

    seen: list[dict] = []
    fake_uvicorn = SimpleNamespace(run=lambda a, **kw: seen.append(kw))
    monkeypatch.setattr(cli, "web_stack", lambda: (object(), fake_uvicorn))
    monkeypatch.setattr(cli.threading, "Timer", _SyncTimer)
    monkeypatch.setattr(
        cli.webbrowser, "open", lambda url: seen.append({"opened": url})
    )
    result = CliRunner().invoke(cli.main, ["--workspace", str(tmp_path), *args])
    assert result.exit_code == 0, result.output
    return result, seen


def _opened(seen: list[dict]) -> bool:
    return any("opened" in event for event in seen)


def test_api_only_mode_reports_how_to_build_and_opens_no_browser(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pytest.importorskip("fastapi")  # before touching semantica.workbench.app
    from semantica.workbench import cli

    monkeypatch.setattr(
        "semantica.workbench.app.frontend_available", lambda *a, **k: False
    )
    result, _ = _run_main(monkeypatch, tmp_path, "--no-browser")
    assert cli.BUILD_HINT.splitlines()[0] in result.output
    result, seen = _run_main(monkeypatch, tmp_path)
    assert not _opened(seen), "nothing to open without pages"
    assert "proxy_headers" in seen[-1] and seen[-1]["proxy_headers"] is False
    assert seen[-1]["host"] == "127.0.0.1"


def test_browser_opens_only_with_pages_and_without_no_browser(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pytest.importorskip("fastapi")  # before touching semantica.workbench.app
    monkeypatch.setattr(
        "semantica.workbench.app.frontend_available", lambda *a, **k: True
    )
    _, seen = _run_main(monkeypatch, tmp_path)
    assert _opened(seen) and seen[0] == {"opened": "http://127.0.0.1:8765"}
    _, seen = _run_main(monkeypatch, tmp_path, "--no-browser")
    assert not _opened(seen)


def test_settings_survive_deepcopy_and_pickle(tmp_path: Path) -> None:
    """Later work packages pass settings to child processes (N5)."""
    import copy
    import dataclasses
    import pickle

    (tmp_path / "workspace.yaml").write_text(
        "pricing:\n  demo-model:\n    input: '1.5'\n    output: '2'\n"
        "chat_model:\n  provider: demo\n  model: demo-1\n",
        encoding="utf-8",
    )
    settings = load_settings({}, overrides={"root": tmp_path})
    for clone in (copy.deepcopy(settings), pickle.loads(pickle.dumps(settings))):
        assert clone == settings
        assert dict(clone.pricing["demo-model"]) == {
            "input": Decimal("1.5"),
            "output": Decimal(2),
        }
        assert dict(clone.chat_model) == {"provider": "demo", "model": "demo-1"}
    assert dataclasses.asdict(settings)["root"] == tmp_path


@pytest.mark.parametrize("blank", ["   ", "\t", " \n "])
def test_blank_workspace_root_env_falls_back_to_the_default(blank: str) -> None:
    """A whitespace-only SEMANTICA_WORKBENCH_ROOT must fall back, not go relative."""
    settings = load_settings({"SEMANTICA_WORKBENCH_ROOT": blank})
    assert settings.root == settings_module.DEFAULT_ROOT.expanduser()
