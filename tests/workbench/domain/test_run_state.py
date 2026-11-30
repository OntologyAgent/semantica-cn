"""Run state machine, "needs you", resumability and the input-bypass table (T014)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

import pytest

from semantica.workbench.domain.models import (
    Run,
    RunKind,
    RunStatus,
    RunTrigger,
    StopReason,
)
from semantica.workbench.domain.run_state import (
    ACCEPT,
    ACCEPT_AS_CHANGE,
    CONVERT_TO_CHANGE_REQUEST,
    CONVERT_TO_PLAN_CHANGE,
    EDGE_CONDITIONS,
    HOLD_UNTIL_RESUME,
    HOLD_UNTIL_SAFE_POINT,
    INPUT_DISPOSITION,
    INPUT_KINDS,
    INTERRUPTED_ON_RESTART,
    MERGE_INTO_PLAN,
    REJECT_409,
    REJECT_409_RUN_NOT_RESUMABLE,
    RESUMABLE_STOP_REASONS,
    RUN_TRANSITIONS,
    START_NEW_RUN,
    TERMINAL_STATUSES,
    IllegalRunTransition,
    assert_transition,
    can_transition,
    input_disposition,
    needs_you,
    resumable,
)

T0 = datetime(2026, 11, 29, 10, tzinfo=timezone.utc)

#: The run state diagram of plan.md, transcribed: (from, to) -> edge label.
DIAGRAM = {
    ("queued", "planning"): "计划先行适用",
    ("queued", "running"): "其余任务",
    ("queued", "failed"): "受理后、开始前被中断（重启）",
    ("planning", "running"): "开始执行（L0/L1）",
    ("planning", "waiting_approval"): "L3 的计划批准",
    ("planning", "stopped"): "取消",
    ("running", "waiting_approval"): "到达 L2 或 L3 步骤之前",
    ("running", "paused"): "预算用完或长时间无进展",
    ("running", "stopped"): "用户在安全点停止",
    ("running", "failed"): "一步失败且重试用尽",
    ("running", "completed"): "全部完成",
    ("running", "partial"): "有步骤被跳过",
    ("waiting_approval", "running"): "批准并继续",
    ("waiting_approval", "replanning"): "改一下",
    ("replanning", "waiting_approval"): "重新计划完成",
    ("replanning", "failed"): "重新计划中被中断",
    ("waiting_approval", "stopped"): "拒绝，超时，或用户停止",
    ("running", "handed_off"): "转人工",
    ("handed_off", "running"): "接手完成",
    ("handed_off", "stopped"): "放弃",
    ("paused", "running"): "继续",
    ("paused", "stopped"): "停止",
    ("stopped", "waiting_approval"): "从这里继续，重新校验依据",
    ("stopped", "running"): "从这里继续，按恢复表",
    ("failed", "handed_off"): "转人工",
    ("failed", "running"): "重试该步或改参数",
    ("failed", "stopped"): "放弃",
}
#: Edges a reader might take for prose only; all three are drawn in plan.md.
DRAWN_BUT_EASY_TO_MISS = {
    ("queued", "failed"),
    ("replanning", "failed"),
    ("failed", "stopped"),
}


def _run(status: RunStatus, stop_reason: StopReason | None = None) -> Run:
    return Run(
        "01RUN000000000000000000000",
        "01PROJECT00000000000000000",
        RunKind.generate,
        RunTrigger.page,
        status,
        "r",
        "01IDENTITY0000000000000000",
        "p",
        (),
        T0,
        stop_reason=stop_reason,
    )


def test_the_transition_set_is_exactly_the_diagram() -> None:
    expected = {(RunStatus(a), RunStatus(b)) for a, b in DIAGRAM}
    assert RUN_TRANSITIONS == expected
    assert set(EDGE_CONDITIONS) == RUN_TRANSITIONS
    assert len(RUN_TRANSITIONS) == 27
    assert DRAWN_BUT_EASY_TO_MISS <= set(DIAGRAM)  # drawn, not added
    assert ("approved", "stopped") not in DIAGRAM  # a proposal state, not a run


def test_the_full_matrix_is_the_diagram() -> None:
    for source in RunStatus:
        for target in RunStatus:
            expected = (source, target) in RUN_TRANSITIONS
            assert can_transition(source, target) is expected, (source, target)
            if expected:
                assert_transition(source, target)
            else:
                with pytest.raises(IllegalRunTransition):
                    assert_transition(source, target)


def test_every_active_status_reaches_a_terminal_or_stopped_status() -> None:
    ends = TERMINAL_STATUSES | {RunStatus.stopped}
    for start in RunStatus:
        if start in ends:
            continue
        seen, frontier = {start}, {start}
        while frontier and not frontier & ends:
            frontier = {
                t for s in frontier for t in RunStatus if can_transition(s, t)
            } - seen
            seen |= frontier
        assert seen & ends, f"{start} reaches no terminal status"


#: Each paused status and the direct edge that resumes it (plan.md diagram).
RESUME_EDGES = {
    RunStatus.paused: ("paused", "running"),
    RunStatus.stopped: ("stopped", "running"),
    RunStatus.failed: ("failed", "running"),
    RunStatus.handed_off: ("handed_off", "running"),
    RunStatus.waiting_approval: ("waiting_approval", "running"),
}


def test_every_paused_status_has_its_direct_edge_back_to_running() -> None:
    """Asserted edge by edge, not as reachability: with one direct edge deleted
    a path through another status would still 'reach' running."""
    for paused, label in RESUME_EDGES.items():
        assert (paused, RunStatus.running) in RUN_TRANSITIONS, label
        assert (paused, RunStatus.running) in EDGE_CONDITIONS, label
        run = _run(paused, StopReason.by_user if paused is RunStatus.stopped else None)
        assert can_transition(paused, RunStatus.running, run=run), label
    # A stopped run resumes only for a resumable stop reason (see the next test).
    assert not can_transition(
        RunStatus.stopped,
        RunStatus.running,
        run=_run(RunStatus.stopped, StopReason.rejected),
    )


def test_a_stopped_run_continues_only_after_a_timeout_or_a_user_stop() -> None:
    for reason in RESUMABLE_STOP_REASONS:
        run = _run(RunStatus.stopped, reason)
        assert can_transition(RunStatus.stopped, RunStatus.running, run=run)
    for reason in (StopReason.rejected, StopReason.canceled):
        run = _run(RunStatus.stopped, reason)
        assert not can_transition(RunStatus.stopped, RunStatus.running, run=run)
        assert not can_transition(
            RunStatus.stopped, RunStatus.waiting_approval, run=run
        )
        with pytest.raises(IllegalRunTransition, match="cannot continue"):
            assert_transition(RunStatus.stopped, RunStatus.running, run=run)


def test_restart_marks_only_the_active_statuses_interrupted() -> None:
    assert INTERRUPTED_ON_RESTART == {
        RunStatus.queued,
        RunStatus.running,
        RunStatus.replanning,
    }
    for status in INTERRUPTED_ON_RESTART:
        assert can_transition(status, RunStatus.failed)


#: ``contracts/sse-events.md`` 「需要你」的取值, transcribed.
NEEDS_YOU = {
    RunStatus.queued: False,
    RunStatus.running: False,
    RunStatus.replanning: False,
    RunStatus.planning: True,
    RunStatus.waiting_approval: True,
    RunStatus.paused: True,
    RunStatus.handed_off: True,
    RunStatus.failed: True,
    RunStatus.completed: False,
    RunStatus.partial: False,
}
RESUMABLE = {RunStatus.paused: True, RunStatus.failed: True}


@pytest.mark.parametrize("status", list(RunStatus))
def test_needs_you_and_resumable_per_status(status: RunStatus) -> None:
    if status is RunStatus.stopped:
        for reason in StopReason:
            expected = reason in RESUMABLE_STOP_REASONS
            assert needs_you(status, reason) is expected
            assert resumable(status, reason) is expected
        assert not needs_you(status, None) and not resumable(status, None)
        return
    assert needs_you(status) is NEEDS_YOU[status]
    assert resumable(status) is RESUMABLE.get(status, False)


#: ``plan.md`` §输入旁路按运行状态的处理, transcribed: status -> (append, question, edit).
BYPASS = {
    RunStatus.queued: (MERGE_INTO_PLAN, ACCEPT, CONVERT_TO_PLAN_CHANGE),
    RunStatus.planning: (MERGE_INTO_PLAN, ACCEPT, CONVERT_TO_PLAN_CHANGE),
    RunStatus.running: (HOLD_UNTIL_SAFE_POINT, ACCEPT, HOLD_UNTIL_SAFE_POINT),
    RunStatus.waiting_approval: (CONVERT_TO_CHANGE_REQUEST, ACCEPT, ACCEPT_AS_CHANGE),
    RunStatus.replanning: (REJECT_409, ACCEPT, REJECT_409),
    RunStatus.paused: (HOLD_UNTIL_RESUME, ACCEPT, ACCEPT),
    RunStatus.handed_off: (
        HOLD_UNTIL_RESUME,
        ACCEPT,
        ACCEPT,
    ),  # not in the table; waits like paused
    RunStatus.stopped: (START_NEW_RUN, ACCEPT, REJECT_409_RUN_NOT_RESUMABLE),
    RunStatus.failed: (START_NEW_RUN, ACCEPT, REJECT_409_RUN_NOT_RESUMABLE),
    RunStatus.completed: (START_NEW_RUN, ACCEPT, REJECT_409_RUN_NOT_RESUMABLE),
    RunStatus.partial: (START_NEW_RUN, ACCEPT, REJECT_409_RUN_NOT_RESUMABLE),
}
ORDER = ("append", "question", "edit_request")


def test_the_input_bypass_table_covers_every_cell() -> None:
    assert set(INPUT_DISPOSITION) == {(s, k) for s in RunStatus for k in ORDER}
    assert len(INPUT_DISPOSITION) == 33
    for status, row in BYPASS.items():
        for kind, expected in zip(ORDER, row):
            assert input_disposition(status, kind) == expected, (status, kind)


@pytest.mark.parametrize("kind", ["poke", "APPEND", "", "question "])
def test_input_kinds_outside_the_table_are_a_client_error(kind: str) -> None:
    assert kind not in INPUT_KINDS
    with pytest.raises(ValueError, match="unknown input kind"):
        input_disposition(RunStatus.running, kind)


def test_entering_waiting_approval_needs_a_proposal() -> None:
    """plan.md: 进入 waiting_approval 必须带提案与停止时刻 — the status alone
    never allows it."""
    waiting = replace(_run(RunStatus.running), proposal_id="01PROPOSAL0000000000000000")
    assert can_transition(RunStatus.running, RunStatus.waiting_approval, run=waiting)
    assert can_transition(RunStatus.planning, RunStatus.waiting_approval, run=waiting)
    bare = _run(RunStatus.running)
    assert not can_transition(RunStatus.running, RunStatus.waiting_approval, run=bare)
    with pytest.raises(IllegalRunTransition):
        assert_transition(RunStatus.running, RunStatus.waiting_approval, run=bare)
    # Leaving the status needs no proposal of its own (the decision carries it).
    assert can_transition(RunStatus.waiting_approval, RunStatus.running, run=bare)
