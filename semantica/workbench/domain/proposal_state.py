"""The proposal state machine and its guards (data-model Entity 8).

"One thing a human must decide" moves only along the transitions in
:data:`PROPOSAL_TRANSITIONS`, and only when every guard of that transition
holds. The service layer (WP15) reads the facts inside one immediate
transaction, calls :func:`transition`, and writes what the result says; it
never re-implements a rule. Nothing here touches the database.

"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from semantica.workbench.domain.models import (
    Decision,
    DecisionAction,
    ExecutionGrant,
    Identity,
    ProjectPointers,
    Proposal,
    ProposalAction,
    ProposalKind,
    ProposalState,
    Role,
    RunStatus,
    StopReason,
    deadline_for,
    require_utc,
)
from semantica.workbench.domain.roles import (
    FORBIDDEN_ROLE,
    SELF_APPROVAL,
    eligible_approvers,
    is_reviewer,
    separation_violation,
)

# ------------------------------------------------------------------ error codes
ILLEGAL_TRANSITION = "ILLEGAL_TRANSITION"
NOT_ELIGIBLE_APPROVER = "NOT_ELIGIBLE_APPROVER"
INSUFFICIENT_APPROVALS = "INSUFFICIENT_APPROVALS"
EVIDENCE_CHANGED = "EVIDENCE_CHANGED"
RUN_NOT_RESUMABLE = "RUN_NOT_RESUMABLE"
TIMED_OUT = "TIMED_OUT"
QUALITY_GATE_FAILED = "QUALITY_GATE_FAILED"
EMPTY_CHANGE = "EMPTY_CHANGE"
BASELINE_REQUIRED = "BASELINE_REQUIRED"
BAD_REQUEST = "BAD_REQUEST"


class ProposalRejected(Exception):
    """A transition was refused; ``code`` is the REST contract's error code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


# ------------------------------------------------------------------ the table
#: (state, action) -> (next state, guards evaluated in this order).
#: Every row of the "持久化迁移" table in data-model.md, plus ``stopped → draft``
#: from the state diagram in plan.md. ``approve`` reaches ``approved`` only
#: when the required number of distinct approvers is reached; until then the
# proposal stays ``proposed`` and the vote is recorded.
PROPOSAL_TRANSITIONS: dict[
    tuple[ProposalState, ProposalAction], tuple[ProposalState, tuple[str, ...]]
] = {
    (ProposalState.draft, ProposalAction.submit): (
        ProposalState.proposed,
        (
            "author_submits",
            "change_not_empty",
            "quality_passed",
            "draft_is_target",
            "baseline_if_published",
        ),
    ),
    (ProposalState.proposed, ProposalAction.approve): (
        ProposalState.approved,
        ("approver_eligible", "not_timed_out", "draft_is_target"),
    ),
    (ProposalState.proposed, ProposalAction.reject): (
        ProposalState.rejected,
        ("reviewer_not_author", "not_timed_out"),
    ),
    (ProposalState.proposed, ProposalAction.request_changes): (
        ProposalState.revised,
        ("reviewer_not_author", "not_timed_out", "params_present"),
    ),
    (ProposalState.proposed, ProposalAction.timeout): (
        ProposalState.timed_out,
        ("deadline_passed",),
    ),
    (ProposalState.proposed, ProposalAction.stop): (
        ProposalState.stopped,
        ("may_stop",),
    ),
    (ProposalState.proposed, ProposalAction.adopt_evidence): (
        ProposalState.proposed,
        ("author_adopts", "newer_evidence"),
    ),
    # data-model.md ``revised → proposed``: 依据版本递增，写明改了什么. The new
    # draft the replan produced may differ from the old target; ``approve`` checks
    # the draft and the quality gate against the adopted target.
    (ProposalState.revised, ProposalAction.replan_done): (
        ProposalState.proposed,
        (
            "author_finishes_replan",
            "evidence_incremented",
            "change_note_present",
            "new_target_present",
        ),
    ),
    (ProposalState.revised, ProposalAction.back_to_draft): (ProposalState.draft, ()),
    (ProposalState.rejected, ProposalAction.back_to_draft): (ProposalState.draft, ()),
    (ProposalState.stopped, ProposalAction.continue_run): (
        ProposalState.proposed,
        ("continuer_allowed", "run_resumable", "evidence_revalidated"),
    ),
    (ProposalState.stopped, ProposalAction.back_to_draft): (ProposalState.draft, ()),
    (ProposalState.timed_out, ProposalAction.continue_run): (
        ProposalState.proposed,
        ("continuer_allowed", "evidence_revalidated"),
    ),
    (ProposalState.approved, ProposalAction.adopt_evidence): (
        ProposalState.proposed,
        ("author_adopts", "newer_evidence"),
    ),
    (ProposalState.approved, ProposalAction.stop): (
        ProposalState.stopped,
        ("may_stop",),
    ),
    (ProposalState.approved, ProposalAction.execute): (
        ProposalState.executed,
        (
            "grant_live",
            "pointers_match_evidence",
            "quality_passed",
            "executor_has_role",
            "trigger_allowed",
        ),
    ),
}

#: States in which the evidence (the two project pointers) is still checked.
EVIDENCE_STATES = frozenset({ProposalState.proposed, ProposalState.approved})

EvidenceVerdict = Literal["current", "draft_moved", "base_moved"]


# ------------------------------------------------------------------ facts and result
@dataclass(frozen=True)
class GuardFacts:
    """Everything the service reads before calling :func:`transition`.

    All of it comes from one immediate transaction.

    Attributes:
        actor: The identity behind the request.
        author: The proposal's author.
        pointers: The project's two pointers and the published version's snapshot.
        quality_passed: The quality gate's verdict on the target snapshot.
        quality_report_valid: The proposal's quality report still applies to the target.
        change_non_empty: The diff has entries, or an action proposal carries an action.
        decisions: The proposal's decisions (superseded ones are ignored where it
        matters).
        identities: Every identity, to count eligible approvers.
        now: The current time (UTC).
        run_status: Status of the run the proposal belongs to, if any.
        run_resumable: Whether that run can continue.
        params: Changed parameters that came with ``request_changes``.
        new_evidence_version: The newest evidence version attached to the proposal.
        change_note: What changed in the newest evidence version.
        grants: Execution grants issued for this proposal.
        timeout_minutes: Approval timeout of the policy in force.
        trigger: ``page`` when a person clicks, ``run_engine`` when the run resumes.
        delegation_active: Whether a delegation (FR-115) is in force for this
            action class and initiator — then the execution identity is the
            author, not an approver.
        new_target_snapshot_id: The target of the newest evidence version, when
            a replan or an adopted version moved the draft.

    """

    actor: Identity
    author: Identity
    pointers: ProjectPointers
    quality_passed: bool
    quality_report_valid: bool
    change_non_empty: bool
    decisions: tuple[Decision, ...]
    identities: tuple[Identity, ...]
    now: datetime
    run_status: RunStatus | None = None
    run_resumable: bool = False
    params: dict | None = None
    new_evidence_version: int | None = None
    change_note: str | None = None
    grants: tuple[ExecutionGrant, ...] = ()
    timeout_minutes: int = 15
    trigger: str = "page"
    delegation_active: bool = False
    new_target_snapshot_id: str | None = None


@dataclass(frozen=True)
class Transition:
    """What :func:`transition` decided the service must write.

    Attributes:
        next_state: The proposal's state afterwards (it equals the current one
            when a valid approval does not yet reach the required count).
        record_decision: Whether the action is recorded as a decision.
        approvals_complete: Whether the required number of distinct approvers is
        reached.
        executor_id: The last qualifying approver, once the count is reached;
            for ``execute`` the grant's execution identity.
        evidence_version: The evidence version the proposal carries afterwards.
        target_snapshot_id: The target snapshot the proposal carries afterwards,
            when a replan or an adopted version moved it; ``None`` leaves it.
        supersede_decisions: Earlier decisions are kept but marked superseded.
        deadline_at: New stop time when the proposal (re-)enters ``proposed``.
        final_minutes_at: Two minutes before ``deadline_at``.
        run_stops_with: The run's stop reason when the transition stops the run.
        void_grants: Existing execution grants are voided.

    """

    next_state: ProposalState
    record_decision: bool = False
    approvals_complete: bool = False
    executor_id: str | None = None
    evidence_version: int | None = None
    target_snapshot_id: str | None = None
    supersede_decisions: bool = False
    deadline_at: datetime | None = None
    final_minutes_at: datetime | None = None
    run_stops_with: StopReason | None = None
    void_grants: bool = False


# ------------------------------------------------------------------ derived facts
def pointers_verdict(proposal: Proposal, pointers: ProjectPointers) -> EvidenceVerdict:
    """Compare the project pointers with the proposal's evidence, whatever its state."""
    if pointers.draft_head_snapshot_id != proposal.target_snapshot_id:
        return "draft_moved"
    if pointers.has_published_version:
        # A published version without its snapshot is not a baseline anybody
        # can name: moved, never "current" (fail closed on the inconsistent pair).
        if pointers.published_snapshot_id is None:
            return "base_moved"
        if proposal.base_snapshot_id != pointers.published_snapshot_id:
            return "base_moved"
    elif proposal.base_snapshot_id is not None:
        return "base_moved"
    return "current"


def evidence_verdict(proposal: Proposal, pointers: ProjectPointers) -> EvidenceVerdict:
    """Whether the proposal's evidence is still what the project points at.

    Only meaningful for ``proposed`` and ``approved``; other states report
    ``"current"``. Evaluated, never stored. Guards that re-validate a
    stopped or timed-out proposal use :func:`pointers_verdict` directly.

    """
    if proposal.state not in EVIDENCE_STATES:
        return "current"
    return pointers_verdict(proposal, pointers)


def evidence_current(proposal: Proposal, pointers: ProjectPointers) -> bool:
    """Boolean form of :func:`evidence_verdict` (the ``GET /proposals/{id}`` field)."""
    return evidence_verdict(proposal, pointers) == "current"


def timeout_due(proposal: Proposal, now: datetime) -> bool:
    """Whether ``now`` is past the deadline. Only the ``proposed`` phase is bounded
    (D-T31).
    """
    require_utc(now, "now")
    return (
        proposal.state == ProposalState.proposed
        and proposal.deadline_at is not None
        and now > proposal.deadline_at
    )


def valid_approvers(
    decisions: Iterable[Decision], *, author_id: str, evidence_version: int
) -> frozenset[str]:
    """Distinct reviewers whose approvals count for ``evidence_version``.

    Superseded decisions and the author's own do not count; two votes by one
    person count once.

    """
    return frozenset(
        d.actor_id
        for d in decisions
        if d.action == DecisionAction.approve
        and not d.superseded
        and d.evidence_version == evidence_version
        and d.actor_id != author_id
    )


def count_approvals(
    decisions: Iterable[Decision], *, author_id: str, evidence_version: int
) -> int:
    """Number of distinct approvals that count (see :func:`valid_approvers`)."""
    return len(
        valid_approvers(
            decisions, author_id=author_id, evidence_version=evidence_version
        )
    )


# ------------------------------------------------------------------ the guards
def _is_author(actor: Identity, proposal: Proposal) -> bool:
    return actor.id == proposal.author_id


def _live_grant(proposal: Proposal, facts: GuardFacts) -> ExecutionGrant | None:
    """The unused, un-voided grant *of this proposal* for its current evidence
    version."""
    return next(
        (
            g
            for g in facts.grants
            if g.is_live
            and g.proposal_id == proposal.id
            and g.evidence_version == proposal.evidence_version
        ),
        None,
    )


def _author_submits(proposal: Proposal, facts: GuardFacts) -> None:
    if not _is_author(facts.actor, proposal):
        raise ProposalRejected(FORBIDDEN_ROLE, "only the author may submit a proposal")
    if Role.modeler not in facts.actor.roles:
        raise ProposalRejected(
            FORBIDDEN_ROLE, "the author of a proposal must be a modeler"
        )


def _change_not_empty(proposal: Proposal, facts: GuardFacts) -> None:
    if not facts.change_non_empty:
        raise ProposalRejected(EMPTY_CHANGE, "the proposal changes nothing")


def _quality_passed(proposal: Proposal, facts: GuardFacts) -> None:
    if not facts.quality_passed:
        raise ProposalRejected(
            QUALITY_GATE_FAILED, "the target snapshot does not pass the quality gate"
        )


def _draft_is_target(proposal: Proposal, facts: GuardFacts) -> None:
    if facts.pointers.draft_head_snapshot_id != proposal.target_snapshot_id:
        raise ProposalRejected(
            EVIDENCE_CHANGED, "the draft is no longer the proposal's target"
        )


def _baseline_if_published(proposal: Proposal, facts: GuardFacts) -> None:
    """A change set needs a baseline exactly when the project has a release."""
    if proposal.kind != ProposalKind.change_set:
        return
    if facts.pointers.has_published_version and proposal.base_snapshot_id is None:
        raise ProposalRejected(
            BASELINE_REQUIRED,
            "the project has a published version; a change set needs a baseline",
        )
    if (
        not facts.pointers.has_published_version
        and proposal.base_snapshot_id is not None
    ):
        raise ProposalRejected(
            BASELINE_REQUIRED,
            "the project has no published version; the first release starts from an"
            " empty baseline",
        )


def _approver_eligible(proposal: Proposal, facts: GuardFacts) -> None:
    reason = separation_violation(facts.actor, proposal)
    if reason is not None:
        raise ProposalRejected(reason, "the actor may not approve this proposal")
    if facts.actor.id not in {identity.id for identity in facts.identities}:
        raise ProposalRejected(
            NOT_ELIGIBLE_APPROVER, "the actor is not a known identity"
        )
    eligible = eligible_approvers(proposal, facts.identities)
    if len(eligible) < proposal.required_approvals:
        raise ProposalRejected(
            INSUFFICIENT_APPROVALS,
            f"{proposal.required_approvals} distinct approvers holding "
            f"{proposal.required_role.value} are required; {len(eligible)} exist",
        )


def _not_timed_out(proposal: Proposal, facts: GuardFacts) -> None:
    if timeout_due(proposal, facts.now):
        raise ProposalRejected(TIMED_OUT, "the approval deadline has passed")


def _reviewer_not_author(proposal: Proposal, facts: GuardFacts) -> None:
    """Deciding needs the reviewer role only — never the proposal's
    ``required_role``.
    """
    if _is_author(facts.actor, proposal):
        raise ProposalRejected(
            SELF_APPROVAL, "the author may not decide on their own proposal"
        )
    if not is_reviewer(facts.actor):
        raise ProposalRejected(FORBIDDEN_ROLE, "only a reviewer may decide")


def _deadline_passed(proposal: Proposal, facts: GuardFacts) -> None:
    if not timeout_due(proposal, facts.now):
        raise ProposalRejected(ILLEGAL_TRANSITION, "the deadline has not passed")


def _params_present(proposal: Proposal, facts: GuardFacts) -> None:
    if not facts.params:
        raise ProposalRejected(
            BAD_REQUEST, "requesting changes needs the changed parameters"
        )


def _may_stop(proposal: Proposal, facts: GuardFacts) -> None:
    """rest-api.md ``POST /proposals/{id}/stop``: 作者."""
    if not _is_author(facts.actor, proposal):
        raise ProposalRejected(FORBIDDEN_ROLE, "only the author may stop the wait")


def _continuer_allowed(proposal: Proposal, facts: GuardFacts) -> None:
    """「从这里继续」: the author, or a reviewer who holds ``required_role``
    (the people who could have decided it). Nobody else resumes a wait."""
    if _is_author(facts.actor, proposal):
        return
    if not is_reviewer(facts.actor) or proposal.required_role not in facts.actor.roles:
        raise ProposalRejected(
            FORBIDDEN_ROLE, "only the author or an eligible approver may continue"
        )


def _author_adopts(proposal: Proposal, facts: GuardFacts) -> None:
    """The author adopts a new evidence version into their own proposal.

    rest-api.md line 127 says 评审者; the recorded decision (reasons canvas) is
    the author: a reviewer never edits a proposal, they decide on it.
    """
    if not _is_author(facts.actor, proposal) or Role.modeler not in facts.actor.roles:
        raise ProposalRejected(
            FORBIDDEN_ROLE, "only the author may adopt a new evidence version"
        )


def _author_finishes_replan(proposal: Proposal, facts: GuardFacts) -> None:
    if not _is_author(facts.actor, proposal) or Role.modeler not in facts.actor.roles:
        raise ProposalRejected(
            FORBIDDEN_ROLE, "only the author may finish the replan of a proposal"
        )


def _newer_evidence(proposal: Proposal, facts: GuardFacts) -> None:
    if (
        facts.new_evidence_version is None
        or facts.new_evidence_version <= proposal.evidence_version
    ):
        raise ProposalRejected(
            EVIDENCE_CHANGED, "there is no newer evidence version to adopt"
        )


def _evidence_incremented(proposal: Proposal, facts: GuardFacts) -> None:
    if facts.new_evidence_version != proposal.evidence_version + 1:
        raise ProposalRejected(
            EVIDENCE_CHANGED, "a finished replan must attach evidence version + 1"
        )


def _change_note_present(proposal: Proposal, facts: GuardFacts) -> None:
    if not (facts.change_note or "").strip():
        raise ProposalRejected(BAD_REQUEST, "a finished replan must say what changed")


def _new_target_present(proposal: Proposal, facts: GuardFacts) -> None:
    if not facts.new_target_snapshot_id:
        raise ProposalRejected(
            EVIDENCE_CHANGED, "a finished replan must name the target it produced"
        )


def _run_resumable(proposal: Proposal, facts: GuardFacts) -> None:
    if facts.run_status is not None and not facts.run_resumable:
        raise ProposalRejected(RUN_NOT_RESUMABLE, "the run can no longer continue")


def _evidence_revalidated(proposal: Proposal, facts: GuardFacts) -> None:
    if pointers_verdict(proposal, facts.pointers) != "current":
        raise ProposalRejected(
            EVIDENCE_CHANGED, "the evidence moved on; regenerate the change first"
        )
    if not facts.quality_report_valid:
        raise ProposalRejected(
            QUALITY_GATE_FAILED, "the quality report no longer applies"
        )


def _grant_live(proposal: Proposal, facts: GuardFacts) -> None:
    if _live_grant(proposal, facts) is None:
        raise ProposalRejected(
            EVIDENCE_CHANGED, "no unused execution grant for this evidence version"
        )


def _pointers_match_evidence(proposal: Proposal, facts: GuardFacts) -> None:
    if evidence_verdict(proposal, facts.pointers) != "current":
        raise ProposalRejected(
            EVIDENCE_CHANGED, "the project pointers no longer match the evidence"
        )


def _executor_has_role(proposal: Proposal, facts: GuardFacts) -> None:
    """The grant's execution identity still holds ``required_role`` and is still
    one of the people the data model allows to execute: the last qualifying
    approver, or — under a delegation — the author (the initiator)."""
    grant = _live_grant(proposal, facts)
    assert grant is not None  # the previous guard established it
    executor = next((i for i in facts.identities if i.id == grant.executed_as), None)
    if executor is None or proposal.required_role not in executor.roles:
        raise ProposalRejected(
            FORBIDDEN_ROLE, "the execution identity no longer holds the required role"
        )
    if facts.delegation_active:
        if grant.executed_as != proposal.author_id:
            raise ProposalRejected(
                FORBIDDEN_ROLE, "a delegated execution runs as the author"
            )
        return
    voters = valid_approvers(
        facts.decisions,
        author_id=proposal.author_id,
        evidence_version=proposal.evidence_version,
    )
    if grant.executed_as not in voters:
        raise ProposalRejected(
            FORBIDDEN_ROLE,
            "the execution identity is not a qualifying approver of this evidence"
            " version",
        )


def _trigger_allowed(proposal: Proposal, facts: GuardFacts) -> None:
    grant = _live_grant(proposal, facts)
    assert grant is not None
    if facts.trigger == "run_engine":
        return
    # the run engine executes with the grant; the audit names it as the trigger
    if facts.actor.id != grant.executed_as:
        raise ProposalRejected(
            FORBIDDEN_ROLE,
            "only the grant's execution identity may trigger the execution from a page",
        )


Guard = Callable[[Proposal, GuardFacts], None]

GUARDS: dict[str, Guard] = {
    "author_submits": _author_submits,
    "change_not_empty": _change_not_empty,
    "quality_passed": _quality_passed,
    "draft_is_target": _draft_is_target,
    "baseline_if_published": _baseline_if_published,
    "approver_eligible": _approver_eligible,
    "not_timed_out": _not_timed_out,
    "reviewer_not_author": _reviewer_not_author,
    "deadline_passed": _deadline_passed,
    "params_present": _params_present,
    "may_stop": _may_stop,
    "continuer_allowed": _continuer_allowed,
    "author_adopts": _author_adopts,
    "author_finishes_replan": _author_finishes_replan,
    "newer_evidence": _newer_evidence,
    "evidence_incremented": _evidence_incremented,
    "change_note_present": _change_note_present,
    "new_target_present": _new_target_present,
    "run_resumable": _run_resumable,
    "evidence_revalidated": _evidence_revalidated,
    "grant_live": _grant_live,
    "pointers_match_evidence": _pointers_match_evidence,
    "executor_has_role": _executor_has_role,
    "trigger_allowed": _trigger_allowed,
}


# ------------------------------------------------------------------ transition
def transition(
    current: ProposalState,
    action: ProposalAction,
    proposal: Proposal,
    facts: GuardFacts,
) -> Transition:
    """Decide ``action`` on a proposal in ``current``.

    Raises :class:`ProposalRejected` when refused.

    ``current`` must agree with the proposal's stored state.

    """
    require_utc(facts.now, "facts.now")
    if current is not proposal.state:
        raise ProposalRejected(
            ILLEGAL_TRANSITION, "the state argument disagrees with the proposal"
        )
    key = (current, action)
    if key not in PROPOSAL_TRANSITIONS:
        raise ProposalRejected(
            ILLEGAL_TRANSITION,
            f"{action.value} is not possible for a {current.value} proposal",
        )
    next_state, guard_names = PROPOSAL_TRANSITIONS[key]
    for name in guard_names:
        GUARDS[name](proposal, facts)

    if action is ProposalAction.approve:
        # Only votes that would still count today: an approver who lost the role
        # (or vanished) after voting no longer counts toward the quorum.
        still_eligible = {
            identity.id for identity in eligible_approvers(proposal, facts.identities)
        }
        voters = (
            valid_approvers(
                facts.decisions,
                author_id=proposal.author_id,
                evidence_version=proposal.evidence_version,
            )
            & still_eligible
        ) | {facts.actor.id}
        if len(voters) < proposal.required_approvals:
            return Transition(next_state=current, record_decision=True)
        return Transition(
            next_state=ProposalState.approved,
            record_decision=True,
            approvals_complete=True,
            executor_id=facts.actor.id,
        )
    if action in (
        ProposalAction.submit,
        ProposalAction.continue_run,
        ProposalAction.replan_done,
    ):
        deadline, final = deadline_for(facts.now, facts.timeout_minutes)
        return Transition(
            next_state=next_state,
            deadline_at=deadline,
            final_minutes_at=final,
            evidence_version=(
                facts.new_evidence_version
                if action is ProposalAction.replan_done
                else proposal.evidence_version
            ),
            target_snapshot_id=(
                facts.new_target_snapshot_id
                if action is ProposalAction.replan_done
                else None
            ),
        )
    if action is ProposalAction.adopt_evidence:
        return Transition(
            next_state=next_state,
            evidence_version=facts.new_evidence_version,
            target_snapshot_id=facts.new_target_snapshot_id,
            supersede_decisions=True,
            void_grants=current is ProposalState.approved,
        )
    if action is ProposalAction.reject:
        return Transition(
            next_state=next_state,
            record_decision=True,
            run_stops_with=StopReason.rejected,
        )
    if action is ProposalAction.request_changes:
        return Transition(next_state=next_state, record_decision=True)
    if action is ProposalAction.stop:
        return Transition(
            next_state=next_state, run_stops_with=StopReason.by_user, void_grants=True
        )
    if action is ProposalAction.execute:
        grant = _live_grant(proposal, facts)
        return Transition(
            next_state=next_state, executor_id=grant.executed_as if grant else None
        )
    return Transition(next_state=next_state)


__all__ = [
    "BAD_REQUEST",
    "BASELINE_REQUIRED",
    "EVIDENCE_STATES",
    "EMPTY_CHANGE",
    "EVIDENCE_CHANGED",
    "EvidenceVerdict",
    "FORBIDDEN_ROLE",
    "GuardFacts",
    "GUARDS",
    "ILLEGAL_TRANSITION",
    "INSUFFICIENT_APPROVALS",
    "NOT_ELIGIBLE_APPROVER",
    "PROPOSAL_TRANSITIONS",
    "ProposalRejected",
    "QUALITY_GATE_FAILED",
    "RUN_NOT_RESUMABLE",
    "SELF_APPROVAL",
    "TIMED_OUT",
    "Transition",
    "count_approvals",
    "evidence_current",
    "evidence_verdict",
    "pointers_verdict",
    "timeout_due",
    "transition",
    "valid_approvers",
]
