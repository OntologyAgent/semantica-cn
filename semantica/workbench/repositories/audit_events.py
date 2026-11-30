"""Audit events (data-model Entity 17): append-only, hash-chained from the first row.

The database refuses UPDATE and DELETE on this table (triggers in 001_init.sql)
and this repository offers neither. Each row's ``entry_hash`` is the SHA-256 of
the canonical JSON of all its preceding fields, including the previous row's
``entry_hash`` as ``prev_hash`` — so a change made by bypassing the triggers is
detected by :meth:`AuditEventRepository.verify`.
"""

from __future__ import annotations

import builtins
import json
from dataclasses import dataclass
from typing import Any

from semantica.workbench.db.hashing import canonical_json, sha256_hex
from semantica.workbench.repositories.base import Repository

#: Actions that may be written without an actor (system-triggered rows).
DEFAULT_SYSTEM_ACTIONS = frozenset({"policy.loaded", "policy.changed_on_disk"})
_system_actions: set[str] = set(DEFAULT_SYSTEM_ACTIONS)


def set_system_actions(actions: Any) -> None:
    """Replace the whitelist of actions allowed to have no actor (WP03 extends it).

    Args:
        actions: Iterable of action names; replaces the current whitelist.
    """
    global _system_actions
    _system_actions = set(actions) | set(DEFAULT_SYSTEM_ACTIONS)


@dataclass(frozen=True)
class AuditEvent:
    seq: int
    project_id: str | None
    actor_id: str | None
    assurance: str | None
    action: str
    object_type: str
    object_id: str
    outcome: str
    detail: dict[str, Any]
    evidence_hash: str | None
    policy_hash: str | None
    prev_hash: str
    entry_hash: str
    created_at: str


@dataclass(frozen=True)
class AuditBreak:
    """Where and why the chain stopped verifying."""

    seq: int
    reason: str


_HASHED_FIELDS = (
    "seq",
    "project_id",
    "actor_id",
    "assurance",
    "action",
    "object_type",
    "object_id",
    "outcome",
    "detail",
    "evidence_hash",
    "policy_hash",
    "prev_hash",
    "created_at",
)
_COLUMNS = ", ".join((*_HASHED_FIELDS, "entry_hash"))
_INSERT_COLUMNS = ", ".join(name for name in _HASHED_FIELDS if name != "seq")


def compute_entry_hash(values: dict[str, Any]) -> str:
    """Return the chain hash of one audit row over its hashed fields."""
    return sha256_hex(canonical_json({name: values[name] for name in _HASHED_FIELDS}))


def _system_detail(detail: dict[str, Any]) -> bool:
    return isinstance(detail.get("actor"), dict) and detail["actor"].get("kind") in (
        "system",
        "run_engine",
    )


class AuditEventRepository(Repository):
    """Append and read audit events. There is no update and no delete — by design."""

    def append(
        self,
        *,
        action: str,
        object_type: str,
        object_id: str,
        outcome: str,
        detail: dict[str, Any],
        created_at: str,
        project_id: str | None = None,
        actor_id: str | None = None,
        assurance: str | None = None,
        evidence_hash: str | None = None,
        policy_hash: str | None = None,
    ) -> AuditEvent:
        """Append one event inside the open immediate transaction.

        Args:
            action: Action name, e.g. ``proposal.approve`` or ``policy.loaded``.
            object_type: Kind of object acted on (``project``, ``proposal``…).
            object_id: Identifier of the object.
            outcome: ``allowed``, ``denied`` or ``error``.
            detail: Structured context; never secrets.
            created_at: ISO 8601 UTC timestamp supplied by the caller.
            project_id: Optional project scope.
            actor_id: Authenticated identity; ``None`` only for whitelisted
                system actions, whose ``detail`` must name the system actor.
            assurance: Optional assurance marker (``local``).
            evidence_hash: Optional snapshot/evidence hash.
            policy_hash: Optional risk-policy file hash.

        Returns:
            The stored event, including ``seq``, ``prev_hash`` and ``entry_hash``.

        Raises:
            TransactionRequired: Outside an immediate transaction.
            ValueError: If ``actor_id`` is missing for a non-system action.
        """
        self._require_tx("audit_events.append")
        if actor_id is None:
            if action not in _system_actions or not _system_detail(detail):
                raise ValueError(
                    f"audit action {action!r} needs an actor_id (or must be a"
                    f" registered "
                    "system action with detail.actor.kind = system|run_engine)"
                )

        row = self._conn.execute(
            "SELECT seq, entry_hash FROM audit_events ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        seq = 1 if row is None else int(row["seq"]) + 1
        prev_hash = "" if row is None else str(row["entry_hash"])
        values: dict[str, Any] = {
            "seq": seq,
            "project_id": project_id,
            "actor_id": actor_id,
            "assurance": assurance,
            "action": action,
            "object_type": object_type,
            "object_id": object_id,
            "outcome": outcome,
            "detail": detail,
            "evidence_hash": evidence_hash,
            "policy_hash": policy_hash,
            "prev_hash": prev_hash,
            "created_at": created_at,
        }
        entry_hash = compute_entry_hash(values)
        self._conn.execute(
            f"INSERT INTO audit_events ({_COLUMNS}) VALUES ({', '.join('?' * 14)})",
            (
                seq,
                project_id,
                actor_id,
                assurance,
                action,
                object_type,
                object_id,
                outcome,
                json.dumps(detail, ensure_ascii=False, sort_keys=True),
                evidence_hash,
                policy_hash,
                prev_hash,
                created_at,
                entry_hash,
            ),
        )
        return AuditEvent(entry_hash=entry_hash, **values)

    def list(
        self,
        *,
        project_id: str | None = None,
        actor_id: str | None = None,
        object_type: str | None = None,
        object_id: str | None = None,
        since: str | None = None,
        until: str | None = None,
        limit: int = 200,
    ) -> list[AuditEvent]:
        """Search events; newest first. Every filter is optional."""
        clauses: list[str] = []
        params: list[Any] = []
        for column, value in (
            ("project_id", project_id),
            ("actor_id", actor_id),
            ("object_type", object_type),
            ("object_id", object_id),
        ):
            if value is not None:
                clauses.append(f"{column} = ?")
                params.append(value)
        if since is not None:
            clauses.append("created_at >= ?")
            params.append(since)
        if until is not None:
            clauses.append("created_at <= ?")
            params.append(until)
        sql = f"SELECT {_COLUMNS} FROM audit_events"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY seq DESC LIMIT ?"
        params.append(limit)
        rows = self._conn.execute(sql, params).fetchall()
        return self._many(AuditEvent, rows, json_fields=("detail",))

    def count(self) -> int:
        return int(
            self._conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        )

    def verify(self) -> builtins.list[AuditBreak]:  # `list` is the method above
        """Recompute the whole chain; return every break (empty list = intact).

        Checks per row: ``seq`` is consecutive from 1, ``prev_hash`` equals the
        previous row's ``entry_hash`` (``""`` for the first row), and
        ``entry_hash`` equals the recomputed hash.
        """
        breaks: list[AuditBreak] = []
        expected_prev = ""
        expected_seq = 1
        rows = self._conn.execute(
            f"SELECT {_COLUMNS} FROM audit_events ORDER BY seq"
        ).fetchall()
        for row in rows:
            seq = int(row["seq"])
            if seq != expected_seq:
                breaks.append(
                    AuditBreak(seq, f"seq not consecutive (expected {expected_seq})")
                )
            if row["prev_hash"] != expected_prev:
                breaks.append(
                    AuditBreak(seq, "prev_hash does not link to the previous entry")
                )
            values = {name: row[name] for name in _HASHED_FIELDS}
            values["detail"] = json.loads(row["detail"])
            if compute_entry_hash(values) != row["entry_hash"]:
                breaks.append(AuditBreak(seq, "entry_hash does not match the row"))
            expected_prev = str(row["entry_hash"])
            expected_seq = seq + 1
        return breaks
