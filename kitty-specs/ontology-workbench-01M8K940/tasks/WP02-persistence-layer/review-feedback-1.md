# WP02 (persistence layer) — independent review, round 1

- Reviewed: lane `kitty/mission-ontology-workbench-01M8K940-lane-b`, commit `e1192512` on top of `d14e2311` (WP01).
- Method: every claim below was reproduced by the reviewer (suite, linters, 154 mutations, 19 defect probes). Nothing was taken from the Activity Log without re-running. Python 3.13.3, SQLite 3.47.1, toolchain `/Users/luofisher/ToolsChain/semantica-cn/.venv/bin/python`.
- Integrity: lane and feature worktree untouched — `git status` empty in both before and after; the 38 files under `semantica/workbench/` and `tests/workbench/` are byte-identical to the first snapshot taken. Mutations and probes ran on the scratch copy `/tmp/sk-review-wp02` (left in place, sources identical to the lane, harness `_sk_mutate.py` and logs `_sk_results_*.log|.json` inside). The first suite run in the lane refreshed ignored `__pycache__` files; every later run used `PYTHONDONTWRITEBYTECODE=1`. Auxiliary temporary files created by the probes (107 `skp*` directories in the system temp dir, a second pristine copy, lint caches) were removed; other `sk-*` entries in `/tmp` belong to other sessions and were not touched.

## 1. Verdict

**FAIL** — one blocking schema defect (B1) and one blocking test gap by the brief's own rule (B2).

The package is otherwise in good shape: 184 tests green, linters clean, every mutation the brief mandates turns red, the restart tests are real child processes killed with SIGKILL, repositories keep the transaction discipline, scope and C-004 are clean. Both blocking items are about primary keys and are cheap to fix now and expensive later, because `001_init.sql` becomes uneditable the moment this package is accepted (T007 step 4, `MigrationChanged`).

## 2. Blocking findings

### B1. `001_init.sql`: every TEXT primary key column accepts NULL (27 of 34 tables)

- Where: `/Users/luofisher/ToolsChain/semantica-cn/.worktrees/ontology-workbench-01M8K940-lane-b/semantica/workbench/db/migrations/001_init.sql`, lines 30, 38, 57, 91, 109, 118, 129, 139, 173, 190, 204, 232, 246, 271, 291, 306, 321, 337, 398, 410, 421, 432, 445, 453, 462, 474, 487 — every `… TEXT PRIMARY KEY …` column (`identities.id` … `view_states.id`, `import_censuses.snapshot_id`, `modeling_governance.project_id`, `event_counters.project_id`).
- What is wrong: in a SQLite rowid table a non-INTEGER `PRIMARY KEY` column does not imply NOT NULL (documented SQLite quirk), and `CHECK (length(id) = 26)` does not help because a CHECK whose expression evaluates to NULL passes. `data-model.md` declares `id | ULID | 主键` for every entity and T008 step 3 says 主键…是 26 字符的 ULID `TEXT`. So a row whose key is NULL can be stored in 27 tables, and more than one such row per table (NULLs are distinct to the unique index). The repository layer then hands them out as real rows.
- Reproduced (scratch copy, `PYTHONPATH=/tmp/sk-review-wp02`):

  ```python
  conn = connect(":memory:"); migrate(conn, MIGRATIONS_DIR, now=lambda: datetime.now(timezone.utc))
  tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='schema_migrations'")]
  print(sum(1 for t in tables for r in conn.execute(f"PRAGMA table_info({t})") if r["pk"] and not r["notnull"]))
  with immediate(conn):
      conn.execute("INSERT INTO identities (id, display_name, api_key_hash, roles) VALUES (NULL,'null id','h','[]')")
  print(conn.execute("SELECT COUNT(*) FROM identities WHERE id IS NULL").fetchone()[0])
  ```

  Output: `27`, then `1`. In a real workspace, two `INSERT INTO projects (id, …) VALUES (NULL, …)` also succeed and `ProjectRepository(conn).list()` returns `[(None, 'null id'), (None, 'second null id'), ('01PROJECT00000000000000000', 'p')]`; `PRAGMA foreign_key_check` stays empty. The existing "bad ULID length" case in `test_json_enum_and_boolean_columns_reject_bad_values` uses `'01C'`, never NULL.
- Why blocking: `001_init.sql` must not be edited after this package (T007 step 4; Risks: "不回头改 `001`"). SQLite cannot add NOT NULL to an existing column, so fixing this later means a migration that rebuilds 27 tables together with their indexes and foreign keys. This review is the last cheap moment.
- Expected fix: add `NOT NULL` to the 27 primary-key columns in `001_init.sql` before it is frozen, and pin it with a test over every table (see the sketch under B2).

### B2. 17 single-column PRIMARY KEY constraints are not pinned by any test (mutation survivors)

- Where: `tests/workbench/test_migrations.py::test_each_uniqueness_rule_rejects_its_duplicate` (lines 549–714) has 21 cases: the constraints named in T008 step 4 plus `messages (thread_id, seq)`, `view_states (project_id, view_key)`, `audit_events.entry_hash`, the `term_maps` and `event_log` keys and the two `term_maps` identifier indexes. No test inserts a duplicate key into the other tables.
- Reproduced: removing `PRIMARY KEY` from the column definition (one table at a time) leaves the whole WP02 suite green (`89 passed`) for: `sources.id`, `import_censuses.snapshot_id`, `decisions.id`, `published_versions.id`, `execution_grants.id`, `plans.id`, `run_steps.id`, `tool_calls.id`, `messages.id`, `export_bundles.id`, `capability_questions.id`, `requirements.id`, `alignments.id`, `run_feedback.id`, `adjudications.id`, `view_states.id`, `audit_events.seq`. The other 11 single-column keys go red only as a side effect (they are targets of foreign keys, or the UPSERT needs the key), not because a test asserts that a duplicate key fails. Command: `python /tmp/sk-review-wp02/_sk_mutate.py S` (group `S-PK-*` in `_sk_results_S.log`).
- Why blocking: the brief lists "remove one inline UNIQUE/PRIMARY KEY constraint … each must make the corresponding test fail" and "a mutation that leaves the suite green is a BLOCKING finding". If the coordinator meant only the step-4 constraints, downgrade this item to medium — the test to add is the one B1 needs anyway. The schema itself is correct today (all 34 tables have their primary key; verified via `PRAGMA table_info`).
- Expected fix: one data-driven test with two halves, both validated by the reviewer against the current schema. Note that `_minimal()` inserts no row into `event_counters` and `event_log`, so add one first. The declarative half is what pins the primary key itself: on 8 tables (`execution_grants`, `messages`, `published_versions`, `run_steps`, `snapshots`, `term_maps`, `threads`, `view_states`) a fully duplicated row trips another unique index before the key, so a duplicate-row test alone cannot tell the key from the other constraints.

  ```python
  #: table -> its key columns, transcribed from data-model.md
  KEYS = {
      "identities": ("id",), "projects": ("id",), "sources": ("id",),
      "term_maps": ("project_id", "kind", "source_name"), "snapshots": ("id",),
      "import_censuses": ("snapshot_id",), "quality_reports": ("id",), "diffs": ("id",),
      "proposals": ("id",), "decisions": ("id",), "published_versions": ("id",),
      "execution_grants": ("id",), "evidence_versions": ("proposal_id", "version"),
      "plans": ("id",), "runs": ("id",), "run_steps": ("id",), "tool_calls": ("id",),
      "threads": ("id",), "messages": ("id",), "event_counters": ("project_id",),
      "event_log": ("project_id", "seq"), "export_bundles": ("id",),
      "audit_events": ("seq",), "usage": ("run_id", "step_seq", "attempt"),
      "budgets": ("project_id", "period"),
      "delegation_grants": ("project_id", "action_class", "initiator_id"),
      "judgments": ("id",), "view_states": ("id",), "capability_questions": ("id",),
      "requirements": ("id",), "alignments": ("id",), "modeling_governance": ("project_id",),
      "run_feedback": ("id",), "adjudications": ("id",),
  }


  def test_every_primary_key_is_declared_not_null_and_enforced(migrated: sqlite3.Connection) -> None:
      _minimal(migrated)
      project = migrated.execute("SELECT id FROM projects").fetchone()[0]
      with immediate(migrated):  # the two tables _minimal() leaves empty
          migrated.execute("INSERT INTO event_counters (project_id, last_seq) VALUES (?, 1)", (project,))
          migrated.execute(
              "INSERT INTO event_log (project_id, seq, event_type, payload, created_at) VALUES (?, 1, 'a', '{}', ?)",
              (project, T0),
          )
      assert set(KEYS) == TABLES
      for table, key in KEYS.items():
          info = list(migrated.execute(f"PRAGMA table_info({table})"))
          assert tuple(r["name"] for r in info if r["pk"]) == key, table
          for column in (r for r in info if r["pk"]):
              # INTEGER PRIMARY KEY is the rowid alias and never stores NULL; every other key is declared NOT NULL
              assert column["notnull"] or column["type"] == "INTEGER", (table, column["name"])
          cols = [r["name"] for r in info]
          row = dict(migrated.execute(f"SELECT * FROM {table} LIMIT 1").fetchone())
          with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint failed"):
              with immediate(migrated):
                  migrated.execute(
                      f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                      tuple(row[c] for c in cols),
                  )
  ```

  Against the current schema the `notnull` assertion fails (15 of 43 key columns declared NOT NULL) and everything else passes; after the B1 fix the test passes, and removing any of the 28 single-column or 6 table-level primary keys turns it red.

## 3. Non-blocking findings

Ordered by severity. Probe scripts are trimmed in section 5 under the quoted P-numbers.

### N1 (medium) — `SnapshotRepository.insert_if_absent` silently swallows CHECK and NOT NULL violations

- `semantica/workbench/repositories/snapshots.py:49` uses `INSERT OR IGNORE`. `OR IGNORE` skips not only the unique index but also CHECK and NOT NULL violations, after which line 67 returns the caller's object although nothing was stored. This contradicts the design statement "数据库层的约束会让违规写入直接失败" (T010 Notes) and lets a pointer be set to a row that does not exist.
- Reproduced (P2): `content_hash="abc"` (CHECK length = 64), `kernel_version=None` and `created_at=None` (NOT NULL) each returned the input snapshot with no exception; `snapshots.get(s.id)` is `None`; `snapshots` has 0 rows. Afterwards `set_draft_head(PID, <that id>)` succeeds and `get(PID).draft_head_snapshot_id` points at nothing. Mutation M39 (`INSERT OR IGNORE` → `INSERT`) survives with `89 passed`, so no test covers it.
- Fix: use a plain `INSERT` — the lookup on lines 45–47 already runs inside the immediate transaction, and the unique index is the backstop — or catch `sqlite3.IntegrityError` only for `(project_id, content_hash)`. Add a case asserting an invalid snapshot raises `IntegrityError`.

### N2 (medium) — the write guard and `_require_tx` are narrower than the guarantee they are credited with

- `semantica/workbench/db/connection.py:46-70` and `repositories/base.py:46-48`. T006 step 4 is implemented to the letter (four prefixes on `execute`/`executemany`, `executescript` refused), but success criterion 4 ("写语句不在「开始立即事务」内就被连接拒绝") only holds on that path.
- Reproduced (P1, valid statement, no transaction open): `conn.cursor().execute(INSERT)` → not refused, 1 row written; `conn.executemany("-- c\n" + INSERT, …)` → not refused, 1 row written; `conn.execute("WITH x AS (SELECT 1) " + DELETE)` → not refused, 2 rows deleted; a leading `--` or `/* */` comment before INSERT/UPDATE lets the statement reach SQLite (it then failed only on the duplicate id from the previous line); `DROP TABLE`, `DROP TRIGGER audit_events_reject_update`, `PRAGMA journal_mode=DELETE` and `PRAGMA foreign_keys=OFF` all run outside any transaction. In the repositories, `BEGIN DEFERRED`, a plain `BEGIN` and even a bare `SAVEPOINT` satisfy `_require_tx` (`update_fields`, `insert_if_absent` accepted).
- Fix (hardening, cheap now): a guarded `Cursor` subclass via `cursor_factory`; strip leading comments before the prefix test and treat `WITH … INSERT/UPDATE/DELETE/REPLACE` and DDL as writes (or allow-list read-only statements); have `immediate()` tag the connection so `_require_tx` can tell an immediate transaction from a deferred one or a savepoint.

### N3 (medium) — the audit hash chain covers all fields, but tests pin only `detail`

- `tests/workbench/test_persistence.py:505-537` tampers with `outcome = 'allowed', detail = '{}'`, yet every appended row already has `outcome="allowed"` (line 517), so only `detail` actually changes. Mutating `compute_entry_hash` to exclude any one of `seq, project_id, actor_id, assurance, action, object_type, object_id, outcome, evidence_hash, policy_hash, prev_hash, created_at` leaves the suite green (12 of 13 survive; only excluding `detail` goes red). `_sk_results_A.json`.
- The implementation is right: tampering each of the 13 columns behind the triggers is reported as "entry_hash does not match the row" (P14), non-ASCII detail, NULL fields, floats and the first row (`prev_hash == ""`) all verify.
- Fix: parametrize the tamper test over every column and expect the hash break at that `seq`.

### N4 (medium) — "numbers come from the counter, not from the retained rows" is not what the test proves

- `tests/workbench/test_persistence.py:594-645` prunes `up_to_seq=13` of 16, so rows 14–16 remain and `MAX(seq) + 1` equals the counter. Replacing the counter read in `EventLogRepository.append` (`event_log.py:50-55`) with `SELECT COALESCE(MAX(seq), 0) + 1 FROM event_log` survives with `89 passed` (M14). I-15 is precisely "不从保留窗口内的最大编号推导".
- Fix: prune all retained rows (for example `up_to_seq=events.latest_seq(PID)`) and assert the next number is still 17.

### N5 (medium-low) — `ProjectRepository.update_fields` can never update `updated_at`

- `semantica/workbench/repositories/projects.py:12-23, 103-119`: `updated_at` is not in `EDITABLE` and the method does not set it. After `update_fields(PID, name=…, description=…)` the row's `updated_at` still equals `created_at` (P3); passing `updated_at=` raises `ValueError: not editable via update_fields: ['name', 'updated_at']`. `test_project_round_trip_and_editable_fields` (lines 270–272, "nothing else changed") pins this. `set_draft_head`/`set_published_head` do take a `now`.
- Fix: add a `now: str` parameter (or make `updated_at` the one non-pointer exception) and adjust the test.

### N6 (low-medium) — concurrent open is not safe the way the T007 note says

- `semantica/workbench/db/migrations.py:116-138` reads the applied set outside the transaction and never re-checks it inside `immediate()`. The note "第二个进程在 `immediate()` 上等待，随后看到第一个进程已写入的记录" does not hold.
- Reproduced: (P11b, deterministic with a barrier after the applied read) two callers on a warm database with one pending file: `caller 0: ERR OperationalError: table review_probe already exists`, `caller 1: OK ['002_reviewprobe.sql']`. (P11) two processes opening the same fresh workspace at the same instant: in 10 trials one process failed in 9 (`database is locked`); with the failing frame identified, 19 of 40 process runs failed at `connection.py:86 conn.execute("PRAGMA journal_mode=WAL")` — before `migrate()` is reached. The failure is fail-closed (no partial state), and `open_workspace`'s docstring already states the one-process premise.
- Fix: re-read `applied_migrations(conn)` inside the `with immediate(conn)` block and skip files already recorded; correct the note, or document that the premise covers the first open too.

### N7 (low) — `clear_tmp` turns a stray FIFO or socket into "workspace cannot be opened"

- `semantica/workbench/db/connection.py:143-154`: anything that is neither a file nor a symlink goes to `shutil.rmtree`, which raises for non-directories. Reproduced (P8): FIFO → `NotADirectoryError`, Unix socket → `OSError: [Errno 102] Operation not supported on socket`; `open_workspace` on a workspace with a socket in `tmp/` fails at startup with that error. Files, symlinks (to files and to directories) and sub-directories are handled correctly, and the symlink targets are left intact. If `tmp/` itself is a symlink to another directory, `open_workspace` empties that directory.
- Fix: `if entry.is_dir(follow_symlinks=False): rmtree(entry) else: entry.unlink()`; refuse or skip a symlinked `tmp/`.

### N8 (low) — `put_bytes` leaks its temporary file on the concurrent-hit path

- `semantica/workbench/artifacts.py:102-104`: the second `target.exists()` branch returns inside the `try`, so the `except` cleanup never runs and the `.tmp` file stays. Reproduced (P9, object created during the file `fsync`): `put_bytes` returned the digest, `tmp/` still held `01M8M90CJ5P6D361RFS0S2P450.tmp`. Harmless under the single-process premise (the next `open_workspace` clears it).
- Fix: `try/finally` that unlinks `tmp` when it still exists.

### N9 (low) — restart tests: three gaps against T011 step 3

- `tests/workbench/test_restart.py:127` waits for the substring `REACHED` only; the marker's point name is not compared. `artifact.renamed` and `row.before_commit` share identical expectations `(True, False, False)` (lines 157–163), so only the marker distinguishes them.
- `store.verify(digest)` runs only when `row_present` (lines 189–192); the orphan object of the two intermediate cases is never re-hashed.
- The child commits identity and project but no marker snapshot plus `draft_head` before the injection point, so "快照行与指针逐行仍在" is exercised only for the crashing unit itself. N and M are 5 and 6, not "几十".
- Fix: assert the marker equals `REACHED {point}`; `verify` whenever the object is present; commit one snapshot and move `draft_head` before the injection.

### N10 (low) — untested behaviours that matter (surviving mutations)

- `get_connection` never closing the request connection survives (M34). The behaviour is correct — 3 requests closed 3 connections, and the connection is closed when the handler raises inside `BEGIN IMMEDIATE` (P19) — but nothing asserts it.
- Removing the file `fsync` before the rename (M23) or the directory `fsync` after it (M24) survives. Expected, since durability cannot be observed in a process-crash test; a spy on `os.fsync` would at least pin that the calls happen and in which order.
- The six non-unique indexes (`snapshots_parent`, `proposals_project`, `runs_project_status`, `alignments_label`, `event_log_created`, `event_log_stream`) are not asserted (performance only; acceptable).

### N11 (low) — API shape of `ArtifactStore.verify` / `ref`

- `artifacts.py:123-134`: `verify()` is annotated `-> bool` but raises `ArtifactCorrupted` on mismatch and `FileNotFoundError` for a missing object (P9); it never returns `False`. T009 step 3 specifies `verify(hash) -> bool`. `ref()` (lines 42–44) does not validate its argument. Document or return `False` for a missing object.

### N12 (low) — ULIDs are not monotonic when the clock steps backwards

- `semantica/workbench/db/ids.py:42-53`: on `ms <= _last_ms` the random part is incremented but the timestamp part still uses the earlier `ms`. Reproduced (P4, `time.time_ns` patched 5 s backwards between calls): generation order `01MCC5RM00, 01MCC5RM00, 01MCC5RKZV, 01MCC5RKZV, 01MCC5RM00`; `ids == sorted(ids)` is `False`. Same-millisecond monotonicity (the stated requirement) holds, as do uniqueness under 8 threads × 5000 (40000 unique) and each thread's own ordering (P16).
- Fix: encode `max(_last_ms, ms)` as the timestamp part.

### N13 (low) — process and scope notes (nothing to undo)

- `semantica/workbench/app.py:353-369`: +13 lines (helper `_current_workspace` plus one line in the lifespan) against the allowance "不超过 5 行". The wiring itself is the right call (hooks only receive settings) and is recorded in the Activity Log; the overage is not.
- `tests/workbench/test_app_skeleton.py` is not in `owned_files`; the change (fake module answers `current_workspace`, test asserts `app.state.workbench`) is required by the new contract and is recorded.
- `view_states` follows `data-model.md` Entity 31 (`view_key`, `previous_state`, `applied_by`, `applied_by_ai`, `UNIQUE (project_id, view_key)`) rather than the prompt's FR-114 minimal column list. Entity 31 is the newer authority, so this is correct, but the header does not carry the "待 WP24 用自己的迁移补列" note and the Activity Log does not mention the choice. The `tmp/` directory-name decision is likewise not explicitly logged (T006 Notes ask for it).
- `tests/workbench/test_persistence.py`: no test name contains "repository", so the T010 command `-k "repository or audit or counter"` selects 5 tests and skips every round-trip test; the T006 command `-k "connection or transaction or ulid"` skips `test_connect_enables_wal_and_foreign_keys` and the concurrency test. The full-file runs cover them.

### N14 (low) — SQLite typing left looser than the data model (only fixable now without table rebuilds)

- Range checks of the form `col >= n` accept non-numeric text because SQLite ranks TEXT above numbers: `projects.default_min_occurrences = 'abc'` is accepted and stored as text (P-C8), while `BETWEEN` and `IN (0, 1)` checks reject it. Optional hardening: `CHECK (typeof(col) = 'integer' AND col >= n)`.
- Constraints in `data-model.md` that are absent from SQL, most of them deliberately service-level: `term_maps.identifier` format `[A-Za-z_][A-Za-z0-9_]*`; `sources.location` rules (WP08); hex form of `content_hash`/`fingerprint`/`entry_hash` (length only); `run_steps.seq >= 0` where the model says "从 1 递增"; `delegation_grants.per_run_cap >= 1` is stricter than the model (confirm that "0" is never meant to mean "never auto-execute"); pointer and reference columns without a foreign key (`projects.draft_head_snapshot_id`, `projects.published_head_version_id`, `runs.proposal_id`, `run_steps.proposal_id`, `messages.run_id`, `plans.approved_by`, `threads.active_input_id`) — N1 shows the resulting dangling pointer.
- `IdentityRepository.find_by_key_hash` (`identities.py:51-57`) is an exact-match lookup; with per-identity salts it can never match, so WP03 must verify per row. Not a WP02 defect; flagged so WP03 does not build on it.

### N15 (low) — small lifecycle points

- `close_workspace` only forgets the registry entry; `app.state.workbench` stays set after shutdown, so a request that reaches the same app object afterwards still opens a connection (P19). Irrelevant for a real process exit, visible with `TestClient`.
- A joined `write_tx` has no savepoint: a failure that the caller catches inside a joined block leaves that block's writes in the outer transaction (P-Tx 3). This is the specified "加入" semantics; a docstring note would prevent misuse.
- `open_workspace` called a second time on the same root clears `tmp/` and deletes any in-flight temporary file (P18) — by the documented premise.

## 4. Verification checklist

### 4.1 Per-task 验证 items

| Task | Item | Status | Evidence |
|------|------|--------|----------|
| T006 | `pytest tests/workbench/test_persistence.py -q -k "connection or transaction or ulid"` passes | reproduced | `6 passed, 14 deselected` |
| T006 | `BEGIN IMMEDIATE` → `BEGIN DEFERRED` turns the concurrent read-modify-write case red | reproduced | RED: `test_persistence.py::test_concurrent_read_modify_write_loses_no_update` |
| T006 | write guard removed → "事务外写语句被拒" red | reproduced | RED for `execute`, `executemany` and `executescript` separately: `::test_writes_outside_a_transaction_are_refused_but_reads_pass` |
| T007 | `pytest tests/workbench/test_migrations.py -q` passes | reproduced | `34 passed` |
| T007 | hash re-check removed → `MigrationChanged` case red | reproduced | RED: `::test_changing_an_applied_file_is_a_migration_changed_error` |
| T007 | per-statement autocommit → "no half schema" red | reproduced | RED: `::test_a_failing_migration_leaves_neither_half_a_schema_nor_a_record` |
| T008 | `pytest tests/workbench/test_migrations.py -q -k "schema or unique or trigger"` passes | reproduced | `24 passed, 10 deselected` |
| T008 | remove any unique constraint or trigger → red | reproduced | 8/8 triggers, 7/7 unique indexes, 14/14 inline UNIQUE/PRIMARY KEY constraints with a case: all RED |
| T008 | drop a table → table-set assertion red | reproduced | 34/34 tables RED |
| T009 | `pytest tests/workbench/test_artifacts.py -q` passes | reproduced | `26 passed` |
| T009 | `os.replace` → direct write → "no temp file under artifacts/" red | reproduced | RED: `test_artifacts.py::test_object_is_complete_from_the_moment_it_exists` |
| T009 | hit check removed → corrupted-object case red | reproduced | RED: `::test_corrupted_object_is_an_error_not_a_silent_reuse` |
| T010 | `pytest tests/workbench/test_persistence.py -q -k "repository or audit or counter"` passes | reproduced | `5 passed, 15 deselected` (see N13 on what it selects) |
| T010 | drop trigger, edit a row → `verify()` reports its `seq` | reproduced | `::test_verify_reports_a_row_edited_behind_the_triggers` passes; M07a/M07b RED |
| T010 | `prune` resets counter → red | reproduced | RED: `::test_event_numbers_come_from_a_counter_that_prune_never_touches` |
| T011 | `pytest tests/workbench/test_restart.py -q` passes | reproduced | `9 passed`; 15 repeated runs and 4 parallel runs under CPU load all clean |
| T011 | `put_bytes` direct write → `[artifact.temp_written]` red | reproduced, with a nuance | RED, but at `wait_for_line`: `AssertionError: child never printed 'REACHED'` (the injection point is the patched `os.replace`, which is no longer called). The "no partial object" assertion itself is pinned by the artifacts test above. |
| T011 | `immediate()` auto-commit → `[row.before_commit]` "行不存在" red | reproduced, with a nuance | Only when the connection guard and `_require_tx` are neutralised as well; otherwise the child dies at its first write and all 9 cases fail for the wrong reason. With all three neutralised exactly the three `before_commit` cases fail; `row.before_commit` at `test_restart.py:183`: `assert ['d9b6…96'] == []`. |

### 4.2 Definition of Done

| Item | Status | Evidence |
|------|--------|----------|
| Six 验证 sets hold, commands and outputs logged | reproduced (see 4.1) | Activity Log summarises rather than shows raw output; every claim re-run here |
| Four WP02 test files green | reproduced | `89 passed` |
| `pytest tests/workbench/guard -q`, `pytest tests/test_python_support_policy.py -q` pass; nothing outside the owned list changed except recorded allowances | reproduced | `11 passed`, `14 passed`; only `app.py` (recorded) and `tests/workbench/test_app_skeleton.py` (recorded, N13) outside `owned_files` |
| `001_init.sql` builds Entity 1–30 in one go; table set asserted | reproduced, with B1 | 34 tables asserted exactly; 348 columns, 0 mismatches against `data-model.md` (Entity 31 included) |
| Conventional Commits; no real company names, no real order numbers | reproduced | `feat(WP02): …`; C-004 scan clean (4.3 F) |
| No UI, no demo (C-010) | not applicable | backend-only package |

### 4.3 The brief's sections A–H

| Section | Result |
|---------|--------|
| A suite and linters | reproduced — see section 5 |
| B mutations | all mandated mutations RED (74 + the two restart variants). Reviewer's extended set: 154 mutations, 113 RED, 41 survived — B2 ×17, N3 ×12, N4 ×1 (`M14`), N1 ×1 (`M39`), N10 ×3 (`M23`, `M24`, `M34`) plus 6 non-unique indexes, 1 equivalent mutant (`M37`: pre-lookup removed in `insert_if_absent`, behaviour identical because `INSERT OR IGNORE` plus the final `get_by_hash` already returns the stored row) |
| C schema vs data model | 34 tables / 348 columns: 0 missing, 0 extra; enum values verbatim on 34 enum columns; `json_valid` on all 42 JSON columns; 7 boolean columns `INTEGER CHECK IN (0, 1)`; nullability correct for every non-key column; cross-package constraints present and enforced (`snapshots UNIQUE(project_id, content_hash)`, `execution_grants` two partial unique indexes, `usage PRIMARY KEY (run_id, step_seq, attempt)`, `event_counters(project_id PRIMARY KEY, last_seq >= 0)`); no clock function in the SQL (grep); `usage.cost` and `budgets.limit_amount` are `TEXT`. Defect: B1. |
| D repositories | no `commit(`/`rollback(`/`close(`/`executescript(` in `semantica/workbench/repositories/` (grep); all 14 write and guarded-read methods call `_require_tx`; `AuditEventRepository` has only `append`, `list`, `count`, `verify`; chain hashes all 13 columns; non-ASCII, NULL fields and first row verified. Caveats: N2 (`_require_tx` accepts deferred transactions), N3 (tests). |
| E restart tests | real `subprocess.Popen([sys.executable, "-c", …])`; `os.kill(os.getpid(), signal.SIGKILL)` at `test_restart.py:62`; no `terminate()`, no mocks. Each of the 8 injection points reached: marker `REACHED <point>` and exit status −9 (control: `DONE`, 0). No flakiness in 15 + 4 runs. Gaps: N9; crash between `os.replace` and the directory `fsync` is invisible to SIGKILL (page cache) and is covered by the fsync ordering only; leftover `-wal`/`-shm` after the crash are recovered by the reopen (observed, not asserted). |
| F scope and C-004 | `git diff d14e2311 e1192512 --stat`: 23 files, all under `semantica/workbench/` and `tests/workbench/`. `git diff 5795ba50… --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'`: `.kittify/config.yaml`, `.kittify/memory/available_tooling.md`, `MANIFEST.in`, `pyproject.toml`, `uv.lock` — WP01's set, none touched by WP02. Diff scan: no secrets, no company names, no order numbers, no LEI-shaped token, no reference to `examples/fibo-lei/records/`. |
| G defect hunt | findings N1, N2, N5, N6, N7, N8, N11, N12, N14, N15. Confirmed fine: no SQL built from non-constant input (every f-string interpolates `_COLUMNS` or a whitelisted column name; values are parameters); `immediate()` rolls back on every exception class including `KeyboardInterrupt`/`SystemExit`, nested `immediate()` raises and rolls back the owner, a lock wait ends after the 5 s busy timeout with no transaction left open, statement-scoped aborts keep the transaction open, the connection stays usable; startup failures are surfaced, not swallowed (real CLI: `PermissionError`, `sqlite3.DatabaseError: file is not a database`, `MigrationChanged` each end in `Application startup failed. Exiting.`, exit code 3); `synchronous=FULL` by default; `canonical_json` rejects NaN/Inf, mixed key types and lone surrogates, handles floats, big ints and nested non-ASCII; no logging or `print` in the WP02 modules, identities store a hash only. |
| H test quality | the two vacuous cases the implementer reports as fixed are fixed (every uniqueness case must raise `UNIQUE constraint failed`; `term_maps` and `event_log` keys have cases). Remaining weak spots: B2, N3, N4, N9, N10, plus `assert not hasattr(repo, "set_pointers")` (`test_persistence.py:285`, a name that never existed) and `assert client.app.state.workbench is not None` after shutdown (line 671). |

### 4.4 Activity Log claims

| Claim | Status |
|-------|--------|
| `184 passed` with the per-file split 20 / 34 / 26 / 9 / 81 / 14 | reproduced exactly |
| ruff, black, isort, flake8, mypy clean | reproduced |
| "75/75 caught" mutation run | reproduced for the mandated set; the reviewer's wider set finds the survivors in B2, N3, N4, N10 |
| sdist and wheel carry `db/migrations/001_init.sql` | reproduced through `tests/workbench/test_packaging.py` (`4 passed`, builds sdist → wheel and asserts the file); the fresh-venv install was not repeated |
| real CLI: `/api/health` 200, `/` → 503 `FRONTEND_NOT_BUILT`, `workspace.db` created (WAL, 35 tables, integrity ok) | reproduced from the tree |
| SQLite floor 3.24.0 with JSON1 | not reproduced (needs the amalgamation build; no network). By inspection `001` uses UPSERT (3.24), `json_valid`, partial indexes (3.8) and no `RETURNING`. |

## 5. Commands and key outputs (trimmed)

```text
$ cd <lane> && PYTHONPATH="$PWD" .venv/bin/python -m pytest tests/workbench tests/test_python_support_policy.py -q -p no:cacheprovider
184 passed, 2 warnings in 10.43s            (second run: 184 passed in 9.13s)
  per file: persistence 20, migrations 34, artifacts 26, restart 9, WP01 incl. guards 81, policy 14
$ pytest tests/workbench/test_persistence.py tests/workbench/test_migrations.py tests/workbench/test_artifacts.py tests/workbench/test_restart.py -q
89 passed in 1.28s
$ pytest tests/workbench/guard -q                      11 passed
$ pytest tests/test_python_support_policy.py -q        14 passed

$ ruff check --no-cache semantica/workbench tests/workbench        All checks passed!
$ black --check semantica/workbench tests/workbench                35 files would be left unchanged.
$ isort --check-only semantica/workbench tests/workbench           (no output)
$ mypy --ignore-missing-imports semantica/workbench                 Success: no issues found in 23 source files
$ flake8 --max-line-length=88 --extend-ignore=E203,W503 semantica/workbench   (no output, exit 0)

# mutations (scratch copy): python _sk_mutate.py code | A | S
  mandated (brief B):  74/74 RED = 11 code mutations (M01, M02a-c, M03, M04, M05, M06, M07a, M07b, M08)
                                 + 63 schema mutations (8 triggers, 7 unique indexes, 34 tables, 14 inline constraints)
                      restart variants M05R and M09b (auto-commit with guard and _require_tx neutralised): RED
  code group:          43 mutations, 37 RED, 6 survived  (M14, M23, M24, M34, M37-equivalent, M39)
  audit-field group:   13 mutations,  1 RED,  12 survived
  schema group:        98 mutations, 75 RED, 23 survived (6 non-unique indexes, 17 single-column primary keys)
  triggers 8/8 RED, unique indexes 7/7 RED, tables 34/34 RED, inline UNIQUE/PK with a case 14/14 RED
  example: RED M01  1 failed, 3 passed  test_persistence.py::test_concurrent_read_modify_write_loses_no_update
           RED M08  1 failed, 17 passed test_persistence.py::test_event_numbers_come_from_a_counter_that_prune_never_touches
           GREEN(SURVIVED) M14  89 passed
           GREEN(SURVIVED) A-FIELD-actor_id  89 passed
           GREEN(SURVIVED) S-PK-messages-id  89 passed

# B1  NULL primary key
27        # PK columns with notnull = 0
1         # identities rows with id IS NULL after one INSERT ... VALUES (NULL, ...)
[(None, 'null id'), (None, 'second null id'), ('01PROJECT00000000000000000', 'p')]   # ProjectRepository.list()

# P1  write guard, valid statement, no transaction
A conn.execute(INSERT)                       [guarded]       -> WriteOutsideTransaction
B conn.cursor().execute(INSERT)              [cursor]        -> NOT REFUSED; rows changed = 1
G conn.executemany('-- c\n' + INSERT, […])   [comment]       -> NOT REFUSED; rows changed = 1
H conn.execute('WITH x AS (SELECT 1) ' + DELETE)             -> NOT REFUSED; rows changed = 2
DROP TABLE / DROP TRIGGER / PRAGMA journal_mode=DELETE / PRAGMA foreign_keys=OFF -> ALLOWED
BEGIN DEFERRED; ProjectRepository.update_fields(...)         -> ALLOWED

# P2  insert_if_absent (INSERT OR IGNORE)
content_hash of 3 chars (CHECK length=64)  -> no exception; returned.id=01SNAPA… stored_row=None
kernel_version=None (NOT NULL)             -> no exception; returned.id=01SNAPC… stored_row=None
rows in snapshots: 0 ; set_draft_head(PID, '01SNAPC…') -> draft_head = 01SNAPC… ; snapshots.get() = None

# P3  update_fields
after update_fields(name, description): updated_at = 2026-11-29T10:00:00+00:00 (unchanged)
passing updated_at explicitly: ValueError: not editable via update_fields: ['name', 'updated_at']

# P11 / P11b  concurrent open
same instant, 10 trials: {('ERR','OK'): 6, ('OK','ERR'): 3, ('OK','OK'): 1}   ERR = OperationalError database is locked
failing frame over 40 process runs: 19x connection.py:86 conn.execute("PRAGMA journal_mode=WAL")
P11b: caller 0: ('ERR', 'OperationalError: table review_probe already exists') ; caller 1: ('OK', ['002_reviewprobe.sql'])

# P8  clear_tmp / open_workspace with a non-regular file in tmp/
FIFO in tmp/:        NotADirectoryError: [Errno 20] Not a directory
unix socket in tmp/: OSError: [Errno 102] Operation not supported on socket
open_workspace with a socket in tmp/: STARTUP FAILS with OSError

# P9  put_bytes when the object appears between the check and the rename
tmp leftovers: ['01M8M90CJ5P6D361RFS0S2P450.tmp'] ; verify(missing) raises FileNotFoundError

# P4  ULID after a 5 s clock step backwards
generation order ['01MCC5RM00','01MCC5RM00','01MCC5RKZV','01MCC5RKZV','01MCC5RM00'] ; sorted == creation order? False

# P14 audit chain: tamper each column behind the triggers
13 of 13 -> ['entry_hash does not match the row'] (seq also 'seq not consecutive'); first row prev_hash == '' ; verify() == []
NaN in detail: ValueError Out of range float values are not JSON compliant: nan

# P15 / P16  concurrency
4 connections x 25 event appends -> errors: [] | events: 100 | contiguous 1..100: True | counter: 100
8 threads x 5000 ULIDs -> total 40000 | unique 40000 | each thread's own sequence sorted: True

# P18 / P19  lifecycle
in-flight temp file survives a second open_workspace(): False
3 successful requests -> connections closed: 3 ; handler raising inside BEGIN IMMEDIATE -> 500, connections closed: 1
request after lifespan shutdown -> 200 (app.state.workbench is still set)

# P-Tx  transaction helpers
write_tx inside immediate, inner raises -> rolled back ; immediate() nested in an owning write_tx -> NestedTransaction, rolled back
KeyboardInterrupt / SystemExit inside -> rolled back, connection usable ; IntegrityError propagating -> rolled back
caught failure in a joined write_tx, outer commits -> 3 rows (the joined block's INSERT was not undone)
BEGIN IMMEDIATE while another connection holds the write lock -> OperationalError: database is locked after 5.4s, no transaction left open

# C7 / C8  SQLite typing
PK columns with notnull = 0: 27 of 34 tables ; INSERT INTO identities/projects ... VALUES (NULL, ...) -> accepted (see B1)
projects.default_min_occurrences = 'abc' (CHECK >= 1) -> ACCEPTED, stored as text ; pipeline_stage = 'abc' (BETWEEN), archived = 'abc' (IN) -> IntegrityError

# P12 / P13  migration statement splitting (all correct)
trigger body with CASE…END -> 2 statements ; ';' inside a string literal -> 2 ; inside a block comment -> 1 ; line comment containing ';' -> 1
last statement without ';' -> applied ; trailing comment after the last ';' -> ignored

# E  restart children
none                      DONE                             0   tmp/=[]
artifact.temp_written     REACHED artifact.temp_written   -9   tmp/=['01M8M99VE….tmp']  (+ workspace.db-wal, -shm)
artifact.renamed          REACHED artifact.renamed        -9
row.before_commit         REACHED row.before_commit       -9
row.after_commit          REACHED row.after_commit        -9
audit.before_commit / audit.after_commit / events.before_commit / events.after_commit   REACHED …  -9
15 repeated runs of test_restart + test_persistence: 15 clean ; 4 parallel runs under CPU load: 9 passed each

# G  real CLI when open_workspace fails
(a) read-only parent:  PermissionError … Application startup failed. Exiting.   exit code 3
(b) corrupt workspace.db: sqlite3.DatabaseError: file is not a database …      exit code 3
(c) hash mismatch: MigrationChanged: migration '001_init.sql' changed …        exit code 3
(d) control: Application startup complete ; /api/health 200 ; / 503 FRONTEND_NOT_BUILT ;
    workspace.db: 35 tables, journal_mode wal, integrity ok, [('001_init.sql', …)]

# F  scope
git diff d14e2311 e1192512 --stat            23 files changed, 4091 insertions(+), 1 deletion(-)  (semantica/workbench/, tests/workbench/ only)
git diff 5795ba50… --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'
  .kittify/config.yaml  .kittify/memory/available_tooling.md  MANIFEST.in  pyproject.toml  uv.lock   (5 files changed)
C-004 scan of added lines: no secret patterns, no company/order tokens, no 20-char LEI token, no examples/fibo-lei reference
```

Aside, not a WP02 finding: mixing the `tests/workbench/guard` directory argument with `tests/test_python_support_policy.py` and individual workbench files (for example `pytest tests/workbench/guard tests/test_python_support_policy.py tests/workbench/test_app_skeleton.py`) yields `fixture 'client' not found` errors in this repository, also with the WP01 version of `test_app_skeleton.py`. The documented per-module commands and `pytest tests/workbench tests/test_python_support_policy.py` pass.
