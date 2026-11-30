"""Migrations and the initial schema (WP02 T007, T008).

The schema is a contract for the whole mission, so these tests pin it: which
tables and triggers exist, that the file never reads a clock, that a minimal
fixture satisfies every foreign key, and that each uniqueness rule really rejects
its duplicate. The migration runner itself is checked for ordering, idempotence,
atomic failure and tamper detection.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest

from semantica.workbench.db.connection import connect, immediate
from semantica.workbench.db.hashing import sha256_hex
from semantica.workbench.db.migrations import (
    MIGRATIONS_DIR,
    MigrationChanged,
    applied_migrations,
    migrate,
)

NOW = lambda: datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc)  # noqa: E731
INIT = "001_init.sql"
TABLES = {
    "identities",
    "projects",
    "sources",
    "term_maps",
    "snapshots",
    "import_censuses",
    "quality_reports",
    "diffs",
    "proposals",
    "decisions",
    "published_versions",
    "execution_grants",
    "evidence_versions",
    "plans",
    "runs",
    "run_steps",
    "tool_calls",
    "threads",
    "messages",
    "event_counters",
    "event_log",
    "export_bundles",
    "audit_events",
    "usage",
    "budgets",
    "delegation_grants",
    "judgments",
    "view_states",
    "capability_questions",
    "requirements",
    "alignments",
    "modeling_governance",
    "run_feedback",
    "adjudications",
}
APPEND_ONLY = ("audit_events", "judgments", "run_feedback", "adjudications")
T0 = "2026-11-29T10:00:00+00:00"
U = "01" + "0" * 24  # a ULID-shaped prefix


def _ulid(char: str, n: int = 1) -> str:
    return "01" + char * 22 + f"{n:02d}"


def _write(dir_: Path, name: str, sql: str) -> None:
    dir_.mkdir(exist_ok=True)
    (dir_ / name).write_text(sql, encoding="utf-8")


# --------------------------------------------------------------------- runner
def test_migrations_apply_in_name_order_and_are_idempotent(tmp_path: Path) -> None:
    _write(tmp_path, "002_second.sql", "INSERT INTO t VALUES (2);")
    _write(
        tmp_path,
        "001_first.sql",
        "CREATE TABLE t (n INTEGER); INSERT INTO t VALUES (1);",
    )
    _write(
        tmp_path,
        "003_third.sql",
        "-- a trigger body contains semicolons\n"
        "CREATE TRIGGER t_trig BEFORE INSERT ON t\nBEGIN\n"
        "  SELECT RAISE(ABORT, 'no');\nEND;\n",
    )
    conn = connect(tmp_path / "db.sqlite")
    assert migrate(conn, tmp_path, now=NOW) == [
        "001_first.sql",
        "002_second.sql",
        "003_third.sql",
    ]
    assert applied_migrations(conn) == [
        (name, __import__("hashlib").sha256((tmp_path / name).read_bytes()).hexdigest())
        for name in ("001_first.sql", "002_second.sql", "003_third.sql")
    ]
    assert [r[0] for r in conn.execute("SELECT n FROM t ORDER BY n")] == [
        1,
        2,
    ], "name order, two per line"
    assert migrate(conn, tmp_path, now=NOW) == [], "already applied: nothing runs again"
    with pytest.raises(sqlite3.IntegrityError, match="no"):
        with immediate(conn):
            conn.execute("INSERT INTO t VALUES (3)")
    assert [r[0] for r in conn.execute("SELECT applied_at FROM schema_migrations")] == [
        NOW().isoformat()
    ] * 3


@pytest.mark.parametrize(
    "name",
    [
        "01_short.sql",
        "1234_toolong.sql",
        "1_Bad-Name.sql",
        "010_Upper.sql",
        "010_has space.sql",
    ],
)
def test_file_names_outside_the_convention_are_rejected(
    tmp_path: Path, name: str
) -> None:
    _write(tmp_path, name, "SELECT 1;")
    conn = connect(tmp_path / "db.sqlite")
    with pytest.raises(ValueError, match=name):
        migrate(conn, tmp_path, now=NOW)


def test_a_failing_migration_leaves_neither_half_a_schema_nor_a_record(
    tmp_path: Path,
) -> None:
    _write(tmp_path, "001_ok.sql", "CREATE TABLE a (x INTEGER);")
    _write(
        tmp_path,
        "002_broken.sql",
        "CREATE TABLE b (x INTEGER);\nINSERT INTO a VALUES (1);\nCREATE TABLE a (x"
        " INTEGER);",
    )
    conn = connect(tmp_path / "db.sqlite")
    with pytest.raises(sqlite3.OperationalError, match="already exists"):
        migrate(conn, tmp_path, now=NOW)
    assert [r[0] for r in conn.execute("SELECT filename FROM schema_migrations")] == [
        "001_ok.sql"
    ]
    tables = {
        r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert (
        "a" in tables and "b" not in tables
    ), "the statement before the failure was rolled back with the whole file"
    assert conn.execute("SELECT COUNT(*) FROM a").fetchone()[0] == 0
    assert not conn.in_transaction
    _write(tmp_path, "002_broken.sql", "CREATE TABLE b (x INTEGER);")  # repaired
    assert migrate(conn, tmp_path, now=NOW) == ["002_broken.sql"]


def test_changing_an_applied_file_is_a_migration_changed_error(tmp_path: Path) -> None:
    _write(tmp_path, "001_init.sql", "CREATE TABLE a (x INTEGER);")
    conn = connect(tmp_path / "db.sqlite")
    migrate(conn, tmp_path, now=NOW)
    _write(
        tmp_path, "001_init.sql", "CREATE TABLE a (x TEXT);"
    )  # one character, different meaning
    with pytest.raises(MigrationChanged, match="001_init.sql"):
        migrate(conn, tmp_path, now=NOW)
    with pytest.raises(MigrationChanged):
        migrate(conn, tmp_path / "elsewhere", now=NOW)  # an applied file that vanished


# --------------------------------------------------------------------- schema shape
@pytest.fixture
def migrated() -> sqlite3.Connection:
    conn = connect(":memory:")
    assert migrate(conn, MIGRATIONS_DIR, now=NOW) == [INIT]
    return conn


def _objects(conn: sqlite3.Connection, kind: str) -> set[str]:
    return {
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type = ?", (kind,))
    }


def test_schema_has_exactly_the_expected_tables_triggers_and_views(
    migrated: sqlite3.Connection,
) -> None:
    assert _objects(migrated, "table") - {"sqlite_sequence"} == TABLES | {
        "schema_migrations"
    }
    assert _objects(migrated, "view") == set()
    expected_triggers = {
        f"{t}_{suffix}"
        for t in APPEND_ONLY
        for suffix in ("reject_update", "reject_delete")
    }
    assert _objects(migrated, "trigger") == expected_triggers
    # Named indexes (SQLite's own ``sqlite_autoindex_*`` for inline keys excluded).
    assert _objects(migrated, "index") - {
        name for name in _objects(migrated, "index") if name.startswith("sqlite_")
    } == {
        "term_maps_identifier_per_kind",
        "term_maps_relation_field_no_collision",
        "snapshots_parent",
        "proposals_project",
        "execution_grants_one_live_per_evidence",
        "execution_grants_one_used_per_proposal",
        "runs_project_status",
        "threads_one_per_run",
        "threads_one_per_page",
        "threads_one_active_input",
        "alignments_label",
        "event_log_created",
        "event_log_stream",
    }


def test_schema_sql_never_reads_a_clock_and_has_no_real_money(
    migrated: sqlite3.Connection,
) -> None:
    sql = "\n".join(
        line
        for line in (MIGRATIONS_DIR / INIT).read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith("--")
    ).upper()
    for forbidden in (
        "CURRENT_TIMESTAMP",
        "DATETIME('NOW'",
        " STRFTIME(",
        "JULIANDAY(",
    ):
        assert forbidden not in sql, forbidden
    for money in ("COST", "LIMIT_AMOUNT"):  # decimals are TEXT, never binary floats
        assert re.search(rf"{money}\s+TEXT", sql) and not re.search(
            rf"{money}\s+REAL", sql
        )
    for table in TABLES | {"schema_migrations"}:
        for column in migrated.execute(f"PRAGMA table_info({table})").fetchall():
            assert (
                "time" not in str(column["dflt_value"]).lower()
                and "date" not in str(column["dflt_value"]).lower()
            ), (table, column["name"], column["dflt_value"])


def _minimal(conn: sqlite3.Connection) -> dict[str, str]:
    """Insert one row per table in dependency order; returns the ids used."""
    ids = {
        name: _ulid(chr(ord("A") + i))
        for i, name in enumerate(
            "IDENT PROJ SNAP QUAL DIFF PROP DEC PUBV EXGR EVVI PLAN RUN STEP TOOL THRD"
            " MSG EXBU"
            " JUDG VIEW CAPQ REQW ALIGN FEED ADJU USAG BUDG DELG".split()
        )
    }
    i, p, s = ids["IDENT"], ids["PROJ"], ids["SNAP"]
    rows = [
        (
            "INSERT INTO identities (id, display_name, api_key_hash, roles) VALUES (?,"
            " 'n', ?, ?)",
            (i, "h" * 64, '["modeler"]'),
        ),
        (
            "INSERT INTO projects (id, name, base_uri, default_thresholds, created_by,"
            " created_at, updated_at)"
            " VALUES (?, 'p', 'https://example.org/x/', '{}', ?, ?, ?)",
            (p, i, T0, T0),
        ),
        (
            "INSERT INTO sources (id, project_id, kind, allowed_root, location,"
            " status, created_at)"
            " VALUES (?, ?, 'dataset', 'uploads', 'a.json', 'available', ?)",
            (_ulid("Z", 1), p, T0),
        ),
        (
            "INSERT INTO term_maps (project_id, kind, source_name, identifier, label,"
            " suggested_by, origin, updated_at)"
            " VALUES (?, 'class', '客户', 'Customer', '客户', 'rule', 'auto', ?)",
            (p, T0),
        ),
        (
            "INSERT INTO snapshots (id, project_id, content_hash, origin,"
            " kernel_version, adapter_version, params,"
            " source_fingerprints, term_map_hash, created_at) VALUES (?, ?, ?,"
            " 'generated', 'k', 'a', '{}', '[]', 't', ?)",
            (s, p, "a" * 64, T0),
        ),
        (
            "INSERT INTO import_censuses (snapshot_id, source_triples,"
            " modeled_triples, unmodeled, created_at)"
            " VALUES (?, 10, 7, ?, ?)",
            (s, '[{"category":"individual","count":3}]', T0),
        ),
        (
            "INSERT INTO runs (id, project_id, kind, trigger, status, title,"
            " created_at, initiated_by, policy_hash,"
            " source_fingerprints) VALUES (?, ?, 'generate', 'page', 'completed', 'r',"
            " ?, ?, 'p', '[]')",
            (ids["RUN"], p, T0, i),
        ),
        (
            "INSERT INTO quality_reports (id, snapshot_id, thresholds, passed, checks,"
            " kernel_report, created_by_run_id,"
            " created_at) VALUES (?, ?, '{}', 1, '[]', '{}', ?, ?)",
            (ids["QUAL"], s, ids["RUN"], T0),
        ),
        (
            "INSERT INTO diffs (id, project_id, base_snapshot_id, target_snapshot_id,"
            " summary, detail, created_at)"
            " VALUES (?, ?, NULL, ?, '{}', '[]', ?)",
            (ids["DIFF"], p, s, T0),
        ),
        (
            "INSERT INTO proposals (id, project_id, title, kind, run_id, step_seq,"
            " required_role, what, impact, basis,"
            " target_snapshot_id, diff_id, quality_report_id, risk_level,"
            " required_approvals, state, author_id,"
            " created_at, updated_at) VALUES (?, ?, 't', 'change_set', ?, 2,"
            " 'publisher', 'w', '{}', '{}', ?, ?, ?,"
            " 'L2', 1, 'proposed', ?, ?, ?)",
            (ids["PROP"], p, ids["RUN"], s, ids["DIFF"], ids["QUAL"], i, T0, T0),
        ),
        (
            "INSERT INTO decisions (id, proposal_id, actor_id, action,"
            " evidence_target_snapshot_id, evidence_version,"
            " assurance, policy_hash, created_at) VALUES (?, ?, ?, 'approve', ?, 1,"
            " 'local', 'p', ?)",
            (ids["DEC"], ids["PROP"], i, s, T0),
        ),
        (
            "INSERT INTO execution_grants (id, proposal_id, evidence_version,"
            " executed_as, granted_by, created_at)"
            " VALUES (?, ?, 1, ?, ?, ?)",
            (ids["EXGR"], ids["PROP"], i, i, T0),
        ),
        (
            "INSERT INTO evidence_versions (proposal_id, version, base_snapshot_id,"
            " target_snapshot_id, diff_id,"
            " quality_report_id, created_at) VALUES (?, 1, NULL, ?, ?, ?, ?)",
            (ids["PROP"], s, ids["DIFF"], ids["QUAL"], T0),
        ),
        (
            "INSERT INTO plans (id, run_id, goal, steps, tools, impact, estimates,"
            " source, fingerprint, created_at)"
            " VALUES (?, ?, 'g', '[]', '[]', '{}', '{}', 'scripted', ?, ?)",
            (ids["PLAN"], ids["RUN"], "f" * 64, T0),
        ),
        (
            "INSERT INTO run_steps (id, run_id, seq, title, status) VALUES (?, ?, 1,"
            " 's', 'completed')",
            (ids["STEP"], ids["RUN"]),
        ),
        (
            "INSERT INTO tool_calls (id, run_id, step_seq, tool_name, risk_level,"
            " policy_hash, args, status,"
            " created_at) VALUES (?, ?, 1, 'run_generation', 'L1', 'p', '{}',"
            " 'completed', ?)",
            (ids["TOOL"], ids["RUN"], T0),
        ),
        (
            "INSERT INTO threads (id, project_id, scope, run_id, created_by,"
            " created_at)"
            " VALUES (?, ?, 'run', ?, ?, ?)",
            (ids["THRD"], p, ids["RUN"], i, T0),
        ),
        (
            "INSERT INTO messages (id, thread_id, seq, role, kind, content,"
            " through_event_seq, created_at)"
            " VALUES (?, ?, 1, 'user', 'append', 'hi', 0, ?)",
            (ids["MSG"], ids["THRD"], T0),
        ),
        (
            "INSERT INTO judgments (id, project_id, run_id, purpose, state_ref,"
            " question, answer, probability,"
            " confidence, probabilities, latency_ms, model, created_at)"
            " VALUES (?, ?, ?, 'term_mapping', 'sha', '{}', '{}', 0.9, 0.9, '{}', 12,"
            " 'm', ?)",
            (ids["JUDG"], p, ids["RUN"], T0),
        ),
        (
            "INSERT INTO view_states (id, project_id, view_key, state, updated_at)"
            " VALUES (?, ?, 'classes', '{}', ?)",
            (ids["VIEW"], p, T0),
        ),
        (
            "INSERT INTO capability_questions (id, project_id, question, created_at,"
            " updated_at)"
            " VALUES (?, ?, 'q', ?, ?)",
            (ids["CAPQ"], p, T0, T0),
        ),
        (
            "INSERT INTO requirements (id, project_id, title, detail, created_at,"
            " updated_at)"
            " VALUES (?, ?, 't', 'd', ?, ?)",
            (ids["REQW"], p, T0, T0),
        ),
        (
            "INSERT INTO alignments (id, project_id, local_identifier, vocabulary,"
            " external_iri, external_label,"
            " relation, created_by, created_at) VALUES (?, ?, 'Customer', 'FIBO',"
            " 'https://x/Y', 'Y', 'exact', ?, ?)",
            (ids["ALIGN"], p, i, T0),
        ),
        (
            "INSERT INTO modeling_governance (project_id, namespace_policy, modules,"
            " import_relations, updated_at)"
            " VALUES (?, '{}', '[]', '[]', ?)",
            (p, T0),
        ),
        (
            "INSERT INTO run_feedback (id, run_id, submitted_by, rating, created_at)"
            " VALUES (?, ?, ?, 'helpful', ?)",
            (ids["FEED"], ids["RUN"], i, T0),
        ),
        (
            "INSERT INTO adjudications (id, project_id, run_id, proposal_id, item,"
            " decision, rationale, decided_by,"
            " decided_at) VALUES (?, ?, ?, ?, '{}', 'accept_generator', 'r', ?, ?)",
            (ids["ADJU"], p, ids["RUN"], ids["PROP"], i, T0),
        ),
        (
            "INSERT INTO usage (run_id, step_seq, attempt, currency, missing_usage,"
            " recorded_at)"
            " VALUES (?, 1, 1, 'CNY', 0, ?)",
            (ids["RUN"], T0),
        ),
        (
            "INSERT INTO budgets (project_id, period, limit_amount, currency,"
            " updated_by, updated_at)"
            " VALUES (?, '2026-11', '12.50', 'CNY', ?, ?)",
            (p, i, T0),
        ),
        (
            "INSERT INTO delegation_grants (project_id, action_class, initiator_id,"
            " per_run_cap, granted_by, granted_at)"
            " VALUES (?, 'export_delivery', ?, 5, ?, ?)",
            (p, i, i, T0),
        ),
        (
            "INSERT INTO export_bundles (id, project_id, snapshot_id, kind, format,"
            " files, manifest_ref,"
            " created_by_run_id, created_at) VALUES (?, ?, ?, 'owl', 'turtle', '[]',"
            " 'm', ?, ?)",
            (ids["EXBU"], p, s, ids["RUN"], T0),
        ),
        (
            "INSERT INTO published_versions (id, project_id, version_label,"
            " proposal_id, snapshot_id, published_by,"
            " manifest_ref, audit_chain_head, created_at) VALUES (?, ?, '1.1', ?, ?,"
            " ?, 'm', 'h', ?)",
            (ids["PUBV"], p, ids["PROP"], s, i, T0),
        ),
        (
            "INSERT INTO audit_events (seq, project_id, actor_id, action, object_type,"
            " object_id, outcome, detail,"
            " prev_hash, entry_hash, created_at) VALUES (1, ?, ?, 'project.create',"
            " 'project', ?, 'allowed', '{}', '',"
            " ?, ?)",
            (p, i, p, "e" * 64, T0),
        ),
    ]
    with immediate(conn):
        for sql, params in rows:
            conn.execute(sql, params)
    return ids


def test_a_minimal_fixture_satisfies_every_foreign_key(
    migrated: sqlite3.Connection,
) -> None:
    _minimal(migrated)
    assert migrated.execute("PRAGMA foreign_key_check").fetchall() == []


def test_json_enum_and_boolean_columns_reject_bad_values(
    migrated: sqlite3.Connection,
) -> None:
    i = _ulid("A")
    with immediate(migrated):
        migrated.execute(
            "INSERT INTO identities (id, display_name, api_key_hash, roles) VALUES (?,"
            " 'n', ?, ?)",
            (i, "h" * 64, '["modeler"]'),
        )
    bad = [
        (
            "INSERT INTO projects (id, name, base_uri, default_thresholds, created_by,"
            " created_at, updated_at)"
            " VALUES (?, 'p', 'https://example.org/x/', 'not json', ?, ?, ?)",
            (_ulid("B"), i, T0, T0),
        ),
        (
            "INSERT INTO projects (id, name, base_uri, default_thresholds, created_by,"
            " created_at, updated_at)"
            " VALUES (?, 'p', 'https://example.org/x/', '{}', ?, ?, ?)",
            ("01C", i, T0, T0),
        ),  # bad ULID length
        (
            "INSERT INTO projects (id, name, base_uri, default_thresholds,"
            " pipeline_stage, created_by, created_at, updated_at)"
            " VALUES (?, 'p', 'https://example.org/x/', '{}', 10, ?, ?, ?)",
            (_ulid("D", 1), i, T0, T0),
        ),
        (
            "INSERT INTO projects (id, name, base_uri, default_thresholds, archived,"
            " created_by, created_at, updated_at)"
            " VALUES (?, 'p', 'https://example.org/x/', '{}', 2, ?, ?, ?)",
            (_ulid("E", 1), i, T0, T0),
        ),
        (
            "INSERT INTO sources (id, project_id, kind, allowed_root, location,"
            " status, created_at)"
            " VALUES (?, ?, 'spreadsheet', 'uploads', 'a', 'available', ?)",
            (_ulid("F"), _ulid("A"), T0),
        ),
        (
            "INSERT INTO projects (id, name, base_uri, default_thresholds, created_by,"
            " created_at, updated_at)"
            " VALUES (?, 'p', 'https://example.org/x#', '{}', ?, ?, ?)",
            (_ulid("G"), i, T0, T0),
        ),
        (
            "INSERT INTO projects (id, name, base_uri, default_thresholds, created_by,"
            " created_at, updated_at)"
            " VALUES (?, 'p', 'ftp://example.org/x/', '{}', ?, ?, ?)",
            (_ulid("H"), i, T0, T0),
        ),
        (  # a TEXT PRIMARY KEY does not imply NOT NULL in SQLite; the schema must
            "INSERT INTO projects (id, name, base_uri, default_thresholds, created_by,"
            " created_at, updated_at)"
            " VALUES (NULL, 'p', 'https://example.org/x/', '{}', ?, ?, ?)",
            (i, T0, T0),
        ),
        (  # SQLite ranks text above every number: 'abc' >= 1 would be true
            "INSERT INTO projects (id, name, base_uri, default_thresholds,"
            " default_min_occurrences, created_by, created_at, updated_at)"
            " VALUES (?, 'p', 'https://example.org/x/', '{}', 'abc', ?, ?, ?)",
            (_ulid("J"), i, T0, T0),
        ),
    ]
    for sql, params in bad:
        with pytest.raises(sqlite3.IntegrityError):
            with immediate(migrated):
                migrated.execute(sql, params)
        assert migrated.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0


def test_hash_columns_are_lowercase_hex(migrated: sqlite3.Connection) -> None:
    ids = _minimal(migrated)
    for bad_hash in ("z" * 64, "A" * 64, "a" * 63, "a" * 65, "g" * 64):
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    "INSERT INTO snapshots (id, project_id, content_hash, origin,"
                    " kernel_version, adapter_version, params,"
                    " source_fingerprints, term_map_hash, created_at)"
                    " VALUES (?, ?, ?, 'edited', 'k', 'a', '{}', '[]', 't', ?)",
                    (_ulid("Z", 3), ids["PROJ"], bad_hash, T0),
                )
    with immediate(migrated):  # a real hash is accepted
        migrated.execute(
            "INSERT INTO snapshots (id, project_id, content_hash, origin,"
            " kernel_version, adapter_version, params,"
            " source_fingerprints, term_map_hash, created_at)"
            " VALUES (?, ?, ?, 'edited', 'k', 'a', '{}', '[]', 't', ?)",
            (_ulid("Z", 4), ids["PROJ"], "0123456789abcdef" * 4, T0),
        )
    for bad_hash in ("z" * 64, "A" * 64, "a" * 63, "a" * 65, "g" * 64):  # other two
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    "INSERT INTO plans (id, run_id, goal, steps, tools, impact,"
                    " estimates, source, fingerprint, created_at)"
                    " VALUES (?, ?, 'g', '[]', '[]', '{}', '{}', 'scripted', ?, ?)",
                    (_ulid("Z", 6), ids["RUN"], bad_hash, T0),
                )
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    "INSERT INTO audit_events (seq, action, object_type, object_id,"
                    " outcome, detail, prev_hash, entry_hash, created_at)"
                    " VALUES (9, 'a', 't', 'o', 'allowed', '{}', '', ?, ?)",
                    (bad_hash, T0),
                )


#: table -> its key columns, transcribed from data-model.md
KEYS = {
    "identities": ("id",),
    "projects": ("id",),
    "sources": ("id",),
    "term_maps": ("project_id", "kind", "source_name"),
    "snapshots": ("id",),
    "import_censuses": ("snapshot_id",),
    "quality_reports": ("id",),
    "diffs": ("id",),
    "proposals": ("id",),
    "decisions": ("id",),
    "published_versions": ("id",),
    "execution_grants": ("id",),
    "evidence_versions": ("proposal_id", "version"),
    "plans": ("id",),
    "runs": ("id",),
    "run_steps": ("id",),
    "tool_calls": ("id",),
    "threads": ("id",),
    "messages": ("id",),
    "event_counters": ("project_id",),
    "event_log": ("project_id", "seq"),
    "export_bundles": ("id",),
    "audit_events": ("seq",),
    "usage": ("run_id", "step_seq", "attempt"),
    "budgets": ("project_id", "period"),
    "delegation_grants": ("project_id", "action_class", "initiator_id"),
    "judgments": ("id",),
    "view_states": ("id",),
    "capability_questions": ("id",),
    "requirements": ("id",),
    "alignments": ("id",),
    "modeling_governance": ("project_id",),
    "run_feedback": ("id",),
    "adjudications": ("id",),
}


def test_every_primary_key_is_declared_not_null_and_enforced(
    migrated: sqlite3.Connection,
) -> None:
    """Each key exists as declared, rejects NULL and rejects a duplicate row."""
    _minimal(migrated)
    project = migrated.execute("SELECT id FROM projects").fetchone()[0]
    with immediate(migrated):  # the two tables _minimal() leaves empty
        migrated.execute(
            "INSERT INTO event_counters (project_id, last_seq) VALUES (?, 1)",
            (project,),
        )
        migrated.execute(
            "INSERT INTO event_log (project_id, seq, event_type, payload, created_at)"
            " VALUES (?, 1, 'a', '{}', ?)",
            (project, T0),
        )
    assert set(KEYS) == TABLES
    for table, key in KEYS.items():
        info = list(migrated.execute(f"PRAGMA table_info({table})"))
        assert tuple(r["name"] for r in info if r["pk"]) == key, table
        for column in (r for r in info if r["pk"]):
            # INTEGER PRIMARY KEY is the rowid alias and never stores NULL;
            # every other key column must be declared NOT NULL.
            assert column["notnull"] or column["type"] == "INTEGER", (
                table,
                column["name"],
            )
        cols = [r["name"] for r in info]
        row = dict(migrated.execute(f"SELECT * FROM {table} LIMIT 1").fetchone())
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    f"INSERT INTO {table} ({', '.join(cols)})"
                    f" VALUES ({', '.join('?' * len(cols))})",
                    tuple(row[c] for c in cols),
                )
        # A NULL key is rejected — except for the rowid alias, where SQLite
        # assigns a number instead. Only checked where NULL in the key would be
        # the only violation of the duplicated row.
        key_types = {r["name"]: r["type"] for r in info if r["pk"]}
        rowid_alias = key_types == {key[0]: "INTEGER"}
        others_present = all(row[c] is not None for c in cols if c not in key)
        if not rowid_alias and others_present:
            nulls = tuple(None if c in key else row[c] for c in cols)
            with pytest.raises(
                sqlite3.IntegrityError, match="NOT NULL constraint failed"
            ):
                with immediate(migrated):
                    migrated.execute(
                        f"INSERT INTO {table} ({', '.join(cols)})"
                        f" VALUES ({', '.join('?' * len(cols))})",
                        nulls,
                    )


def _second_proposal(conn: sqlite3.Connection, ids: dict[str, str]) -> str:
    other = _ulid("9", 9)
    with immediate(conn):
        conn.execute(
            "INSERT INTO proposals (id, project_id, title, kind, required_role, what,"
            " impact, basis,"
            " target_snapshot_id, diff_id, quality_report_id, risk_level,"
            " required_approvals, state, author_id,"
            " created_at, updated_at) VALUES (?, ?, 't2', 'change_set', 'publisher',"
            " 'w', '{}', '{}', ?, ?, ?,"
            " 'L2', 1, 'proposed', ?, ?, ?)",
            (
                other,
                ids["PROJ"],
                ids["SNAP"],
                ids["DIFF"],
                ids["QUAL"],
                ids["IDENT"],
                T0,
                T0,
            ),
        )
    return other


@pytest.mark.parametrize(
    "rule, sql",
    [
        (
            "snapshots(project, content_hash)",
            "INSERT INTO snapshots (id, project_id, content_hash, origin,"
            " kernel_version, adapter_version, params,"
            " source_fingerprints, term_map_hash, created_at) VALUES ('{n}', {PROJ},"
            " '{HEX}', 'edited', 'k', 'a',"
            " '{}', '[]', 't', '{t}')",
        ),
        (
            "run_steps(run, seq)",
            "INSERT INTO run_steps (id, run_id, seq, title, status) VALUES ('{n}',"
            " {RUN}, 1, 'dup', 'completed')",
        ),
        (
            "published_versions(proposal)",
            "INSERT INTO published_versions (id, project_id, version_label,"
            " proposal_id, snapshot_id, published_by,"
            " manifest_ref, audit_chain_head, created_at) VALUES ('{n}', {PROJ},"
            " '1.2', {PROP}, {SNAP}, {IDENT},"
            " 'm', 'h', '{t}')",
        ),
        (
            "published_versions(project, version_label)",
            "INSERT INTO published_versions (id, project_id, version_label,"
            " proposal_id, snapshot_id, published_by,"
            " manifest_ref, audit_chain_head, created_at) VALUES ('{n}', {PROJ},"
            " '1.1', {OTHER}, {SNAP}, {IDENT},"
            " 'm', 'h', '{t}')",
        ),
        (
            "execution_grants(one live per proposal and evidence version)",
            "INSERT INTO execution_grants (id, proposal_id, evidence_version,"
            " executed_as, granted_by, created_at)"
            " VALUES ('{n}', {PROP}, 1, {IDENT}, {IDENT}, '{t}')",
        ),
        (
            "execution_grants(one used per proposal)",
            "INSERT INTO execution_grants (id, proposal_id, evidence_version,"
            " executed_as, granted_by, created_at, used_at)"
            " VALUES ('{n}', {PROP}, 2, {IDENT}, {IDENT}, '{t}', '{t}')",
        ),
        (
            "usage primary key",
            "INSERT INTO usage (run_id, step_seq, attempt, currency, recorded_at)"
            " VALUES ({RUN}, 1, 1, 'EUR', '{t}')",
        ),
        (
            "budgets primary key",
            "INSERT INTO budgets (project_id, period, limit_amount, currency,"
            " updated_by, updated_at)"
            " VALUES ({PROJ}, '2026-11', NULL, 'CNY', {IDENT}, '{t}')",
        ),
        (
            "delegation_grants primary key",
            "INSERT INTO delegation_grants (project_id, action_class, initiator_id,"
            " per_run_cap, granted_by,"
            " granted_at) VALUES ({PROJ}, 'export_delivery', {IDENT}, 9, {IDENT},"
            " '{t}')",
        ),
        (
            "evidence_versions primary key",
            "INSERT INTO evidence_versions (proposal_id, version, target_snapshot_id,"
            " diff_id, quality_report_id,"
            " created_at) VALUES ({PROP}, 1, {SNAP}, {DIFF}, {QUAL}, '{t}')",
        ),
        (
            "modeling_governance primary key",
            "INSERT INTO modeling_governance (project_id, namespace_policy, modules,"
            " import_relations, updated_at)"
            " VALUES ({PROJ}, '{}', '[]', '[]', '{t}')",
        ),
        (
            "threads(one per run)",
            "INSERT INTO threads (id, project_id, scope, run_id, created_by,"
            " created_at)"
            " VALUES ('{n}', {PROJ}, 'run', {RUN}, {IDENT}, '{t}')",
        ),
        (
            "threads(one per page)",
            "INSERT INTO threads (id, project_id, scope, page_key, created_by,"
            " created_at)"
            " VALUES ('{n}', {PROJ}, 'page', 'classes', {IDENT}, '{t}'),"
            " ('01YYYYYYYYYYYYYYYYYYYYYYYY', {PROJ}, 'page', 'classes',"
            " {IDENT}, '{t}')",
        ),
        (
            "threads(one active input per thread)",
            "INSERT INTO threads (id, project_id, scope, page_key, created_by,"
            " active_input_id, created_at)"
            " VALUES ('{n}', {PROJ}, 'page', 'other', {IDENT},"
            " '01MMMMMMMMMMMMMMMMMMMMMM01', '{t}'),"
            " ('01YYYYYYYYYYYYYYYYYYYYYYYY', {PROJ}, 'page', 'third', {IDENT},"
            " '01MMMMMMMMMMMMMMMMMMMMMM01', '{t}')",
        ),
        (
            "messages(thread, seq)",
            "INSERT INTO messages (id, thread_id, seq, role, kind, content,"
            " through_event_seq, created_at)"
            " VALUES ('{n}', {THRD}, 1, 'assistant', 'answer', 'x', 0, '{t}')",
        ),
        (
            "view_states(project, view_key)",
            "INSERT INTO view_states (id, project_id, view_key, state, updated_at)"
            " VALUES ('{n}', {PROJ}, 'classes', '{}', '{t}')",
        ),
        (
            "audit_events(entry_hash)",
            "INSERT INTO audit_events (seq, action, object_type, object_id, outcome,"
            " detail, prev_hash, entry_hash,"
            " created_at) VALUES (2, 'a', 't', 'o', 'allowed', '{}', 'x', '{ENTRY}',"
            " '{t}')",
        ),
        (
            "term_maps(identifier unique per kind)",
            "INSERT INTO term_maps (project_id, kind, source_name, identifier, label,"
            " suggested_by, origin, updated_at)"
            " VALUES ({PROJ}, 'class', 'another', 'Customer', 'x', 'rule', 'auto',"
            " '{t}')",
        ),
        (
            "term_maps(relation and field never collide)",
            "INSERT INTO term_maps (project_id, kind, source_name, identifier, label,"
            " suggested_by, origin, updated_at)"
            " VALUES ({PROJ}, 'field', 'f1', 'hasOrder', 'x', 'rule', 'auto', '{t}'),"
            " ({PROJ}, 'relation', 'r1', 'hasOrder', 'x', 'rule', 'auto', '{t}')",
        ),
        (
            "term_maps primary key (project, kind, source_name)",
            "INSERT INTO term_maps (project_id, kind, source_name, identifier, label,"
            " suggested_by, origin, updated_at)"
            " VALUES ({PROJ}, 'class', '客户', 'Other', 'x', 'rule', 'auto', '{t}')",
        ),
        (
            "event_log primary key (project, seq)",
            "INSERT INTO event_log (project_id, seq, event_type, payload, created_at)"
            " VALUES ({PROJ}, 1, 'a', '{}', '{t}'), ({PROJ}, 1, 'b', '{}', '{t}')",
        ),
    ],
)
def test_each_uniqueness_rule_rejects_its_duplicate(
    migrated: sqlite3.Connection, rule: str, sql: str
) -> None:
    ids = _minimal(migrated)
    if "{OTHER}" in sql:
        ids["OTHER"] = _second_proposal(migrated, ids)
    if rule == "execution_grants(one used per proposal)":
        with immediate(migrated):  # the fixture's grant is used first
            migrated.execute(
                "UPDATE execution_grants SET used_at = ? WHERE proposal_id = ?",
                (T0, ids["PROP"]),
            )
    ids["n"] = _ulid("Z", 7)
    ids["HEX"] = "a" * 64
    ids["ENTRY"] = migrated.execute("SELECT entry_hash FROM audit_events").fetchone()[0]
    ids["t"] = T0
    statement = re.sub(
        r"'\?'", "?", re.sub(r"\{(\w+)\}", "?", sql)
    )  # quoted '?' is not a parameter
    params = [ids[name] for name in re.findall(r"\{(\w+)\}", sql)]
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint failed"):
        with immediate(migrated):
            migrated.execute(statement, params)
    assert migrated.execute("PRAGMA foreign_key_check").fetchall() == []


def test_append_only_tables_refuse_update_and_delete(
    migrated: sqlite3.Connection,
) -> None:
    _minimal(migrated)
    for table in APPEND_ONLY:
        for sql in (f"UPDATE {table} SET rowid = rowid", f"DELETE FROM {table}"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                with immediate(migrated):
                    migrated.execute(sql)
    assert migrated.execute("PRAGMA foreign_key_check").fetchall() == []


def test_a_file_recorded_by_another_runner_is_skipped_not_replayed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The applied set is read again inside the file's own transaction."""
    import semantica.workbench.db.migrations as migrations

    _write(tmp_path, "001_init.sql", "CREATE TABLE a (x INTEGER);")
    conn = connect(tmp_path / "db.sqlite")
    real = migrations.applied_migrations
    calls = 0

    def another_runner_wins(conn_: sqlite3.Connection) -> list[tuple[str, str]]:
        nonlocal calls
        calls += 1
        recorded = real(conn_)
        if calls == 2:  # after our first read, before the file's transaction
            digest = sha256_hex((tmp_path / "001_init.sql").read_bytes())
            conn_.execute(
                "INSERT INTO schema_migrations VALUES (?,?,?)",
                ("001_init.sql", digest, T0),
            )
            return [("001_init.sql", digest)]
        return recorded

    monkeypatch.setattr(migrations, "applied_migrations", another_runner_wins)
    assert migrate(conn, tmp_path, now=NOW) == []
    assert [r[0] for r in conn.execute("SELECT filename FROM schema_migrations")] == [
        "001_init.sql"
    ]
    assert "a" not in _objects(
        conn, "table"
    ), "the file was not replayed over the other runner"


def test_step_sequences_start_at_one_and_are_integers(
    migrated: sqlite3.Connection,
) -> None:
    """``run_steps.seq`` and ``tool_calls.step_seq`` are checked on INSERT too:
    their foreign keys would mask a bad value on UPDATE."""
    ids = _minimal(migrated)
    for seq in (0, -1, 1.5, "abc", b"1"):
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    "INSERT INTO run_steps (id, run_id, seq, title, status)"
                    " VALUES (?, ?, ?, 's', 'completed')",
                    (_ulid("Z", 5), ids["RUN"], seq),
                )
    with immediate(migrated):  # a fresh step 2 makes step 2 a valid tool call target
        migrated.execute(
            "INSERT INTO run_steps (id, run_id, seq, title, status)"
            " VALUES (?, ?, 2, 's', 'completed')",
            (_ulid("Z", 6), ids["RUN"]),
        )
    for seq in (0, 1.5, "abc"):
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    "INSERT INTO tool_calls (id, run_id, step_seq, tool_name,"
                    " risk_level, policy_hash, args, status, duration_ms, created_at)"
                    " VALUES (?, ?, ?, 'run_generation', 'L1', 'p', '{}',"
                    " 'completed', 0, ?)",
                    (_ulid("Z", 7), ids["RUN"], seq, T0),
                )


def test_every_integer_column_rejects_non_numeric_text(
    migrated: sqlite3.Connection,
) -> None:
    """SQLite ranks text above numbers, so a bare ``col >= n`` would let 'abc' through.

    Every integer column is probed with text, a non-integer number and a blob
    on the minimal row. A column that is also part of a foreign key is
    rejected by that key instead of by its CHECK; either way the value must
    not get in.
    """
    _minimal(migrated)
    project = migrated.execute("SELECT id FROM projects").fetchone()[0]
    with immediate(migrated):
        migrated.execute(
            "INSERT INTO event_counters (project_id, last_seq) VALUES (?, 1)",
            (project,),
        )
        migrated.execute(
            "INSERT INTO event_log (project_id, seq, event_type, payload, created_at)"
            " VALUES (?, 1, 'a', '{}', ?)",
            (project, T0),
        )
        for trigger in _objects(migrated, "trigger"):  # probes go through UPDATE
            migrated.execute(f"DROP TRIGGER {trigger}")
    checked = 0
    for table in sorted(TABLES):
        info = list(migrated.execute(f"PRAGMA table_info({table})"))
        integers = [r["name"] for r in info if r["type"] == "INTEGER"]
        if (
            not integers
            or migrated.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
        ):
            continue
        for column in integers:
            for bad in ("'abc'", "1.5", "x'00'"):  # text, a non-integer number, a blob
                with pytest.raises(sqlite3.IntegrityError):
                    with immediate(migrated):
                        migrated.execute(
                            f"UPDATE {table} SET {column} = {bad} WHERE rowid ="
                            f" (SELECT MIN(rowid) FROM {table})"
                        )
                stored = migrated.execute(
                    f"SELECT typeof({column}) FROM {table} LIMIT 1"
                )
                assert stored.fetchone()[0] in ("integer", "null"), (table, column, bad)
            checked += 1
    assert checked == 38, checked


def _range_checks() -> list[tuple[str, str, str, str]]:
    """(table, column, a value below the minimum, the minimum) for every range CHECK.

    Covers the four spellings the schema uses: a required integer with a
    range, a nullable integer with a range, and a number in ``[0, 1]`` written
    inline or as a table-level constraint.
    """
    sql = (MIGRATIONS_DIR / INIT).read_text()
    found: set[tuple[str, str, str, str]] = set()
    integer_range = r"(?:>= (\d+)|BETWEEN (\d+) AND \d+)"
    for table in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S):
        name, body = table.group(1), table.group(2)
        patterns = (
            rf"CHECK \(typeof\((\w+)\) = 'integer' AND \1 {integer_range}\)",
            rf"CHECK \((\w+) IS NULL OR \(typeof\(\1\) = 'integer' AND \1"
            rf" {integer_range}\)\)",
        )
        for pattern in patterns:
            for col in re.finditer(pattern, body):
                low = col.group(2) or col.group(3)
                found.add((name, col.group(1), str(int(low) - 1), low))
        for col in re.finditer(
            r"CHECK \((\w+) IS NULL OR \(typeof\(\1\) IN \('integer', 'real'\)\s+"
            r"AND \1 >= 0\.0 AND \1 <= 1\.0\)\)",
            body,
        ):
            found.add((name, col.group(1), "-0.5", "0.5"))
        for col in re.finditer(
            r"(\w+)\s+(?:REAL|INTEGER) NOT NULL CHECK "
            r"\(typeof\(\1\) IN \('integer', 'real'\) AND \1 >= 0\.0 AND \1 <= 1\.0\)",
            body,
        ):
            found.add((name, col.group(1), "1.5", "0.5"))
    return sorted(found)


RANGES = _range_checks()


def test_every_pinned_range_is_enforced(migrated: sqlite3.Connection) -> None:
    """Each ``>= n`` / ``BETWEEN`` / unit-interval check rejects a value outside it."""
    assert len(RANGES) == 36, RANGES
    _minimal(migrated)
    project = migrated.execute("SELECT id FROM projects").fetchone()[0]
    with immediate(migrated):
        migrated.execute(
            "INSERT INTO event_counters (project_id, last_seq) VALUES (?, 1)",
            (project,),
        )
        migrated.execute(
            "INSERT INTO event_log (project_id, seq, event_type, payload, created_at)"
            " VALUES (?, 1, 'a', '{}', ?)",
            (project, T0),
        )
        for trigger in _objects(migrated, "trigger"):
            migrated.execute(f"DROP TRIGGER {trigger}")
    for table, column, below, low in RANGES:
        with pytest.raises(sqlite3.IntegrityError):  # CHECK, or a key guarding it
            with immediate(migrated):
                migrated.execute(
                    f"UPDATE {table} SET {column} = {below} WHERE rowid ="
                    f" (SELECT MIN(rowid) FROM {table})"
                )


def _real_columns() -> list[tuple[str, str]]:
    """(table, column) of every REAL column that carries a typeof guard."""
    sql = (MIGRATIONS_DIR / INIT).read_text()
    return [
        (table.group(1), col.group(1))
        for table in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S)
        for col in re.finditer(r"(\w+)\s+REAL(?: NOT NULL)? CHECK \(", table.group(2))
    ] + [
        (table.group(1), col.group(1))  # table-level checks, as in term_maps
        for table in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S)
        for col in re.finditer(
            r"CHECK \((\w+) IS NULL OR \(typeof\(\1\) IN \('integer', 'real'\)",
            table.group(2),
        )
    ]


def _identifier_columns() -> list[tuple[str, str]]:
    """(table, column) of every column pinned to a 26-character TEXT identifier."""
    sql = (MIGRATIONS_DIR / INIT).read_text()
    return [
        (table.group(1), col.group(1))
        for table in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S)
        for col in re.finditer(
            r"(\w+)\s+TEXT[^,\n]*CHECK \(typeof\(\1\) = 'text'", table.group(2)
        )
    ] + [  # nullable pointer columns guarded the same way
        (table.group(1), col.group(1))
        for table in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S)
        for col in re.finditer(
            r"(\w+)\s+TEXT CHECK \(\1 IS NULL OR \(typeof\(\1\) = 'text'",
            table.group(2),
        )
    ]


def test_real_valued_columns_reject_non_numbers(migrated: sqlite3.Connection) -> None:
    ids = _minimal(migrated)
    reals = sorted(set(_real_columns()))
    assert len(reals) == 6, reals
    with immediate(migrated):
        for trigger in _objects(migrated, "trigger"):
            migrated.execute(f"DROP TRIGGER {trigger}")
    for table, column in reals:
        for bad in ("'abc'", "x'00'", "9e999"):
            with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
                with immediate(migrated):
                    migrated.execute(
                        f"UPDATE {table} SET {column} = {bad} WHERE rowid ="
                        f" (SELECT MIN(rowid) FROM {table})"
                    )
    with immediate(migrated):  # ints are fine probabilities
        migrated.execute(
            "INSERT INTO judgments (id, project_id, purpose, state_ref, question,"
            " probability, confidence, probabilities, latency_ms, model, answer,"
            " created_at)"
            " VALUES (?, ?, 'triage', 's', '{}', 1, 0, '{}', 1, 'm', '{}', ?)",
            (_ulid("Z", 9), ids["PROJ"], T0),
        )


def test_identifiers_must_be_text_of_length_26(migrated: sqlite3.Connection) -> None:
    """A 26-byte BLOB has length 26 but is not an identifier; a 25-character
    text is text but not an identifier either."""
    columns = sorted(set(_identifier_columns()))
    assert len(columns) == 35, columns
    _minimal(migrated)
    project = migrated.execute("SELECT id FROM projects").fetchone()[0]
    with immediate(migrated):  # event_log holds one of the guarded columns
        migrated.execute(
            "INSERT INTO event_counters (project_id, last_seq) VALUES (?, 1)",
            (project,),
        )
        migrated.execute(
            "INSERT INTO event_log (project_id, seq, event_type, payload, created_at)"
            " VALUES (?, 1, 'a', '{}', ?)",
            (project, T0),
        )
    bad_values = (
        b"x'" + b"\x00" * 26 + b"'",
        "01TOOSHORT" + "0" * 15,  # 25 characters
    )  # blob, 25 chars
    for table, column in columns:
        info = list(migrated.execute(f"PRAGMA table_info({table})"))
        row = dict(migrated.execute(f"SELECT * FROM {table} LIMIT 1").fetchone())
        cols = [r["name"] for r in info]
        for bad in bad_values:
            values = dict(row)
            values[column] = bad
            for key in (r["name"] for r in info if r["pk"]):  # keep the keys distinct
                if (
                    isinstance(values[key], str)
                    and len(values[key]) == 26
                    and key != column
                ):
                    values[key] = _ulid("Y", 4)
            with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
                with immediate(migrated):
                    migrated.execute(
                        f"INSERT INTO {table} ({', '.join(cols)})"
                        f" VALUES ({', '.join('?' * len(cols))})",
                        tuple(values[c] for c in cols),
                    )


def _enum_and_boolean_checks() -> list[tuple[str, str, str]]:
    """(table, column, a value outside the list) for every ``col IN (...)`` check."""
    sql = (MIGRATIONS_DIR / INIT).read_text()
    found = []
    for table in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S):
        for col in re.finditer(
            r"CHECK \((?:(\w+) IS NULL OR )?[\"']?(\w+)[\"']? IN \(([^)]*)\)\)",
            table.group(2),
        ):
            allowed = [v.strip() for v in col.group(3).split(",")]
            if allowed[0].isdigit():  # an integer list: the first gap after it
                bad = str(max(int(v) for v in allowed) + 1)
            else:
                bad = "'__nope__'"
            found.append((table.group(1), col.group(2), bad))
    return sorted(set(found))


def test_every_enum_and_boolean_check_is_enforced(migrated: sqlite3.Connection) -> None:
    probes = _enum_and_boolean_checks()
    assert (
        len(probes) == 42
    ), probes  # every IN check in the schema, quoted names included
    _minimal(migrated)
    project = migrated.execute("SELECT id FROM projects").fetchone()[0]
    with immediate(migrated):
        migrated.execute(
            "INSERT INTO event_counters (project_id, last_seq) VALUES (?, 1)",
            (project,),
        )
        for trigger in _objects(migrated, "trigger"):
            migrated.execute(f"DROP TRIGGER {trigger}")
    for table, column, bad in probes:
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    f"UPDATE {table} SET {column} = {bad} WHERE rowid ="
                    f" (SELECT MIN(rowid) FROM {table})"
                )


def test_cross_column_and_format_checks(migrated: sqlite3.Connection) -> None:
    ids = _minimal(migrated)
    with pytest.raises(
        sqlite3.IntegrityError, match="modeled_triples <= source_triples"
    ):
        with immediate(migrated):
            migrated.execute(
                "UPDATE import_censuses SET modeled_triples = source_triples + 1"
                " WHERE snapshot_id = ?",
                (ids["SNAP"],),
            )
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        with immediate(migrated):
            migrated.execute(
                "INSERT INTO budgets (project_id, period, limit_amount, currency,"
                " updated_by,"
                " updated_at) VALUES (?, '2026-1', NULL, 'CNY', ?, ?)",
                (ids["PROJ"], ids["IDENT"], T0),
            )
    for bad_uri in (
        "https://example.org/x/#/",  # only CHECK (instr(base_uri, '#') = 0) fails
        "httpx://example.org/x/",  # only the http://|https:// GLOB fails
        "https://example.org/x#",  # both checks fail
        "https://example.org/x",  # the GLOB fails (no trailing slash)
        "ftp://example.org/x/",  # the GLOB fails (neither scheme)
    ):
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    "UPDATE projects SET base_uri = ? WHERE id = ?",
                    (bad_uri, ids["PROJ"]),
                )
    for good_uri in ("https://example.org/x/", "http://example.org/x/"):
        with immediate(migrated):
            migrated.execute(
                "UPDATE projects SET base_uri = ? WHERE id = ?", (good_uri, ids["PROJ"])
            )


def test_every_json_column_rejects_text_that_is_not_json(
    migrated: sqlite3.Connection,
) -> None:
    sql = (MIGRATIONS_DIR / INIT).read_text()
    probes = [
        (table.group(1), col.group(1))
        for table in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S)
        for col in re.finditer(
            r"CHECK \((?:\w+ IS NULL OR )?json_valid\((\w+)\)\)", table.group(2)
        )
    ]
    assert len(probes) == 42, probes
    _minimal(migrated)
    project = migrated.execute("SELECT id FROM projects").fetchone()[0]
    with immediate(migrated):
        migrated.execute(
            "INSERT INTO event_counters (project_id, last_seq) VALUES (?, 1)",
            (project,),
        )
        migrated.execute(
            "INSERT INTO event_log (project_id, seq, event_type, payload, created_at)"
            " VALUES (?, 1, 'a', '{}', ?)",
            (project, T0),
        )
        for trigger in _objects(migrated, "trigger"):
            migrated.execute(f"DROP TRIGGER {trigger}")
    for table, column in probes:
        with pytest.raises(sqlite3.IntegrityError, match="json_valid"):
            with immediate(migrated):
                migrated.execute(
                    f"UPDATE {table} SET {column} = 'not json' WHERE rowid ="
                    f" (SELECT MIN(rowid) FROM {table})"
                )


def test_cross_column_rules(migrated: sqlite3.Connection) -> None:
    ids = _minimal(migrated)
    with immediate(
        migrated
    ):  # judgments is append-only: the probe goes past its triggers
        for trigger in _objects(migrated, "trigger"):
            migrated.execute(f"DROP TRIGGER {trigger}")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        with immediate(migrated):  # a run-scoped thread needs a run
            migrated.execute(
                "UPDATE threads SET run_id = NULL, page_key = NULL WHERE id = ?",
                (ids["THRD"],),
            )
    with immediate(migrated):  # a page-scoped thread needs a page
        migrated.execute(
            "UPDATE threads SET scope = 'page', run_id = NULL, page_key = 'classes'"
            " WHERE id = ?",
            (ids["THRD"],),
        )
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        with immediate(
            migrated
        ):  # applied judgments must record threshold and eval set
            migrated.execute(
                "UPDATE judgments SET applied = 1, threshold_used = NULL WHERE id = ?",
                (ids["JUDG"],),
            )


def test_the_migration_record_needs_a_filename(tmp_path: Path) -> None:
    _write(tmp_path, "001_init.sql", "CREATE TABLE a (x INTEGER);")
    conn = connect(tmp_path / "db.sqlite")
    migrate(conn, tmp_path, now=NOW)
    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL"):
        with immediate(conn):
            conn.execute(
                "INSERT INTO schema_migrations (filename, sha256, applied_at)"
                " VALUES (NULL, 'x', ?)",
                (T0,),
            )


def test_proposals_of_kind_action_need_an_action_and_judgments_need_both_markers(
    migrated: sqlite3.Connection,
) -> None:
    ids = _minimal(migrated)
    with immediate(migrated):
        for trigger in _objects(migrated, "trigger"):
            migrated.execute(f"DROP TRIGGER {trigger}")
    with pytest.raises(
        sqlite3.IntegrityError, match="kind != 'action' OR action IS NOT NULL"
    ):
        with immediate(migrated):
            migrated.execute(
                "UPDATE proposals SET kind = 'action', action = NULL WHERE id = ?",
                (ids["PROP"],),
            )
    for keep in (
        "threshold_used = NULL, eval_set_version = 'v'",
        "threshold_used = 0.8, eval_set_version = NULL",
    ):
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            with immediate(migrated):
                migrated.execute(
                    f"UPDATE judgments SET applied = 1, {keep} WHERE id = ?",
                    (ids["JUDG"],),
                )
