"""The recovery table (T014): every row of plan.md §恢复表 is data and is hit."""

from __future__ import annotations

from dataclasses import replace

import pytest

from semantica.workbench.domain.models import ProposalState, RunStatus, StopReason
from semantica.workbench.domain.recovery import (
    APPROVAL,
    BACK_TO_WAITING,
    BACKFILL,
    CONTINUE_AFTER_HANDOFF,
    EFFECT_HAPPENED,
    EFFECT_NOT_HAPPENED,
    EFFECT_UNKNOWN,
    ENGINE,
    HAND_TO_HUMAN,
    KEEP,
    NOT_RESUMABLE,
    RECOVERY_ACTIONS,
    RECOVERY_ROWS,
    REDO,
    RESTART_REPLAN,
    STEP_APPROVAL,
    STEP_PLAN_APPROVAL,
    STEP_REPLANNING,
    STEP_WORK,
    RecoveryFacts,
    recovery_action,
)

INTERRUPTED = "interrupted"

#: plan.md §恢复表, transcribed: (facts, expected action, owner, row number).
CASES = [
    # 1  waiting_approval | step k (L2/L3) | proposed → 原样保留
    (
        RecoveryFacts(
            RunStatus.waiting_approval,
            step_seq=3,
            step_kind=STEP_APPROVAL,
            proposal_state=ProposalState.proposed,
        ),
        KEEP,
        APPROVAL,
        1,
    ),
    # 2  waiting_approval | step k (计划批准) | proposed → 同上；批准后校验计划指纹
    (
        RecoveryFacts(
            RunStatus.waiting_approval,
            step_seq=1,
            step_kind=STEP_PLAN_APPROVAL,
            proposal_state=ProposalState.proposed,
        ),
        KEEP,
        APPROVAL,
        2,
    ),
    # 3  planning → 原样保留，等用户开始执行
    (RecoveryFacts(RunStatus.planning), KEEP, ENGINE, 3),
    # 4  paused → 原样保留；预算恢复或用户继续后从游标继续
    (RecoveryFacts(RunStatus.paused), KEEP, ENGINE, 4),
    # 5  failed(interrupted) | 步骤 k，不可重入，效果「已发生」 | executed → 补记
    (
        RecoveryFacts(
            RunStatus.failed,
            error_code=INTERRUPTED,
            step_seq=4,
            step_kind=STEP_WORK,
            step_reentrant=False,
            effect_probe=EFFECT_HAPPENED,
            proposal_state=ProposalState.executed,
        ),
        BACKFILL,
        ENGINE,
        5,
    ),
    # 6  failed(interrupted) | 不可重入，「未发生」，授权未用 | approved → 凭授权重做
    (
        RecoveryFacts(
            RunStatus.failed,
            error_code=INTERRUPTED,
            step_seq=4,
            step_kind=STEP_WORK,
            step_reentrant=False,
            effect_probe=EFFECT_NOT_HAPPENED,
            proposal_state=ProposalState.approved,
            grant_unused=True,
        ),
        REDO,
        APPROVAL,
        6,
    ),
    # 6  … 无法判定 → 交给人工选择
    (
        RecoveryFacts(
            RunStatus.failed,
            error_code=INTERRUPTED,
            step_seq=4,
            step_kind=STEP_WORK,
            step_reentrant=False,
            effect_probe=EFFECT_UNKNOWN,
            proposal_state=ProposalState.approved,
            grant_unused=True,
        ),
        HAND_TO_HUMAN,
        APPROVAL,
        6,
    ),
    # 7  failed(interrupted) | 步骤 k，可重入 | 任意 → 重做
    (
        RecoveryFacts(
            RunStatus.failed,
            error_code=INTERRUPTED,
            step_seq=4,
            step_kind=STEP_WORK,
            step_reentrant=True,
        ),
        REDO,
        ENGINE,
        7,
    ),
    # 8  failed(interrupted) | 重新计划中 | revised → 从修改后的参数重新开始计划
    (
        RecoveryFacts(
            RunStatus.failed,
            error_code=INTERRUPTED,
            step_seq=2,
            step_kind=STEP_REPLANNING,
            proposal_state=ProposalState.revised,
        ),
        RESTART_REPLAN,
        APPROVAL,
        8,
    ),
    # 9  stopped(approval_timeout / by_user) | 等待中的步骤 k | timed_out / stopped → 回到等待
    (
        RecoveryFacts(
            RunStatus.stopped,
            StopReason.approval_timeout,
            step_seq=3,
            step_kind=STEP_APPROVAL,
            proposal_state=ProposalState.timed_out,
        ),
        BACK_TO_WAITING,
        APPROVAL,
        9,
    ),
    (
        RecoveryFacts(
            RunStatus.stopped,
            StopReason.by_user,
            step_seq=3,
            step_kind=STEP_PLAN_APPROVAL,
            proposal_state=ProposalState.stopped,
        ),
        BACK_TO_WAITING,
        APPROVAL,
        9,
    ),
    # 10 stopped(rejected / canceled) → 不可继续
    (
        RecoveryFacts(
            RunStatus.stopped,
            StopReason.rejected,
            proposal_state=ProposalState.rejected,
        ),
        NOT_RESUMABLE,
        APPROVAL,
        10,
    ),
    (
        RecoveryFacts(RunStatus.stopped, StopReason.canceled),
        NOT_RESUMABLE,
        APPROVAL,
        10,
    ),
    # 11 handed_off | 步骤 k → 接手完成后从 k+1 继续
    (
        RecoveryFacts(RunStatus.handed_off, step_seq=5, step_kind=STEP_WORK),
        CONTINUE_AFTER_HANDOFF,
        ENGINE,
        11,
    ),
]


@pytest.mark.parametrize(
    "facts, action, owner, row", CASES, ids=lambda v: v if isinstance(v, int) else ""
)
def test_each_row_of_the_table(facts, action, owner, row) -> None:
    result = recovery_action(facts)
    assert (result.action, result.owner, result.row) == (action, owner, row)
    assert result.action in RECOVERY_ACTIONS


def test_every_row_is_hit_by_at_least_one_case() -> None:
    hit = {row for _, _, _, row in CASES}
    assert hit == {r.number for r in RECOVERY_ROWS}


@pytest.mark.parametrize(
    "facts",
    [
        RecoveryFacts(RunStatus.running),
        RecoveryFacts(RunStatus.completed),
        RecoveryFacts(RunStatus.queued),
        RecoveryFacts(
            RunStatus.failed
        ),  # not interrupted: an ordinary failure is the engine's retry business
        RecoveryFacts(
            RunStatus.failed,
            error_code=INTERRUPTED,
            step_seq=2,
            step_reentrant=False,
            effect_probe=EFFECT_NOT_HAPPENED,
            proposal_state=ProposalState.approved,
            grant_unused=False,
        ),  # grant already used
        RecoveryFacts(
            RunStatus.failed,
            error_code=INTERRUPTED,
            step_seq=2,
            step_reentrant=False,
            effect_probe=EFFECT_HAPPENED,
            proposal_state=ProposalState.approved,
        ),  # effect happened but not executed
        RecoveryFacts(
            RunStatus.stopped,
            StopReason.by_user,
            step_seq=3,
            step_kind=STEP_APPROVAL,
            proposal_state=ProposalState.approved,
        ),  # nothing to go back to
        RecoveryFacts(RunStatus.stopped),
        RecoveryFacts(RunStatus.handed_off),  # no step named
    ],
    ids=[
        "running",
        "completed",
        "queued",
        "failed",
        "grant-used",
        "happened-not-executed",
        "approved-stop",
        "stopped-no-reason",
        "handed-off-no-step",
    ],
)
def test_unknown_combinations_go_to_a_human(facts: RecoveryFacts) -> None:
    result = recovery_action(facts)
    assert result.action == HAND_TO_HUMAN
    assert result.row == 0
    assert result.action != "continue_from_cursor"


def test_recovery_never_says_continue_on_its_own() -> None:
    """First match wins and the probe comes first: a reentrant step is redone
    even when its effect was probed; a non-reentrant step is never redone blind."""
    reentrant_probed = RecoveryFacts(
        RunStatus.failed,
        error_code=INTERRUPTED,
        step_seq=2,
        step_reentrant=True,
        effect_probe=EFFECT_HAPPENED,
        proposal_state=ProposalState.executed,
    )
    assert recovery_action(reentrant_probed).action == REDO
    blind = RecoveryFacts(
        RunStatus.failed,
        error_code=INTERRUPTED,
        step_seq=2,
        step_reentrant=False,
        effect_probe=None,
        proposal_state=ProposalState.approved,
        grant_unused=True,
    )
    assert recovery_action(blind).action == HAND_TO_HUMAN


def test_every_row_has_an_owner() -> None:
    for row in RECOVERY_ROWS:
        assert row.owner in (ENGINE, APPROVAL), row
    assert {r.number for r in RECOVERY_ROWS if r.owner == APPROVAL} >= {
        1,
        2,
        6,
        8,
        9,
        10,
    }


def test_a_wait_whose_proposal_is_already_decided_is_not_kept() -> None:
    """plan.md row 1-2 read the proposal-state column: ``proposed`` is kept as is;
    an ``approved`` proposal (decided, not yet executed when the process died)
    is none of the table's rows and goes to a human."""
    for kind in (STEP_APPROVAL, STEP_PLAN_APPROVAL):
        decided = RecoveryFacts(
            RunStatus.waiting_approval,
            step_seq=3,
            step_kind=kind,
            proposal_state=ProposalState.approved,
        )
        result = recovery_action(decided)
        assert (result.action, result.row) == (HAND_TO_HUMAN, 0), kind
        rejected = replace(decided, proposal_state=ProposalState.rejected)
        assert recovery_action(rejected).action == HAND_TO_HUMAN
