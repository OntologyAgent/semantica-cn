"""The recovery table (plan.md §恢复表): after a restart or a manual continue.

The run engine does not improvise after a crash. It collects a few facts and
reads the action off :data:`RECOVERY_ROWS`, first match wins: probe the effect
first, then backfill, redo, or hand over to a human. A combination no row
names ends with a human, never with a silent go-ahead. WP09 performs the rows
owned by the run engine; WP16 implements the approval-related rows through
its recovery hook. Pure data and functions.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from semantica.workbench.domain.models import ProposalState, RunStatus, StopReason

# ------------------------------------------------------------------ actions
KEEP = "keep"
CONTINUE_FROM_CURSOR = "continue_from_cursor"
BACKFILL = "backfill"
REDO = "redo"
RESTART_REPLAN = "restart_replan"
BACK_TO_WAITING = "back_to_waiting"
CONTINUE_AFTER_HANDOFF = "continue_after_handoff"
HAND_TO_HUMAN = "hand_to_human"
NOT_RESUMABLE = "not_resumable"

RECOVERY_ACTIONS: frozenset[str] = frozenset(
    {
        KEEP,
        CONTINUE_FROM_CURSOR,
        BACKFILL,
        REDO,
        RESTART_REPLAN,
        BACK_TO_WAITING,
        CONTINUE_AFTER_HANDOFF,
        HAND_TO_HUMAN,
        NOT_RESUMABLE,
    }
)

#: Who performs a row: the run engine (WP09) or the approval integration (WP16).
ENGINE = "WP09"
APPROVAL = "WP16"

# Step kinds as the recovery table names them.
STEP_APPROVAL = "approval"  # an L2/L3 step the run waits before
STEP_PLAN_APPROVAL = "plan_approval"  # the L3 plan approval
STEP_WORK = "work"  # an ordinary step
STEP_REPLANNING = "replanning"  # interrupted while replanning

EFFECT_HAPPENED = "happened"
EFFECT_NOT_HAPPENED = "not_happened"
EFFECT_UNKNOWN = "unknown"

StepKind = str
EffectVerdict = str


@dataclass(frozen=True)
class RecoveryFacts:
    """The three columns of the recovery table plus the effect probe's verdict.

    Attributes:
        run_status: The run's status after the restart or at the continue.
        stop_reason: The run's stop reason, if it is stopped.
        error_code: The run's error code (``interrupted`` after a restart).
        step_seq: The interrupted or awaited step, if any.
        step_kind: Which kind of step it is (see the ``STEP_*`` constants).
        step_reentrant: Whether the step may simply run again.
        effect_probe: What the step's effect probe found (``happened``,
            ``not_happened``, ``unknown``), or ``None`` when there is nothing to probe.
        proposal_state: State of the proposal the run waits for, read by the caller.
        grant_unused: Whether an unused execution grant still exists.
        plan_fingerprint_matches: For a plan approval: the approved plan still matches.
    """

    run_status: RunStatus
    stop_reason: StopReason | None = None
    error_code: str | None = None
    step_seq: int | None = None
    step_kind: StepKind | None = None
    step_reentrant: bool | None = None
    effect_probe: EffectVerdict | None = None
    proposal_state: ProposalState | None = None
    grant_unused: bool = False
    plan_fingerprint_matches: bool = True


@dataclass(frozen=True)
class RecoveryAction:
    """One row's decision: what to do, who does it, and the table's own words."""

    action: str
    owner: str
    note: str
    row: int


@dataclass(frozen=True)
class _Row:
    number: int
    owner: str
    note: str
    action: str
    matches: Callable[[RecoveryFacts], bool]


def _stopped_resumable(f: RecoveryFacts) -> bool:
    return f.run_status is RunStatus.stopped and f.stop_reason in (
        StopReason.approval_timeout,
        StopReason.by_user,
    )


def _interrupted(f: RecoveryFacts) -> bool:
    return f.run_status is RunStatus.failed and f.error_code == "interrupted"


def _awaiting(f: RecoveryFacts) -> bool:
    return f.step_seq is not None and f.step_kind in (STEP_APPROVAL, STEP_PLAN_APPROVAL)


#: The recovery table, in the order plan.md gives it (first match wins).
RECOVERY_ROWS: tuple[_Row, ...] = (
    _Row(
        1,
        APPROVAL,
        "原样保留；截止时刻按原值重新生效",
        KEEP,
        lambda f: f.run_status is RunStatus.waiting_approval
        and f.step_kind is STEP_APPROVAL
        and f.proposal_state is ProposalState.proposed,
    ),
    _Row(
        2,
        APPROVAL,
        "同上；批准后校验计划指纹",
        KEEP,
        lambda f: f.run_status is RunStatus.waiting_approval
        and f.step_kind is STEP_PLAN_APPROVAL
        and f.proposal_state is ProposalState.proposed,
    ),
    _Row(
        3,
        ENGINE,
        "原样保留，等用户开始执行",
        KEEP,
        lambda f: f.run_status is RunStatus.planning,
    ),
    _Row(
        4,
        ENGINE,
        "原样保留；预算恢复或用户继续后从游标继续",
        KEEP,
        lambda f: f.run_status is RunStatus.paused,
    ),
    _Row(
        5,
        ENGINE,
        "补记步骤为完成，游标推进到 k+1",
        BACKFILL,
        lambda f: _interrupted(f)
        and f.step_seq is not None
        and f.step_reentrant is False
        and f.effect_probe == EFFECT_HAPPENED
        and f.proposal_state is ProposalState.executed,
    ),
    _Row(
        6,
        APPROVAL,
        "凭授权重做一次",
        REDO,
        lambda f: _interrupted(f)
        and f.step_seq is not None
        and f.step_reentrant is False
        and f.effect_probe == EFFECT_NOT_HAPPENED
        and f.grant_unused
        and f.proposal_state is ProposalState.approved,
    ),
    _Row(
        6,
        APPROVAL,
        "无法判定的交给人工选择",
        HAND_TO_HUMAN,
        lambda f: _interrupted(f)
        and f.step_seq is not None
        and f.step_reentrant is False
        and f.effect_probe == EFFECT_UNKNOWN,
    ),
    _Row(
        7,
        ENGINE,
        "重做",
        REDO,
        lambda f: _interrupted(f)
        and f.step_seq is not None
        and f.step_reentrant is True,
    ),
    _Row(
        8,
        APPROVAL,
        "从修改后的参数重新开始计划",
        RESTART_REPLAN,
        lambda f: _interrupted(f)
        and f.step_kind is STEP_REPLANNING
        and f.proposal_state is ProposalState.revised,
    ),
    _Row(
        9,
        APPROVAL,
        "「从这里继续」：重新校验依据与授权，回到等待并给出新的停止时刻",
        BACK_TO_WAITING,
        lambda f: _stopped_resumable(f)
        and _awaiting(f)
        and f.proposal_state in (ProposalState.timed_out, ProposalState.stopped),
    ),
    _Row(
        10,
        APPROVAL,
        "不可继续",
        NOT_RESUMABLE,
        lambda f: f.run_status is RunStatus.stopped
        and f.stop_reason in (StopReason.rejected, StopReason.canceled),
    ),
    _Row(
        11,
        ENGINE,
        "持所需角色者「接手完成」后从 k+1 继续；作者可放弃",
        CONTINUE_AFTER_HANDOFF,
        lambda f: f.run_status is RunStatus.handed_off and f.step_seq is not None,
    ),
)

DEFAULT_ACTION = HAND_TO_HUMAN


def recovery_action(facts: RecoveryFacts) -> RecoveryAction:
    """The first row that matches ``facts``; no row means a human decides.

    Nothing here ever says "continue" on its own: the default is
    ``hand_to_human``, so an unknown combination stops the run rather than
    letting it proceed.
    """
    for row in RECOVERY_ROWS:
        if row.matches(facts):
            return RecoveryAction(row.action, row.owner, row.note, row.number)
    return RecoveryAction(
        DEFAULT_ACTION, ENGINE, "no recovery row matches; a human decides", 0
    )


__all__ = [
    "APPROVAL",
    "BACKFILL",
    "BACK_TO_WAITING",
    "CONTINUE_AFTER_HANDOFF",
    "CONTINUE_FROM_CURSOR",
    "DEFAULT_ACTION",
    "EFFECT_HAPPENED",
    "EFFECT_NOT_HAPPENED",
    "EFFECT_UNKNOWN",
    "ENGINE",
    "HAND_TO_HUMAN",
    "KEEP",
    "NOT_RESUMABLE",
    "REDO",
    "RECOVERY_ACTIONS",
    "RECOVERY_ROWS",
    "RESTART_REPLAN",
    "STEP_APPROVAL",
    "STEP_PLAN_APPROVAL",
    "STEP_REPLANNING",
    "STEP_WORK",
    "RecoveryAction",
    "RecoveryFacts",
    "recovery_action",
]
