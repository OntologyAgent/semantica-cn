"""The risk policy: one human-edited file decides levels and approval counts.

The policy is loaded from bytes (the caller reads the file), validated
strictly — unknown keys, missing fields and a level that disagrees with its
approval count are errors, never silently ignored — and hashed. ``resolve``
is the only way to learn an action's level; a name the policy does not list
is an error, so a level claimed by a model or a tool never counts.

There is deliberately no function here that writes a policy. The
:class:`PolicyWatcher` notices a changed file, audits it through an injected
callback and reloads; nothing in ``domain/`` imports a repository.

"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from semantica.workbench.domain.models import ActionPolicy, RiskLevel, Role

DEFAULT_TIMEOUT_MINUTES = 15
DEFAULT_BATCH_THRESHOLD = 20
DEFAULT_DELEGATION = {"consecutive_approvals": 3, "per_run_cap": 5}

TOP_LEVEL_KEYS = ("defaults", "levels", "batch", "delegation", "actions")
LEVEL_KEYS = ("requires_approval", "required_approvals", "plan_approval_first")
ACTION_KEYS = ("risk_level", "required_role", "delegable", "source")
ACTION_OPTIONAL_KEYS = ("timeout_minutes",)

#: What each level means; the file must agree with it. One source: the enum.
LEVEL_APPROVALS = {level: level.default_approvals for level in RiskLevel}

SYSTEM_ACTOR = {"kind": "system"}


class PolicyError(ValueError):
    """The policy file is not a valid risk policy (the message names the spot)."""

    def __init__(self, message: str, *, path: str) -> None:
        super().__init__(f"{path}: {message}")
        self.path = path


@dataclass(frozen=True)
class PolicyDefaults:
    """Values that apply to every action unless it overrides them."""

    approval_timeout_minutes: int
    batch_threshold: int
    delegation_consecutive_approvals: int
    delegation_per_run_cap: int


@dataclass(frozen=True)
class RiskPolicy:
    """A validated policy plus the SHA-256 of the bytes it was loaded from."""

    path: str
    hash: str
    defaults: PolicyDefaults
    actions: dict[str, ActionPolicy]
    plan_approval_levels: frozenset[RiskLevel]

    def resolve(self, action: str) -> ActionPolicy:
        """The policy for ``action``; an unlisted name is an error, never a default.

        Raises:
            PolicyError: If the policy does not list ``action``.

        """
        try:
            return self.actions[action]
        except KeyError:
            raise PolicyError(
                f"action {action!r} is not in the policy; a tool or model cannot"
                f" assign a level",
                path=self.path,
            ) from None


def _require_mapping(value: Any, where: str, path: str) -> dict:
    if not isinstance(value, dict):
        raise PolicyError(f"{where} must be a mapping", path=path)
    return value


def _reject_unknown(
    mapping: dict, allowed: tuple[str, ...], where: str, path: str
) -> None:
    unknown = sorted(set(mapping) - set(allowed))
    if unknown:
        raise PolicyError(f"{where} has unknown keys {unknown}", path=path)


def _positive_int(value: Any, where: str, path: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise PolicyError(f"{where} must be a positive integer", path=path)
    return value


class _StrictLoader(yaml.SafeLoader):
    """``safe_load`` that refuses a duplicate mapping key instead of keeping the last
    one.
    """


def _construct_mapping(
    loader: yaml.SafeLoader, node: yaml.Node, deep: bool = False
) -> dict:
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate key {key!r}", key_node.start_mark
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_StrictLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping
)


def load_yaml(data: bytes | str) -> Any:
    """Parse YAML like ``yaml.safe_load``, but a duplicated key is an error."""
    return yaml.load(data, Loader=_StrictLoader)


def parse(data: bytes | str, *, path: str = "<policy>") -> dict[str, Any]:
    """Parse the YAML text; a syntax error or a duplicate key is a
    :class:`PolicyError`.
    """
    try:
        loaded = load_yaml(data)
    except yaml.YAMLError as exc:
        raise PolicyError(f"not valid YAML: {exc}", path=path) from None
    return _require_mapping(loaded, "the policy", path)


def _levels(section: Any, path: str) -> dict[str, Any]:
    levels = _require_mapping(section, "levels", path)
    _reject_unknown(levels, tuple(level.value for level in RiskLevel), "levels", path)
    missing = [level.value for level in RiskLevel if level.value not in levels]
    if missing:
        raise PolicyError(f"levels is missing {missing}", path=path)
    for name, body in levels.items():
        body = _require_mapping(body, f"levels.{name}", path)
        _reject_unknown(body, LEVEL_KEYS, f"levels.{name}", path)
        for key in LEVEL_KEYS:
            if key not in body:
                raise PolicyError(f"levels.{name} is missing {key}", path=path)
        level = RiskLevel(name)
        if body["required_approvals"] != LEVEL_APPROVALS[level]:
            raise PolicyError(
                f"levels.{name} needs exactly {LEVEL_APPROVALS[level]} approvals, "
                f"not {body['required_approvals']!r}",
                path=path,
            )
        if body["requires_approval"] is not level.requires_approval:
            raise PolicyError(
                f"levels.{name}: requires_approval must be {level.requires_approval}",
                path=path,
            )
        if name == "L3" and body["plan_approval_first"] is not True:
            raise PolicyError("levels.L3 must approve the plan first", path=path)
        if name != "L3" and body["plan_approval_first"] is not False:
            raise PolicyError(f"levels.{name} does not approve plans first", path=path)
    return levels


def load(data: bytes | str, *, path: str = "<policy>") -> RiskPolicy:
    """Validate ``data`` and return the policy with the SHA-256 of those bytes.

    Raises:
        PolicyError: On anything that is not a complete, consistent policy.

    """
    raw = data.encode("utf-8") if isinstance(data, str) else data
    document = parse(raw, path=path)
    _reject_unknown(document, TOP_LEVEL_KEYS, "the policy", path)
    missing = [key for key in TOP_LEVEL_KEYS if key not in document]
    if missing:
        raise PolicyError(f"the policy is missing {missing}", path=path)

    levels = _levels(document["levels"], path)

    defaults = _require_mapping(document["defaults"], "defaults", path)
    _reject_unknown(defaults, ("approval_timeout_minutes",), "defaults", path)
    timeout = _positive_int(
        defaults.get("approval_timeout_minutes"),
        "defaults.approval_timeout_minutes",
        path,
    )

    batch = _require_mapping(document["batch"], "batch", path)
    _reject_unknown(batch, ("threshold",), "batch", path)
    threshold = _positive_int(batch.get("threshold"), "batch.threshold", path)

    delegation = _require_mapping(document["delegation"], "delegation", path)
    _reject_unknown(delegation, tuple(DEFAULT_DELEGATION), "delegation", path)
    consecutive = _positive_int(
        delegation.get("consecutive_approvals"),
        "delegation.consecutive_approvals",
        path,
    )
    per_run_cap = _positive_int(
        delegation.get("per_run_cap"), "delegation.per_run_cap", path
    )

    actions_section = _require_mapping(document["actions"], "actions", path)
    actions: dict[str, ActionPolicy] = {}
    for name, body in actions_section.items():
        where = f"actions.{name}"
        body = _require_mapping(body, where, path)
        _reject_unknown(body, ACTION_KEYS + ACTION_OPTIONAL_KEYS, where, path)
        for key in ACTION_KEYS:
            if key not in body:
                raise PolicyError(f"{where} is missing {key}", path=path)
        try:
            level = RiskLevel(body["risk_level"])
        except ValueError:
            raise PolicyError(
                f"{where}: unknown risk level {body['risk_level']!r}", path=path
            ) from None
        try:
            role = Role(body["required_role"])
        except ValueError:
            raise PolicyError(
                f"{where}: unknown role {body['required_role']!r}", path=path
            ) from None
        if not isinstance(body["delegable"], bool):
            raise PolicyError(f"{where}: delegable must be true or false", path=path)
        if level is RiskLevel.L3 and body["delegable"]:
            raise PolicyError(f"{where}: an L3 action is never delegable", path=path)
        if not isinstance(body["source"], str) or not body["source"].strip():
            raise PolicyError(
                f"{where}: source must cite where the action comes from", path=path
            )
        minutes = timeout
        if "timeout_minutes" in body:
            minutes = _positive_int(
                body["timeout_minutes"], f"{where}.timeout_minutes", path
            )
        actions[name] = ActionPolicy(
            action=name,
            action_class=name,
            risk_level=level,
            requires_approval=level.requires_approval,
            required_role=role,
            required_approvals=LEVEL_APPROVALS[level],
            delegable=body["delegable"],
            timeout_minutes=minutes,
        )

    return RiskPolicy(
        path=path,
        hash=hashlib.sha256(raw).hexdigest(),
        defaults=PolicyDefaults(timeout, threshold, consecutive, per_run_cap),
        actions=actions,
        plan_approval_levels=frozenset(
            RiskLevel(name)
            for name, body in levels.items()
            if body["plan_approval_first"]
        ),
    )


def approvals_required(
    policy: RiskPolicy, action: str, *, delegation_active: bool
) -> int:
    """How many distinct approvers ``action`` needs right now.

    A delegable L2 action needs none while a delegation is in force; L3 and
    every non-delegable action never benefit from delegation.

    """
    resolved = policy.resolve(action)
    if delegation_active and resolved.delegable and resolved.risk_level is RiskLevel.L2:
        return 0
    return resolved.required_approvals


class PolicyWatcher:
    """Serves the current policy and notices the file changing on disk.

    Every call to :meth:`current` re-hashes the file. A change is audited
    first (``policy.changed_on_disk`` with the old and new hash) and only
    then loaded; a file that no longer validates — or can no longer be read —
    keeps the previous policy and is audited with ``outcome="error"``.
    Loading at start writes ``policy.loaded``.

    """

    def __init__(
        self,
        path: Path,
        on_event: Callable[..., None],
        *,
        loader: Callable[[bytes], RiskPolicy] | None = None,
        read: Callable[[], bytes],
    ) -> None:
        self.path = Path(path)
        self._on_event = on_event
        # The default loader records the watcher's path in the policy it builds.
        self._loader = loader or (lambda raw: load(raw, path=str(self.path)))
        self._read = read  # injected: domain/ never reads a file itself
        self._policy: RiskPolicy | None = None
        self._unreadable_events = 0

    @property
    def loaded(self) -> RiskPolicy | None:
        """The policy in force, or ``None`` before the first successful load."""
        return self._policy

    def load_initial(self) -> RiskPolicy:
        """Load at startup and audit ``policy.loaded``; an invalid file raises."""
        raw = self._read()
        policy = self._loader(raw)
        self._policy = policy
        self._emit("policy.loaded", {"hash": policy.hash}, "allowed")
        return policy

    def current(self) -> RiskPolicy:
        """The policy in force after checking the file; see the class docstring."""
        if self._policy is None:
            return self.load_initial()
        try:
            raw = self._read()
        except OSError as exc:
            # Unreadable (deleted, permissions): keep what we have, but say so
            # once per outage rather than silently.
            if self._unreadable_events == 0:
                self._unreadable_events += 1
                self._emit(
                    "policy.changed_on_disk",
                    {
                        "from": self._policy.hash,
                        "to": None,
                        "error": f"unreadable: {exc.__class__.__name__}",
                    },
                    "error",
                )
            return self._policy
        self._unreadable_events = 0
        new_hash = hashlib.sha256(raw).hexdigest()
        if new_hash == self._policy.hash:
            return self._policy
        try:
            new_policy = self._loader(raw)
        except PolicyError as exc:
            self._emit(
                "policy.changed_on_disk",
                {"from": self._policy.hash, "to": new_hash, "error": str(exc)},
                "error",
            )
            return self._policy
        old_hash = self._policy.hash
        self._emit(
            "policy.changed_on_disk",
            {"from": old_hash, "to": new_policy.hash},
            "allowed",
        )
        self._policy = new_policy
        return new_policy

    def _emit(self, action: str, detail: dict[str, Any], outcome: str) -> None:
        self._on_event(action, {"actor": SYSTEM_ACTOR, **detail}, outcome)


__all__ = [
    "DEFAULT_BATCH_THRESHOLD",
    "DEFAULT_DELEGATION",
    "DEFAULT_TIMEOUT_MINUTES",
    "LEVEL_APPROVALS",
    "PolicyError",
    "PolicyWatcher",
    "RiskPolicy",
    "approvals_required",
    "load",
    "load_yaml",
    "parse",
]
