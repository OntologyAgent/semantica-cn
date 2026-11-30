"""Display state (T015): the card's nine states, the lifecycle, a step's waiting
state.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from itertools import product

import pytest

from semantica.workbench.domain.display_state import (
    APPROVED,
    CARD_STATES,
    DATA_CHANGED,
    DRAFT,
    FINAL_MINUTES,
    HANDLED_BY_OTHERS,
    REJECTED,
    REVISED,
    STOPPED,
    TIMED_OUT,
    WAITING,
    card_state,
    project_lifecycle,
    step_display,
)
from semantica.workbench.domain.models import (
    AWAITING_APPROVAL,
    Assurance,
    Decision,
    DecisionAction,
    ProjectPointers,
    Proposal,
    ProposalKind,
    ProposalState,
    RiskLevel,
    Role,
    Run,
    RunKind,
    RunStatus,
    RunStep,
    RunTrigger,
    StepStatus,
    StopReason,
)

T0 = datetime(2026, 11, 29, 10, tzinfo=timezone.utc)
AUTHOR, VIEWER, OTHER = (
    "01AUTHOR00000000000000000",
    "01VIEWER00000000000000000",
    "01OTHER0000000000000000000",
)
TARGET, DRAFT_SNAP, RELEASE_SNAP = (
    "01TARGET00000000000000000",
    "01DRAFT000000000000000000",
    "01RELEASE00000000000000000",
)
DEADLINE = T0 + timedelta(minutes=15)
FINAL = DEADLINE - timedelta(minutes=2)
CURRENT = ProjectPointers(TARGET, "01VERSION0000000000000000", RELEASE_SNAP)


def _proposal(**overrides) -> Proposal:
    base = Proposal(
        "01PROPOSAL0000000000000000",
        "01PROJECT00000000000000000",
        "发布",
        ProposalKind.change_set,
        None,
        1,
        Role.publisher,
        "what",
        {},
        {},
        TARGET,
        RiskLevel.L2,
        1,
        ProposalState.proposed,
        AUTHOR,
        T0,
        T0,
        diff_id="01DIFF00000000000000000000000",
        quality_report_id="01QREPORT00000000000000000000",
        base_snapshot_id=RELEASE_SNAP,
        submitted_at=T0,
        deadline_at=DEADLINE,
        final_minutes_at=FINAL,
    )
    return replace(base, **overrides)


def _approval(actor: str, proposal: Proposal) -> Decision:
    return Decision(
        f"01DECISION{actor[-14:]}",
        proposal.id,
        actor,
        DecisionAction.approve,
        TARGET,
        1,
        "p",
        T0,
        Assurance.local,
    )


def _expected(
    proposal: Proposal,
    pointers: ProjectPointers,
    now: datetime,
    viewer: str | None,
    decided: bool,
) -> str:
    """The nine rules of data-model.md in order, transcribed independently of the
    code.
    """
    state = proposal.state
    if (
        state is ProposalState.proposed
        and proposal.deadline_at is not None
        and now > proposal.deadline_at
    ):
        return TIMED_OUT
    if state is ProposalState.executed and viewer == VIEWER:
        return APPROVED
    if (
        state in (ProposalState.proposed, ProposalState.approved)
        and pointers != CURRENT
    ):
        return DATA_CHANGED
    if state is ProposalState.revised:
        return REVISED
    if state is ProposalState.timed_out:
        return TIMED_OUT
    if state is ProposalState.stopped:
        return STOPPED
    if state is ProposalState.rejected and decided:
        return REJECTED
    if state in (ProposalState.approved, ProposalState.executed) and viewer == VIEWER:
        return APPROVED
    if state in (
        ProposalState.rejected,
        ProposalState.revised,
        ProposalState.approved,
        ProposalState.executed,
    ):
        return HANDLED_BY_OTHERS
    if state is ProposalState.proposed and now >= FINAL:
        return FINAL_MINUTES
    if state is ProposalState.proposed:
        return WAITING
    return DRAFT


POINTER_CASES = {
    "current": CURRENT,
    "draft-moved": ProjectPointers(
        DRAFT_SNAP, "01VERSION0000000000000000", RELEASE_SNAP
    ),
    "base-moved": ProjectPointers(
        TARGET, "01VERSION0000000000000000", "01OTHER00000000000000000"
    ),
    "nothing-published": ProjectPointers(TARGET, None, None),
}
TIME_CASES = {
    "before": T0 + timedelta(minutes=10),
    "final": FINAL,
    "deadline": DEADLINE,
    "after": DEADLINE + timedelta(seconds=1),
}


@pytest.mark.parametrize(
    "state, pointer, time, viewer",
    product(
        ProposalState,
        POINTER_CASES,
        TIME_CASES,
        ("viewer", "author", "other", "nobody"),
    ),
)
def test_every_combination_has_the_defined_state(state, pointer, time, viewer) -> None:
    proposal = _proposal(state=state)
    decisions = (_approval(VIEWER, proposal),)
    viewer_id = {"viewer": VIEWER, "author": AUTHOR, "other": OTHER, "nobody": None}[
        viewer
    ]
    decided = state is ProposalState.rejected and viewer == "viewer"
    proposal = replace(
        proposal, decided_by=VIEWER if state is ProposalState.rejected else None
    )
    result = card_state(
        proposal,
        POINTER_CASES[pointer],
        TIME_CASES[time],
        viewer_id,
        decisions=decisions,
    )
    assert result.state == _expected(
        proposal, POINTER_CASES[pointer], TIME_CASES[time], viewer_id, decided
    ), (state, pointer, time, viewer)
    assert result.state in CARD_STATES | {DRAFT}
    assert result.evidence_current == (
        POINTER_CASES[pointer] == CURRENT
        or state not in (ProposalState.proposed, ProposalState.approved)
    )


def test_data_changed_outranks_the_final_minutes() -> None:
    """Order: proposed, pointers moved, inside the last two minutes → data_changed."""
    proposal = _proposal()
    view = card_state(
        proposal,
        POINTER_CASES["draft-moved"],
        FINAL,
        VIEWER,
        decisions=(_approval(VIEWER, proposal),),
    )
    assert view.state == DATA_CHANGED
    view = card_state(
        proposal, CURRENT, FINAL, VIEWER, decisions=(_approval(VIEWER, proposal),)
    )
    assert view.state == FINAL_MINUTES


def test_viewer_independent_facts_do_not_change_with_the_viewer() -> None:
    proposal = _proposal(state=ProposalState.executed, decided_by=OTHER)
    a = card_state(
        proposal, CURRENT, DEADLINE, VIEWER, decisions=(_approval(VIEWER, proposal),)
    )
    b = card_state(
        proposal, CURRENT, DEADLINE, OTHER, decisions=(_approval(VIEWER, proposal),)
    )
    assert (a.state, b.state) == (APPROVED, HANDLED_BY_OTHERS)
    assert (
        a.evidence_current,
        a.deadline_at,
        a.final_minutes_at,
        a.evidence_version,
    ) == (b.evidence_current, b.deadline_at, b.final_minutes_at, b.evidence_version)
    assert a.decided_by == b.decided_by == OTHER


def test_published_is_flagged_only_for_an_executed_release_seen_by_an_approver() -> (
    None
):
    executed = _proposal(state=ProposalState.executed)
    approved = _proposal(state=ProposalState.approved)
    decisions = (_approval(VIEWER, executed),)
    assert (
        card_state(executed, CURRENT, DEADLINE, VIEWER, decisions=decisions).published
        is True
    )
    assert (
        card_state(approved, CURRENT, DEADLINE, VIEWER, decisions=decisions).published
        is False
    )
    assert (
        card_state(executed, CURRENT, DEADLINE, OTHER, decisions=decisions).state
        == HANDLED_BY_OTHERS
    )


@pytest.mark.parametrize(
    "proposed, approved_current, released, expected",
    [
        (False, False, None, "draft"),
        (True, False, None, "review"),
        (True, True, "01VERSION0000000000000000", "review"),
        (False, True, None, "approved"),
        (False, True, "01VERSION0000000000000000", "approved"),
        (False, False, "01VERSION0000000000000000", "published"),
    ],
)
def test_project_lifecycle_rules(
    proposed, approved_current, released, expected
) -> None:
    assert project_lifecycle(proposed, approved_current, released) == expected


def _run(status: RunStatus, suspended: int | None) -> Run:
    return Run(
        "01RUN000000000000000000000",
        "01PROJECT00000000000000000",
        RunKind.generate,
        RunTrigger.page,
        status,
        "r",
        AUTHOR,
        "p",
        (),
        T0,
        suspended_step=suspended,
        stop_reason=StopReason.by_user if status is RunStatus.stopped else None,
    )


def _step(seq: int, status: StepStatus) -> RunStep:
    return RunStep(
        f"01STEP000000000000000000{seq:02d}",
        "01RUN000000000000000000000",
        seq,
        "s",
        status,
    )


def test_step_states_are_stored_except_awaiting_approval() -> None:
    for status in StepStatus:
        if status is StepStatus.not_started:
            continue  # the one derived state, asserted right below
        assert (
            step_display(_step(2, status), _run(RunStatus.waiting_approval, 2))
            == status.value
        )
    assert (
        step_display(
            _step(2, StepStatus.not_started), _run(RunStatus.waiting_approval, 2)
        )
        == AWAITING_APPROVAL
    )
    assert (
        step_display(
            _step(3, StepStatus.not_started), _run(RunStatus.waiting_approval, 2)
        )
        == "not_started"
    )
    assert (
        step_display(_step(2, StepStatus.not_started), _run(RunStatus.running, 2))
        == "not_started"
    )
    assert (
        step_display(
            _step(2, StepStatus.not_started), _run(RunStatus.waiting_approval, None)
        )
        == "not_started"
    )


def test_decisions_is_a_required_parameter_of_card_state() -> None:
    """Round-1 N20: a caller omitting ``decisions`` showed the approver
    handled_by_others for their own approved proposal — the parameter must
    have no default, or that caller becomes possible again."""
    import inspect

    parameter = inspect.signature(card_state).parameters["decisions"]
    assert parameter.default is inspect.Parameter.empty
    with pytest.raises(TypeError):
        card_state(_proposal(), CURRENT, DEADLINE, VIEWER)  # type: ignore[call-arg]
