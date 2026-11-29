"""Settings for the workbench.

Precedence: environment variables > ``<workspace>/workspace.yaml`` > defaults.
Unknown keys are rejected in both sources rather than silently ignored, so a
typo never hides a misconfiguration. This module imports no web stack and no
kernel internals: it is safe to load before the optional ``workbench`` extra is
known to be installed.
"""

from __future__ import annotations

import ipaddress
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from types import MappingProxyType
from typing import Any
from urllib.parse import urlsplit

import yaml

ENV_PREFIX = "SEMANTICA_WORKBENCH_"
#: Kept from the plan's Technical Context (older than the generic prefix rule).
ROOT_ENV = "SEMANTICA_WORKBENCH_ROOT"
DECISION_URL_ENV = "SEMANTICA_WORKBENCH_DECISION_URL"
#: Flat settings that may also come from the environment (key -> variable).
ENV_KEYS: Mapping[str, str] = {
    "root": ROOT_ENV,
    "host": ENV_PREFIX + "HOST",
    "port": ENV_PREFIX + "PORT",
    "allowed_source_roots": ENV_PREFIX + "ALLOWED_SOURCE_ROOTS",
    "budget_cap": ENV_PREFIX + "BUDGET_CAP",
    "currency": ENV_PREFIX + "CURRENCY",
    "decision_model_url": DECISION_URL_ENV,
}
ENV_VARS = frozenset(ENV_KEYS.values())

WORKSPACE_FILE = "workspace.yaml"
CHAT_MODEL_KEYS = frozenset({"provider", "model", "base_url", "api_key_env"})
PRICING_KEYS = frozenset({"input", "output"})  # price per million tokens

DEFAULT_ROOT = Path("~/.semantica/workbench")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
DEFAULT_DECISION_URL = "http://127.0.0.1:8090"
DEFAULT_CURRENCY = "CNY"

#: How to build the frontend when it is missing (shared by the CLI and /api responses).
BUILD_INSTRUCTIONS = (
    "cd workbench && npm ci && npm run build",
    "产物写入 semantica/workbench/static/；重新启动 semantica-workbench 即可访问页面。",
)


class SettingsError(ValueError):
    """A setting is missing, malformed or unsafe to use."""


@dataclass(frozen=True)
class Settings:
    """Resolved configuration for one workbench process."""

    root: Path
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    allowed_source_roots: tuple[Path, ...] = ()
    #: ``None`` means "no budget"; ``0`` means a budget of zero.
    budget_cap: Decimal | None = None
    currency: str = DEFAULT_CURRENCY
    #: model name -> ``{"input": price, "output": price}`` per million tokens.
    pricing: Mapping[str, Mapping[str, Decimal]] = field(default_factory=dict)
    decision_model_url: str = DEFAULT_DECISION_URL
    #: provider / model / base_url / api_key_env — the secret itself never lives here.
    chat_model: Mapping[str, str] = field(default_factory=dict)
    open_browser: bool = True

    def __post_init__(self) -> None:
        # Frozen on the outside too: the mapping fields are made read-only proxies.
        object.__setattr__(
            self,
            "pricing",
            MappingProxyType(
                {k: MappingProxyType(dict(v)) for k, v in self.pricing.items()}
            ),
        )
        object.__setattr__(self, "chat_model", MappingProxyType(dict(self.chat_model)))

    @property
    def source_roots(self) -> tuple[Path, ...]:
        """Allowed source roots; defaults to ``<workspace>/sources``."""
        return self.allowed_source_roots or (self.root / "sources",)

    @property
    def is_loopback(self) -> bool:
        try:
            return ipaddress.ip_address(self.host).is_loopback
        except ValueError:
            return self.host.strip().lower() == "localhost"

    def require_loopback(self) -> None:
        """Refuse anything but a loopback bind (spec C-007: local only).

        Raises:
            SettingsError: When ``host`` is not a loopback address or ``localhost``.
        """
        if not self.is_loopback:
            raise SettingsError(
                f"监听地址 {self.host!r} 不是回环地址：工作台只允许本机访问，"
                "不能用 0.0.0.0 或对外地址（规格 C-007）"
            )

    @property
    def base_url(self) -> str:
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"http://{host}:{self.port}"


def _unknown_env_vars(env: Mapping[str, str]) -> list[str]:
    return sorted(k for k in env if k.startswith(ENV_PREFIX) and k not in ENV_VARS)


def workspace_file(root: Path) -> Path:
    return root / WORKSPACE_FILE


def _root(env: Mapping[str, str], overrides: Mapping[str, Any]) -> Path:
    # CLI flags arrive as None when unused; only a real value outranks the env.
    raw = overrides.get("root") or env.get(ROOT_ENV)
    if raw is None or raw == "":
        return DEFAULT_ROOT.expanduser()
    return Path(raw).expanduser()


def _read_workspace_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise SettingsError(f"{path.name} 不是合法的 YAML：{exc}") from exc
    if not isinstance(loaded, dict):
        raise SettingsError(
            f"{path.name} 的顶层必须是映射，而不是 {type(loaded).__name__}"
        )
    unknown = sorted(str(k) for k in loaded if k not in _ALL_KEYS)
    if unknown:
        raise SettingsError(f"{path.name} 含未知键：{', '.join(unknown)}")
    return {str(k): v for k, v in loaded.items()}


def _from_env(env: Mapping[str, str]) -> dict[str, Any]:
    values: dict[str, Any] = {}
    if env.get(ROOT_ENV):
        values["root"] = env[ROOT_ENV]
    if env.get(ENV_KEYS["host"]):
        values["host"] = env[ENV_KEYS["host"]]
    if env.get(ENV_KEYS["port"]):
        values["port"] = env[ENV_KEYS["port"]]
    if env.get(ENV_KEYS["allowed_source_roots"]):
        values["allowed_source_roots"] = env[ENV_KEYS["allowed_source_roots"]].split(
            os.pathsep
        )
    if env.get(ENV_KEYS["budget_cap"]):
        values["budget_cap"] = env[ENV_KEYS["budget_cap"]]
    if env.get(ENV_KEYS["currency"]):
        values["currency"] = env[ENV_KEYS["currency"]]
    if env.get(DECISION_URL_ENV):
        values["decision_model_url"] = env[DECISION_URL_ENV]
    return values


_ALL_KEYS = frozenset(ENV_KEYS) | {"pricing", "chat_model", "open_browser"}


def _decimal(name: str, raw: Any) -> Decimal:
    try:
        value = Decimal(str(raw))
    except InvalidOperation as exc:
        raise SettingsError(f"{name} 不是数字：{raw!r}") from exc
    if not value.is_finite():
        raise SettingsError(f"{name} 必须是有限数：{raw!r}")
    return value


def _port(raw: Any) -> int:
    try:
        port = int(raw)
    except (TypeError, ValueError) as exc:
        raise SettingsError(f"port 必须是整数：{raw!r}") from exc
    if not 1 <= port <= 65535:
        raise SettingsError(f"port 超出范围（1–65535）：{port}")
    return port


def _paths(name: str, raw: Any) -> tuple[Path, ...]:
    items = list(raw) if isinstance(raw, (list, tuple)) else [raw]
    roots = []
    for item in items:
        path = Path(str(item)).expanduser()
        if not path.is_absolute():
            raise SettingsError(f"{name} 必须是绝对路径：{item!r}")
        roots.append(path)
    return tuple(roots)


def _http_url(name: str, raw: Any) -> str:
    parts = urlsplit(str(raw))
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise SettingsError(f"{name} 必须是 http(s) 地址：{raw!r}")
    return str(raw).rstrip("/")


def _pricing(raw: Any) -> dict[str, dict[str, Decimal]]:
    if not isinstance(raw, dict):
        raise SettingsError("pricing 必须是映射：模型名 -> {input, output}")
    pricing: dict[str, dict[str, Decimal]] = {}
    for model, entry in raw.items():
        if not isinstance(entry, dict) or not entry:
            raise SettingsError(f"pricing.{model} 必须是非空映射")
        unknown = sorted(str(k) for k in entry if k not in PRICING_KEYS)
        if unknown:
            raise SettingsError(f"pricing.{model} 含未知键：{', '.join(unknown)}")
        prices = {k: _decimal(f"pricing.{model}.{k}", v) for k, v in entry.items()}
        if any(p < 0 for p in prices.values()):
            raise SettingsError(f"pricing.{model} 的单价不能为负")
        pricing[str(model)] = prices
    return pricing


def _chat_model(raw: Any) -> dict[str, str]:
    if not isinstance(raw, dict):
        raise SettingsError(
            "chat_model 必须是映射：provider / model / base_url / api_key_env"
        )
    unknown = sorted(str(k) for k in raw if k not in CHAT_MODEL_KEYS)
    if unknown:
        raise SettingsError(f"chat_model 含未知键：{', '.join(unknown)}")
    return {str(k): str(v) for k, v in raw.items()}


def load_settings(
    env: Mapping[str, str] | None = None,
    *,
    overrides: Mapping[str, Any] | None = None,
) -> Settings:
    """Resolve settings from ``env`` (default ``os.environ``) plus CLI ``overrides``.

    Precedence: overrides > environment > ``<workspace>/workspace.yaml`` > defaults.

    Args:
        env: Environment to read; ``None`` means the process environment.
        overrides: Values given on the command line. ``None`` entries are ignored.

    Returns:
        The resolved settings.

    Raises:
        SettingsError: On unknown keys, malformed values or unsafe settings.
    """
    env = os.environ if env is None else env
    overrides = overrides or {}
    unknown_overrides = sorted(k for k in overrides if k not in _ALL_KEYS)
    if unknown_overrides:
        raise SettingsError(f"未知的配置项：{', '.join(unknown_overrides)}")
    unknown_env = _unknown_env_vars(env)
    if unknown_env:
        raise SettingsError(
            f"未知的环境变量：{', '.join(unknown_env)}（前缀 {ENV_PREFIX}）"
        )

    root = _root(env, overrides)
    values: dict[str, Any] = {}
    values.update(_read_workspace_file(workspace_file(root)))
    values.update(_from_env(env))
    values.update({k: v for k, v in overrides.items() if v is not None})

    budget = values.get("budget_cap")
    if budget is not None and str(budget).strip() != "":
        budget = _decimal("budget_cap", budget)
        if budget < 0:
            raise SettingsError("budget_cap 不能为负")
    else:
        budget = None

    return Settings(
        root=root,
        host=str(values.get("host", DEFAULT_HOST)),
        port=_port(values.get("port", DEFAULT_PORT)),
        allowed_source_roots=_paths(
            "allowed_source_roots", values.get("allowed_source_roots", ())
        ),
        budget_cap=budget,
        currency=str(values.get("currency", DEFAULT_CURRENCY)),
        pricing=_pricing(values.get("pricing", {})),
        decision_model_url=_http_url(
            "decision_model_url", values.get("decision_model_url", DEFAULT_DECISION_URL)
        ),
        chat_model=_chat_model(values.get("chat_model", {})),
        open_browser=bool(values.get("open_browser", True)),
    )
