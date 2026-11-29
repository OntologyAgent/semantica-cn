"""Risk policy (T016): the file is the only source; nothing here edits it."""

from __future__ import annotations

import inspect
import re
from pathlib import Path

import pytest

from semantica.workbench.domain import risk_policy as rp
from semantica.workbench.domain.models import RiskLevel, Role

DEFAULT = Path(rp.__file__).parents[1] / "policy" / "risk_policy.default.yaml"
TEXT = DEFAULT.read_text(encoding="utf-8")

#: Golden rows copied from contracts/rest-api.md and data-model.md.
GOLDEN = {
    # action: (level, role, approvals, delegable)
    "run_quality": (RiskLevel.L0, Role.modeler, 0, False),
    "open_source": (RiskLevel.L0, Role.modeler, 0, False),
    "open_snapshot": (RiskLevel.L0, Role.modeler, 0, False),
    "ask": (RiskLevel.L0, Role.modeler, 0, False),
    "run_generation": (RiskLevel.L1, Role.modeler, 0, False),
    "ingest": (RiskLevel.L1, Role.modeler, 0, False),
    "text_generation": (RiskLevel.L1, Role.modeler, 0, False),
    "edit_draft": (RiskLevel.L1, Role.modeler, 0, False),
    "create_change_set": (RiskLevel.L1, Role.modeler, 0, False),
    "publish": (RiskLevel.L2, Role.publisher, 1, False),
    "submit_change_set": (RiskLevel.L2, Role.modeler, 1, False),
    "export_delivery": (RiskLevel.L2, Role.publisher, 1, True),
    "delete_class": (RiskLevel.L2, Role.modeler, 1, True),
    "adjudicate": (RiskLevel.L2, Role.reviewer, 1, False),
    "batch": (RiskLevel.L3, Role.reviewer, 2, False),
}


def test_the_default_policy_matches_the_golden_rows() -> None:
    policy = rp.load(TEXT, path="policy/risk_policy.yaml")
    assert set(policy.actions) == set(GOLDEN)
    for action, (level, role, approvals, delegable) in GOLDEN.items():
        resolved = policy.resolve(action)
        assert (
            resolved.risk_level,
            resolved.required_role,
            resolved.required_approvals,
            resolved.delegable,
        ) == (level, role, approvals, delegable), action
        assert resolved.requires_approval is level.requires_approval
        assert resolved.timeout_minutes == 15


def test_the_defaults_are_the_confirmed_ones() -> None:
    policy = rp.load(TEXT)
    assert policy.defaults.approval_timeout_minutes == 15
    assert policy.defaults.batch_threshold == 20
    assert (
        policy.defaults.delegation_consecutive_approvals,
        policy.defaults.delegation_per_run_cap,
    ) == (3, 5)
    assert policy.plan_approval_levels == {RiskLevel.L3}
    assert (
        policy.batch_level(19) is RiskLevel.L1
        and policy.batch_level(20) is RiskLevel.L3
    )


def test_the_hash_is_of_the_file_bytes_and_stable() -> None:
    a, b = rp.load(TEXT), rp.load(TEXT)
    assert a.hash == b.hash and re.fullmatch(r"[0-9a-f]{64}", a.hash)
    assert rp.load(TEXT + "\n").hash != a.hash
    assert rp.load(TEXT.encode("utf-8")).hash == a.hash


def test_an_unlisted_action_is_an_error_not_a_default() -> None:
    policy = rp.load(TEXT)
    for name in ("run_generation_v2", "PUBLISH", "", "publish "):
        with pytest.raises(rp.PolicyError, match="not in the policy"):
            policy.resolve(name)


@pytest.mark.parametrize(
    "mutate, where",
    [
        (lambda t: t + "\nextra: 1\n", "unknown keys"),
        (
            lambda t: t.replace(
                "levels:\n",
                "levels:\n  L4: {requires_approval: true, required_approvals: 3,"
                " plan_approval_first: false}\n",
            ),
            "unknown keys ['L4']",
        ),
        (
            lambda t: t.replace(
                "  L2: {requires_approval: true,  required_approvals: 1,",
                "  L2: {requires_approval: true,  required_approvals: 2,",
            ),
            "exactly 1 approvals",
        ),
        (
            lambda t: t.replace(
                "  L3: {requires_approval: true,  required_approvals: 2,"
                " plan_approval_first: true}",
                "  L3: {requires_approval: true,  required_approvals: 2,"
                " plan_approval_first: false}",
            ),
            "approve the plan first",
        ),
        (
            lambda t: t.replace(
                "  L1: {requires_approval: false, required_approvals: 0,"
                " plan_approval_first: false}",
                "  L1: {requires_approval: true, required_approvals: 0,"
                " plan_approval_first: false}",
            ),
            "requires_approval must be False",
        ),
        (
            lambda t: t.replace("delegation:", "delegation:\n  extra: 1"),
            "unknown keys ['extra']",
        ),
        (
            lambda t: t.replace(
                "approval_timeout_minutes: 15", "approval_timeout_minutes: 0"
            ),
            "positive integer",
        ),
        (
            lambda t: t.replace(
                "approval_timeout_minutes: 15", "approval_timeout_minutes: '15'"
            ),
            "positive integer",
        ),
        (lambda t: t.replace("  threshold: 20", "  threshold: -1"), "positive integer"),
        (
            lambda t: t.replace(
                "publish:          {risk_level: L2, required_role: publisher,"
                " delegable: false,",
                "publish:          {risk_level: L9, required_role: publisher,"
                " delegable: false,",
            ),
            "unknown risk level",
        ),
        (
            lambda t: t.replace(
                "publish:          {risk_level: L2, required_role: publisher,"
                " delegable: false,",
                "publish:          {risk_level: L2, required_role: emperor, delegable:"
                " false,",
            ),
            "unknown role",
        ),
        (
            lambda t: t.replace(
                "publish:          {risk_level: L2, required_role: publisher,"
                " delegable: false,",
                "publish:          {risk_level: L2, required_role: publisher,"
                " delegable: 'no',",
            ),
            "delegable must be true or false",
        ),
        (
            lambda t: t.replace(
                "batch:            {risk_level: L3, required_role: reviewer, "
                " delegable: false,",
                "batch:            {risk_level: L3, required_role: reviewer, "
                " delegable: true,",
            ),
            "never delegable",
        ),
        (lambda t: t.replace('source: "FR-055; data-model Entity 8"}', "}"), "missing"),
        (
            lambda t: t.replace('source: "FR-055; data-model Entity 8"', 'source: ""'),
            "must cite",
        ),
        (
            lambda t: t.replace(
                "actions:\n",
                "actions:\n  brand_new:\n    risk_level: L2\n    required_role:"
                " publisher\n    delegable: false\n    source: x\n    sneaky: 1\n",
            ),
            "unknown keys ['sneaky']",
        ),
        (
            lambda t: t.replace(
                "actions:\n",
                "actions:\n  publish: {risk_level: L0, required_role: modeler,"
                " delegable: false, source: x}\n",
            ),
            "duplicate key 'publish'",
        ),
        (lambda t: t.replace("levels:\n", ""), "missing"),
        (lambda t: "levels: [", "not valid YAML"),
        (lambda t: "- just\n- a list\n", "must be a mapping"),
    ],
    ids=[
        "extra-top",
        "extra-level",
        "L2-two-votes",
        "L3-no-plan",
        "L1-approval",
        "extra-delegation",
        "zero-timeout",
        "str-timeout",
        "neg-threshold",
        "bad-level",
        "bad-role",
        "str-delegable",
        "L3-delegable",
        "missing-source",
        "empty-source",
        "extra-action-key",
        "duplicate-action",
        "no-levels",
        "yaml-error",
        "not-mapping",
    ],
)
def test_invalid_policies_are_errors_never_defaults(mutate, where) -> None:
    with pytest.raises(rp.PolicyError, match=re.escape(where)):
        rp.load(mutate(TEXT))


def test_an_action_may_override_only_its_timeout() -> None:
    policy = rp.load(
        TEXT.replace(
            'source: "FR-055; data-model Entity 8"}',
            'source: "FR-055; data-model Entity 8", timeout_minutes: 30}',
        )
    )
    assert policy.resolve("publish").timeout_minutes == 30
    assert policy.resolve("adjudicate").timeout_minutes == 15


@pytest.mark.parametrize(
    "action, delegated, expected",
    [
        ("publish", False, 1),
        ("publish", True, 1),  # never delegable
        ("export_delivery", False, 1),
        ("export_delivery", True, 0),
        ("delete_class", False, 1),
        ("delete_class", True, 0),
        ("adjudicate", True, 1),  # not delegable
        ("batch", True, 2),  # L3 never benefits
        ("run_generation", True, 0),
        ("run_generation", False, 0),
    ],
)
def test_approvals_required(action, delegated, expected) -> None:
    policy = rp.load(TEXT)
    assert (
        rp.approvals_required(policy, action, delegation_active=delegated) == expected
    )


# ------------------------------------------------------------------ the watcher
def _watcher(tmp_path: Path, events: list) -> tuple[rp.PolicyWatcher, Path]:
    path = tmp_path / "policy" / "risk_policy.yaml"
    path.parent.mkdir()
    path.write_text(TEXT, encoding="utf-8")
    watcher = rp.PolicyWatcher(
        path,
        lambda action, detail, outcome: events.append((action, detail, outcome)),
        read=path.read_bytes,
    )
    return watcher, path


def test_startup_loads_and_audits(tmp_path: Path) -> None:
    events: list = []
    watcher, _ = _watcher(tmp_path, events)
    policy = watcher.load_initial()
    assert events == [
        ("policy.loaded", {"actor": {"kind": "system"}, "hash": policy.hash}, "allowed")
    ]
    assert watcher.current() is policy and len(events) == 1


def test_a_changed_file_is_audited_before_it_is_loaded(tmp_path: Path) -> None:
    """When the audit callback runs, the old policy is still the one in force:
    the record of the change exists before the change does."""
    events: list = []
    seen_at_event: list[str] = []
    path = tmp_path / "policy" / "risk_policy.yaml"
    path.parent.mkdir()
    path.write_text(TEXT, encoding="utf-8")

    def on_event(action: str, detail: dict, outcome: str) -> None:
        events.append((action, detail, outcome))
        seen_at_event.append(watcher.loaded.hash if watcher.loaded else "none")

    watcher = rp.PolicyWatcher(path, on_event, read=path.read_bytes)
    old = watcher.load_initial()
    path.write_text(
        TEXT.replace("approval_timeout_minutes: 15", "approval_timeout_minutes: 20"),
        encoding="utf-8",
    )
    new = watcher.current()
    assert new.defaults.approval_timeout_minutes == 20 and new.hash != old.hash
    assert events[1] == (
        "policy.changed_on_disk",
        {"actor": {"kind": "system"}, "from": old.hash, "to": new.hash},
        "allowed",
    )
    assert seen_at_event == [
        old.hash,
        old.hash,
    ], "audited while the old policy was still in force"


def test_an_invalid_change_keeps_the_old_policy_and_audits_an_error(
    tmp_path: Path,
) -> None:
    events: list = []
    watcher, path = _watcher(tmp_path, events)
    old = watcher.load_initial()
    path.write_text("levels: {}", encoding="utf-8")
    assert watcher.current() is old
    action, detail, outcome = events[1]
    assert (action, outcome) == ("policy.changed_on_disk", "error")
    assert (
        detail["from"] == old.hash
        and detail["to"] != old.hash
        and "missing" in detail["error"]
    )


def test_the_watcher_rereads_the_file_on_every_call(tmp_path: Path) -> None:
    events: list = []
    watcher, path = _watcher(tmp_path, events)
    watcher.load_initial()
    path.write_text(
        TEXT.replace("approval_timeout_minutes: 15", "approval_timeout_minutes: 25"),
        encoding="utf-8",
    )
    assert watcher.current().defaults.approval_timeout_minutes == 25


def test_no_public_function_of_the_policy_module_writes_anything() -> None:
    """No update/set/save entry point exists — the policy is edited by people, with a
    text editor.
    """
    public = [
        name
        for name, obj in vars(rp).items()
        if not name.startswith("_")
        and (inspect.isfunction(obj) or inspect.isclass(obj))
    ]
    offenders = [
        name
        for name in public
        if re.search(r"update|set_|save|write|edit|modify", name)
    ]
    assert offenders == []
    assert not hasattr(rp.RiskPolicy, "update") and not hasattr(rp, "save_policy")
    sources = Path(rp.__file__).read_text(encoding="utf-8")
    for forbidden in ("write_text", "write_bytes", "open(", ".unlink(", "shutil."):
        assert forbidden not in sources, forbidden
