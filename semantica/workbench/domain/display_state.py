"""Derived display state — the one place that computes it (data-model "卡面九态").

Card state, project lifecycle and a step's "awaiting approval" are not stored;
they follow from the proposal, the project pointers, the current time and who
is looking. The service computes them here and sends the result; the frontend
never re-derives a state, it only refetches at the two moments the result
names (D-T32). Pure functions.

"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Final, Literal

from semantica.workbench.domain.models import (
    AWAITING_APPROVAL,
    Decision,
    ProjectPointers,
    Proposal,
    ProposalState,
    Run,
    RunStatus,
    RunStep,
    require_utc,
)
from semantica.workbench.domain.proposal_state import evidence_verdict, valid_approvers

CardState = Literal[
    "waiting",
    "final_minutes",
    "data_changed",
    "revised",
    "timed_out",
    "stopped",
    "rejected",
    "approved",
    "handled_by_others",
    "draft",
]

# ------------------------------------------------------------------ card states
WAITING: Final[CardState] = "waiting"
FINAL_MINUTES: Final[CardState] = "final_minutes"
DATA_CHANGED: Final[CardState] = "data_changed"
REVISED: Final[CardState] = "revised"
TIMED_OUT: Final[CardState] = "timed_out"
STOPPED: Final[CardState] = "stopped"
REJECTED: Final[CardState] = "rejected"
APPROVED: Final[CardState] = "approved"
HANDLED_BY_OTHERS: Final[CardState] = "handled_by_others"
DRAFT: Final[CardState] = "draft"

#: The nine card states of the approval card; ``DRAFT`` is not a card.
CARD_STATES: frozenset[str] = frozenset(
    {
        WAITING,
        FINAL_MINUTES,
        DATA_CHANGED,
        REVISED,
        TIMED_OUT,
        STOPPED,
        REJECTED,
        APPROVED,
        HANDLED_BY_OTHERS,
    }
)


@dataclass(frozen=True)
class CardView:
    """What the approval card shows for one viewer.

    Attributes:
        state: The card state identifier (WP21 maps it to Chinese copy).
        evidence_current: Whether the proposal still matches the pointers.
        decided_by: Who made the final decision, if any.
        decided_at: When.
        evidence_version: The evidence version the decision was made on.
        deadline_at: The stop time, passed through as stored.
        final_minutes_at: Two minutes before it, passed through as stored.
        published: ``True`` for an executed change set seen by an approver.

    """

    state: CardState
    evidence_current: bool
    decided_by: str | None
    decided_at: datetime | None
    evidence_version: int
    deadline_at: datetime | None
    final_minutes_at: datetime | None
    published: bool = False


def card_state(
    proposal: Proposal,
    pointers: ProjectPointers,
    now: datetime,
    viewer_id: str | None,
    *,
    decisions: tuple[Decision, ...] = (),
) -> CardView:
    """The card state for ``viewer_id`` looking at ``proposal`` at ``now``.

    Rules are applied in the order of the data model and the first hit wins;
    every combination of state, pointers, viewer and time has a result.

    Args:
        proposal: The proposal with its stored state.
        pointers: The project's current pointers.
        now: The current time (UTC).
        viewer_id: The identity looking, or ``None`` for an anonymous view.
        decisions: The proposal's decisions, needed to know its approvers.

    """
    require_utc(now, "now")
    current = evidence_verdict(proposal, pointers) == "current"
    approvers = valid_approvers(
        decisions,
        author_id=proposal.author_id,
        evidence_version=proposal.evidence_version,
    )
    is_approver = viewer_id is not None and viewer_id in approvers
    is_decider = viewer_id is not None and viewer_id == proposal.decided_by
    state: CardState

    # Two rules sit in front of the table.
    if (
        proposal.state is ProposalState.proposed
        and proposal.deadline_at is not None
        and now > proposal.deadline_at
    ):
        state = TIMED_OUT  # shown as timed out before the lazy write-back lands
    elif proposal.state is ProposalState.executed and is_approver:
        state = APPROVED  # with "published": the execution is the release
    elif proposal.state in EVIDENCE_CHECKED and not current:
        state = DATA_CHANGED
    elif proposal.state is ProposalState.revised:
        state = REVISED
    elif proposal.state is ProposalState.timed_out:
        state = TIMED_OUT
    elif proposal.state is ProposalState.stopped:
        state = STOPPED
    elif proposal.state is ProposalState.rejected and is_decider:
        state = REJECTED
    elif (
        proposal.state in (ProposalState.approved, ProposalState.executed)
        and is_approver
    ):
        state = APPROVED
    elif proposal.state in DECIDED_STATES:
        state = HANDLED_BY_OTHERS  # whoever is left did not decide anything that shows
    elif proposal.state is ProposalState.proposed and _in_final_minutes(proposal, now):
        state = FINAL_MINUTES
    elif proposal.state is ProposalState.proposed:
        state = WAITING
    else:
        state = DRAFT

    return CardView(
        state=state,
        evidence_current=current,
        decided_by=proposal.decided_by,
        decided_at=proposal.decided_at,
        evidence_version=proposal.evidence_version,
        deadline_at=proposal.deadline_at,
        final_minutes_at=proposal.final_minutes_at,
        published=state == APPROVED and proposal.state is ProposalState.executed,
    )


#: States for which the pointers matter.
EVIDENCE_CHECKED = frozenset({ProposalState.proposed, ProposalState.approved})

#: States in which somebody other than the viewer may have decided.
DECIDED_STATES = frozenset(
    {
        ProposalState.rejected,
        ProposalState.revised,
        ProposalState.approved,
        ProposalState.executed,
    }
)


def _in_final_minutes(proposal: Proposal, now: datetime) -> bool:
    return proposal.final_minutes_at is not None and now >= proposal.final_minutes_at


# ------------------------------------------------------------------ lifecycle
Lifecycle = Literal["draft", "review", "approved", "published"]


def project_lifecycle(
    has_proposed: bool,
    has_approved_current: bool,
    published_head_version_id: str | None,
) -> Lifecycle:
    """The project's lifecycle, derived.

    Review, else approved, else published, else draft.

    ``pipeline_stage`` is independent of this (FR-004).

    """
    if has_proposed:
        return "review"
    if has_approved_current:
        return "approved"
    if published_head_version_id is not None:
        return "published"
    return "draft"


# ------------------------------------------------------------------ steps
def step_display(step: RunStep, run: Run) -> str:
    """The step's display state.

    Its stored status, or the derived ``awaiting_approval``.

    A step that has not started while its run waits for approval right before
    it shows as ``awaiting_approval`` (the eighth step state); nothing else
    changes a stored status.

    """
    if (
        step.status.value == "not_started"
        and run.status is RunStatus.waiting_approval
        and run.suspended_step == step.seq
    ):
        return AWAITING_APPROVAL
    return step.status.value


__all__ = [
    "APPROVED",
    "CARD_STATES",
    "CardView",
    "DATA_CHANGED",
    "DRAFT",
    "FINAL_MINUTES",
    "HANDLED_BY_OTHERS",
    "REJECTED",
    "REVISED",
    "STOPPED",
    "TIMED_OUT",
    "WAITING",
    "card_state",
    "project_lifecycle",
    "step_display",
]
