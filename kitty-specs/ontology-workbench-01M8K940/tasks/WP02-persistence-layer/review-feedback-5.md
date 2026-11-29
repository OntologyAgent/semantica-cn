# WP02 (persistence layer) — independent review, round 5 (closing verification)

- Reviewed: lane `kitty/mission-ontology-workbench-01M8K940-lane-b`, commit `c98e05f4` (cycle 4) on `420519cf` on `ac6a3223` on `b8ae6e45` on `e1192512` on `d14e2311` (WP01).
- Method: everything below was produced by the reviewer — the suite, the five linters, 215 mutation operators of my own (39 code, 176 schema), a re-run of the implementer's own harness from a copy, some fifteen probe scripts, the schema on SQLite 3.47.1, 3.24.0 and 3.51.0, the real CLI, and 400 real `SIGINT`s. Nothing was taken from the Activity Log or the commit message without re-running. Python 3.13.3, SQLite 3.47.1, toolchain `/Users/luofisher/ToolsChain/semantica-cn/.venv/bin/python`. The 3.24.0 shell was rebuilt by me with `clang` from the amalgamation unpacked under `/tmp/sk-wp/sqlite-floor/src` (`3.24.0 2018-06-04 19:24:41 c7ee0833…`); its provenance cannot be checked offline.
- Integrity: the lane is untouched — `git status` empty before and after, HEAD `c98e05f4` unchanged, SHA-256 manifest of the 38 tracked files under `semantica/workbench/` and `tests/workbench/` identical before and after, no file in the lane with an mtime after the review began (newest 05:41:03; review 05:42–06:15). One disclosure: two of my read-only git commands — a `git status` inside my scratch copy before I detached it from the lane's git metadata, and a `git diff --quiet HEAD` in the lane — refreshed the stat cache of the lane worktree's index file (05:48:53, 05:51:33). The staged tree stayed identical to HEAD (`git diff --cached --quiet HEAD` = 0) and the reflog is unchanged. All work ran on copies under `/tmp/sk-review-wp02-r5*` detached from git; copies, scripts, probe workspaces, the shell build and pytest scratch are removed; the 22 `sk-*` entries that were in `/tmp` before the review are the only ones there now. The guard tests were the only thing run in the lane (`PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`).

## 1. Verdict

**CONDITIONAL PASS** — no blocking finding.

- Round 4 asked for three things. (1) The ninth pointer column is guarded: fixed, on 3.47.1, 3.24.0 and 3.51.0. (2) The three unpinned behaviours are pinned: fixed, each mutation is red. (3) The seven record statements: five are corrected, one was replaced by a new untrue statement, one is now reproducible as totals but still mischaracterized.
- What holds, with my own evidence: a failed `COMMIT` rolls back and the connection stays usable — shown with a real `SQLITE_BUSY` (rollback journal, a reader holding `SHARED`, 5.4 s) and with a deferred-foreign-key failure at `COMMIT`, not only with the monkeypatched `_end` of the unit test. `BEGIN IMMEDIATE` outside a block is refused on every guarded path, fresh or warm, in 11 spellings. Every assignment and action pragma I could spell — backticks and `/* */` comments included — is refused with no change to 45 pragma values, both schemas or the transaction state. 42 `IN` checks and 42 `json_valid` checks are each killed when removed; the `length = 26` half is killed on all 33 identifier columns. Suite 230 (216 + 14 policy), five linters, scope, floor and ceiling engines, real CLI, restart ×10, three parallel suites and `/tmp` are all clean. 197 of my 215 mutations are red, including all 13 the brief mandates.
- What keeps this from a plain PASS — all cheap, and (a) expensive once `001` is frozen:
  1. Two more `ULID` pointer columns are bare `TEXT` (`plans.approved_by`, `event_log.stream_id`), and the schema header still says every identifier column carries the guard (finding 1).
  2. Round-4 finding 4b is reported as fixed and is not: no `base_uri` case breaks only the `#` check, so that check is still pinned by no test (finding 2).
  3. Two statements of the cycle-4 records are untrue (findings 2, 3), and three things left undone from round-4 finding 9 are not recorded (finding 5).
  4. Two behaviours added in cycle 4 — backtick-quoted pragma names, trailing `/* */` comments — are pinned by no test (finding 4).
- Closing these is a records correction, five or six test inputs, two `CHECK` constraints (or a qualified header sentence) and one optional one-line change. None of it needs another review round if done exactly as listed under each finding.

## 2. Blocking findings

None.

## 3. Non-blocking findings

Ordered by what becomes expensive once `001_init.sql` is frozen. Paths are relative to the lane; outputs are quoted in section 7.

### 1 (medium-low) — Two more ULID pointer columns are unguarded, and the header still overclaims

- Where: `semantica/workbench/db/migrations/001_init.sql:260` (`approved_by  TEXT,`), `:515` (`stream_id   TEXT,`); header `:6-8`.
- What is wrong: `data-model.md` declares `plans.approved_by` `ULID | None` (line 302, the proposal a plan approval refers to) and `event_log.stream_id` `ULID | None` (line 408). Round 3 named nine pointer columns "with neither a `typeof` guard nor a foreign key"; cycles 3 and 4 guarded those nine and stopped. Mapping every `ULID`-typed field of `data-model.md` (63) to the schema: 19 carry the `typeof` guard, 42 are protected by a foreign key or primary key, and **2 have neither**.
- Reproduced on 3.47.1: `UPDATE plans SET approved_by = <26-byte BLOB / 'abc' / 5 characters / integer 7>` → ACCEPTED, all four; same for `UPDATE event_log SET stream_id = …`.
- The header sentence written in cycle 3 — "every column that holds one says `typeof(col) = 'text' AND length(col) = 26`" — is still unqualified (round 4 asked to qualify it): it is false for these two columns, and literally false for the 42 foreign-key columns the key protects instead.
- Expected fix: the same `CHECK` as the other nine (`_identifier_columns()` then finds 35), and qualify the header ("…or is a foreign key / primary key"). Or, if bare is intended for these two, qualify the header and say so.

### 2 (low-medium) — Finding 4b is not fixed, and the records say it is

- Where: `tests/workbench/test_migrations.py:1227-1237`.
- What is wrong: the comment says "each case breaks exactly one of the two checks", and the commit message and log say "base_uri cases break one check each". Evaluated by SQLite itself: `https://example.org/x#` breaks **both** checks (no trailing slash, so the `GLOB` fails, and it has a fragment); `https://example.org/x` and `ftp://example.org/x/` each break only the `GLOB` check. No case breaks only `CHECK (instr(base_uri, '#') = 0)`.
- Mutation: removing that `CHECK` leaves the suite green. Of round 4's five operators the score is unchanged at 1 of 5 (only dropping `https://*/` is red, and that is the fixture's own URI); dropping the `http://*/` alternative and loosening either `GLOB` to `http*://*/` also survive. The two inputs that discriminate — `https://example.org/x/#/` and `httpx://example.org/x/` — are rejected by the schema and absent from the test.
- Expected fix: add those two inputs to the loop (each then breaks exactly one check) and correct the comment.

### 3 (low-medium) — Two statements of the cycle-4 records are untrue

- "the 5 survivors each drop one guard layer whose other layer still refuses the same statement" (commit message): false for one of the five. In the implementer's own harness the survivor "guard: the immediate flag ignores the transaction" is the `in_immediate` operator, not a guard layer; it "survives" only because the harness runs it with `-k closed_even_through`. Run against the four WP02 files it is red, at `test_an_implicit_rollback_inside_the_block_cannot_pass_as_committed` — the same log entry's item (5) correctly says this behaviour is pinned. The other four are guard-layer drops.
- "each `base_uri` case breaks exactly one check" (log), "base_uri cases break one check each" (commit): finding 2.
- Also, for the record: the saved `m-code.log` (05:39:36) says 34/40 with six "NOT CAUGHT"; it was written before the harness was fixed (`patch_harness_c4c.py`, 05:40:43). 35/40 is what the current harness gives.

### 4 (low) — Two behaviours added in cycle 4 are pinned by no test

- Backtick-quoted pragma names and a trailing `/* */` comment were added to `_PRAGMA` in cycle 4 (round-4 finding 7). With either withdrawn the four WP02 test files are green (135 passed, 135 passed). The `--` comment tolerance is pinned (withdrawing every trailing comment is red).
- Expected fix: two entries in the `read` list of `test_guard_covers_cursors_comments_ctes_ddl_and_pragmas` (`tests/workbench/test_persistence.py:878-893`): ``PRAGMA `foreign_keys` `` and `PRAGMA foreign_keys /* = */`.

### 5 (low) — Round-4 finding 9 is partly addressed; the remainder is not recorded

- Pinned now: all 42 `json_valid` checks (42/42 red) and the `threads` rule (whole check, run half and page half each red).
- Still unpinned: the `proposals` rule `CHECK (kind != 'action' OR action IS NOT NULL)` — removing it leaves the suite green. The `judgments` rule only as a whole: `CHECK (applied = 0 OR threshold_used IS NOT NULL)` and `CHECK (applied = 0 OR eval_set_version IS NOT NULL)` each survive, because the single probe violates both halves at once.
- `except BaseException` → `except Exception` in `immediate()` still survives (no `KeyboardInterrupt` case). The log entry does not mention it, so it is neither fixed nor recorded as deliberate.
- Expected fix: one `UPDATE proposals SET kind = 'action', action = NULL` probe; two probes for `judgments`; a line in the log for whatever is left.

### 6 (low) — `BEGIN IMMEDIATE` still enters Python's statement cache

- Where: `connection.py:357-363`. `_begin_immediate` goes through the public `execute`, so the text is cached on every connection that has run a block.
- Reproduced on a warm connection: `sqlite3.Connection.execute(conn, "BEGIN IMMEDIATE")` and `conn.cursor(factory=sqlite3.Cursor).execute("BEGIN IMMEDIATE")` → RAN, `in_transaction True`, `in_immediate False`, every flag `False`. Then `conn.rollback()` → `not authorized`, `conn.execute("ROLLBACK")` → `WriteOutsideTransaction`, `immediate(conn)` → `NestedTransaction`; a guarded write is refused; only `close()` ends it. The same for `SAVEPOINT sp`, the text `test_savepoints_are_allowed_inside_immediate` caches. Every other spelling is refused by the authorizer on a warm connection too.
- These are the two paths the module docstring excludes, so this is consistent with the stated boundary; but round 4's suggested fix (issue the `BEGIN` through the base class under `_beginning`, so it never enters the cache) would close it at no cost. The docstring of the new test (`tests/workbench/test_persistence.py:1121-1122`, "nobody else opens a transaction") claims more than the test checks.
- Expected fix: `sqlite3.Connection.execute(self, "BEGIN IMMEDIATE")` in `_begin_immediate`; reword the docstring.

### 7 (low) — `autocommit` cannot be *assigned*; two other routes change the real mode

- The property itself is sound: `conn.autocommit = True / False / 0 / 1 / -1 / 'x'`, `object.__setattr__` and `del` all raise `AttributeError`; an instance-dict entry is shadowed; the attribute stays `LEGACY_TRANSACTION_CONTROL`. Nothing else breaks: connections are not picklable or copyable in any case; `Connection.__init__` works, also re-invoked; `isolation_level = "DEFERRED"` is harmless — Python's implicit `BEGIN` through the base class or a plain cursor is refused by the authorizer (`not authorized`), fresh and warm, transaction closed, row unchanged; inside a block `isolation_level = None` raises `not authorized` and leaves the transaction intact.
- Python's `sqlite3` keeps its own C-level mode and never consults the property. Two routes set it without the property noticing, and the attribute then reports `LEGACY` while the real mode differs:
  - the constructor kwarg — `sqlite3.connect(path, factory=Connection, isolation_level=None, autocommit=False)`: `in_transaction` is **True right after construction** (PEP 249 mode opens a transaction inside `Connection.__init__`, before the authorizer is installed), `immediate()` always raises `NestedTransaction`, `rollback()` answers `not authorized`, and `close()` raises `not authorized` (the connection does close). With `autocommit=True`: a block exits without error but no `COMMIT` is ever issued (`commit()` is a no-op in that mode), so nothing is committed and the next block raises `NestedTransaction`.
  - the base descriptor — `sqlite3.Connection.autocommit.__set__(conn, False)` raises `not authorized` and still leaves the C-level mode `False`.
- Neither is reachable from `connect()`, which passes fixed arguments. Expected fix: `__init__` forces `kwargs["autocommit"] = sqlite3.LEGACY_TRANSACTION_CONTROL`; qualify the docstring ("cannot be changed through the attribute").
- Nit: the `conn.isolation_level = "DEFERRED"` step of `test_the_transaction_control_mode_cannot_be_changed` asserts nothing about `isolation_level` — the text guard refuses every `UPDATE` outside a block whatever it is set to.

### 8 (low) — The text layer classifies one assignment spelling as a read

- Where: `connection.py:63-68`. Under `re.S` the group `/\*.*?\*/` can span an assignment: `PRAGMA foreign_keys /* a */ = OFF /* b */` (also with newlines inside the comments) → `_is_read` = True; `conn.execute` then fails with `DatabaseError: not authorized` from the authorizer instead of the text layer's `WriteOutsideTransaction`. No state change; the three single-comment and `--` forms are classified as writes.
- So no assignment is admitted — the authorizer decided all 28 assignment and action forms I tried, on `execute`, a plain cursor and the base class — but the docstring's "Every other `PRAGMA` counts as a write" has this exception. Expected fix: `/\*(?:[^*]|\*(?!/))*\*/`.

### 9 (low) — Round-4 finding 7 is three spellings out of four

- Now read on all three paths: ``PRAGMA `foreign_keys` ``, ``PRAGMA `foreign_keys` /* = */ ``, `PRAGMA foreign_keys /* = */`, `PRAGMA table_list /* c */`, ``PRAGMA `table_info`(identities) ``. Still refused by the text layer while the authorizer allows it: `PRAGMA table_info /* c */ (identities)` (a comment before the argument). Fail-closed.

### 10 (low) — `reset_database` is not a pragma of this build either

- `_PRAGMA_ACTIONS` (`connection.py:88-96`) still lists `reset_database`; 3.47.1's `pragma_list` has `optimize`, `shrink_memory`, `wal_checkpoint`, `incremental_vacuum` and not it. Same class as the removed `wal_flush`, harmless and fail-closed.

### Notes (no action)

- `_beginning`: only `_begin_immediate` sets it. Between the store and the `try` body there is one `NOP`, outside the exception table and not a signal check point: 400 real `SIGINT`s during 48,997 blocks left `_beginning`, `_ending` and `_immediate` set **0** times each. An exception raised by a tracing hook at that `NOP`, or inside the `finally` before the store, does leave it set (`sys.settrace` line injection), and a guarded `BEGIN IMMEDIATE` then runs; moving the store into the `try` would close the first.
- An asynchronous exception at any line of `immediate()` outside its two `try` blocks (427, 430, 445–447, 452–453) leaves a transaction only `close()` can end: 138 of the 400 real `SIGINT`s did. Pre-existing structure; cycle 4 only re-indented the commit lines.
- A busy `BEGIN IMMEDIATE` (another connection holding the write lock): 5.4 s, `database is locked`, all flags clear, connection usable and committing once the lock is gone.
- Re-entrancy: a trace callback issuing `BEGIN DEFERRED` through the base class while `_beginning` is set is authorized; the outer `BEGIN IMMEDIATE` then fails. In-process callback, the class round 4 already noted.
- Threads: two connections in two threads, 300 blocks each, no flag left set.
- A failed commit whose rollback also fails: the commit's error is raised (the rollback's is swallowed), the transaction stays open. The raised error is the commit's own object. An exception from a trace callback during `COMMIT` is ignored by Python's `sqlite3` and the commit completes.
- The cycle-3 mechanism the log describes is real: on `420519cf`, fresh connection → `not authorized`; after one block on the same connection → `RAN`, unflagged.

## 4. Round-4 verification table

All evidence produced in this review; outputs in section 7.

| # | Round-4 finding | Status | Evidence |
|---|-----------------|--------|----------|
| 1 | `messages.run_id` bare `TEXT` | **fixed**; the header sentence is not qualified, and two more columns are bare (finding 1) | `UPDATE messages SET run_id =` 26-byte BLOB / `'abc'` / 25 / 27 characters / integer 26 → `CHECK constraint failed`; 26-character text and `NULL` → accepted. Identical on 3.24.0 and 3.51.0. Mutation back to bare `TEXT` → RED `::test_identifiers_must_be_text_of_length_26` (33 columns). |
| 2 | Three behaviours pinned by no test | **fixed** | exit check removed → RED `::test_an_implicit_rollback_inside_the_block_cannot_pass_as_committed`; `in_immediate = self._immediate` → RED (same test; the both-layers mutant too); `schema_migrations.filename` nullable → RED `::test_the_migration_record_needs_a_filename`. |
| 3 | Seven record statements | **five corrected; two not** | section 6: `BEGIN … through conn.execute` corrected and true; the pointer count corrected (true of round 3's list); 40 → 42 corrected and true; `wal_flush` corrected and true; `_require_tx` now documented. Not: "both `base_uri` checks are probed" became "each case breaks exactly one check", untrue (finding 2); the survivor description is untrue for one of five (finding 3). |
| 4 | Probes that do not pin what they say | **(a), (c), (d) fixed; (b) not** | (a) `len(probes) == 42`; removing each of the 42 `IN` checks → 42/42 RED, `runs."trigger"` and `audit_events.assurance` included. (c) removing `length(col) = 26` → 33/33 RED; removing the `typeof` half → 33/33 RED. (d) the dead block is gone; no `if False` left in either test file. (b) finding 2. |
| 5 | `BEGIN IMMEDIATE` outside a block | **fixed on the guarded paths** | Fresh connection, 11 openers (`BEGIN IMMEDIATE`, with `;`, `TRANSACTION`, lower case, leading `--` and `/* */` comments, `BEGIN`, `DEFERRED`, `EXCLUSIVE`, `SAVEPOINT` ×2) × {`execute`, guarded cursor, `executemany`, plain `sqlite3.Cursor`, base class}: 55 × refused. Warm connection: guarded paths 33 × refused; plain cursor and base class: 18 × `not authorized`, 4 × RAN — the two cached texts only (finding 6). Mutation back to the cycle-3 text check → RED `::test_begin_immediate_is_reserved_for_the_context_manager`; authorizer's `_beginning` condition removed → RED `::test_transaction_control_is_closed_even_through_the_base_class`; `_beginning` never cleared → RED. |
| 6 | A failed `COMMIT` leaves a transaction only `close()` can end | **fixed** | Real `SQLITE_BUSY`: rollback journal, a reader holding `SHARED`; after 5.4 s `OperationalError: database is locked` (`SQLITE_BUSY`), SQL trace `BEGIN IMMEDIATE, COMMIT, ROLLBACK`, `_end` called with `commit` then `rollback`, flags all `False`, write not kept, next block commits. Deferred foreign key: `IntegrityError: FOREIGN KEY constraint failed` at `COMMIT`, same trace, same clean state. The rollback runs under `_ending`, so the authorizer allows it; issued without `_ending` it would be refused, and that mutant is RED. Mutants "no rollback" and "commit error swallowed" → RED. |
| 7 | Backticks and `/* */` still refused | **3 of 4 fixed** | All three paths read ``PRAGMA `foreign_keys` ``, ``PRAGMA `foreign_keys` /* = */ ``, `PRAGMA foreign_keys /* = */`, `PRAGMA table_list /* c */`. `PRAGMA table_info /* c */ (identities)`: text layer refuses, authorizer allows (finding 9). |
| 8 | `wal_flush`, docstrings, `conn.autocommit = False`, leaked connection | **fixed** (finding 7 for the kwarg) | `wal_flush` absent from the module; 3.47.1 `pragma_list` has `wal_autocheckpoint`, `wal_checkpoint`; no rows on 3.24.0 and 3.51.0. `_authorize` docstring matches the code statement for statement. `conn.autocommit = False` → `AttributeError`, attribute stays `-1` (LEGACY). `_project(workspace.connect())` now runs in `try/finally: close()`. |
| 9 | Checks no test pins | **partly fixed** (finding 5) | `json_valid` 42/42 RED; `threads` rule RED three ways; `judgments` RED as a whole, 2 survivors for the halves; `proposals` rule survives; `except Exception` survives. |

## 5. Verification checklist

### 5.1 Per-task 验证 items

| Task | Item | Status | Evidence |
|------|------|--------|----------|
| T006 | `pytest tests/workbench/test_persistence.py -q -k "connection or transaction or ulid"` passes | reproduced | `15 passed, 35 deselected` (was 13) |
| T006 | `BEGIN IMMEDIATE` → `BEGIN DEFERRED` turns the concurrent read-modify-write case red | reproduced | RED `::test_concurrent_transactions_lose_no_update` (text check relaxed for it; the strict variant fails at the first block, 90 tests) |
| T006 | write guard removed → "事务外写语句被拒" red | reproduced | RED `::test_writes_outside_a_transaction_are_refused_but_reads_pass` (6 tests) |
| T007 | `pytest tests/workbench/test_migrations.py -q` passes | reproduced | `47 passed` |
| T007 | hash re-check removed → `MigrationChanged` case red | reproduced | RED `::test_changing_an_applied_file_is_a_migration_changed_error` |
| T007 | per-statement autocommit → "no half schema" red | reproduced | RED `::test_a_failing_migration_leaves_neither_half_a_schema_nor_a_record` (90 tests) |
| T008 | `pytest tests/workbench/test_migrations.py -q -k "schema or unique or trigger"` passes | reproduced | `24 passed, 23 deselected` |
| T008 | remove any unique constraint or trigger → red | reproduced | my operators: unique index `threads_one_per_run` → RED `::test_each_uniqueness_rule_rejects_its_duplicate[threads(one…`, trigger `audit_events_reject_delete` → RED `::test_append_only_tables_refuse_update_and_delete`; implementer's set: 19 uniqueness mutations (7 unique indexes, 12 inline keys), 8 triggers, 34 tables — 61/61 |
| T008 | drop a table → table-set assertion red | reproduced | `view_states` → RED `::test_schema_has_exactly_the_expected_tables_triggers_and_views`; implementer's set 34/34 |
| T009 | `pytest tests/workbench/test_artifacts.py -q` passes | reproduced | `29 passed` |
| T009 | `os.replace` → direct write → "no temp file under artifacts/" red | reproduced | RED `::test_object_is_complete_from_the_moment_it_exists` (with `::test_a_failed_rename_leaves_no_object_and_no_temp_file` and the fsync-order test) |
| T009 | hit check removed → corrupted-object case red | reproduced | RED `::test_corrupted_object_is_an_error_not_a_silent_reuse` |
| T010 | `pytest tests/workbench/test_persistence.py -q -k "repository or audit or counter"` passes | reproduced | `24 passed, 26 deselected` |
| T010 | drop trigger, edit a row → `verify()` reports its `seq` | reproduced | `::test_audit_verify_reports_a_row_edited_behind_the_triggers` green in the suite; `verify()` ignoring `entry_hash` → RED (12 cases); ignoring the link → RED `::test_audit_verify_reports_a_rewritten_link` |
| T010 | `prune` resets counter → red | reproduced | RED `::test_event_numbers_come_from_a_counter_that_prune_never_touches` |
| T011 | `pytest tests/workbench/test_restart.py -q` passes | reproduced | `9 passed`; 10 sequential runs (0.71–0.84 s), 3 × (restart + persistence) in parallel `59 passed` each, 3 × suite in parallel `205 passed` each; `/tmp` listing identical before and after |
| T011 | `put_bytes` direct write → `[artifact.temp_written]` red | reproduced | exactly that case RED among the restart tests |
| T011 | `immediate()` auto-commit → `[row.before_commit]` "行不存在" red | reproduced | implementer's five-edit operator → exactly `[row.before_commit]` RED |
| T011 step 6 | guard, CLI + skeleton + packaging, policy | reproduced | `11 passed` (in the lane), `70 passed`, `14 passed` |

### 5.2 Definition of Done

| Item | Status | Evidence |
|------|--------|----------|
| Six 验证 sets hold, commands and outputs logged | reproduced | section 5.1 |
| Four WP02 test files green | reproduced | `135 passed` (persistence 50, migrations 47, artifacts 29, restart 9) |
| `pytest tests/workbench/guard -q`, `pytest tests/test_python_support_policy.py -q` pass; nothing outside the owned list except recorded allowances | reproduced | `11 passed`, `14 passed`; `git diff d14e2311 c98e05f4`: 23 files, all under `semantica/workbench/` and `tests/workbench/`, nothing under `kitty-specs`; outside `owned_files` only `app.py` (+19/−3) and `tests/workbench/test_app_skeleton.py` (+5/−1), both recorded |
| `001_init.sql` builds Entity 1–30 in one go; table set asserted | reproduced | 34 tables, 348 columns, 13 named indexes, 8 triggers, 0 views; the cycle-4 schema diff is one `CHECK`, so the column set is the one round 4 matched field-for-field; applies whole on 3.24.0 and 3.51.0 (21/21 uniqueness rules, 8/8 append-only statements) |
| Conventional Commits; no real company names, no real order numbers | reproduced | `fix(WP02): …`; the 251 added lines of cycle 4 contain two URLs, both `https://example.org/x…` |
| No UI, no demo (C-010) | n.a. | backend-only package |

### 5.3 The coordinator's Part B list

| Area | Result |
|------|--------|
| `_guard`: the `_beginning` condition | Nothing else sets the flag; no asynchronous-exception point between the store and the `try` body; busy `BEGIN`, threads and 400 real `SIGINT`s leave it clear; only a tracing-hook exception can leave it set (Notes). No caller breaks: `BEGIN` appears in the package only in `_begin_immediate`, in the non-ours branch for plain connections, and in a test on a plain `sqlite3` connection. |
| The failed-commit path | Rollback through `_end("rollback")` under `_ending` (confirmed by a real failure); `_immediate` is already `False` when the commit runs and nothing writes in between; the commit's error is re-raised as the same object; a rollback that also fails is swallowed and the transaction stays open. |
| `autocommit` property | Sound on the normal path; the C code keeps its own mode (finding 7). |
| `_PRAGMA` regex | One assignment spelling admitted by the text layer and refused by the authorizer (finding 8); 28 other assignment and action forms refused on three paths with no state change. |
| Schema | `messages.run_id` rejects nothing legitimate; all 33 guarded columns reject a 26-byte BLOB, `'abc'`, 25 and 27 characters; two further `ULID` columns bare (finding 1). |
| New tests vacuous? | No. Each is killed by an operator: `BEGIN` reserved (2 operators), failed commit (3), implicit rollback (2, plus the both-layers mutant), autocommit setter (1), `filename` (1), enum (42), `json_valid` (42), `threads` (3). Weak spots: findings 2, 4, 5, 7. |
| Scope | `git diff d14e2311 c98e05f4 --stat`: 23 files, all owned. Against `5795ba50…` outside `kitty-specs`/`semantica/workbench`/`tests/workbench`: `.kittify/config.yaml`, `.kittify/memory/available_tooling.md`, `MANIFEST.in`, `pyproject.toml`, `uv.lock` — byte-identical to `d14e2311`. |
| Stability | restart ×10, 3 × 59, 3 × 205 in parallel; `/tmp` identical before and after. |

## 6. Claims check

### 6.1 Commit message `c98e05f4`

| Claim | Status |
|-------|--------|
| `BEGIN IMMEDIATE` is accepted only while `immediate()` itself is issuing it | true on the guarded paths, fresh and warm; a cached `BEGIN IMMEDIATE` still replays through the two excluded paths on a warm connection (finding 6) |
| Outside a block it is refused by the text check, which runs before SQLite's statement cache can replay a prepared `BEGIN` | true |
| A failed `COMMIT` (busy, I/O) rolls the transaction back before the error propagates; previously only `close()` could end it | true for busy (real `SQLITE_BUSY`) and for a constraint failure at `COMMIT`; an I/O failure not reproduced |
| `autocommit` cannot be set on a workbench connection | true for attribute assignment; false for the constructor kwarg and the base descriptor (finding 7) |
| PEP 249-style autocommit would bring back implicit transactions | true as a motive: on such a connection Python issues an implicit `BEGIN`, which the authorizer refuses (`not authorized`) |
| Pragma names may be quoted with backticks and followed by a `/* */` comment | true; pinned by no test (finding 4) |
| `wal_flush` (not a pragma in any SQLite here) is dropped from the action list | true |
| Two docstrings say exactly what the code does | `_authorize`: true. `_is_read`: one exception (finding 8) |
| `_require_tx` documents the plain-connection fallback | true |
| `messages.run_id`, the ninth pointer column named in round 3, now requires `TEXT` of length 26 | true |
| Tests: `BEGIN IMMEDIATE` outside a block refused before and after a block | true |
| Tests: a failed commit rolls back and the connection stays usable | true (a monkeypatched `_end`; my real-failure probes agree) |
| Tests: an implicit rollback inside the block raises `TransactionClosedInsideBlock` and nothing runs in autocommit afterwards | true |
| Tests: `autocommit` is not settable | true for attribute assignment |
| Tests: `schema_migrations` rejects a NULL filename | true |
| Tests: the identifier probe also uses a 25-character text | true (33/33 red) |
| Tests: the enum probe finds all 42 `IN` checks, quoted name and NULL-or-IN included | true |
| Tests: `base_uri` cases break one check each | **false** (finding 2) |
| Tests: all 42 `json_valid` checks and the threads/judgments cross-column rules are probed | `json_valid`: true (42/42 red). `threads`: true. `judgments`: the whole check yes, either half alone no |
| Tests: the leaked connection is closed; the dead block is gone | true |
| 230 tests | true exactly: `tests/workbench` 216 (persistence 50, migrations 47, artifacts 29, restart 9, skeleton 44, cli 22, packaging 4, guard 11) + policy 14 |
| In my harness: schema mutations 61/61 red | true — reproduced from a copy of `/tmp/sk-wp/mutate.py`, log identical |
| code mutations 35/40 red | true with the harness as it is now; the saved `m-code.log` says 34/40 (finding 3) |
| the 5 survivors each drop one guard layer whose other layer still refuses the same statement | **false for one of the five** (finding 3) |
| hardening mutations 90/97 red | true — reproduced, log identical |
| 6 guards another constraint enforces and 1 is a comment line | true: five `judgments` real-number guards (the `[0, 1]` range rejects `'abc'`, a BLOB and `9e999` by itself), `audit_events.seq` (rowid alias), and the `typeof(col)` on line 7 of the header comment |
| The schema applies on SQLite 3.24.0 and 3.51.0 | true: 55 statements, 34 tables, 13 indexes, 8 triggers on both |

### 6.2 Activity Log entry of 2026-11-29T21:41:41Z

| Claim | Status |
|-------|--------|
| Review cycle 4: CONDITIONAL PASS, no blocking finding; the guard held against everything it tried; seven statements did not reproduce (corrected below) | true up to "corrected below": five of the seven are corrected |
| (1) `messages.run_id`, the ninth pointer column round 3 had named, now requires `TEXT` of length 26; "eight" was wrong by one | true of round 3's list; two columns round 3 did not name are still bare (finding 1) |
| (2) SQLite caches prepared statements; on a connection that had run a block `conn.execute("BEGIN IMMEDIATE")` opened an unflagged transaction; the earlier claim was therefore false; the text check now closes it | true: reproduced on `420519cf` (fresh → `not authorized`; after one block → RAN, unflagged) |
| (3) A failed `COMMIT` rolls back before the error propagates (before, only `close()` could end it) | true |
| (4) `autocommit` cannot be set on a workbench connection | attribute: true; kwarg and descriptor: false (finding 7) |
| (5) `TransactionClosedInsideBlock`, `in_immediate` false after an in-block rollback with later writes refused, `schema_migrations.filename NOT NULL` are pinned | true (three mutations red) |
| (6) The enum probe finds all 42 `IN` checks; the earlier count was 40 of 42 | true |
| (6) Each `base_uri` case breaks exactly one check | **false** (finding 2) |
| (6) The identifier probe also uses a 25-character text | true |
| (6) All 42 `json_valid` checks and the threads/judgments cross-column rules are probed | `json_valid` 42/42 red; `threads` yes; `judgments` as a whole only |
| (7) Pragma names may be backtick-quoted and followed by a `/* */` comment | true; pinned by no test |
| (7) `wal_flush` is not a pragma in any SQLite here and is dropped; the earlier statement came from the round-3 report | true |
| The `_authorize`, `_is_read` and `_require_tx` docstrings say what the code does | `_authorize`, `_require_tx`: true; `_is_read`: one exception |
| The leaked connection is closed, the dead block removed | true |
| Mutation counts come from my own harness with `-k` selections; the harness and its logs live under `/tmp/sk-wp/` | true |
| State after `c98e05f4`: 230 passed | true |
| ruff/black/isort/flake8/mypy clean | true: `All checks passed!`; 35 files unchanged; isort and flake8 silent; `Success: no issues found in 23 source files` |
| The schema applies on SQLite 3.24.0 and 3.51.0 (21/21 uniqueness rules, 8/8 append-only statements) | true |

Not stated in the records, and not done: the `proposals` rule, the halves of the `judgments` rule, the `BaseException` catch, the `table_info /* c */ (identities)` spelling, the two unpinned pragma tolerances, the cached `BEGIN` through the excluded paths.

## 7. Commands and key outputs (trimmed)

```text
$ cd <scratch> && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<scratch> <venv>/python -m pytest tests/workbench -q -p no:cacheprovider
205 passed (without guard)      guard in the lane: 11 passed      policy: 14 passed      -> 230
persistence 50 / migrations 47 / artifacts 29 / restart 9 = 135     skeleton 44, cli 22, packaging 4
-k "connection or transaction or ulid"  15 passed, 35 deselected   -k "repository or audit or counter"  24 passed, 26 deselected
-k "schema or unique or trigger"         24 passed, 23 deselected
$ ruff check --no-cache semantica/workbench tests/workbench    All checks passed!
$ black --check …            35 files would be left unchanged      isort --check-only / flake8 --max-line-length=88 --extend-ignore=E203,W503: silent
$ mypy --cache-dir=/dev/null --ignore-missing-imports semantica/workbench    Success: no issues found in 23 source files

# S  schema (own fixture; SQLite 3.47.1)
34 tables, 348 columns (+3 of schema_migrations), 8 triggers; IN checks 42, json_valid checks 42, identifier guards 33
messages.run_id: BLOB26 / 'abc' / 25 / 27 chars / integer 26 -> rejected; 26-char text / NULL -> ACCEPTED
33 identifier columns x {BLOB26, 'abc', 25-char, 27-char} -> all rejected
data-model.md ULID fields 63 = 19 typeof-guarded + 42 FK/PK + 2 neither: plans.approved_by (001_init.sql:260), event_log.stream_id (:515)
UPDATE plans SET approved_by = BLOB26 / 'abc' / 5 chars / 7   -> ACCEPTED (all four); same for event_log.stream_id
base_uri cases evaluated by SQLite:  https://example.org/x#  -> GLOB FAILS, '#' FAILS (2 checks)
                                     https://example.org/x   -> GLOB FAILS (1)     ftp://example.org/x/ -> GLOB FAILS (1)
   discriminating, absent from the test: https://example.org/x/#/ and https://example.org/a#b/ -> '#' check only

# G  guard (G = execute / guarded cursor / executemany, P = plain sqlite3.Cursor, B = sqlite3.Connection base class)
A. FRESH connection, 11 openers x {G, G, G, P, B}            55 x refused (G: WriteOutsideTransaction; P, B: not authorized)
B. WARM connection (one block ran earlier)                   G: 33 x refused; P, B: 21 x not authorized, 4 x RAN:
   'BEGIN IMMEDIATE' and 'SAVEPOINT sp' (the cached texts)   -> in_transaction=True in_immediate=False; rollback(): not authorized;
                                                                immediate(): NestedTransaction; guarded write: refused; only close()
C. BEGIN IMMEDIATE inside a block, G / B / P                 cannot start a transaction within a transaction; block commits
cycle-3 code 420519cf: fresh -> not authorized | after one block -> RAN, unflagged

# P  pragmas x {G, P, B}, fingerprint of 45 pragma values + schema + transaction before/after
18 read spellings (backticks, '…', "…", schema., /* = */, /* x */, --, ;, table-valued): RAN on all three, no state change
  except 'PRAGMA table_info /* c */ (identities)': G refused (text layer), P and B RAN
28 assignment / action forms ('PRAGMA `foreign_keys` = OFF', 'foreign_keys /* x */ = OFF', '= /* c */ OFF', '/**/=OFF', '-- c\n = OFF',
  backticked optimize / wal_checkpoint / incremental_vacuum / shrink_memory, …): refused on all three; no STATE CHANGED anywhere
'PRAGMA foreign_keys /* a */ = OFF /* b */' (and with newlines): text layer = read; G -> not authorized (authorizer)
wal_flush: absent from the module; pragma_list 3.47.1 -> wal_autocheckpoint, wal_checkpoint; reset_database also absent

# C  failed commit
deferred FK at COMMIT: IntegrityError: FOREIGN KEY constraint failed | _end calls: commit, rollback | trace BEGIN IMMEDIATE, COMMIT, ROLLBACK
  flags (False,False,False,False) | write discarded | next block commits
real SQLITE_BUSY (journal_mode=DELETE, reader holds SHARED): after 5.4s OperationalError: database is locked (SQLITE_BUSY)
  trace BEGIN IMMEDIATE, COMMIT, ROLLBACK | flags clear | write not kept | usable afterwards
rollback also fails: raised = the commit's error; transaction stays open      raised error is the commit's own object: True
close() inside the block + normal exit: ProgrammingError (connection.py:447)

# A  autocommit
attribute: = True / False / 0 / 1 / -1 / 'x' / object.__setattr__ / del -> AttributeError; instance dict shadowed; stays LEGACY_TRANSACTION_CONTROL (-1)
isolation_level = "DEFERRED": base-class / plain-cursor UPDATE outside a block -> not authorized (fresh and warm), transaction closed
  inside a block: isolation_level = None -> not authorized, transaction intact       pickle / copy: cannot pickle 'Connection' object
constructor kwarg autocommit=False: in_transaction True right after construction; immediate(): NestedTransaction;
  rollback(): not authorized; close(): not authorized (closes)        kwarg autocommit=True: block exits, no COMMIT issued, nothing committed
base descriptor __set__(conn, False): not authorized, C-level mode left False, attribute still LEGACY

# F  flags
_begin_immediate bytecode: STORE_ATTR _beginning, NOP (line 360, outside the exception table), then the body
settrace line injection: line 359 / 361 -> flag clear; line 360 / 363 -> _beginning left True; stale flag -> guarded BEGIN IMMEDIATE RAN
400 real SIGINTs during 48,997 blocks: stale _beginning 0, _ending 0, _immediate 0; 138 left a transaction only close() ended
busy BEGIN IMMEDIATE: 5.4s, database is locked, flags clear, usable afterwards      threads 2 x 300 blocks: no flag left set
KeyboardInterrupt injected at lines 427, 430, 445, 446, 447, 452, 453 of immediate(): transaction left open; at 431: rolled back

# mutations (own runner, 3 detached copies, every edit verified, every file restored and SHA-256 checked)
own 215 : 197 RED, 18 survive
  code 39: 28 RED, 11 survive   -> survivors: backtick tolerance withdrawn; /* */ tolerance withdrawn; except BaseException -> Exception;
            _immediate not cleared on the normal exit path; in_immediate = in_transaction only; authorizer consults the raw flag
            (killed together with the raw-flag text mutant); COMMIT statement / COMMIT spellings / PRAGMA assignments pass the
            text check; pragma_*() read branch removed; _require_tx in_transaction only
  identifier length half 33/33, typeof half 33/33, IN checks 42/42, json_valid 42/42, hash 6/6           RED
  base_uri 2/6 RED (survive: drop the '#' check, drop http://*/, loosen either GLOB)
  cross-column 6/9 RED (survive: proposals rule; judgments with either half alone)
  brief-mandated 13: 13 RED (restart: [artifact.temp_written], [row.before_commit])
implementer's harness, re-run from a copy:  code 35/40, schema 61/61, hardening 90/97
  code survivors: PRAGMA assignments / COMMIT statement / COMMIT spellings pass the text check; the immediate flag ignores the
  transaction (red on the four WP02 files); acting pragma functions allowed
  hardening survivors: identities.col (header comment line 7); judgments gate / probability / confidence / none_probability /
  threshold_used; audit_events.seq
  saved m-code.log (05:39:36, before the harness fix at 05:40:43): 34/40

# stability (pristine copy)
restart: 10 sequential, 9 passed each (0.71-0.84s); 3 parallel (restart + persistence) 59 passed each;
3 x tests/workbench in parallel 205 passed each; /tmp listing identical before and after

# real CLI from the pristine copy (temp root, free port)
GET /api/health 200 | GET / -> 503 FRONTEND_NOT_BUILT | non-loopback Host 403 | SIGTERM: "Application shutdown complete."
root = {artifacts, sources, tmp, workspace.db}; journal_mode wal, integrity ok, 35 tables, 8 triggers, [('001_init.sql',)], filename NOT NULL

# floor / ceiling
3.24.0 (rebuilt) and 3.51.0 (/usr/bin/sqlite3): 55 statements, 34 tables, 13 indexes, 8 triggers; 21/21 uniqueness rules;
8/8 append-only statements; foreign_key_check empty; messages.run_id: 5 invalid forms rejected, 26-char text and NULL accepted

# scope
git diff d14e2311 c98e05f4 --stat                 23 files, all under semantica/workbench/ and tests/workbench/; kitty-specs: none
git diff 5795ba50… c98e05f4 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'
  .kittify/config.yaml  .kittify/memory/available_tooling.md  MANIFEST.in  pyproject.toml  uv.lock   (byte-identical to d14e2311)
```
