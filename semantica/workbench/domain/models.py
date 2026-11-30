"""Workbench data classes and enumerations — values verbatim from ``data-model.md``.

Routes, services and the orchestrator only ever pass these types around. The
module is pure: no repository, no database, no file access. Times are timezone-
aware UTC ``datetime`` objects; naive inputs are rejected by the helpers here.

"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from typing import Any

FINAL_MINUTES = timedelta(minutes=2)


class Role(StrEnum):
    modeler = "modeler"
    reviewer = "reviewer"
    publisher = "publisher"
    admin = "admin"


class RiskLevel(StrEnum):
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"

    @property
    def requires_approval(self) -> bool:
        """L0 and L1 run on their own; L2 and L3 stop for a proposal."""
        return self in (RiskLevel.L2, RiskLevel.L3)

    @property
    def default_approvals(self) -> int:
        """Approvers a proposal of this level needs (0 when none is required)."""
        return {RiskLevel.L0: 0, RiskLevel.L1: 0, RiskLevel.L2: 1, RiskLevel.L3: 2}[
            self
        ]


class ProposalKind(StrEnum):
    change_set = "change_set"  # an ontology difference, e.g. a release
    action = "action"  # one irreversible or outward-facing action
    plan = "plan"  # the whole plan of an L3 run


class ProposalState(StrEnum):
    draft = "draft"
    proposed = "proposed"
    approved = "approved"
    rejected = "rejected"
    revised = "revised"
    stopped = "stopped"
    executed = "executed"
    timed_out = "timed_out"


class ProposalAction(StrEnum):
    submit = "submit"
    approve = "approve"
    reject = "reject"
    request_changes = "request_changes"
    stop = "stop"
    timeout = "timeout"
    replan_done = "replan_done"
    adopt_evidence = "adopt_evidence"
    continue_run = "continue_run"
    execute = "execute"
    back_to_draft = "back_to_draft"


class DecisionAction(StrEnum):
    approve = "approve"
    reject = "reject"
    request_changes = "request_changes"
    stop = "stop"


class RunStatus(StrEnum):
    queued = "queued"
    planning = "planning"
    running = "running"
    waiting_approval = "waiting_approval"
    replanning = "replanning"
    paused = "paused"
    stopped = "stopped"
    failed = "failed"
    completed = "completed"
    partial = "partial"
    handed_off = "handed_off"


class PauseReason(StrEnum):
    awaiting_approval = "awaiting_approval"
    budget_exhausted = "budget_exhausted"
    budget_unknown = "budget_unknown"
    no_progress = "no_progress"


class StopReason(StrEnum):
    rejected = "rejected"
    approval_timeout = "approval_timeout"
    by_user = "by_user"
    canceled = "canceled"


class StepStatus(StrEnum):
    not_started = "not_started"
    running = "running"
    completed = "completed"
    partial = "partial"
    failed = "failed"
    skipped = "skipped"
    stopped = "stopped"


#: The derived eighth step state (``run.suspended_step == seq`` while the run
#: waits for approval); it is never stored on the step row.
AWAITING_APPROVAL = "awaiting_approval"


class ToolCallStatus(StrEnum):
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"
    denied = "denied"


class Assurance(StrEnum):
    local = "local"  # the only level a local single-user workbench can claim


class RunKind(StrEnum):
    generate = "generate"
    import_ = "import"
    grow = "grow"
    quality = "quality"
    shacl_validate = "shacl_validate"
    competency_check = "competency_check"
    dual_model = "dual_model"
    chat_turn = "chat_turn"
    page_task = "page_task"
    export = "export"


class RunTrigger(StrEnum):
    console = "console"
    inpage = "inpage"
    page = "page"
    api = "api"


class PlanSource(StrEnum):
    model = "model"
    template = "template"
    scripted = "scripted"


def require_utc(value: datetime, name: str = "datetime") -> datetime:
    """Return ``value`` normalized to UTC; a naive datetime is rejected."""
    if not isinstance(value, datetime):
        raise TypeError(f"{name} must be a datetime, got {type(value).__name__}")
    if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
        raise ValueError(f"{name} must be timezone-aware (UTC), got a naive datetime")
    return value.astimezone(timezone.utc)


def deadline_for(
    submitted_at: datetime, timeout_minutes: int
) -> tuple[datetime, datetime]:
    """Return ``(deadline_at, final_minutes_at)`` for a proposal.

    The proposal was submitted at ``submitted_at``.

    ``deadline_at = submitted_at + timeout_minutes`` and
    ``final_minutes_at = deadline_at - 2 minutes``; both in UTC.

    """
    start = require_utc(submitted_at, "submitted_at")
    if isinstance(timeout_minutes, bool) or not isinstance(timeout_minutes, int):
        raise TypeError("timeout_minutes must be an int")
    if timeout_minutes <= 0:
        raise ValueError("timeout_minutes must be positive")
    deadline = start + timedelta(minutes=timeout_minutes)
    return deadline, deadline - FINAL_MINUTES


@dataclass(frozen=True)
class ProjectPointers:
    """The two stored project pointers plus the snapshot the published version points
    at.
    """

    draft_head_snapshot_id: str | None
    published_head_version_id: str | None
    published_snapshot_id: str | None = None

    @property
    def has_published_version(self) -> bool:
        return self.published_head_version_id is not None


@dataclass(frozen=True)
class Proposal:
    """Entity 8."""

    id: str
    project_id: str
    title: str
    kind: ProposalKind
    action: dict[str, Any] | None  # {tool, args} when kind is ``action``
    evidence_version: int
    required_role: Role
    what: str
    impact: dict[str, Any]
    basis: dict[str, Any]
    target_snapshot_id: str
    risk_level: RiskLevel
    required_approvals: int
    state: ProposalState
    author_id: str
    created_at: datetime
    updated_at: datetime
    # NOT NULL in the schema and FOREIGN KEYs: the service layer (WP15) writes a
    # real diffs row (a void row for an action proposal) and a real
    # quality_reports row and passes their ids; "" is not a key and is rejected
    # by `PRAGMA foreign_keys=ON`. Required, no default, so no caller forgets.
    diff_id: str
    quality_report_id: str
    run_id: str | None = None
    step_seq: int | None = None
    base_snapshot_id: str | None = None
    submitted_at: datetime | None = None
    deadline_at: datetime | None = None
    final_minutes_at: datetime | None = None
    decided_by: str | None = None
    decided_at: datetime | None = None
    decision_note: str | None = None
    published_version_id: str | None = None


@dataclass(frozen=True)
class Decision:
    """Entity 9 — append-only; ``superseded`` decisions no longer count."""

    id: str
    proposal_id: str
    actor_id: str
    action: DecisionAction
    evidence_target_snapshot_id: str
    evidence_version: int
    policy_hash: str
    created_at: datetime
    assurance: Assurance = Assurance.local
    note: str | None = None
    params: dict[str, Any] | None = None
    evidence_base_snapshot_id: str | None = None
    superseded: bool = False


@dataclass(frozen=True)
class ExecutionGrant:
    """Entity 22 — the one-time right to execute an approved proposal once."""

    id: str
    proposal_id: str
    evidence_version: int
    executed_as: str  # the approver who cast the last qualifying approval
    granted_by: str
    created_at: datetime
    used_at: datetime | None = None
    voided_reason: str | None = None

    @property
    def is_live(self) -> bool:
        """Unused and not voided."""
        return self.used_at is None and self.voided_reason is None


@dataclass(frozen=True)
class PlanStep:
    """One entry of ``Plan.steps`` — exactly the nine keys of Entity 11."""

    seq: int
    title: str
    tool: str | None
    action_class: str | None
    risk_level: RiskLevel | str
    requires_approval: bool
    reentrant: bool
    effect_probe: str | None
    safe_point: bool


@dataclass(frozen=True)
class Run:
    """Entity 12."""

    id: str
    project_id: str
    kind: RunKind
    trigger: RunTrigger
    status: RunStatus
    title: str
    initiated_by: str
    policy_hash: str
    source_fingerprints: tuple[dict[str, str], ...]
    created_at: datetime
    cursor: int = 0
    plan_id: str | None = None
    suspended_step: int | None = None
    proposal_id: str | None = None
    pause_reason: PauseReason | None = None
    stop_reason: StopReason | None = None
    thread_id: str | None = None
    summary: dict[str, Any] | None = None
    error: dict[str, Any] | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


@dataclass(frozen=True)
class RunStep:
    """Entity 12, RunStep."""

    id: str
    run_id: str
    seq: int
    title: str
    status: StepStatus
    artifacts: tuple[dict[str, str], ...] = field(default_factory=tuple)
    attempts: int = 0
    tool_name: str | None = None
    conclusion: str | None = None
    result: dict[str, Any] | None = None
    duration_ms: int | None = None
    executed_by: str | None = None
    proposal_id: str | None = None
    skip_reason: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


@dataclass(frozen=True)
class Identity:
    """Entity 18. Only the salted hash of the key is ever stored; it is kept out of
    ``repr``.
    """

    id: str
    display_name: str
    roles: frozenset[Role]
    api_key_hash: str = field(repr=False, default="")
    is_preset: bool = False

    def __post_init__(self) -> None:
        if not self.roles:
            raise ValueError(f"identity {self.display_name!r} needs at least one role")


@dataclass(frozen=True)
class ActionPolicy:
    """What the risk policy says about one action — the only source of risk level and
    approvals.
    """

    action: str
    action_class: str
    risk_level: RiskLevel
    requires_approval: bool
    required_role: Role
    required_approvals: int
    delegable: bool
    timeout_minutes: int
