"""Crash-restart tests (WP02): a real ``SIGKILL`` at chosen points, then reopen.

A child process opens a workspace, works up to a named injection point, prints
a marker naming that point and kills itself. The parent reopens the workspace
and asserts exactly what survived: nothing half-written is ever visible as
complete, and nothing committed — including work committed long before the
crash — is ever lost.

``SIGKILL`` proves atomicity against a process crash (the operating system keeps
the page cache). Power-loss durability rests on the ``fsync`` calls in
:mod:`semantica.workbench.artifacts` and on SQLite's WAL, not on this test.
"""

from __future__ import annotations

import hashlib
import signal
from collections.abc import Callable
from pathlib import Path

import pytest

from semantica.workbench.artifacts import ArtifactStore
from semantica.workbench.db.connection import Workspace, immediate, open_workspace
from semantica.workbench.repositories import (
    AuditEventRepository,
    EventLogRepository,
    ProjectRepository,
)
from tests.workbench.conftest import start_child, wait_for_line

UID = "01IDENTITY0000000000000000"
PID = "01PROJECT00000000000000000"
MARKER = "01" + "MARKER" + "0" * 18  # 26 characters like every id
SNAPSHOT = "01SNAPSHOT0000000000000000"
T0 = "2026-11-29T10:00:00+00:00"
COMMITTED = 40  # units of work committed before the one the crash interrupts
MARKER_PAYLOAD = b"committed long before the crash"

# The child: ``python -c CHILD <root> <point>``. ``point`` names the moment it
# dies; ``none`` runs to completion (the control that proves the script itself
# is correct). Everything before the injection point is identical for all
# points: identity, project, one committed snapshot with its object, and the
# draft pointer moved onto that snapshot.
CHILD = r"""
import hashlib, os, signal, sys, time
from pathlib import Path

from semantica.workbench.artifacts import ArtifactStore
from semantica.workbench.db.connection import immediate, open_workspace
from semantica.workbench.repositories import (
    AuditEventRepository, EventLogRepository, IdentityRepository, ProjectRepository,
    SnapshotRepository,
)
from semantica.workbench.repositories.identities import Identity
from semantica.workbench.repositories.projects import Project
from semantica.workbench.repositories.snapshots import Snapshot

UID, PID, MARKER, SNAPSHOT = (
    "01IDENTITY0000000000000000", "01PROJECT00000000000000000",
    "01" + "MARKER" + "0" * 18, "01SNAPSHOT0000000000000000",
)
T0 = "2026-11-29T10:00:00+00:00"
COMMITTED = 40
root, point = Path(sys.argv[1]), sys.argv[2]
mode = point.split(".")[0]
if mode == "row":
    mode = "artifact"

def die():
    print("REACHED", point, flush=True)
    sys.stdout.flush()
    os.kill(os.getpid(), signal.SIGKILL)
    time.sleep(30)

def unit(i):
    # One unit of work: a committed audit entry or a committed event.
    if mode == "audit":
        audit.append(
            action="project.update", object_type="project", object_id=PID,
            outcome="allowed", detail={"i": i}, created_at=T0, actor_id=UID,
        )
    else:
        events.append(
            project_id=PID, event_type="step", payload={"i": i}, created_at=T0
        )

ws = open_workspace(root)
conn = ws.connect()
store = ArtifactStore(ws.root)
marker_digest = store.put_bytes(b"committed long before the crash")
marker_hash = hashlib.sha256(b"marker snapshot").hexdigest()
with immediate(conn):
    IdentityRepository(conn).insert(
        Identity(UID, "restart tester", "h" * 64, ["modeler"], True)
    )
    ProjectRepository(conn).insert(Project(
        PID, "restart project", None, "https://example.org/restart/", "1.0", 1,
        {"min_coverage": 0.8}, 0, None, None, False, UID, T0, T0,
    ))
    SnapshotRepository(conn).insert_if_absent(Snapshot(
        MARKER, PID, marker_hash, None, None, "imported", "0.0.0", "0.0.0", {},
        [], "d" * 64, marker_digest, T0,
    ))
    ProjectRepository(conn).set_draft_head(PID, MARKER, now=T0)

if mode == "artifact":
    payload = ("payload for " + str(root)).encode()
    if point == "artifact.temp_written":  # temp file fsynced, not yet renamed
        def replace_then_die(src, dst):
            die()
        os.replace = replace_then_die
    digest = store.put_bytes(payload)
    if point == "artifact.renamed":
        die()
    with immediate(conn):
        SnapshotRepository(conn).insert_if_absent(Snapshot(
            SNAPSHOT, PID, "c" * 64, MARKER, None, "edited", "0.0.0", "0.0.0", {},
            [], "e" * 64, digest, T0,
        ))
        if point == "row.before_commit":
            die()
    if point == "row.after_commit":
        die()

elif mode in ("audit", "events"):
    audit, events = AuditEventRepository(conn), EventLogRepository(conn)
    for i in range(1, COMMITTED + 1):
        with immediate(conn):
            unit(i)
    with immediate(conn):  # the next one is the crash's, or not
        unit(COMMITTED + 1)
        if point.endswith("before_commit"):
            die()
    if point.endswith("after_commit"):
        die()

print("DONE", flush=True)
"""


def _kill_at(root: Path, point: str) -> int:
    """Run the child up to ``point`` (marker line must name it); return its status."""
    proc = start_child(CHILD, str(root), point)
    marker = wait_for_line(proc, "REACHED" if point != "none" else "DONE")
    expected = "DONE" if point == "none" else f"REACHED {point}"
    assert marker.strip() == expected, marker
    return proc.wait(timeout=30)


def _marker_digest() -> str:
    return hashlib.sha256(MARKER_PAYLOAD).hexdigest()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "ws"


@pytest.fixture
def crashed(root: Path) -> Callable[[str], Workspace]:
    """Kill the child at ``point`` and reopen the workspace like an app restart."""

    def run(point: str) -> Workspace:
        assert _kill_at(root, point) == -signal.SIGKILL
        return open_workspace(root)

    return run


def _committed_state(conn, root: Path) -> None:
    """Everything committed before the injection point is still there, intact."""
    assert ArtifactStore(root).verify(_marker_digest()) is True
    rows = conn.execute(
        "SELECT id, content_hash, source_artifact_hash FROM snapshots WHERE id = ?",
        (MARKER,),
    ).fetchall()
    assert [tuple(r) for r in rows] == [
        (MARKER, hashlib.sha256(b"marker snapshot").hexdigest(), _marker_digest())
    ]
    project = ProjectRepository(conn).get(PID)
    assert project is not None and project.draft_head_snapshot_id == MARKER


def test_control_child_completes(root: Path) -> None:
    """``none`` runs the shared prologue and exits cleanly."""
    assert _kill_at(root, "none") == 0
    conn = open_workspace(root).connect()
    _committed_state(conn, root)
    assert AuditEventRepository(conn).count() == 0
    assert EventLogRepository(conn).counter(PID) == 0
    assert conn.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0] == 1


ARTIFACT_CASES = {
    # point: (crashing object on disk, crashing row in the database, temp file left)
    "artifact.temp_written": (False, False, True),
    "artifact.renamed": (True, False, False),
    "row.before_commit": (True, False, False),
    "row.after_commit": (True, True, False),
}


@pytest.mark.parametrize("point", ARTIFACT_CASES)
def test_artifact_and_row_survive_together_or_not_at_all(
    root: Path, point: str
) -> None:
    object_present, row_present, temp_left = ARTIFACT_CASES[point]
    assert _kill_at(root, point) == -signal.SIGKILL
    digest = hashlib.sha256(f"payload for {root}".encode()).hexdigest()
    store = ArtifactStore(root)
    assert store.exists(digest) is object_present
    leftovers = list((root / "tmp").iterdir())
    assert (
        bool(leftovers) is temp_left
    ), "a crash between write and rename leaves its temp file"

    conn = open_workspace(root).connect()
    crashing = conn.execute(
        "SELECT source_artifact_hash FROM snapshots WHERE id = ?", (SNAPSHOT,)
    ).fetchall()
    assert [r[0] for r in crashing] == ([digest] if row_present else [])
    assert list((root / "tmp").iterdir()) == [], "reopening clears the crash leftovers"
    # Nothing but complete objects lives under artifacts/: whatever is there
    # re-hashes to its key, orphan or not.
    for present in store.hashes():
        assert store.verify(present) is True
    assert (digest in store.hashes()) is object_present
    if row_present:
        project = ProjectRepository(conn).get(PID)
        assert project is not None and project.draft_head_snapshot_id == MARKER
    _committed_state(conn, root)


@pytest.mark.parametrize(
    "point, expected",
    [("audit.before_commit", COMMITTED), ("audit.after_commit", COMMITTED + 1)],
)
def test_audit_chain_survives_a_crash_and_continues(
    crashed: Callable[[str], Workspace], root: Path, point: str, expected: int
) -> None:
    conn = crashed(point).connect()
    _committed_state(conn, root)
    audit = AuditEventRepository(conn)
    assert audit.count() == expected
    assert audit.verify() == [], "the chain is intact after the crash"
    assert [e.seq for e in audit.list(limit=expected)] == list(range(expected, 0, -1))
    with immediate(conn):
        event = audit.append(
            action="project.update",
            object_type="project",
            object_id=PID,
            outcome="allowed",
            detail={"after": "restart"},
            created_at=T0,
            actor_id=UID,
        )
    assert event.seq == expected + 1, "the next entry continues the chain"
    assert event.prev_hash == audit.list(limit=2)[1].entry_hash
    assert audit.verify() == []


@pytest.mark.parametrize(
    "point, expected",
    [("events.before_commit", COMMITTED), ("events.after_commit", COMMITTED + 1)],
)
def test_event_numbers_survive_a_crash_and_never_repeat(
    crashed: Callable[[str], Workspace], root: Path, point: str, expected: int
) -> None:
    conn = crashed(point).connect()
    _committed_state(conn, root)
    events = EventLogRepository(conn)
    assert events.counter(PID) == expected == events.latest_seq(PID)
    assert len(events.since(PID, 0)) == expected
    with immediate(conn):
        seq = events.append(
            project_id=PID,
            event_type="step",
            payload={"after": "restart"},
            created_at=T0,
        )
    assert seq == expected + 1, "a number handed out before the crash is never reused"
