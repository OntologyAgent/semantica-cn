"""Persistence core (WP02 T006, T010): transactions, ULIDs, hashing, repositories.

Every guarantee here is one that would otherwise be enforced only by
convention: writes need an explicit immediate transaction, pointers move only
inside one, the audit chain links row to row and cannot be edited even in SQL,
event numbers never go backwards.
"""

from __future__ import annotations

import json
import os
import socket
import sqlite3
import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest

from semantica.workbench.db.connection import (
    Connection,
    NestedTransaction,
    TransactionClosedInsideBlock,
    WorkspaceError,
    WriteOutsideTransaction,
    connect,
    immediate,
    open_workspace,
    write_tx,
)
from semantica.workbench.db.hashing import canonical_json, sha256_hex
from semantica.workbench.db.ids import (
    ALPHABET,
    LENGTH,
    is_ulid,
    new_ulid,
    ulid_timestamp,
)
from semantica.workbench.repositories.audit_events import (
    AuditEventRepository,
    set_system_actions,
)
from semantica.workbench.repositories.base import TransactionRequired
from semantica.workbench.repositories.diffs import Diff, DiffRepository
from semantica.workbench.repositories.event_log import EventLogRepository
from semantica.workbench.repositories.identities import Identity, IdentityRepository
from semantica.workbench.repositories.projects import Project, ProjectRepository
from semantica.workbench.repositories.quality_reports import (
    QualityReport,
    QualityReportRepository,
)
from semantica.workbench.repositories.snapshots import Snapshot, SnapshotRepository
from semantica.workbench.repositories.sources import Source, SourceRepository

T0 = "2026-11-29T10:00:00+00:00"
T1 = "2026-11-29T10:05:00+00:00"
UID = "01IDENTITY0000000000000000"
PID = "01PROJECT00000000000000000"
HEX = "a" * 64


def _ulid(char: str) -> str:
    return "01" + char * 24


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    return open_workspace(tmp_path / "ws")


@pytest.fixture
def conn(workspace: Path) -> sqlite3.Connection:
    connection = workspace.connect()
    yield connection
    connection.close()


def _identity(conn: sqlite3.Connection, identity_id: str = UID) -> Identity:
    identity = Identity(identity_id, "示例建模者", "h" * 64, ["modeler"], True)
    with write_tx(conn):
        IdentityRepository(conn).insert(identity)
    return identity


def _project(conn: sqlite3.Connection, project_id: str = PID) -> Project:
    _identity(conn)
    project = Project(
        project_id,
        "示例项目",
        None,
        "https://example.org/demo/",
        "1.0",
        1,
        {"min_coverage": 0.8},
        0,
        None,
        None,
        False,
        UID,
        T0,
        T0,
    )
    with write_tx(conn):
        ProjectRepository(conn).insert(project)
    return project


# --------------------------------------------------------------------- connection / tx
def test_connection_enables_wal_and_foreign_keys(workspace: Path) -> None:
    conn = workspace.connect()
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.isolation_level is None, "no implicit transactions"
    assert (
        workspace.root / "workspace.db-wal"
    ).exists(), "WAL is on while a connection is open"
    conn.close()


def test_writes_outside_a_transaction_are_refused_but_reads_pass(
    conn: sqlite3.Connection,
) -> None:
    for sql in (
        "INSERT INTO identities (id, display_name, api_key_hash, roles) VALUES"
        " ('01XXXXXXXXXXXXXXXXXXXXXXXX','y','z','[]')",
        "UPDATE identities SET display_name = 'x'",
        "DELETE FROM identities",
        "REPLACE INTO identities (id, display_name, api_key_hash, roles) VALUES"
        " ('01XXXXXXXXXXXXXXXXXXXXXXXX','y','z','[]')",
    ):
        with pytest.raises(WriteOutsideTransaction):
            conn.execute(sql)
    with pytest.raises(WriteOutsideTransaction):
        conn.executemany(
            "INSERT INTO identities (id) VALUES (?)", [("01XXXXXXXXXXXXXXXXXXXXXXXX",)]
        )
    with pytest.raises(WriteOutsideTransaction):
        conn.executescript(
            "INSERT INTO identities (id) VALUES ('01XXXXXXXXXXXXXXXXXXXXXXXX');"
        )
    assert conn.execute("SELECT COUNT(*) FROM identities").fetchone()[0] == 0
    with immediate(conn):
        conn.execute(
            "INSERT INTO identities (id, display_name, api_key_hash, roles) VALUES"
            " ('01XXXXXXXXXXXXXXXXXXXXXXXX','y','z','[]')"
        )
    assert conn.execute("SELECT COUNT(*) FROM identities").fetchone()[0] == 1


def test_immediate_cannot_nest_and_rolls_back_on_error(
    conn: sqlite3.Connection,
) -> None:
    with pytest.raises(NestedTransaction):
        with immediate(conn):
            with immediate(conn):
                pass
    assert not conn.in_transaction, "the failed nesting left no transaction open"
    with pytest.raises(RuntimeError, match="boom"):
        with immediate(conn):
            conn.execute(
                "INSERT INTO identities (id, display_name, api_key_hash, roles) VALUES"
                " ('01XXXXXXXXXXXXXXXXXXXXXXXX','y','z','[]')"
            )
            raise RuntimeError("boom")
    assert conn.execute("SELECT COUNT(*) FROM identities").fetchone()[0] == 0
    with immediate(conn), write_tx(conn):  # write_tx joins an open transaction
        conn.execute(
            "INSERT INTO identities (id, display_name, api_key_hash, roles) VALUES"
            " ('01XXXXXXXXXXXXXXXXXXXXXXXX','y','z','[]')"
        )
    assert conn.execute("SELECT COUNT(*) FROM identities").fetchone()[0] == 1
    assert not conn.in_transaction


def test_concurrent_transactions_lose_no_update(workspace: Path) -> None:
    """Two connections, each read → add one → write inside BEGIN IMMEDIATE."""
    a, b = workspace.connect(), workspace.connect()
    _project(a)
    with immediate(a):
        a.execute(
            "INSERT INTO budgets (project_id, period, limit_amount, currency,"
            " updated_by, updated_at)"
            " VALUES (?, '2026-11', '10', 'CNY', ?, ?)",
            (PID, UID, T0),
        )

    barrier = threading.Barrier(2)

    def add_one(conn: sqlite3.Connection) -> None:
        barrier.wait()
        with immediate(conn):  # the second one waits for the first to commit
            current = int(
                conn.execute(
                    "SELECT limit_amount FROM budgets WHERE project_id = ?", (PID,)
                ).fetchone()[0]
            )
            time.sleep(0.05)  # widen the window in which a deferred BEGIN would overlap
            conn.execute(
                "UPDATE budgets SET limit_amount = ? WHERE project_id = ?",
                (str(current + 1), PID),
            )

    threads = [threading.Thread(target=add_one, args=(c,)) for c in (a, b)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert not any(t.is_alive() for t in threads)
    assert (
        b.execute(
            "SELECT limit_amount FROM budgets WHERE project_id = ?", (PID,)
        ).fetchone()[0]
        == "12"
    )
    a.close()
    b.close()


# --------------------------------------------------------------------- ids and hashing
def test_ulid_format_uniqueness_and_monotonic_order() -> None:
    ids = [new_ulid() for _ in range(2000)]
    assert len(set(ids)) == len(ids)
    assert all(len(value) == LENGTH and set(value) <= set(ALPHABET) for value in ids)
    assert ids == sorted(
        ids
    ), "ULIDs sort in creation order, also within one millisecond"
    assert not {"I", "L", "O", "U"} & set(ALPHABET)
    now_ms = time.time_ns() // 1_000_000
    for value in ids[:5] + ids[-5:]:
        assert abs(ulid_timestamp(value) - now_ms) < 60_000


def test_is_ulid_rejects_malformed_values() -> None:
    assert is_ulid(new_ulid())
    for bad in (
        "",
        "x" * 26,
        "0" * 25,
        "0" * 27,
        "I" * 26,
        "0" * 25 + "-",
        None,
        42,
        "0" * 25 + "ü",
    ):
        assert not is_ulid(bad), bad
    with pytest.raises(ValueError):
        ulid_timestamp("not-a-ulid")


def test_canonical_json_is_key_order_independent_and_utf8() -> None:
    a = canonical_json({"b": [1, {"d": 2, "c": 3}], "a": "中文"})
    b = canonical_json({"a": "中文", "b": [1, {"c": 3, "d": 2}]})
    assert a == b == '{"a":"中文","b":[1,{"c":3,"d":2}]}'.encode("utf-8")
    assert sha256_hex(b"abc") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    with pytest.raises(ValueError):
        canonical_json({"x": float("nan")})


# --------------------------------------------------------------------- repositories
def test_project_repository_round_trip_and_editable_fields(
    conn: sqlite3.Connection,
) -> None:
    project = _project(conn)
    repo = ProjectRepository(conn)
    got = repo.get(PID)
    assert (
        got == project
        and got.archived is False
        and got.default_thresholds == {"min_coverage": 0.8}
    )
    with write_tx(conn):
        repo.update_fields(PID, name="改名", archived=True, now=T1)
    edited = repo.get(PID)
    assert (edited.name, edited.archived, edited.updated_at) == ("改名", True, T1)
    assert (
        replace(edited, name="示例项目", archived=False, updated_at=T0) == project
    ), "nothing else changed"
    with pytest.raises(ValueError):
        with write_tx(conn):
            repo.update_fields(PID, draft_head_snapshot_id="x", now=T1)
    with pytest.raises(TransactionRequired):
        repo.update_fields(PID, name="无事务", now=T1)


def test_project_pointers_move_only_inside_a_transaction(
    conn: sqlite3.Connection,
) -> None:
    repo = ProjectRepository(conn)
    _project(conn)
    for call in (
        lambda: repo.set_draft_head(PID, "01S", now=T0),
        lambda: repo.set_published_head(PID, "01P", now=T0),
        lambda: repo.get_locked(PID),
    ):
        with pytest.raises(TransactionRequired):
            call()
    with write_tx(conn):
        repo.set_draft_head(PID, _ulid("S"), now=T0)
        repo.set_published_head(PID, _ulid("P"), now=T0)
        assert repo.get_locked(PID).pointers == (_ulid("S"), _ulid("P"))
    with pytest.raises(
        sqlite3.IntegrityError, match="FOREIGN KEY"
    ):  # rows must reference real parents
        with immediate(conn):
            conn.execute(
                "INSERT INTO snapshots (id, project_id, content_hash, origin,"
                " kernel_version, adapter_version,"
                " params, source_fingerprints, term_map_hash, created_at)"
                " VALUES ('01XXXXXXXXXXXXXXXXXXXXXXXX', 'nope', ?, 'generated', 'k',"
                " 'a', '{}', '[]', 't', ?)",
                (HEX, T0),
            )


def test_source_and_diff_repositories_round_trip(conn: sqlite3.Connection) -> None:
    _project(conn)
    sources, diffs = SourceRepository(conn), DiffRepository(conn)
    source = Source(
        _ulid("R"),
        PID,
        "dataset",
        "uploads",
        "sample/data.json",
        None,
        None,
        "available",
        HEX,
        {"rows": 3, "encoding": "utf-8"},
        T0,
    )
    diff = Diff(
        _ulid("D"),
        PID,
        None,
        _ulid("T"),
        {"added": 1, "removed": 0, "changed": 2},
        [{"kind": "added", "name": "示例类"}],
        T0,
    )
    with write_tx(conn):
        conn.execute(  # the diff's target must exist (foreign key)
            "INSERT INTO snapshots (id, project_id, content_hash, origin,"
            " kernel_version, adapter_version,"
            " params, source_fingerprints, term_map_hash, created_at)"
            " VALUES (?, ?, ?, 'generated', 'k', 'a', '{}', '[]', 't', ?)",
            (_ulid("T"), PID, "b" * 64, T0),
        )
        sources.insert(source)
        diffs.insert(diff)
        sources.record_probe(source.id, status="missing", probe={"error": "gone"})
    probed = sources.get(source.id)
    assert (probed.status, probed.probe) == ("missing", {"error": "gone"})
    assert (
        replace(probed, status="available", probe={"rows": 3, "encoding": "utf-8"})
        == source
    )
    assert sources.list(PID) == [sources.get(source.id)]
    assert diffs.get(diff.id) == diff


def test_snapshot_repository_deduplicates_per_content_hash(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    repo = SnapshotRepository(conn)
    base = Snapshot(
        _ulid("1"),
        PID,
        HEX,
        None,
        None,
        "generated",
        "1.0",
        "0.1",
        {},
        [{"source_id": _ulid("R"), "content_hash": HEX}],
        "tm",
        None,
        T0,
    )
    with write_tx(conn):
        first = repo.insert_if_absent(base)
        again = repo.insert_if_absent(
            replace(base, id=_ulid("2"), created_at="2026-12-01T00:00:00+00:00")
        )
    assert first.id == again.id == _ulid("1"), "the second save returns the stored row"
    assert repo.get_by_hash(PID, HEX).id == _ulid("1")
    assert not hasattr(repo, "update") and not hasattr(repo, "delete")
    with pytest.raises(TransactionRequired):
        repo.insert_if_absent(replace(base, id=_ulid("3")))
    assert repo.list(PID) == [first]


def test_quality_report_and_identity_repositories_round_trip(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    reports = QualityReportRepository(conn)
    run_id = _ulid("N")  # created_by_run_id has a foreign key; keep it a real run later
    with immediate(conn):
        conn.execute(
            "INSERT INTO runs (id, project_id, kind, trigger, status, title,"
            " created_at, initiated_by,"
            " policy_hash, source_fingerprints) VALUES (?, ?, 'generate', 'page',"
            " 'completed', '示例运行', ?, ?,"
            " 'p', '[]')",
            (run_id, PID, T0, UID),
        )
    report = QualityReport(
        _ulid("Q"),
        _ulid("Z"),
        {"min_coverage": 0.8},
        False,
        [{"code": "non_empty", "severity": "error", "count": 1}],
        {"valid": True},
        run_id,
        T0,
    )
    with immediate(conn):
        conn.execute(
            "INSERT INTO snapshots (id, project_id, content_hash, origin,"
            " kernel_version, adapter_version,"
            " params, source_fingerprints, term_map_hash, created_at) VALUES (?, ?, ?,"
            " 'generated', 'k', 'a',"
            " '{}', '[]', 't', ?)",
            (_ulid("Z"), PID, "b" * 64, T0),
        )
        reports.insert(report)
    assert reports.get(report.id) == report and reports.get(report.id).passed is False
    assert reports.latest_for_snapshot(_ulid("Z")) == report
    identities = IdentityRepository(conn)
    assert identities.count() == 1 and identities.get(UID).roles == ["modeler"]
    assert identities.get(UID).is_preset is True
    with pytest.raises(ValueError, match="salted"):
        with write_tx(conn):
            identities.insert(Identity(_ulid("X"), "越权", "short", ["admin"], False))


def test_audit_chain_links_rows_and_refuses_edits(conn: sqlite3.Connection) -> None:
    _project(conn)
    audit = AuditEventRepository(conn)
    assert not hasattr(audit, "update") and not hasattr(audit, "delete")
    with write_tx(conn):
        first = audit.append(
            action="project.create",
            object_type="project",
            object_id=PID,
            outcome="allowed",
            detail={},
            created_at=T0,
            project_id=PID,
            actor_id=UID,
        )
        second = audit.append(
            action="policy.loaded",
            object_type="policy",
            object_id="risk",
            outcome="allowed",
            detail={"actor": {"kind": "system"}},
            created_at=T0,
        )
        third = audit.append(
            action="proposal.approve",
            object_type="proposal",
            object_id=_ulid("P"),
            outcome="denied",
            detail={"reason": "SELF_APPROVAL"},
            created_at=T0,
            project_id=PID,
            actor_id=UID,
            assurance="local",
            policy_hash="p" * 64,
        )
    assert first.seq == 1 and first.prev_hash == "" and len(first.entry_hash) == 64
    assert (second.prev_hash, third.prev_hash) == (first.entry_hash, second.entry_hash)
    assert audit.verify() == []
    assert audit.count() == 3
    listed = audit.list(project_id=PID, actor_id=UID)
    assert [e.seq for e in listed] == [3, 1]
    assert [e.seq for e in audit.list(object_type="policy")] == [2]
    assert [e.seq for e in audit.list(since=T0, until=T0)] == [3, 2, 1]
    assert audit.list(actor_id=_ulid("Z")) == []


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE audit_events SET outcome = 'allowed' WHERE seq = 1",
        "DELETE FROM audit_events WHERE seq = 1",
    ],
)
def test_database_refuses_editing_audit_rows(
    conn: sqlite3.Connection, sql: str
) -> None:
    _project(conn)
    with write_tx(conn):
        AuditEventRepository(conn).append(
            action="project.create",
            object_type="project",
            object_id=PID,
            outcome="allowed",
            detail={},
            created_at=T0,
            project_id=PID,
            actor_id=UID,
        )
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        with immediate(conn):
            conn.execute(sql)
    assert conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 1


def _four_audit_rows(conn: sqlite3.Connection) -> AuditEventRepository:
    _project(conn)
    audit = AuditEventRepository(conn)
    with write_tx(conn):
        for n in range(4):
            audit.append(
                action="project.update",
                object_type="project",
                object_id=PID,
                outcome="allowed",
                detail={"n": n},
                created_at=T0,
                project_id=PID,
                actor_id=UID,
                assurance="local",
            )
    with immediate(conn):  # an attacker with direct database access
        conn.execute("DROP TRIGGER audit_events_reject_update")
        conn.execute("DROP TRIGGER audit_events_reject_delete")
    return audit


#: Every hashed column of the audit row (except ``seq``) with a value that is
#: valid for the schema but different from what was appended.
TAMPERS = {
    "project_id": "NULL",
    "actor_id": "NULL",
    "assurance": "NULL",
    "action": "'other.action'",
    "object_type": "'other'",
    "object_id": "'other'",
    "outcome": "'denied'",
    "detail": "'{\"tampered\": true}'",
    "evidence_hash": "'" + "a" * 64 + "'",
    "policy_hash": "'" + "b" * 64 + "'",
    "prev_hash": "'x'",
    "created_at": f"'{T1}'",
}


def test_audit_chain_covers_every_hashed_column() -> None:
    from semantica.workbench.repositories.audit_events import _HASHED_FIELDS

    assert set(TAMPERS) == set(_HASHED_FIELDS) - {
        "seq"
    }, "a new hashed field needs a case"


@pytest.mark.parametrize("column, value", sorted(TAMPERS.items()))
def test_audit_verify_reports_a_row_edited_behind_the_triggers(
    conn: sqlite3.Connection, column: str, value: str
) -> None:
    audit = _four_audit_rows(conn)
    with immediate(conn):
        conn.execute(f"UPDATE audit_events SET {column} = {value} WHERE seq = 3")
    breaks = audit.verify()
    assert [(b.seq, b.reason) for b in breaks if "entry_hash" in b.reason] == [
        (3, "entry_hash does not match the row")
    ], f"editing {column} must be visible"
    assert {b.seq for b in breaks} == {3}, "the other rows still verify"


def test_audit_verify_reports_a_rewritten_link(conn: sqlite3.Connection) -> None:
    """Editing a row and re-hashing it breaks the chain at the next row."""
    from semantica.workbench.repositories.audit_events import compute_entry_hash

    audit = _four_audit_rows(conn)
    with immediate(conn):
        row = conn.execute("SELECT * FROM audit_events WHERE seq = 3").fetchone()
        values = {name: row[name] for name in row.keys() if name != "entry_hash"}
        values["detail"] = {"tampered": True}  # the hash covers the parsed detail
        conn.execute(
            "UPDATE audit_events SET detail = ?, entry_hash = ? WHERE seq = 3",
            (json.dumps(values["detail"], sort_keys=True), compute_entry_hash(values)),
        )
    assert [(b.seq, b.reason) for b in audit.verify()] == [
        (4, "prev_hash does not link to the previous entry")
    ]


def test_audit_verify_reports_a_deleted_row(conn: sqlite3.Connection) -> None:
    audit = _four_audit_rows(conn)
    with immediate(conn):
        conn.execute("DELETE FROM audit_events WHERE seq = 2")
    assert [(b.seq, b.reason) for b in audit.verify()] == [
        (3, "seq not consecutive (expected 2)"),
        (3, "prev_hash does not link to the previous entry"),
    ]


def test_audit_verify_reports_a_renumbered_row(conn: sqlite3.Connection) -> None:
    audit = _four_audit_rows(conn)
    with immediate(conn):
        conn.execute("UPDATE audit_events SET seq = 9 WHERE seq = 2")
    reasons = {(b.seq, b.reason) for b in audit.verify()}
    assert any("not consecutive" in r for _, r in reasons) and any(
        "link" in r for _, r in reasons
    )


def test_audit_without_actor_only_for_whitelisted_system_actions(
    conn: sqlite3.Connection,
) -> None:
    audit = AuditEventRepository(conn)
    system = {"actor": {"kind": "system"}}
    with write_tx(conn):
        with pytest.raises(ValueError, match="needs an actor_id"):
            audit.append(
                action="project.create",
                object_type="project",
                object_id=PID,
                outcome="allowed",
                detail=system,
                created_at=T0,
            )
        with pytest.raises(ValueError):
            audit.append(
                action="policy.loaded",
                object_type="policy",
                object_id="risk",
                outcome="allowed",
                detail={},
                created_at=T0,
            )  # system action must name its system actor
        audit.append(
            action="policy.changed_on_disk",
            object_type="policy",
            object_id="risk",
            outcome="allowed",
            detail={"actor": {"kind": "system"}, "before": "a", "after": "b"},
            created_at=T0,
        )
    set_system_actions({"deadline.scan"})
    try:
        with write_tx(conn):
            audit.append(
                action="deadline.scan",
                object_type="proposal",
                object_id=_ulid("P"),
                outcome="allowed",
                detail={
                    "actor": {
                        "kind": "run_engine",
                        "run_id": _ulid("N"),
                        "wake": "timeout",
                    }
                },
                created_at=T0,
            )
    finally:
        set_system_actions(set())
    assert audit.count() == 2


def test_event_numbers_come_from_a_counter_that_prune_never_touches(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    events = EventLogRepository(conn)
    with write_tx(conn):
        for n in range(12):
            events.append(
                project_id=PID,
                event_type="step.finished",
                payload={"n": n},
                created_at=T0,
                stream_id=_ulid("A") if n % 2 else _ulid("B"),
            )
            if n % 3 == 0:
                events.append(
                    project_id=PID,
                    event_type="proposal.updated",
                    payload={"n": n},
                    created_at=T0,
                )
    assert events.latest_seq(PID) == 16 and events.counter(PID) == 16
    assert events.earliest_seq(PID) == 1
    page = events.since(PID, 0, limit=10)
    assert [e.seq for e in page] == list(
        range(1, 11)
    ), "ascending, no gap, no duplicate"
    rest = events.since(PID, page[-1].seq)
    assert [e.seq for e in rest] == list(range(11, 17))
    stream_a = events.since(PID, 0, stream_id=_ulid("A"))
    expected_a = [e.seq for e in events.since(PID, 0) if e.stream_id == _ulid("A")]
    assert [e.seq for e in stream_a] == expected_a == [3, 5, 8, 11, 13, 16]
    with write_tx(conn):
        removed = events.prune(PID, up_to_seq=13)
    assert removed == 13
    assert events.earliest_seq(PID) == 14 and events.earliest_seq(PID, _ulid("A")) == 16
    assert events.latest_seq(PID) == 16, "pruning retained rows never moves the counter"
    with write_tx(conn):
        assert (
            events.append(
                project_id=PID, event_type="run.finished", payload={}, created_at=T0
            )
            == 17
        )
    with pytest.raises(TransactionRequired):
        events.prune(PID, up_to_seq=1)
    with pytest.raises(TransactionRequired):
        events.append(project_id=PID, event_type="x", payload={}, created_at=T0)
    assert (
        events.latest_seq(_ulid("OTHER")) == 0
        and events.earliest_seq(_ulid("OTHER")) is None
    )


def test_workspace_hook_and_request_connection(settings, client_factory) -> None:
    from fastapi import Depends

    from semantica.workbench.db.connection import Connection, get_connection

    seen: list[sqlite3.Connection] = []

    def count(conn: sqlite3.Connection = Depends(get_connection)) -> dict:
        seen.append(conn)
        return {
            "identities": conn.execute("SELECT COUNT(*) FROM identities").fetchone()[0]
        }

    def boom(conn: sqlite3.Connection = Depends(get_connection)) -> dict:
        seen.append(conn)
        conn.execute("SELECT 1")
        raise RuntimeError("handler failed after using the connection")

    client = client_factory(settings, client_kwargs={"raise_server_exceptions": False})
    client.app.add_api_route("/api/__count2", count)
    client.app.add_api_route("/api/__boom", boom)
    with client:
        workspace = client.app.state.workbench
        assert workspace is not None and workspace.root == settings.root
        assert (settings.root / "workspace.db").exists()
        assert {"artifacts", "sources", "tmp", "workspace.db"} <= {
            p.name for p in settings.root.iterdir()
        }
        # WP03's startup hook has created the three preset identities by now.
        assert client.get("/api/__count2").json() == {"identities": 3}
        assert client.get("/api/__count2").json() == {"identities": 3}
        assert client.get("/api/__boom").status_code == 500
    assert len(seen) == 3 and all(isinstance(c, Connection) for c in seen)
    for used in seen:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            used.execute("SELECT 1")  # closed when the request ended, success or not
    assert client.app.state.workbench is None
    assert client.get("/api/__count2").status_code == 503, "closed app stays closed"


def test_request_connection_fails_closed_without_a_workspace(
    settings, client_factory
) -> None:
    from fastapi import Depends

    from semantica.workbench.db.connection import get_connection

    client = client_factory(settings)
    client.app.state.workbench = None

    def needs(conn: sqlite3.Connection = Depends(get_connection)) -> dict:
        return {"ok": True}

    client.app.add_api_route("/api/__needs", needs)
    response = client.get("/api/__needs")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "WORKSPACE_NOT_OPEN"


# ----------------------------------------------------------- review cycle 1 additions
def test_snapshot_repository_refuses_an_invalid_row_instead_of_ignoring_it(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    repo = SnapshotRepository(conn)
    good = Snapshot(
        _ulid("S"), PID, HEX, None, None, "generated", "k", "a", {}, [], "t", None, T0
    )
    for broken in (
        replace(good, content_hash="abc"),  # CHECK (length = 64)
        replace(good, kernel_version=None),  # NOT NULL
        replace(good, created_at=None),
        replace(good, project_id=_ulid("NOPE")),  # foreign key
    ):
        with pytest.raises(sqlite3.IntegrityError):
            with write_tx(conn):
                repo.insert_if_absent(broken)
    assert conn.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0] == 0
    with write_tx(conn):
        stored = repo.insert_if_absent(good)
        again = repo.insert_if_absent(replace(good, id=_ulid("T")))
    assert stored.id == again.id == good.id, "the same content is one row"


def test_guard_covers_cursors_comments_ctes_ddl_and_pragmas(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    identity_row = "INSERT INTO identities (id, display_name, api_key_hash, roles)"
    values = " VALUES ('01XXXXXXXXXXXXXXXXXXXXXXXX', 'y', 'z', '[]')"
    refused = [
        identity_row + values,  # the plain case, as a control
        "-- a comment first\n" + identity_row + values,
        "/* a block comment */ " + identity_row + values,
        "WITH x AS (SELECT 1) UPDATE identities SET display_name = 'z'",
        "WITH x AS (SELECT 1) DELETE FROM identities",
        "WITH x AS (SELECT 1) SELECT 2",  # a CTE read is refused too (fail-closed)
        "SAVEPOINT sneak",
        "BEGIN",
        "BEGIN DEFERRED",
        "BEGIN TRANSACTION",
        "DROP TABLE identities",
        "DROP TRIGGER audit_events_reject_update",
        "CREATE TABLE sneak (x)",
        "ALTER TABLE identities RENAME COLUMN display_name TO n",
        "PRAGMA journal_mode=DELETE",
        "PRAGMA foreign_keys = OFF",
        "PRAGMA foreign_keys=OFF",
        "PRAGMA foreign_keys(OFF)",
        'PRAGMA "foreign_keys" = OFF',
        "PRAGMA main.foreign_keys = OFF",
        "PRAGMA foreign_keys /* = */ = OFF",
        "PRAGMA foreign_keys\t=\tOFF",
        "PRAGMA journal_mode = DELETE",
        "PRAGMA journal_mode(DELETE)",
        "PRAGMA user_version = 7",
        "PRAGMA writable_schema = ON",
        "PRAGMA wal_checkpoint(TRUNCATE)",
        "PRAGMA optimize",
        "PRAGMA shrink_memory",
        "PRAGMA incremental_vacuum",
        "EXPLAIN PRAGMA foreign_keys = OFF",  # flag pragmas act at parse time
        "EXPLAIN PRAGMA optimize",  # bare action pragmas through EXPLAIN too
        "EXPLAIN QUERY PLAN PRAGMA wal_checkpoint",
        "EXPLAIN QUERY PLAN PRAGMA ignore_check_constraints = ON",
        "SELECT * FROM pragma_optimize()",  # acts through a table-valued function
        "SELECT 1 FROM identities, pragma_wal_checkpoint() AS w",
        "SELECT (SELECT count(*) FROM pragma_optimize())",
        "COMMIT",
        "ROLLBACK",
        "VACUUM",
        "",
    ]
    for sql in refused:
        for run in (
            conn.execute,
            conn.cursor().execute,
            lambda statement, *a: conn.executemany(statement, []),
            lambda statement, *a: conn.execute("SELECT 1").execute(statement),
            lambda statement, *a: conn.execute("SELECT 1").executemany(statement, []),
        ):
            # the text guard names the mistake; the authorizer is the backstop
            with pytest.raises((WriteOutsideTransaction, sqlite3.DatabaseError)):
                run(sql)
        assert not conn.in_transaction, sql
    with pytest.raises(WriteOutsideTransaction):
        conn.execute("SELECT 1").executescript(identity_row + values)
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM identities").fetchone()[0] == 1
    assert [
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")
    ] != []
    for read in (  # comments, tight spacing and table-valued pragmas still read
        "-- lookup\nSELECT COUNT(*) FROM identities",
        "/* lookup */ PRAGMA foreign_keys",
        "SELECT*FROM identities",
        "SELECT(1)",
        "PRAGMA table_info(identities)",
        "PRAGMA main.table_info( identities )",
        "PRAGMA foreign_key_check",
        "PRAGMA foreign_keys;",
        "PRAGMA foreign_keys -- trailing comment",
        "PRAGMA foreign_keys /* trailing block comment */",
        'PRAGMA "foreign_keys"',
        "PRAGMA `foreign_keys`",  # backtick-quoted name
        "PRAGMA table_info /* c */ (identities)",
        "PRAGMA table_list",
        "SELECT * FROM pragma_table_info('identities')",
        "SELECT * FROM pragma_user_version()",
        "EXPLAIN SELECT 1",
    ):
        conn.execute(read).fetchall()  # refused statements raise; reads do not
    with immediate(conn):  # the same write is fine inside immediate()
        conn.cursor().execute(
            identity_row + values.replace("XXXXXXXXXXXXXXXXXXXXXXXX", "Y" * 24)
        )
        conn.execute("SELECT 1").execute(
            identity_row + values.replace("XXXXXXXXXXXXXXXXXXXXXXXX", "Z" * 24)
        )
        for ending in (  # the context manager ends it, in every spelling
            "COMMIT",
            "COMMIT;",
            "commit;",
            "END",
            "COMMIT--",
            "COMMIT-- x",
            "COMMIT/* x */",
            "ROLLBACK;",
            "ROLLBACK/* c */",
        ):
            with pytest.raises(
                (WriteOutsideTransaction, sqlite3.Error),
                match="context manager|not authorized",
            ):
                conn.execute(ending)
        for call in (conn.commit, conn.rollback):
            with pytest.raises(WriteOutsideTransaction, match="context manager"):
                call()
        for weakening in (  # constraint checks cannot be switched off inside either
            "PRAGMA ignore_check_constraints = ON",
            "EXPLAIN PRAGMA ignore_check_constraints = ON",
            "PRAGMA foreign_keys = OFF",
        ):
            with pytest.raises(
                (WriteOutsideTransaction, sqlite3.Error),
                match="immediate transaction|not authorized",
            ):
                conn.execute(weakening)
        assert conn.in_immediate and conn.in_transaction
    assert not conn.in_immediate and not conn.in_transaction
    assert conn.execute("SELECT COUNT(*) FROM identities").fetchone()[0] == 3


def test_the_immediate_flag_lives_exactly_as_long_as_the_transaction(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    repo = ProjectRepository(conn)
    assert not conn.in_immediate
    with pytest.raises(TransactionRequired):  # nothing open
        repo.update_fields(PID, name="x", now=T1)
    with immediate(conn):
        assert conn.in_immediate and conn.in_transaction
        repo.update_fields(PID, name="committed", now=T1)
    assert not conn.in_immediate and not conn.in_transaction
    with pytest.raises(RuntimeError):
        with immediate(conn):
            assert conn.in_immediate
            repo.update_fields(PID, name="rolled back", now=T1)
            raise RuntimeError("boom")
    assert not conn.in_immediate and not conn.in_transaction
    with pytest.raises(WriteOutsideTransaction):  # the flag is gone with the rollback
        conn.execute("UPDATE projects SET name = 'late'")
    with pytest.raises(TransactionRequired):
        repo.update_fields(PID, name="late", now=T1)
    assert repo.get(PID).name == "committed"


def test_event_numbers_never_come_from_the_retained_rows(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    events = EventLogRepository(conn)
    with write_tx(conn):
        for n in range(16):
            events.append(
                project_id=PID, event_type="step", payload={"n": n}, created_at=T0
            )
    with write_tx(conn):
        assert events.prune(PID, up_to_seq=events.latest_seq(PID)) == 16
    assert events.since(PID, 0) == []  # nothing retained
    assert events.counter(PID) == events.latest_seq(PID) == 16
    with write_tx(conn):
        assert (
            events.append(project_id=PID, event_type="step", payload={}, created_at=T0)
            == 17
        )


def test_clear_tmp_handles_every_kind_of_leftover(tmp_path: Path) -> None:
    import tempfile

    from semantica.workbench.db.connection import clear_tmp

    tmp = tmp_path / "tmp"
    (tmp / "dir").mkdir(parents=True)
    (tmp / "dir" / "file").write_text("x")
    (tmp / "file").write_text("x")
    (tmp / "link").symlink_to(tmp / "file")
    (tmp / "dirlink").symlink_to(tmp / "dir", target_is_directory=True)
    os.mkfifo(tmp / "fifo")
    listener = socket.socket(socket.AF_UNIX)
    # macOS limits socket paths to about 100 characters: bind at a short path
    # and move the socket file into tmp/ (nothing is left under /tmp).
    short = Path(tempfile.mkdtemp(prefix="sk-sock-", dir="/tmp")) / "s"
    try:
        listener.bind(str(short))
        os.rename(short, tmp / "socket")
        assert clear_tmp(tmp) == 6
        assert list(tmp.iterdir()) == []
    finally:
        listener.close()
        short.parent.rmdir()


def test_a_symlinked_tmp_directory_is_refused(tmp_path: Path) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "precious").write_text("keep")
    root = tmp_path / "ws"
    root.mkdir()
    (root / "tmp").symlink_to(elsewhere, target_is_directory=True)
    with pytest.raises(WorkspaceError, match="symlink"):
        open_workspace(root)
    assert (elsewhere / "precious").read_text() == "keep"


def test_ulids_stay_monotonic_when_the_clock_steps_backwards(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import semantica.workbench.db.ids as ids

    real = ids.time.time_ns
    offset = 0
    monkeypatch.setattr(ids.time, "time_ns", lambda: real() + offset)
    before = [new_ulid() for _ in range(20)]
    offset = -5_000_000_000  # the clock jumps five seconds backwards
    after = [new_ulid() for _ in range(20)]
    everything = before + after
    assert len(set(everything)) == 40
    assert everything == sorted(everything), "generation order is still lexical order"
    assert min(ulid_timestamp(u) for u in after) >= max(
        ulid_timestamp(u) for u in before
    )


def test_transaction_control_is_closed_even_through_the_base_class(
    conn: sqlite3.Connection,
) -> None:
    """SQLite's authorizer refuses every BEGIN/COMMIT/ROLLBACK that the
    context manager did not ask for, whichever Python path issues it."""
    _project(conn)
    repo = ProjectRepository(conn)
    for opener in ("BEGIN DEFERRED", "BEGIN", "SAVEPOINT s"):
        with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
            sqlite3.Connection.execute(conn, opener)
        assert not conn.in_transaction and not conn.in_immediate
    with pytest.raises(RuntimeError):
        with immediate(conn):
            assert conn.in_immediate
            for ending in ("COMMIT;", "commit", "END TRANSACTION", "ROLLBACK"):
                with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                    sqlite3.Connection.execute(conn, ending)
                assert conn.in_immediate and conn.in_transaction
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                sqlite3.Connection.commit(conn)
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                sqlite3.Connection.rollback(conn)
            assert conn.in_immediate and conn.in_transaction
            raise RuntimeError("the block ends")
    assert not conn.in_transaction and not conn.in_immediate
    assert repo.get(PID).name == "示例项目"


def test_a_plain_sqlite_connection_is_judged_by_in_transaction_alone(
    workspace: Path,
) -> None:
    """``_require_tx`` trusts the flag only on our connections; a plain
    ``sqlite3`` connection (not what the workbench opens) falls back to
    ``in_transaction``, so a deferred BEGIN satisfies it there. Pinned so the
    fallback is a documented choice, not an accident."""
    setup = workspace.connect()
    try:
        _project(setup)
    finally:
        setup.close()
    plain = sqlite3.connect(workspace.db_path, isolation_level=None)
    plain.row_factory = sqlite3.Row
    try:
        repo = ProjectRepository(plain)
        assert getattr(plain, "in_immediate", None) is None
        with pytest.raises(TransactionRequired):
            repo.update_fields(PID, name="no transaction", now=T1)
        plain.execute("BEGIN DEFERRED")
        repo.update_fields(
            PID, name="deferred", now=T1
        )  # accepted on a plain connection
        plain.rollback()
        assert repo.get(PID).name == "示例项目"
    finally:
        plain.close()


def test_savepoints_are_allowed_inside_immediate(conn: sqlite3.Connection) -> None:
    _project(conn)
    with immediate(conn):
        conn.execute("SAVEPOINT sp")
        conn.execute("UPDATE projects SET name = 'in sp'")
        conn.execute("ROLLBACK TO sp")  # a savepoint rollback, not the transaction's
        assert conn.in_immediate and conn.in_transaction
        conn.execute("RELEASE sp")
    assert ProjectRepository(conn).get(PID).name == "示例项目"


def test_a_closed_connection_inside_a_block_keeps_the_blocks_error(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    with pytest.raises(RuntimeError, match="boom"):
        with immediate(conn):
            conn.close()
            raise RuntimeError("boom")


# ----------------------------------------------------------- review cycle 4 additions
def test_begin_immediate_is_reserved_for_the_context_manager(
    conn: sqlite3.Connection,
) -> None:
    """Through the guarded paths nobody else opens a transaction, on a fresh
    connection and on one that has already run a block (SQLite caches prepared
    statements, so the authorizer is not asked again for a known text). The
    sqlite3 base class and a plain cursor are outside what the guard covers."""
    with pytest.raises(WriteOutsideTransaction, match="outside an immediate"):
        conn.execute("BEGIN IMMEDIATE")
    with immediate(conn):
        pass
    assert not conn.in_transaction
    with pytest.raises(WriteOutsideTransaction, match="outside an immediate"):
        conn.execute("BEGIN IMMEDIATE")
    assert not conn.in_transaction and not conn.in_immediate


def test_a_failed_commit_rolls_back_and_the_connection_stays_usable(
    conn: sqlite3.Connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    _project(conn)
    calls: list[str] = []
    real_end = conn._end

    def failing_end(verb: str) -> None:
        calls.append(verb)
        if verb == "commit" and calls.count("commit") == 1:  # fail once
            raise sqlite3.OperationalError("database or disk is full")
        real_end(verb)

    monkeypatch.setattr(conn, "_end", failing_end)
    with pytest.raises(sqlite3.OperationalError, match="full"):
        with immediate(conn):
            ProjectRepository(conn).update_fields(PID, name="lost", now=T1)
    assert calls == ["commit", "rollback"]
    assert not conn.in_transaction and not conn.in_immediate
    assert (
        ProjectRepository(conn).get(PID).name == "示例项目"
    ), "the write was not committed"
    with immediate(conn):  # the connection is still usable
        ProjectRepository(conn).update_fields(PID, name="after", now=T1)
    assert ProjectRepository(conn).get(PID).name == "after"


def test_an_implicit_rollback_inside_the_block_cannot_pass_as_committed(
    conn: sqlite3.Connection,
) -> None:
    _project(conn)
    with pytest.raises(TransactionClosedInsideBlock, match="ended inside the block"):
        with immediate(conn):
            conn.execute("UPDATE projects SET name = 'written before the conflict'")
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute("INSERT OR ROLLBACK INTO projects (id) VALUES (?)", (PID,))
            assert not conn.in_immediate and not conn.in_transaction
            with pytest.raises(
                WriteOutsideTransaction
            ):  # nothing may run in autocommit now
                conn.execute("UPDATE projects SET name = 'after the rollback'")
    assert ProjectRepository(conn).get(PID).name == "示例项目"


def test_the_transaction_control_mode_cannot_be_changed(
    conn: sqlite3.Connection,
) -> None:
    assert (
        conn.autocommit == sqlite3.LEGACY_TRANSACTION_CONTROL
        and conn.isolation_level is None
    )
    with pytest.raises(AttributeError, match="legacy transaction control"):
        conn.autocommit = False
    assert conn.autocommit == sqlite3.LEGACY_TRANSACTION_CONTROL
    conn.isolation_level = (
        "DEFERRED"  # the attribute is settable; the guard still holds
    )
    assert conn.isolation_level == "DEFERRED"
    with pytest.raises(WriteOutsideTransaction):
        conn.execute("UPDATE projects SET name = 'implicit'")
    conn.isolation_level = None
    assert conn.isolation_level is None


def test_the_constructor_keyword_autocommit_is_refused(workspace: Path) -> None:
    """`connect()` never passes it; a Connection built by hand cannot opt into
    PEP 249 autocommit either (it would be born inside an unauthorised transaction)."""
    for value in (False, True):
        with pytest.raises(ValueError, match="legacy transaction control"):
            sqlite3.connect(
                workspace.db_path,
                isolation_level=None,
                factory=Connection,
                autocommit=value,
            )
    fresh = connect(workspace.db_path)
    assert fresh.autocommit == sqlite3.LEGACY_TRANSACTION_CONTROL
    fresh.close()


def test_an_assignment_hidden_in_comments_is_refused_by_the_text_layer(
    conn: sqlite3.Connection,
) -> None:
    for sql in (
        "PRAGMA foreign_keys /* a */ = OFF /* b */",
        "PRAGMA foreign_keys -- = OFF\n= OFF",
    ):
        with pytest.raises(WriteOutsideTransaction, match="outside an immediate"):
            conn.execute(sql)
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
