"""Gradual delegation (FR-115): thresholds are derived from decision records.

Whether a delegation may be offered is computed from the proposal decisions
of one initiator and one action class: consecutive approvals with no
rejection in between. Any rejection resets the count. Delegation itself is an
authorisation a person switches on explicitly (WP28 stores it); nothing here
grants anything. Pure functions.
"""

from __future__ import annotations

from collections.abc import Iterable

from semantica.workbench.domain.models import Decision, DecisionAction


def consecutive_approvals(
    decisions: Iterable[Decision],
    *,
    initiator_id: str,
    action_class: str,
    classes: dict[str, str],
) -> int:
    """Consecutive approvals by ``initiator_id`` of ``action_class``, newest last.

    Args:
        decisions: The decisions touching proposals authored by ``initiator_id``,
            in the order they were made (oldest first).
        initiator_id: The author of the proposals (the one a delegation would apply to).
        action_class: The class of action the delegation would cover.
        classes: Proposal id -> action class, for the proposals decided on.

    A ``reject`` or ``stop`` on a proposal of that class by that initiator
    resets the count to zero; ``request_changes`` neither counts nor resets;
    superseded decisions are ignored; other initiators and other classes are
    ignored.
    """
    run = 0
    for decision in decisions:
        if decision.superseded or classes.get(decision.proposal_id) != action_class:
            continue
        if decision.action is DecisionAction.approve:
            run += 1
        elif decision.action in (DecisionAction.reject, DecisionAction.stop):
            run = 0
    return run


def delegation_offered(
    consecutive: int, threshold: int, *, already_active: bool
) -> bool:
    """Whether the card may offer "run this class automatically from now on?".

    Offered once the threshold is reached and no delegation is active; never
    offered twice, and a threshold below 1 disables the feature.
    """
    return threshold >= 1 and not already_active and consecutive >= threshold


def automatic_execution_allowed(
    *,
    action_class: str,
    delegable: bool,
    active_classes: Iterable[str],
    initiator_id: str,
    initiator_grants: Iterable[str],
    used_this_run: int,
    per_run_cap: int,
) -> bool:
    """Whether one more automatic execution of ``action_class`` is allowed now.

    Re-evaluated at the start of every step: the action must be delegable, a
    grant for this class and initiator must be active, and the per-run cap
    must not be reached.
    """
    if not delegable or action_class not in active_classes:
        return False
    if initiator_id not in initiator_grants:
        return False
    return used_this_run < per_run_cap


__all__ = [
    "automatic_execution_allowed",
    "consecutive_approvals",
    "delegation_offered",
]
