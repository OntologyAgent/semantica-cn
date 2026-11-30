"""Data classes, enumerations and roles (T012) — values checked against golden
tables.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from semantica.workbench.domain import models
from semantica.workbench.domain.models import (
    FINAL_MINUTES,
    ActionPolicy,
    Assurance,
    Decision,
    DecisionAction,
    Identity,
    PlanStep,
    Proposal,
    ProposalAction,
    ProposalKind,
    ProposalState,
    RiskLevel,
    Role,
    RunStatus,
    StepStatus,
    ToolCallStatus,
    deadline_for,
)
from semantica.workbench.domain.roles import (
    ASSURANCE,
    FORBIDDEN_ROLE,
    PRESET_NAMES,
    PRESET_ROLES,
    ROLES,
    SELF_APPROVAL,
    eligible_approvers,
    has_role,
    is_reviewer,
    separation_violation,
)

# Golden tables copied from data-model.md — a missing value fails here.
GOLDEN = {
    Role: ["modeler", "reviewer", "publisher", "admin"],
    RiskLevel: ["L0", "L1", "L2", "L3"],
    ProposalKind: ["change_set", "action", "plan"],
    ProposalState: [
        "draft",
        "proposed",
        "approved",
        "rejected",
        "revised",
        "stopped",
        "executed",
        "timed_out",
    ],
    ProposalAction: [
        "submit",
        "approve",
        "reject",
        "request_changes",
        "stop",
        "timeout",
        "replan_done",
        "adopt_evidence",
        "continue_run",
        "execute",
        "back_to_draft",
    ],
    DecisionAction: ["approve", "reject", "request_changes", "stop"],
    RunStatus: [
        "queued",
        "planning",
        "running",
        "waiting_approval",
        "replanning",
        "paused",
        "stopped",
        "failed",
        "completed",
        "partial",
        "handed_off",
    ],
    StepStatus: [
        "not_started",
        "running",
        "completed",
        "partial",
        "failed",
        "skipped",
        "stopped",
    ],
    ToolCallStatus: ["in_progress", "completed", "failed", "denied"],
    Assurance: ["local"],
    models.PauseReason: [
        "awaiting_approval",
        "budget_exhausted",
        "budget_unknown",
        "no_progress",
    ],
    models.StopReason: ["rejected", "approval_timeout", "by_user", "canceled"],
    models.RunKind: [
        "generate",
        "import",
        "grow",
        "quality",
        "shacl_validate",
        "competency_check",
        "dual_model",
        "chat_turn",
        "page_task",
        "export",
    ],
    models.RunTrigger: ["console", "inpage", "page", "api"],
    models.PlanSource: ["model", "template", "scripted"],
}


@pytest.mark.parametrize(
    "enum, values", sorted(GOLDEN.items(), key=lambda kv: kv[0].__name__)
)
def test_enum_values_match_the_data_model(enum, values) -> None:
    assert [member.value for member in enum] == values
    assert len(set(values)) == len(values)


def test_level_semantics() -> None:
    assert [level.requires_approval for level in RiskLevel] == [
        False,
        False,
        True,
        True,
    ]
    assert [level.default_approvals for level in RiskLevel] == [0, 0, 1, 2]
    assert ROLES == frozenset(Role)


T0 = datetime(2026, 11, 29, 10, tzinfo=timezone.utc)


def test_deadline_and_final_minutes() -> None:
    deadline, final = deadline_for(T0, 15)
    assert deadline == T0 + timedelta(minutes=15)
    assert final == deadline - FINAL_MINUTES == deadline - timedelta(minutes=2)
    assert deadline.tzinfo is not None
    offset = datetime(2026, 11, 29, 18, tzinfo=timezone(timedelta(hours=8)))
    assert deadline_for(offset, 15)[0] == T0 + timedelta(
        minutes=15
    ), "normalised to UTC"


@pytest.mark.parametrize(
    "bad", [datetime(2026, 11, 29, 10), "2026-11-29", None, 1764391200]
)
def test_naive_or_non_datetime_input_is_refused(bad) -> None:
    with pytest.raises((TypeError, ValueError)):
        deadline_for(bad, 15)


@pytest.mark.parametrize("minutes", [0, -1, 1.5, True, "15"])
def test_the_timeout_must_be_a_positive_int(minutes) -> None:
    with pytest.raises((TypeError, ValueError)):
        deadline_for(T0, minutes)


def test_preset_roles() -> None:
    assert PRESET_ROLES == {
        "modeler": frozenset({Role.modeler}),
        "reviewer": frozenset({Role.reviewer}),
        "publisher": frozenset({Role.reviewer, Role.publisher}),
    }
    assert set(PRESET_NAMES) == set(PRESET_ROLES)
    assert ASSURANCE == "local"


MODELER = Identity(
    "01MODELERS000000000000000", "建模者", PRESET_ROLES["modeler"], is_preset=True
)
REVIEWER = Identity(
    "01REVIEWER0000000000000000", "评审者", PRESET_ROLES["reviewer"], is_preset=True
)
PUBLISHER = Identity(
    "01PUBLISHER000000000000000", "发布者", PRESET_ROLES["publisher"], is_preset=True
)
EVERYONE = (MODELER, REVIEWER, PUBLISHER)


def test_role_helpers() -> None:
    assert has_role(PUBLISHER, Role.publisher) and has_role(PUBLISHER, "publisher")
    assert not has_role(REVIEWER, Role.publisher)
    assert is_reviewer(PUBLISHER) and is_reviewer(REVIEWER) and not is_reviewer(MODELER)


def _proposal(role: Role = Role.publisher, approvals: int = 1) -> Proposal:
    return Proposal(
        "01PROPOSAL0000000000000000",
        "01PROJECT00000000000000000",
        "t",
        ProposalKind.change_set,
        None,
        1,
        role,
        "w",
        {},
        {},
        "01TARGET00000000000000000",
        RiskLevel.L2,
        approvals,
        ProposalState.draft,
        MODELER.id,
        T0,
        T0,
        diff_id="01DIFF00000000000000000000000",
        quality_report_id="01QREPORT00000000000000000000",
    )


def test_eligible_approvers_exclude_the_author_and_those_without_the_role() -> None:
    proposal = _proposal()
    assert eligible_approvers(proposal, EVERYONE) == (PUBLISHER,)
    assert eligible_approvers(_proposal(Role.reviewer), EVERYONE) == (
        REVIEWER,
        PUBLISHER,
    )
    author_who_reviewers = replace(
        MODELER, roles=frozenset({Role.reviewer, Role.publisher})
    )
    assert eligible_approvers(proposal, (author_who_reviewers, REVIEWER)) == ()
    assert separation_violation(MODELER, proposal) == SELF_APPROVAL
    assert separation_violation(REVIEWER, proposal) == FORBIDDEN_ROLE
    assert separation_violation(PUBLISHER, proposal) is None


def test_an_l3_publisher_proposal_has_one_eligible_approver_under_the_presets() -> None:
    l3 = _proposal(Role.publisher, approvals=2)
    assert len(eligible_approvers(l3, EVERYONE)) == 1 < 2


def test_a_preset_publisher_can_approve_a_release() -> None:
    """The publisher holds the reviewer role too — otherwise nobody local could
    approve.
    """
    assert is_reviewer(PUBLISHER)
    assert separation_violation(PUBLISHER, _proposal(Role.publisher)) is None
    assert PRESET_ROLES["publisher"] != frozenset(
        {Role.publisher}
    )  # which is the point


def test_every_decision_carries_the_local_assurance() -> None:
    decision = Decision(
        "01DECISION000000000000000",
        "01PROPOSAL0000000000000000",
        REVIEWER.id,
        DecisionAction.approve,
        "01TARGET00000000000000000",
        1,
        "p",
        T0,
    )
    assert decision.assurance == "local" and decision.assurance is Assurance.local


def test_an_identity_needs_a_role_and_hides_its_hash() -> None:
    with pytest.raises(ValueError):
        Identity("01X", "no role", frozenset())
    assert "secret" not in repr(Identity("01X", "n", frozenset({Role.admin}), "secret"))


PLAN_STEP_KEYS = {
    "seq",
    "title",
    "tool",
    "action_class",
    "risk_level",
    "requires_approval",
    "reentrant",
    "effect_probe",
    "safe_point",
}


def test_a_plan_step_has_exactly_the_nine_keys_of_the_data_model() -> None:
    step = PlanStep(1, "t", None, None, "L0", False, True, None, True)
    assert set(step.__dataclass_fields__) == PLAN_STEP_KEYS


def test_action_policy_shape() -> None:
    policy = ActionPolicy(
        "publish", "publish", RiskLevel.L2, True, Role.publisher, 1, False, 15
    )
    assert (
        policy.risk_level,
        policy.required_role,
        policy.required_approvals,
        policy.delegable,
        policy.timeout_minutes,
    ) == (RiskLevel.L2, Role.publisher, 1, False, 15)


def test_diff_and_quality_report_are_required_constructor_arguments() -> None:
    """data-model Entity 8: NOT NULL with FOREIGN KEYs — the service layer
    writes real rows and passes their ids; a default (let alone "") would let
    a caller construct a proposal the schema cannot persist."""
    import inspect

    parameters = inspect.signature(Proposal).parameters
    assert parameters["diff_id"].default is inspect.Parameter.empty
    assert parameters["quality_report_id"].default is inspect.Parameter.empty
    with pytest.raises(TypeError):
        Proposal(
            "01PROPOSAL0000000000000000",
            "01PROJECT00000000000000000",
            "t",
            ProposalKind.change_set,
            None,
            1,
            Role.publisher,
            "w",
            {},
            {},
            "01TARGET00000000000000000",
            RiskLevel.L2,
            1,
            ProposalState.draft,
            MODELER.id,
            T0,
            T0,
        )  # type: ignore[call-arg]
