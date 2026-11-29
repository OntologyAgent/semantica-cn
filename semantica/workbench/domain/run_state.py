"""The run state machine, the "needs you" table and the input-bypass table.

Whether a run may move from one status to another, what it needs from the
person, and what happens to input that arrives mid-run are all decided by
tables here. WP09 (the run engine) performs the transitions, WP16 wires the
approval-related ones; neither re-derives a rule. Pure data and functions.

"""

from __future__ import annotations

from semantica.workbench.domain.models import PauseReason, Run, RunStatus, StopReason

# ------------------------------------------------------------------ transitions
#: Every edge of the run state diagram in plan.md, plus three the text names:
#: ``queued → failed`` and ``replanning → failed`` (a process restart marks
#: ``queued``, ``running`` and ``replanning`` as ``failed(interrupted)``) and
#: ``failed → stopped`` (giving up, FR-108).
RUN_TRANSITIONS: frozenset[tuple[RunStatus, RunStatus]] = frozenset(
    {
        (RunStatus.queued, RunStatus.planning),
        (RunStatus.queued, RunStatus.running),
        (RunStatus.queued, RunStatus.failed),
        (RunStatus.planning, RunStatus.running),
        (RunStatus.planning, RunStatus.waiting_approval),
        (RunStatus.planning, RunStatus.stopped),
        (RunStatus.running, RunStatus.waiting_approval),
        (RunStatus.running, RunStatus.paused),
        (RunStatus.running, RunStatus.stopped),
        (RunStatus.running, RunStatus.failed),
        (RunStatus.running, RunStatus.completed),
        (RunStatus.running, RunStatus.partial),
        (RunStatus.waiting_approval, RunStatus.running),
        (RunStatus.waiting_approval, RunStatus.replanning),
        (RunStatus.replanning, RunStatus.waiting_approval),
        (RunStatus.replanning, RunStatus.failed),
        (RunStatus.waiting_approval, RunStatus.stopped),
        (RunStatus.running, RunStatus.handed_off),
        (RunStatus.handed_off, RunStatus.running),
        (RunStatus.handed_off, RunStatus.stopped),
        (RunStatus.paused, RunStatus.running),
        (RunStatus.paused, RunStatus.stopped),
        (RunStatus.stopped, RunStatus.waiting_approval),
        (RunStatus.stopped, RunStatus.running),
        (RunStatus.failed, RunStatus.handed_off),
        (RunStatus.failed, RunStatus.running),
        (RunStatus.failed, RunStatus.stopped),
    }
)

#: Statuses a process restart marks as ``failed(interrupted)``.
INTERRUPTED_ON_RESTART: frozenset[RunStatus] = frozenset(
    {RunStatus.queued, RunStatus.running, RunStatus.replanning}
)

#: Statuses with no outgoing edge.
TERMINAL_STATUSES: frozenset[RunStatus] = frozenset(
    {RunStatus.completed, RunStatus.partial}
)

#: Stop reasons after which a run may still continue.
RESUMABLE_STOP_REASONS: frozenset[StopReason] = frozenset(
    {StopReason.approval_timeout, StopReason.by_user}
)

#: What each edge requires (evaluated in the write transaction by the engine).
EDGE_CONDITIONS: dict[tuple[RunStatus, RunStatus], str] = {
    (RunStatus.queued, RunStatus.planning): "plan-first applies to the run kind",
    (RunStatus.queued, RunStatus.running): "any other task",
    (RunStatus.queued, RunStatus.failed): "interrupted before starting (restart)",
    (RunStatus.planning, RunStatus.running): "the user starts execution (L0/L1)",
    (
        RunStatus.planning,
        RunStatus.waiting_approval,
    ): "an L3 plan: proposal created and stop time written in the same transaction",
    (RunStatus.planning, RunStatus.stopped): "cancelled",
    (
        RunStatus.running,
        RunStatus.waiting_approval,
    ): "before an L2/L3 step: proposal and stop time written in the same transaction",
    (
        RunStatus.running,
        RunStatus.paused,
    ): "budget exhausted or unknown, or no progress",
    (RunStatus.running, RunStatus.stopped): "the user stops at a safe point",
    (RunStatus.running, RunStatus.failed): "a step failed and its retries are used up",
    (RunStatus.running, RunStatus.completed): "every step completed",
    (RunStatus.running, RunStatus.partial): "steps were skipped",
    (
        RunStatus.waiting_approval,
        RunStatus.running,
    ): "approved and continued; the step runs once as the approver",
    (
        RunStatus.waiting_approval,
        RunStatus.replanning,
    ): "change requested: new parameters",
    (
        RunStatus.replanning,
        RunStatus.waiting_approval,
    ): "replan finished and says what changed",
    (RunStatus.replanning, RunStatus.failed): "interrupted while replanning (restart)",
    (
        RunStatus.waiting_approval,
        RunStatus.stopped,
    ): "rejected, timed out, or stopped by the user",
    (RunStatus.running, RunStatus.handed_off): "handed to a human",
    (
        RunStatus.handed_off,
        RunStatus.running,
    ): "a human with the required role took over",
    (RunStatus.handed_off, RunStatus.stopped): "given up",
    (
        RunStatus.paused,
        RunStatus.running,
    ): "continued (budget restored or the user decides)",
    (RunStatus.paused, RunStatus.stopped): "stopped",
    (
        RunStatus.stopped,
        RunStatus.waiting_approval,
    ): "continued from here: evidence and grant re-validated, new stop time",
    (
        RunStatus.stopped,
        RunStatus.running,
    ): "continued from here by the recovery table, from the cursor",
    (RunStatus.failed, RunStatus.handed_off): "handed to a human",
    (
        RunStatus.failed,
        RunStatus.running,
    ): "the step is retried or its parameters changed",
    (RunStatus.failed, RunStatus.stopped): "given up",
}

assert set(EDGE_CONDITIONS) == RUN_TRANSITIONS, "every edge has its condition"


class IllegalRunTransition(Exception):
    """A run may not move along this edge (or not under these circumstances)."""

    def __init__(self, source: RunStatus, target: RunStatus, reason: str) -> None:
        super().__init__(f"{source.value} -> {target.value}: {reason}")
        self.source = source
        self.target = target
        self.reason = reason


def can_transition(
    source: RunStatus, target: RunStatus, *, run: Run | None = None
) -> bool:
    """Whether the run in status ``source`` may move to ``target``.

    ``run`` adds what the status alone does not know: a run stopped by a
    rejection or a cancellation has no way back, and a run that is waiting
    leaves that state only through its proposal.

    """
    if (source, target) not in RUN_TRANSITIONS:
        return False
    if run is not None:
        if (
            source is RunStatus.stopped
            and run.stop_reason not in RESUMABLE_STOP_REASONS
        ):
            return False
        if (
            source is RunStatus.stopped
            and target is RunStatus.waiting_approval
            and run.stop_reason not in RESUMABLE_STOP_REASONS
        ):
            return False
    return True


def assert_transition(
    source: RunStatus, target: RunStatus, *, run: Run | None = None
) -> None:
    """Raise :class:`IllegalRunTransition` unless :func:`can_transition` holds."""
    if (source, target) not in RUN_TRANSITIONS:
        raise IllegalRunTransition(
            source, target, "no such edge in the run state diagram"
        )
    if run is not None and not can_transition(source, target, run=run):
        raise IllegalRunTransition(
            source,
            target,
            f"a run stopped by"
            f" {run.stop_reason.value if run.stop_reason else 'nothing'} cannot"
            f" continue",
        )


# ------------------------------------------------------------------ needs you
def needs_you(status: RunStatus, stop_reason: StopReason | None = None) -> bool:
    """The "needs you" flag of ``contracts/sse-events.md``, a run-level fact."""
    if status in (RunStatus.queued, RunStatus.running, RunStatus.replanning):
        return False
    if status is RunStatus.stopped:
        return stop_reason in RESUMABLE_STOP_REASONS
    if status in TERMINAL_STATUSES:
        return False
    return True  # planning, waiting_approval, paused, handed_off, failed


def resumable(status: RunStatus, stop_reason: StopReason | None = None) -> bool:
    """Whether "continue from here" is offered for a run in this status."""
    if status is RunStatus.stopped:
        return stop_reason in RESUMABLE_STOP_REASONS
    return status in (RunStatus.paused, RunStatus.failed)


# ------------------------------------------------------------------ input bypass
InputKind = str
Disposition = str

INPUT_KINDS: frozenset[str] = frozenset({"append", "question", "edit_request"})

#: Dispositions of ``plan.md`` §输入旁路按运行状态的处理.
MERGE_INTO_PLAN = "merge_into_plan"
ACCEPT = "accept"
CONVERT_TO_PLAN_CHANGE = "convert_to_plan_change"
HOLD_UNTIL_SAFE_POINT = "hold_until_safe_point"
CONVERT_TO_CHANGE_REQUEST = "convert_to_change_request"
ACCEPT_AS_CHANGE = "accept_as_change"
HOLD_UNTIL_RESUME = "hold_until_resume"
REJECT_409 = "reject_409"
START_NEW_RUN = "start_new_run"
REJECT_409_RUN_NOT_RESUMABLE = "reject_409_RUN_NOT_RESUMABLE"

_PLANNING_ROW = (MERGE_INTO_PLAN, ACCEPT, CONVERT_TO_PLAN_CHANGE)
_RUNNING_ROW = (HOLD_UNTIL_SAFE_POINT, ACCEPT, HOLD_UNTIL_SAFE_POINT)
_WAITING_ROW = (CONVERT_TO_CHANGE_REQUEST, ACCEPT, ACCEPT_AS_CHANGE)
_REPLANNING_ROW = (REJECT_409, ACCEPT, REJECT_409)
_PAUSED_ROW = (HOLD_UNTIL_RESUME, ACCEPT, ACCEPT)
_STOPPED_ROW = (START_NEW_RUN, ACCEPT, REJECT_409_RUN_NOT_RESUMABLE)
_ORDER = ("append", "question", "edit_request")

INPUT_DISPOSITION: dict[tuple[RunStatus, InputKind], Disposition] = {
    **{
        (status, kind): value
        for status in (RunStatus.queued, RunStatus.planning)
        for kind, value in zip(_ORDER, _PLANNING_ROW)
    },
    **{(RunStatus.running, kind): value for kind, value in zip(_ORDER, _RUNNING_ROW)},
    **{
        (RunStatus.waiting_approval, kind): value
        for kind, value in zip(_ORDER, _WAITING_ROW)
    },
    **{
        (RunStatus.replanning, kind): value
        for kind, value in zip(_ORDER, _REPLANNING_ROW)
    },
    **{(RunStatus.paused, kind): value for kind, value in zip(_ORDER, _PAUSED_ROW)},
    # plan.md's table does not list ``handed_off``; it waits for a human like ``paused``
    # does.
    **{(RunStatus.handed_off, kind): value for kind, value in zip(_ORDER, _PAUSED_ROW)},
    **{
        (status, kind): value
        for status in (RunStatus.stopped, RunStatus.failed, *TERMINAL_STATUSES)
        for kind, value in zip(_ORDER, _STOPPED_ROW)
    },
}


def input_disposition(status: RunStatus, kind: str) -> Disposition:
    """What happens to input of ``kind`` while the run is in ``status``.

    Raises:
        ValueError: For an input kind outside :data:`INPUT_KINDS` (the route answers
        400).

    """
    if kind not in INPUT_KINDS:
        raise ValueError(
            f"unknown input kind {kind!r}; expected one of {sorted(INPUT_KINDS)}"
        )
    return INPUT_DISPOSITION[(status, kind)]


def pause_reason_of(
    status: RunStatus, reason: PauseReason | None
) -> PauseReason | None:
    """The pause reason a run in ``status`` carries, or ``None`` (consistency
    helper).
    """
    return reason if status is RunStatus.paused else None


__all__ = [
    "ACCEPT",
    "ACCEPT_AS_CHANGE",
    "CONVERT_TO_CHANGE_REQUEST",
    "CONVERT_TO_PLAN_CHANGE",
    "EDGE_CONDITIONS",
    "HOLD_UNTIL_RESUME",
    "HOLD_UNTIL_SAFE_POINT",
    "INPUT_DISPOSITION",
    "INPUT_KINDS",
    "INTERRUPTED_ON_RESTART",
    "IllegalRunTransition",
    "MERGE_INTO_PLAN",
    "REJECT_409",
    "REJECT_409_RUN_NOT_RESUMABLE",
    "RESUMABLE_STOP_REASONS",
    "RUN_TRANSITIONS",
    "START_NEW_RUN",
    "TERMINAL_STATUSES",
    "assert_transition",
    "can_transition",
    "input_disposition",
    "needs_you",
    "pause_reason_of",
    "resumable",
]
