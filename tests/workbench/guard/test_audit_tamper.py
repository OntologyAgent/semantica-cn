"""Audit tamper resistance (T017 step 7, guard) — the storage layer refuses edits
and the hash chain exposes edits made behind its back."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from semantica.workbench import auth
from semantica.workbench.db.connection import immediate, open_workspace
from semantica.workbench.repositories.audit_events import (
    AuditEventRepository,
    compute_entry_hash,
)
from semantica.workbench.repositories.identities import IdentityRepository

T0 = "2026-11-29T10:00:00+00:00"


class _Out:
    def write(self, text: str) -> None:
        pass

    def flush(self) -> None:
        pass


@pytest.fixture
def five_rows(workspace_root: Path) -> sqlite3.Connection:
    """A workspace with its preset identities and five audit rows."""
    from tests.workbench.conftest import make_settings

    auth.bootstrap(make_settings(workspace_root), out=_Out())
    conn = open_workspace(workspace_root).connect()
    audit = AuditEventRepository(conn)
    actor = IdentityRepository(conn).list()[0].id
    with immediate(conn):
        for n in range(4):
            audit.append(
                action="project.update",
                object_type="project",
                object_id="01PROJECT00000000000000000",
                outcome="allowed",
                detail={"n": n},
                created_at=T0,
                actor_id=actor,
            )
    assert audit.count() == 5 and audit.verify() == []
    return conn


def test_a_clean_chain_verifies(five_rows: sqlite3.Connection) -> None:
    assert AuditEventRepository(five_rows).verify() == []


@pytest.mark.parametrize(
    "sql", ["UPDATE audit_events SET rowid = rowid", "DELETE FROM audit_events"]
)
def test_the_database_refuses_editing_audit_rows(
    five_rows: sqlite3.Connection, sql: str
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with immediate(five_rows):
            five_rows.execute(sql)


def test_verify_reports_an_edited_row(five_rows: sqlite3.Connection) -> None:
    audit = AuditEventRepository(five_rows)
    with immediate(five_rows):  # an attacker with direct database access
        five_rows.execute("DROP TRIGGER audit_events_reject_update")
        five_rows.execute(
            "UPDATE audit_events SET detail = '{\"n\": 99}' WHERE seq = 3"
        )
    breaks = audit.verify()
    assert [(b.seq, b.reason) for b in breaks if "entry_hash" in b.reason] == [
        (3, "entry_hash does not match the row")
    ]


def test_verify_reports_a_rewritten_link(five_rows: sqlite3.Connection) -> None:
    """Editing a row and re-hashing it breaks the chain at the next row."""
    audit = AuditEventRepository(five_rows)
    with immediate(five_rows):
        five_rows.execute("DROP TRIGGER audit_events_reject_update")
        row = five_rows.execute("SELECT * FROM audit_events WHERE seq = 3").fetchone()
        values = {name: row[name] for name in row.keys() if name != "entry_hash"}
        values["detail"] = {"n": 99}
        five_rows.execute(
            "UPDATE audit_events SET detail = ?, entry_hash = ? WHERE seq = 3",
            ('{"n": 99}', compute_entry_hash(values)),
        )
    assert [(b.seq, b.reason) for b in audit.verify()] == [
        (4, "prev_hash does not link to the previous entry")
    ]


def test_verify_reports_a_deleted_row(five_rows: sqlite3.Connection) -> None:
    audit = AuditEventRepository(five_rows)
    with immediate(five_rows):
        five_rows.execute("DROP TRIGGER audit_events_reject_delete")
        five_rows.execute("DELETE FROM audit_events WHERE seq = 2")
    assert [(b.seq, b.reason) for b in audit.verify()] == [
        (3, "seq not consecutive (expected 2)"),
        (3, "prev_hash does not link to the previous entry"),
    ]


def test_unauthenticated_requests_never_reach_the_audit_chain(
    settings, client_factory: Callable[..., TestClient]
) -> None:
    printed: list[str] = []

    class _Keep(_Out):
        def write(self, text: str) -> None:
            printed.append(text)

    auth.bootstrap(settings, out=_Keep())
    # The preset whose key we hold; the roleless case below strips its roles.
    name, identity_id, key = printed[0].strip().split("\t")
    client = client_factory(settings, client_kwargs={"raise_server_exceptions": False})
    with client:
        before = AuditEventRepository(open_workspace(settings.root).connect()).count()
        assert client.get("/api/identity").status_code == 401  # no key
        assert (
            client.get("/api/identity", headers={"X-API-Key": "wbk_x"}).status_code
            == 401
        )
        assert (
            client.get("/api/identity", headers={"Host": "evil.example"}).status_code
            == 403
        )
        assert (
            client.get(
                "/api/identity",
                headers={"Origin": "https://evil.example", "X-API-Key": "wbk_x"},
            ).status_code
            == 403
        ), "Host/Origin is refused before the key is looked at"
        # A valid key whose identity lost every role: 403, still no audit row.
        conn = open_workspace(settings.root).connect()
        try:
            with immediate(conn):
                conn.execute(
                    "UPDATE identities SET roles = '[]' WHERE id = ?", (identity_id,)
                )
        finally:
            conn.close()
        assert (
            client.get("/api/identity", headers={"X-API-Key": key}).status_code == 403
        )
        conn = open_workspace(settings.root).connect()
        try:
            assert AuditEventRepository(conn).count() == before
        finally:
            conn.close()
