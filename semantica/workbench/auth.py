"""Key-based identities for a local, single-user workbench.

Who you are is decided only by the ``X-API-Key`` every request carries. Keys
are shown once — when they are generated — and only a salted PBKDF2 hash of
each is stored. Authentication failures never reach the audit chain (any web
page could otherwise flood an append-only table); they go to a bounded,
rate-limited run log that never contains key material.

The module also bootstraps a workspace at start: the preset identities, the
extra identities ``<root>/identities.yaml`` lists, and the risk policy copied
from the package and audited when it loads.

"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import os
import secrets
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from fastapi import Depends, Header, Request

from semantica.workbench.app import ApiError
from semantica.workbench.db.connection import (
    Workspace,
    current_workspace,
    immediate,
    open_workspace,
)
from semantica.workbench.db.ids import LENGTH as ULID_LENGTH
from semantica.workbench.db.ids import new_ulid
from semantica.workbench.domain.models import Identity, Role
from semantica.workbench.domain.risk_policy import PolicyWatcher, RiskPolicy, load_yaml
from semantica.workbench.domain.roles import PRESET_NAMES, PRESET_ROLES
from semantica.workbench.repositories.audit_events import AuditEventRepository
from semantica.workbench.repositories.identities import Identity as StoredIdentity
from semantica.workbench.repositories.identities import IdentityRepository

KEY_PREFIX = "wbk"
KEY_RANDOM_BYTES = 32
KEY_RANDOM_LENGTH = 43  # base64url of 32 bytes without padding
HASH_SCHEME = "pbkdf2_sha256"
SALT_BYTES = 16
DEFAULT_ITERATIONS = 200_000
VERIFICATION_BUDGET_MS = 50
POLICY_LOADED = "policy.loaded"
POLICY_CHANGED = "policy.changed_on_disk"
POLICY_RELPATH = Path("policy") / "risk_policy.yaml"
IDENTITIES_RELPATH = Path("identities.yaml")
LOG_WINDOW_S = 10.0

_log = logging.getLogger("semantica.workbench.auth")


# ------------------------------------------------------------------ keys and hashes
def generate_api_key(identity_id: str) -> str:
    """A new key for ``identity_id``: ``wbk_<ULID>_<43 base64url characters>``."""
    random = base64.urlsafe_b64encode(secrets.token_bytes(KEY_RANDOM_BYTES)).rstrip(
        b"="
    )
    return f"{KEY_PREFIX}_{identity_id}_{random.decode('ascii')}"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_api_key(
    key: str, *, iterations: int = DEFAULT_ITERATIONS, salt: bytes | None = None
) -> str:
    """Return ``pbkdf2_sha256$<iterations>$<salt>$<digest>`` — never the key."""
    salt = salt or secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", key.encode("utf-8"), salt, iterations)
    return f"{HASH_SCHEME}${iterations}${_b64(salt)}${_b64(digest)}"


def verify_api_key(key: str, stored: str) -> bool:
    """Check ``key`` against a stored hash with one PBKDF2 at the stored cost."""
    try:
        scheme, iterations, salt_b64, digest_b64 = stored.split("$")
        if scheme != HASH_SCHEME:
            return False
        actual = hashlib.pbkdf2_hmac(
            "sha256", key.encode("utf-8"), _unb64(salt_b64), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, _unb64(digest_b64))


def choose_iterations(target_ms: int = VERIFICATION_BUDGET_MS) -> int:
    """A round iteration count whose one verification takes at most ``target_ms``
    here.
    """
    probe, salt = secrets.token_bytes(16), secrets.token_bytes(SALT_BYTES)
    start = time.perf_counter()
    hashlib.pbkdf2_hmac("sha256", probe, salt, 20_000)
    seconds_per_20k = time.perf_counter() - start
    # Aim at 80 % of the budget and round down, so a verification under load
    # still stays inside it.
    budget = (target_ms / 1000) * 0.8
    rounds = int(budget / seconds_per_20k)  # how many 20 000-iteration units fit
    return max(1, rounds) * 20_000


class RolelessIdentity(Identity):
    """An identity whose roles were removed after its key was issued."""

    def __post_init__(
        self,
    ) -> None:  # the model insists on a role; this is the exception
        pass


def identity_id_of(key: str) -> str | None:
    """The identity a key claims to belong to (unverified), or ``None``."""
    # The random part may itself contain "_" (base64url), so only the first
    # separator after the prefix counts.
    if not isinstance(key, str) or not key.startswith(KEY_PREFIX + "_"):
        return None
    identity_id, sep, random = key[len(KEY_PREFIX) + 1 :].partition("_")
    if not sep or len(identity_id) != ULID_LENGTH or len(random) != KEY_RANDOM_LENGTH:
        return None
    return identity_id


# ------------------------------------------------------------------ bootstrap
@dataclass(frozen=True)
class BootstrapResult:
    """What a bootstrap did.

    Attributes:
        created: Identities created by this call.
        keys: Plaintext keys of ``created`` by identity id — lives only in this process.
        policy: The policy in force after loading.
        iterations: PBKDF2 iterations used for the keys created here.
        watcher: Serves the policy and reloads it when the file changes; also
            reachable later through :func:`policy_watcher`.

    """

    created: tuple[Identity, ...]
    keys: dict[str, str] = field(default_factory=dict, repr=False)
    policy: RiskPolicy | None = None
    iterations: int = DEFAULT_ITERATIONS
    watcher: PolicyWatcher | None = None


def extra_identities(path: Path) -> tuple[tuple[str, frozenset[Role]], ...]:
    """``(display_name, roles)`` pairs from ``identities.yaml``.

    A missing file means none. Duplicate keys are refused (the strict YAML
    loader), as in the policy file.

    Raises:
        ValueError: On a malformed, unreadable or duplicate-keyed file.

    """
    if not path.exists():
        return ()
    try:
        raw = path.read_bytes()
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"{path}: cannot be read ({exc.__class__.__name__})") from None
    try:
        document = load_yaml(raw) or {}
    except yaml.YAMLError as exc:
        raise ValueError(f"{path}: {exc}") from None
    if not isinstance(document, dict) or set(document) - {"identities"}:
        raise ValueError(
            f"{path}: expected a top-level 'identities' list and nothing else"
        )
    entries = document.get("identities") or []
    if not isinstance(entries, list):
        raise ValueError(f"{path}: 'identities' must be a list")
    result: list[tuple[str, frozenset[Role]]] = []
    for index, entry in enumerate(entries):
        where = f"identities[{index}]"
        if not isinstance(entry, dict) or set(entry) != {"display_name", "roles"}:
            raise ValueError(f"{where}: exactly display_name and roles")
        name, roles = entry["display_name"], entry["roles"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{where}: display_name must be a non-empty string")
        if not isinstance(roles, list) or not roles:
            raise ValueError(f"{where}: roles must be a non-empty list")
        try:
            result.append((name.strip(), frozenset(Role(role) for role in roles)))
        except ValueError as exc:
            raise ValueError(f"{where}: {exc}") from None
    return tuple(result)


def _to_domain(stored: Any) -> Identity:
    return Identity(
        stored.id,
        stored.display_name,
        frozenset(Role(role) for role in stored.roles),
        stored.api_key_hash,
        stored.is_preset,
    )


def bootstrap(
    settings: Any, *, out: Any = None, now: Callable[[], datetime] | None = None
) -> BootstrapResult:
    """Create what a first start needs; print new keys once, then commit their hashes.

    Presets (建模者, 评审者, 发布者) are created only when the database holds
    no identity at all. Identities that ``identities.yaml`` lists and the
    database lacks (matched by display name) are created on every start that
    still lacks them. The default risk policy is copied into the workspace
    when absent and loaded through a :class:`PolicyWatcher`, which audits
    ``policy.loaded``.

    Keys are printed *before* their hashes are committed, so a crash in
    between costs a second printing — never a stored hash nobody has seen.

    Args:
        settings: Resolved settings (``settings.root`` is the workspace).
        out: Where plaintext keys go; ``sys.stdout`` when ``None``.
        now: Clock for audit timestamps.

    """
    stream = sys.stdout if out is None else out
    clock = now or (lambda: datetime.now(timezone.utc))
    workspace: Workspace = open_workspace(settings.root)
    conn = workspace.connect()
    try:
        repo = IdentityRepository(conn)
        existing = repo.list()
        wanted: list[tuple[str, str, frozenset[Role], bool]] = []
        if not existing:  # first start: the three presets
            for key in PRESET_ROLES:
                wanted.append((new_ulid(), PRESET_NAMES[key], PRESET_ROLES[key], True))
        present = {identity.display_name for identity in existing}
        wanted += [
            (new_ulid(), name, roles, False)
            for name, roles in extra_identities(workspace.root / IDENTITIES_RELPATH)
            if name not in present
        ]
        iterations = choose_iterations() if wanted else DEFAULT_ITERATIONS
        keys = {
            identity_id: generate_api_key(identity_id)
            for identity_id, _, _, _ in wanted
        }
        for identity_id, name, _, _ in wanted:  # printed before anything is committed
            print(
                f"{name}\t{identity_id}\t{keys[identity_id]}", file=stream, flush=True
            )
        hashes = {
            identity_id: hash_api_key(keys[identity_id], iterations=iterations)
            for identity_id, _, _, _ in wanted
        }
        created = tuple(
            Identity(identity_id, name, roles, "", is_preset=preset)
            for identity_id, name, roles, preset in wanted
        )
        with immediate(conn):
            for identity in created:
                repo.insert(
                    StoredIdentity(
                        identity.id,
                        identity.display_name,
                        hashes[identity.id],  # the repository row: hash before roles
                        sorted(role.value for role in identity.roles),
                        identity.is_preset,
                    )
                )

        policy_path = workspace.root / POLICY_RELPATH
        policy_path.parent.mkdir(parents=True, exist_ok=True)
        if not policy_path.exists():
            # Atomic: a crash mid-copy leaves no truncated file behind.
            staging = policy_path.with_name(policy_path.name + ".partial")
            staging.write_bytes(
                (
                    Path(__file__).parent / "policy" / "risk_policy.default.yaml"
                ).read_bytes()
            )
            os.replace(staging, policy_path)

        watcher = PolicyWatcher(
            policy_path,
            on_event=policy_auditor(settings, clock=clock),
            read=policy_path.read_bytes,
        )
        policy = watcher.load_initial()
        _watchers[str(workspace.root)] = watcher
        return BootstrapResult(created, keys, policy, iterations, watcher)
    finally:
        conn.close()


def policy_auditor(
    settings: Any, *, clock: Callable[[], datetime] | None = None
) -> Callable[[str, dict[str, Any], str], None]:
    """The callback the :class:`PolicyWatcher` audits through.

    Every event opens its own short-lived connection: the watcher outlives the
    bootstrap's connection, and a later package that calls
    :func:`policy_watcher` needs no repository of its own.

    """
    now = clock or (lambda: datetime.now(timezone.utc))
    root = Path(settings.root).expanduser().resolve()

    def on_event(action: str, detail: dict[str, Any], outcome: str) -> None:
        workspace = current_workspace(root)
        if workspace is None:  # closed meanwhile: nothing to audit into
            return
        conn = workspace.connect()
        try:
            with immediate(conn):
                AuditEventRepository(conn).append(
                    action=action,
                    object_type="policy",
                    object_id=str(POLICY_RELPATH),
                    outcome=outcome,
                    detail=detail,
                    created_at=now().isoformat(),
                    policy_hash=detail.get("to") or detail.get("hash"),
                )
        finally:
            conn.close()

    return on_event


# The watchers made by :func:`bootstrap`, by resolved workspace root.
_watchers: dict[str, PolicyWatcher] = {}


def policy_watcher(settings: Any) -> PolicyWatcher | None:
    """The running application's :class:`PolicyWatcher` for ``settings``, or
    ``None`` before the workspace was bootstrapped in this process. Its
    ``current()`` is how a later package learns the policy in force and
    reloads it when the file changed.
    """
    return _watchers.get(str(Path(settings.root).expanduser().resolve()))


def is_configured(settings: Any) -> bool:
    """Whether the workspace holds at least one identity — WP01's health wiring.

    Never bootstraps. ``False`` when the workspace is not open or cannot be
    read: health then says "not configured", which is the fail-closed answer.

    """
    workspace = current_workspace(Path(settings.root).expanduser().resolve())
    if workspace is None:
        return False
    conn = workspace.connect()
    try:
        return IdentityRepository(conn).count() > 0
    except Exception:  # noqa: BLE001 - any read failure means "not configured"
        return False
    finally:
        conn.close()


# ------------------------------------------------------------------ request identity
class ThrottledLog:
    """At most one warning per source per window; bounded by forgetting stale
    sources.
    """

    def __init__(self, window_s: float = LOG_WINDOW_S) -> None:
        self.window_s = window_s
        self._last: dict[str, float] = {}

    def warn(self, source: str, message: str) -> None:
        now = time.monotonic()
        if len(self._last) > 1000:  # keep the map bounded
            self._last = {
                k: v for k, v in self._last.items() if now - v < self.window_s
            }
        last = self._last.get(source)
        if last is not None and now - last < self.window_s:
            return
        self._last[source] = now
        _log.warning("%s: %s", source, message)


_denials = ThrottledLog()


def authenticate(conn: Any, api_key: str) -> Identity | None:
    """The identity behind ``api_key`` or ``None``; one PBKDF2 for a well-formed key."""
    identity_id = identity_id_of(api_key)
    if identity_id is None:
        return None
    stored = IdentityRepository(conn).get(identity_id)
    if (
        stored is None
        or not stored.api_key_hash
        or not verify_api_key(api_key, stored.api_key_hash)
    ):
        return None
    if not stored.roles:  # a valid key that allows nothing: 403, not an error
        return RolelessIdentity(
            stored.id,
            stored.display_name,
            frozenset(),
            stored.api_key_hash,
            stored.is_preset,
        )
    return _to_domain(stored)


def current_identity(
    request: Request, x_api_key: str | None = Header(default=None, alias="X-API-Key")
) -> Identity:
    """FastAPI dependency: the identity behind the request's ``X-API-Key``.

    401 without a usable key, 503 when no identity is configured yet, 403 when
    the identity has no role. Failures are logged (throttled, no key material)
    and never audited.

    """
    workspace = getattr(request.app.state, "workbench", None)
    if workspace is None:
        raise ApiError(503, "WORKSPACE_NOT_OPEN", "工作区尚未打开")
    source = request.client.host if request.client else "unknown"
    conn = workspace.connect()
    try:
        repo = IdentityRepository(conn)
        if repo.count() == 0:
            _denials.warn(source, "request without any configured identity")
            raise ApiError(503, "IDENTITY_NOT_CONFIGURED", "服务端尚未配置任何身份")
        identity = authenticate(conn, x_api_key) if x_api_key else None
    finally:
        conn.close()
    if identity is None:
        _denials.warn(source, "request with a missing or invalid key")
        raise ApiError(401, "UNAUTHORIZED", "密钥缺失或不正确")
    if not identity.roles:
        _denials.warn(source, "request from an identity without roles")
        raise ApiError(403, "FORBIDDEN_ROLE", "当前身份没有任何角色")
    return identity


def require_role(*roles: Role | str) -> Callable[..., Identity]:
    """A dependency that additionally demands one of ``roles`` (403
    ``FORBIDDEN_ROLE``).
    """
    wanted = frozenset(Role(role) for role in roles)

    def dependency(identity: Identity = Depends(current_identity)) -> Identity:
        if not wanted & identity.roles:
            raise ApiError(403, "FORBIDDEN_ROLE", "当前身份不具备所需角色")
        return identity

    return dependency


__all__ = [
    "BootstrapResult",
    "POLICY_CHANGED",
    "POLICY_LOADED",
    "ThrottledLog",
    "authenticate",
    "bootstrap",
    "choose_iterations",
    "current_identity",
    "extra_identities",
    "generate_api_key",
    "hash_api_key",
    "identity_id_of",
    "is_configured",
    "policy_auditor",
    "policy_watcher",
    "require_role",
    "verify_api_key",
]
