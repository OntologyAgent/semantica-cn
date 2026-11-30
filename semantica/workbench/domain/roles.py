"""Roles and separation of duties — the precondition for a trustworthy approval.

Pure functions over :mod:`semantica.workbench.domain.models`. Nothing here
reads a database; the service layer loads the identities and the proposal
inside one transaction and asks these functions what may happen.
"""

from __future__ import annotations

from collections.abc import Iterable

from semantica.workbench.domain.models import Assurance, Identity, Proposal, Role

#: Every role the workbench knows.
ROLES: frozenset[Role] = frozenset(Role)

#: Roles of the three identities a local workspace starts with. The publisher
#: also holds ``reviewer``: otherwise nobody could approve a release locally
#: (the author may never approve their own proposal).
PRESET_ROLES: dict[str, frozenset[Role]] = {
    "modeler": frozenset({Role.modeler}),
    "reviewer": frozenset({Role.reviewer}),
    "publisher": frozenset({Role.reviewer, Role.publisher}),
}

#: Display names of the preset identities, in bootstrap order.
PRESET_NAMES: dict[str, str] = {
    "modeler": "建模者",
    "reviewer": "评审者",
    "publisher": "发布者",
}

#: The only assurance level a local single-user workbench can claim; every
#: decision and every decision audit row carries it.
ASSURANCE: str = Assurance.local.value

#: Rejection reasons of :func:`separation_violation`, named as in the REST contract.
SELF_APPROVAL = "SELF_APPROVAL"
FORBIDDEN_ROLE = "FORBIDDEN_ROLE"


def has_role(identity: Identity, role: Role | str) -> bool:
    """Return whether ``identity`` holds ``role``."""
    return Role(role) in identity.roles


def is_reviewer(identity: Identity) -> bool:
    """Return whether ``identity`` may review at all."""
    return Role.reviewer in identity.roles


def separation_violation(actor: Identity, proposal: Proposal) -> str | None:
    """Why ``actor`` may not approve ``proposal``; ``None`` when they may.

    Two different reasons, kept apart so the card can say which one applies:
    :data:`SELF_APPROVAL` when the actor is the author, :data:`FORBIDDEN_ROLE`
    when the actor is not a reviewer or lacks the proposal's ``required_role``.
    """
    if actor.id == proposal.author_id:
        return SELF_APPROVAL
    if not is_reviewer(actor) or not has_role(actor, proposal.required_role):
        return FORBIDDEN_ROLE
    return None


def eligible_approvers(
    proposal: Proposal, identities: Iterable[Identity]
) -> tuple[Identity, ...]:
    """Identities that may approve ``proposal``, in the order given.

    An eligible approver is a reviewer, holds the proposal's ``required_role``
    and is not its author. Whether there are *enough* of them is a separate
    question (:func:`semantica.workbench.domain.proposal_state.transition`).
    """
    return tuple(
        identity
        for identity in identities
        if separation_violation(identity, proposal) is None
    )
