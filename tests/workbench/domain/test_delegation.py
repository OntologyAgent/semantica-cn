"""Gradual delegation thresholds (FR-115) — derived from decisions, never stored."""

from __future__ import annotations

from datetime import datetime, timezone

from semantica.workbench.domain.delegation import (
    automatic_execution_allowed,
    consecutive_approvals,
    delegation_offered,
)
from semantica.workbench.domain.models import Assurance, Decision, DecisionAction

T0 = datetime(2026, 11, 29, 10, tzinfo=timezone.utc)
ME, OTHER = "01INITIATOR0000000000000000", "01OTHER0000000000000000000"


def _d(
    proposal: str, action: DecisionAction, actor: str = ME, superseded: bool = False
) -> Decision:
    return Decision(
        f"01D{proposal[-8:]}",
        proposal,
        actor,
        action,
        "01TARGET00000000000000000",
        1,
        "p",
        T0,
        Assurance.local,
        superseded=superseded,
    )


def test_consecutive_approvals_count_runs_that_a_rejection_resets() -> None:
    classes = {f"01PROPOSAL{i:08d}": "export" for i in range(1, 6)}
    p = [f"01PROPOSAL{i:08d}" for i in range(1, 6)]
    decisions = [
        _d(p[0], DecisionAction.approve),
        _d(p[1], DecisionAction.approve),
        _d(p[2], DecisionAction.reject),
        _d(p[3], DecisionAction.approve),
    ]
    assert (
        consecutive_approvals(
            decisions, initiator_id=ME, action_class="export", classes=classes
        )
        == 1
    )
    assert (
        consecutive_approvals(
            decisions[:2], initiator_id=ME, action_class="export", classes=classes
        )
        == 2
    )


def test_request_changes_neither_counts_nor_resets_and_superseded_is_ignored() -> None:
    p = [f"01PROPOSAL{i:08d}" for i in range(1, 6)]
    classes = {x: "export" for x in p}
    decisions = [
        _d(p[0], DecisionAction.approve),
        _d(p[1], DecisionAction.request_changes),
        _d(p[2], DecisionAction.approve),
        _d(p[3], DecisionAction.approve, superseded=True),
    ]
    assert (
        consecutive_approvals(
            decisions, initiator_id=ME, action_class="export", classes=classes
        )
        == 2
    )


def test_other_classes_and_superseded_votes_do_not_count() -> None:
    p = [f"01PROPOSAL{i:08d}" for i in range(1, 5)]
    classes = {p[0]: "export", p[1]: "publish", p[2]: "export", p[3]: "export"}
    decisions = [
        _d(p[0], DecisionAction.approve),
        _d(p[1], DecisionAction.approve),
        _d(p[2], DecisionAction.approve, superseded=True),
        _d(p[3], DecisionAction.approve),
    ]
    assert (
        consecutive_approvals(
            decisions, initiator_id=ME, action_class="export", classes=classes
        )
        == 2
    )


def test_delegation_is_offered_once_the_threshold_is_reached() -> None:
    assert delegation_offered(2, 3, already_active=False) is False
    assert delegation_offered(3, 3, already_active=False) is True
    assert delegation_offered(9, 3, already_active=True) is False
    assert delegation_offered(9, 0, already_active=False) is False


def test_automatic_execution_needs_delegable_grant_and_cap_room() -> None:
    common = dict(
        action_class="export_delivery",
        delegable=True,
        active_classes=("export_delivery",),
        initiator_id=ME,
        initiator_grants=(ME,),
        used_this_run=0,
        per_run_cap=5,
    )
    assert automatic_execution_allowed(**common)
    assert not automatic_execution_allowed(**{**common, "delegable": False})
    assert not automatic_execution_allowed(**{**common, "active_classes": ()})
    assert not automatic_execution_allowed(**{**common, "initiator_grants": (OTHER,)})
    assert not automatic_execution_allowed(**{**common, "used_this_run": 5})
    assert automatic_execution_allowed(**{**common, "used_this_run": 4})
