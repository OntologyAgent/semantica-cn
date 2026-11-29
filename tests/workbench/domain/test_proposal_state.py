"""The proposal state machine and its guards (T013)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from semantica.workbench.domain.models import (
    Assurance,
    Decision,
    DecisionAction,
    ExecutionGrant,
    Identity,
    ProjectPointers,
    Proposal,
    ProposalAction,
    ProposalKind,
    ProposalState,
    RiskLevel,
    Role,
    RunStatus,
)
from semantica.workbench.domain.proposal_state import (
    BAD_REQUEST,
    BASELINE_REQUIRED,
    EMPTY_CHANGE,
    EVIDENCE_CHANGED,
    FORBIDDEN_ROLE,
    ILLEGAL_TRANSITION,
    INSUFFICIENT_APPROVALS,
    PROPOSAL_TRANSITIONS,
    QUALITY_GATE_FAILED,
    RUN_NOT_RESUMABLE,
    SELF_APPROVAL,
    TIMED_OUT,
    GuardFacts,
    ProposalRejected,
    count_approvals,
    evidence_current,
    evidence_verdict,
    timeout_due,
    transition,
)
from semantica.workbench.domain.roles import PRESET_ROLES, eligible_approvers

T0 = datetime(2026, 11, 29, 10, tzinfo=timezone.utc)
MODELER = Identity("01MODELERS000000000000000", "建模者", PRESET_ROLES["modeler"])
AUTHOR = MODELER.id
REVIEWER = Identity("01REVIEWER0000000000000000", "评审者", PRESET_ROLES["reviewer"])
PUBLISHER = Identity("01PUBLISHER000000000000000", "发布者", PRESET_ROLES["publisher"])
EVERYONE = (MODELER, REVIEWER, PUBLISHER)
TARGET, DRAFT, RELEASE = (
    "01TARGET00000000000000000",
    "01DRAFT000000000000000000",
    "01RELEASE00000000000000000",
)
DEADLINE = T0 + timedelta(minutes=15)


def _proposal(**overrides) -> Proposal:
    base = Proposal(
        "01PROPOSAL0000000000000000",
        "01PROJECT00000000000000000",
        "发布 1.0",
        ProposalKind.change_set,
        None,
        1,
        Role.publisher,
        "发布当前草稿",
        {"objects": 3},
        {"from": "step 2"},
        TARGET,
        RiskLevel.L2,
        1,
        ProposalState.draft,
        AUTHOR,
        T0,
        T0,
        base_snapshot_id=RELEASE,
    )
    return replace(base, **overrides)


def _facts(actor: Identity = MODELER, **overrides) -> GuardFacts:
    base = GuardFacts(
        actor=actor,
        author=MODELER,
        pointers=ProjectPointers(TARGET, "01VERSION0000000000000000", RELEASE),
        quality_passed=True,
        quality_report_valid=True,
        change_non_empty=True,
        decisions=(),
        identities=EVERYONE,
        now=T0,
    )
    return replace(base, **overrides)


def _proposed(**overrides) -> Proposal:
    return _proposal(
        state=ProposalState.proposed,
        submitted_at=T0,
        deadline_at=DEADLINE,
        final_minutes_at=DEADLINE - timedelta(minutes=2),
        **overrides,
    )


def _approve_decision(
    actor: Identity, proposal: Proposal, version: int = 1, superseded: bool = False
) -> Decision:
    return Decision(
        f"01DECISION{actor.id[2:]}",
        proposal.id,
        actor.id,
        DecisionAction.approve,
        TARGET,
        version,
        "p",
        T0,
        Assurance.local,
        superseded=superseded,
    )


# ------------------------------------------------------------------ the table
def test_every_legal_transition_has_a_positive_case() -> None:
    positive: dict[tuple[ProposalState, ProposalAction], None] = {}
    for row in LEGAL_CASES:
        positive[row[0]] = None
    assert set(positive) == set(PROPOSAL_TRANSITIONS)


LEGAL_CASES = [
    (
        (ProposalState.draft, ProposalAction.submit),
        _proposal(),
        _facts(),
        ProposalState.proposed,
    ),
    (
        (ProposalState.proposed, ProposalAction.approve),
        _proposed(),
        _facts(PUBLISHER),
        ProposalState.approved,
    ),
    (
        (ProposalState.proposed, ProposalAction.reject),
        _proposed(),
        _facts(REVIEWER),
        ProposalState.rejected,
    ),
    (
        (ProposalState.proposed, ProposalAction.request_changes),
        _proposed(),
        _facts(REVIEWER, params={"x": 1}),
        ProposalState.revised,
    ),
    (
        (ProposalState.proposed, ProposalAction.timeout),
        _proposed(),
        _facts(now=DEADLINE + timedelta(seconds=1)),
        ProposalState.timed_out,
    ),
    (
        (ProposalState.proposed, ProposalAction.stop),
        _proposed(),
        _facts(),
        ProposalState.stopped,
    ),
    (
        (ProposalState.proposed, ProposalAction.adopt_evidence),
        _proposed(),
        _facts(new_evidence_version=2),
        ProposalState.proposed,
    ),
    (
        (ProposalState.revised, ProposalAction.replan_done),
        _proposal(state=ProposalState.revised),
        _facts(new_evidence_version=2, change_note="narrowed"),
        ProposalState.proposed,
    ),
    (
        (ProposalState.revised, ProposalAction.back_to_draft),
        _proposal(state=ProposalState.revised),
        _facts(),
        ProposalState.draft,
    ),
    (
        (ProposalState.rejected, ProposalAction.back_to_draft),
        _proposal(state=ProposalState.rejected),
        _facts(),
        ProposalState.draft,
    ),
    (
        (ProposalState.stopped, ProposalAction.continue_run),
        _proposal(state=ProposalState.stopped),
        _facts(run_status=RunStatus.stopped, run_resumable=True),
        ProposalState.proposed,
    ),
    (
        (ProposalState.stopped, ProposalAction.back_to_draft),
        _proposal(state=ProposalState.stopped),
        _facts(),
        ProposalState.draft,
    ),
    (
        (ProposalState.timed_out, ProposalAction.continue_run),
        _proposal(state=ProposalState.timed_out),
        _facts(),
        ProposalState.proposed,
    ),
    (
        (ProposalState.approved, ProposalAction.adopt_evidence),
        _proposal(state=ProposalState.approved),
        _facts(new_evidence_version=2),
        ProposalState.proposed,
    ),
    (
        (ProposalState.approved, ProposalAction.stop),
        _proposal(state=ProposalState.approved),
        _facts(),
        ProposalState.stopped,
    ),
    (
        (ProposalState.approved, ProposalAction.execute),
        _proposal(state=ProposalState.approved),
        _facts(
            PUBLISHER,
            grants=(
                ExecutionGrant(
                    "01GRANT000000000000000000",
                    "01PROPOSAL0000000000000000",
                    1,
                    PUBLISHER.id,
                    PUBLISHER.id,
                    T0,
                ),
            ),
        ),
        ProposalState.executed,
    ),
]


@pytest.mark.parametrize(
    "key, proposal, facts, expected",
    LEGAL_CASES,
    ids=[f"{k[0].value}->{k[1].value}" for k, *_ in LEGAL_CASES],
)
def test_legal_transition(key, proposal, facts, expected) -> None:
    result = transition(*key, proposal, facts)
    assert result.next_state is expected


def test_every_illegal_combination_is_refused() -> None:
    legal = set(PROPOSAL_TRANSITIONS)
    for state in ProposalState:
        for action in ProposalAction:
            if (state, action) in legal:
                continue
            with pytest.raises(ProposalRejected) as info:
                transition(state, action, _proposal(state=state), _facts())
            assert info.value.code == ILLEGAL_TRANSITION, (state, action)


def test_the_state_argument_must_match_the_proposal() -> None:
    with pytest.raises(ProposalRejected, match="disagrees"):
        transition(ProposalState.draft, ProposalAction.submit, _proposed(), _facts())


# ------------------------------------------------------------------ submit guards
def test_submit_requires_the_author_with_the_modeler_role() -> None:
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.draft, ProposalAction.submit, _proposal(), _facts(REVIEWER)
        )
    assert info.value.code == FORBIDDEN_ROLE
    author_without_role = replace(MODELER, roles=frozenset({Role.reviewer}))
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.draft,
            ProposalAction.submit,
            _proposal(),
            _facts(
                replace(author_without_role, id=AUTHOR),
                author=replace(author_without_role, id=AUTHOR),
            ),
        )
    assert info.value.code == FORBIDDEN_ROLE


@pytest.mark.parametrize(
    "overrides, code",
    [
        ({"change_non_empty": False}, EMPTY_CHANGE),
        ({"quality_passed": False}, QUALITY_GATE_FAILED),
        (
            {"pointers": ProjectPointers(DRAFT, "01VERSION0000000000000000", RELEASE)},
            EVIDENCE_CHANGED,
        ),
    ],
    ids=["empty-change", "quality-gate", "draft-moved"],
)
def test_submit_guards(overrides, code) -> None:
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.draft, ProposalAction.submit, _proposal(), _facts(**overrides)
        )
    assert info.value.code == code


def test_a_baseline_is_needed_exactly_when_the_project_has_a_release() -> None:
    first_release = _proposal(base_snapshot_id=None)
    fresh = ProjectPointers(TARGET, None, None)
    assert (
        transition(
            ProposalState.draft,
            ProposalAction.submit,
            first_release,
            _facts(pointers=fresh),
        ).next_state
        is ProposalState.proposed
    )
    with pytest.raises(
        ProposalRejected
    ) as info:  # a release exists, the change set has no baseline
        transition(ProposalState.draft, ProposalAction.submit, first_release, _facts())
    assert info.value.code == BASELINE_REQUIRED
    with pytest.raises(
        ProposalRejected
    ) as info:  # no release yet, but a baseline was given
        transition(
            ProposalState.draft,
            ProposalAction.submit,
            _proposal(),
            _facts(pointers=fresh),
        )
    assert info.value.code == BASELINE_REQUIRED


# ------------------------------------------------------------------ approvals
def test_an_approval_counts_only_from_distinct_non_author_approvers() -> None:
    proposal = _proposed()
    assert count_approvals((), author_id=AUTHOR, evidence_version=1) == 0
    same_person_twice = (
        _approve_decision(REVIEWER, proposal),
        replace(_approve_decision(REVIEWER, proposal), id="01DECISION02"),
    )
    assert count_approvals(same_person_twice, author_id=AUTHOR, evidence_version=1) == 1
    by_author = (
        _approve_decision(
            replace(MODELER, roles=frozenset({Role.reviewer, Role.publisher})), proposal
        ),
    )
    assert count_approvals(by_author, author_id=MODELER.id, evidence_version=1) == 0
    superseded = (replace(_approve_decision(PUBLISHER, proposal), superseded=True),)
    assert count_approvals(superseded, author_id=AUTHOR, evidence_version=1) == 0
    other_version = (_approve_decision(PUBLISHER, proposal, version=2),)
    assert count_approvals(other_version, author_id=AUTHOR, evidence_version=1) == 0


def test_two_votes_by_one_person_do_not_reach_two() -> None:
    proposal = _proposed(
        required_approvals=2, risk_level=RiskLevel.L3, required_role=Role.reviewer
    )
    twice = (
        replace(_approve_decision(REVIEWER, proposal), id="01DECISION01"),
        replace(_approve_decision(REVIEWER, proposal), id="01DECISION02"),
    )
    facts = _facts(
        REVIEWER,
        identities=EVERYONE
        + (
            Identity(
                "01SECONDREVIEWER0000000000", "第二评审者", PRESET_ROLES["reviewer"]
            ),
        ),
    )
    result = transition(
        ProposalState.proposed,
        ProposalAction.approve,
        proposal,
        replace(facts, decisions=twice),
    )
    assert result.next_state is ProposalState.proposed and not result.approvals_complete
    other = Identity(
        "01SECONDREVIEWER0000000000", "第二评审者", PRESET_ROLES["reviewer"]
    )
    result = transition(
        ProposalState.proposed,
        ProposalAction.approve,
        proposal,
        replace(facts, actor=other, decisions=twice),
    )
    assert (
        result.next_state is ProposalState.approved and result.executor_id == other.id
    )


def test_an_l3_publisher_proposal_is_refused_under_the_preset_identities() -> None:
    proposal = _proposed(
        required_approvals=2, risk_level=RiskLevel.L3, required_role=Role.publisher
    )
    assert [i.display_name for i in eligible_approvers(proposal, EVERYONE)] == [
        "发布者"
    ]
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.proposed, ProposalAction.approve, proposal, _facts(PUBLISHER)
        )
    assert info.value.code == INSUFFICIENT_APPROVALS
    assert "2" in info.value.message and "1" in info.value.message


@pytest.mark.parametrize(
    "actor, code",
    [(MODELER, SELF_APPROVAL), (REVIEWER, FORBIDDEN_ROLE)],
    ids=["self-approval", "missing-role"],
)
def test_who_may_approve_an_l2_publisher_proposal(actor: Identity, code: str) -> None:
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.proposed, ProposalAction.approve, _proposed(), _facts(actor)
        )
    assert info.value.code == code


def test_approval_is_refused_after_the_deadline_and_when_the_draft_moved() -> None:
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.proposed,
            ProposalAction.approve,
            _proposed(),
            _facts(PUBLISHER, now=DEADLINE + timedelta(seconds=1)),
        )
    assert info.value.code == TIMED_OUT
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.proposed,
            ProposalAction.approve,
            _proposed(),
            _facts(
                PUBLISHER,
                pointers=ProjectPointers(DRAFT, "01VERSION0000000000000000", RELEASE),
            ),
        )
    assert info.value.code == EVIDENCE_CHANGED


def test_deciding_needs_the_reviewer_role_only_and_never_the_author() -> None:
    for action, extra in (
        (ProposalAction.reject, {}),
        (ProposalAction.request_changes, {"params": {"x": 1}}),
    ):
        author = replace(MODELER, id=AUTHOR)
        with pytest.raises(ProposalRejected) as info:
            transition(
                ProposalState.proposed, action, _proposed(), _facts(author, **extra)
            )
        assert info.value.code == SELF_APPROVAL
        result = transition(
            ProposalState.proposed, action, _proposed(), _facts(REVIEWER, **extra)
        )
        assert (
            result.record_decision
            and result.next_state
            is PROPOSAL_TRANSITIONS[(ProposalState.proposed, action)][0]
        )
    with pytest.raises(ProposalRejected) as info:  # a modeler without the reviewer role
        transition(
            ProposalState.proposed,
            ProposalAction.reject,
            _proposed(),
            _facts(replace(MODELER, id="01SOMEONE0000000000000000")),
        )
    assert info.value.code == FORBIDDEN_ROLE
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.proposed,
            ProposalAction.request_changes,
            _proposed(),
            _facts(REVIEWER),
        )
    assert info.value.code == BAD_REQUEST


def test_timeout_is_only_recognised_once_the_deadline_passed() -> None:
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.proposed, ProposalAction.timeout, _proposed(), _facts()
        )
    assert info.value.code == ILLEGAL_TRANSITION


# ------------------------------------------------------------------ evidence
def test_evidence_verdict_is_derived_not_stored() -> None:
    proposal = _proposed()
    assert (
        evidence_verdict(
            proposal, ProjectPointers(TARGET, "01VERSION0000000000000000", RELEASE)
        )
        == "current"
    )
    assert evidence_current(
        proposal, ProjectPointers(TARGET, "01VERSION0000000000000000", RELEASE)
    )
    assert (
        evidence_verdict(
            proposal, ProjectPointers(DRAFT, "01VERSION0000000000000000", RELEASE)
        )
        == "draft_moved"
    )
    assert (
        evidence_verdict(
            proposal,
            ProjectPointers(
                TARGET, "01VERSION0000000000000000", "01OTHER00000000000000000"
            ),
        )
        == "base_moved"
    )
    assert (
        evidence_verdict(
            replace(proposal, state=ProposalState.rejected),
            ProjectPointers(DRAFT, None, None),
        )
        == "current"
    )


def test_the_deadline_binds_only_the_proposed_phase() -> None:
    late = DEADLINE + timedelta(hours=1)
    assert timeout_due(_proposed(), late)
    for state in (
        ProposalState.approved,
        ProposalState.executed,
        ProposalState.timed_out,
        ProposalState.stopped,
    ):
        assert not timeout_due(replace(_proposed(), state=state), late)


def test_an_approved_proposal_stays_executable_after_its_deadline() -> None:
    approved = replace(_proposed(), state=ProposalState.approved)
    facts = _facts(
        PUBLISHER,
        now=DEADLINE + timedelta(hours=1),
        grants=(
            ExecutionGrant(
                "01GRANT000000000000000000",
                approved.id,
                1,
                PUBLISHER.id,
                PUBLISHER.id,
                T0,
            ),
        ),
    )
    assert (
        transition(
            ProposalState.approved, ProposalAction.execute, approved, facts
        ).next_state
        is ProposalState.executed
    )


# ------------------------------------------------------------------ adopt, continue,
# execute
def test_adopting_needs_a_newer_version_and_supersedes_the_old_votes() -> None:
    approved = replace(_proposed(), state=ProposalState.approved)
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.approved, ProposalAction.adopt_evidence, approved, _facts()
        )
    assert info.value.code == EVIDENCE_CHANGED
    result = transition(
        ProposalState.approved,
        ProposalAction.adopt_evidence,
        approved,
        _facts(new_evidence_version=2),
    )
    assert result.next_state is ProposalState.proposed and result.evidence_version == 2
    assert result.supersede_decisions and result.void_grants
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.proposed,
            ProposalAction.adopt_evidence,
            _proposed(),
            _facts(REVIEWER, new_evidence_version=2),
        )
    assert info.value.code == FORBIDDEN_ROLE


def test_continue_from_here_revalidates_the_evidence() -> None:
    stopped = _proposal(state=ProposalState.stopped)
    result = transition(
        ProposalState.stopped,
        ProposalAction.continue_run,
        stopped,
        _facts(run_status=RunStatus.stopped, run_resumable=True),
    )
    assert (
        result.next_state is ProposalState.proposed
        and result.deadline_at == T0 + timedelta(minutes=15)
    )
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.stopped,
            ProposalAction.continue_run,
            stopped,
            _facts(run_status=RunStatus.stopped, run_resumable=False),
        )
    assert info.value.code == RUN_NOT_RESUMABLE
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.stopped,
            ProposalAction.continue_run,
            stopped,
            _facts(pointers=ProjectPointers(DRAFT, None, None)),
        )
    assert info.value.code == EVIDENCE_CHANGED
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.stopped,
            ProposalAction.continue_run,
            stopped,
            _facts(quality_report_valid=False),
        )
    assert info.value.code == QUALITY_GATE_FAILED


def test_a_finished_replan_increments_the_version_and_says_what_changed() -> None:
    revised = _proposal(state=ProposalState.revised)
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.revised,
            ProposalAction.replan_done,
            revised,
            _facts(change_note="x"),
        )
    assert info.value.code == EVIDENCE_CHANGED
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.revised,
            ProposalAction.replan_done,
            revised,
            _facts(new_evidence_version=2),
        )
    assert info.value.code == BAD_REQUEST


def test_execute_needs_a_live_grant_for_the_current_evidence() -> None:
    approved = replace(_proposed(), state=ProposalState.approved)
    used = ExecutionGrant(
        "01GRANT000000000000000000",
        approved.id,
        1,
        PUBLISHER.id,
        PUBLISHER.id,
        T0,
        used_at=T0,
    )
    voided = replace(used, used_at=None, voided_reason="evidence changed")
    old = replace(used, used_at=None, evidence_version=0)
    for grant in (used, voided, old):
        with pytest.raises(ProposalRejected) as info:
            transition(
                ProposalState.approved,
                ProposalAction.execute,
                approved,
                _facts(PUBLISHER, grants=(grant,)),
            )
        assert info.value.code == EVIDENCE_CHANGED
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.approved,
            ProposalAction.execute,
            approved,
            _facts(
                PUBLISHER,
                pointers=ProjectPointers(DRAFT, "01VERSION0000000000000000", RELEASE),
                grants=(replace(used, used_at=None),),
            ),
        )
    assert info.value.code == EVIDENCE_CHANGED


def test_the_execution_identity_must_still_hold_the_role_and_be_the_one_clicking() -> (
    None
):
    approved = replace(_proposed(), state=ProposalState.approved)
    grant = replace(
        ExecutionGrant(
            "01GRANT000000000000000000", approved.id, 1, PUBLISHER.id, PUBLISHER.id, T0
        )
    )
    demoted = (MODELER, REVIEWER, replace(PUBLISHER, roles=frozenset({Role.reviewer})))
    with pytest.raises(ProposalRejected) as info:
        transition(
            ProposalState.approved,
            ProposalAction.execute,
            approved,
            _facts(PUBLISHER, identities=demoted, grants=(grant,)),
        )
    assert info.value.code == FORBIDDEN_ROLE
    with pytest.raises(
        ProposalRejected
    ) as info:  # someone else clicks "publish" on the page
        transition(
            ProposalState.approved,
            ProposalAction.execute,
            approved,
            _facts(MODELER, grants=(grant,)),
        )
    assert info.value.code == FORBIDDEN_ROLE
    # the run engine triggers with the grant: the audit records it separately
    result = transition(
        ProposalState.approved,
        ProposalAction.execute,
        approved,
        _facts(MODELER, grants=(grant,), trigger="run_engine"),
    )
    assert result.executor_id == PUBLISHER.id


def test_stopping_voids_the_grant_and_stops_the_run() -> None:
    approved = replace(_proposed(), state=ProposalState.approved)
    result = transition(ProposalState.approved, ProposalAction.stop, approved, _facts())
    assert result.next_state is ProposalState.stopped and result.void_grants
    assert result.run_stops_with is not None
    with pytest.raises(
        ProposalRejected
    ) as info:  # a reviewer may not stop somebody else's run
        transition(
            ProposalState.proposed, ProposalAction.stop, _proposed(), _facts(REVIEWER)
        )
    assert info.value.code == FORBIDDEN_ROLE
