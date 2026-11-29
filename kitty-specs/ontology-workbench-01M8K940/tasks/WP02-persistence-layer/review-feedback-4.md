# WP02 (persistence layer) — independent review, round 4 (closing verification)

- Reviewed: lane `kitty/mission-ontology-workbench-01M8K940-lane-b`, commit `420519cf` (cycle 3) on `ac6a3223` on `b8ae6e45` on `e1192512` on `d14e2311` (WP01).
- Method: everything below was produced by the reviewer — the suite, the linters, 452 mutations (53 code, 396 schema and hardening, 3 restart-specific), about twenty probe scripts, the schema on SQLite 3.24.0, 3.47.1 and 3.51.0, the real CLI. Nothing was taken from the Activity Log or the commit message without re-running; where the two disagree with what I observed, the observation is reported. Python 3.13.3, SQLite 3.47.1, toolchain `/Users/luofisher/ToolsChain/semantica-cn/.venv/bin/python`. The 3.24.0 shell was rebuilt by me with `clang` from the amalgamation unpacked under `/tmp/sk-wp/sqlite-floor` (left there by the implementer; its own version string is `3.24.0 2018-06-04 19:24:41 c7ee0833…`) — the provenance of that download cannot be checked offline.
- Integrity: the lane is untouched — `git status` empty before and after, HEAD `420519cf` unchanged, SHA-256 fingerprint of the 38 tracked files under `semantica/workbench/` and `tests/workbench/` `fe886de7…298b5` before and after, no file in the lane with an mtime after the review began (newest: 04:37:44, the commit; review 04:39–05:33). Mutations ran on two scratch copies, probes on a third; all three, my script directory and every `sk-r4p-*` workspace they created are removed. The 22 `sk-*` entries that were in `/tmp` before the review are still there and nothing else was added. The guard tests were the only thing run in the lane (`PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`); the main checkout was only read.

## 1. Verdict

**CONDITIONAL PASS** — no blocking finding.

- The guard now holds in every form I could find. Round-3 findings 1–3 are closed: 41 `EXPLAIN PRAGMA … = v` forms and nine `pragma_optimize()` spellings are refused on the text-plus-authorizer path, on a plain cursor and through the base class, with no change to any pragma, schema or transaction state; 32 transaction-ending spellings inside `immediate()` are refused on all three paths with the transaction still open and every flag clear; a block whose transaction SQLite rolled back now raises `TransactionClosedInsideBlock` instead of exiting silently. `savepoint`/`ROLLBACK TO`/`RELEASE` cannot end a block; the flags are per connection and cleared on every exit.
- Of the 15 round-3 findings: 11 fixed (1–7, 10, 13, 14, 15), 4 partly fixed (8, 9, 11, 12), none unfixed. The five cycle-2 statements that were untrue are now true. Suite (223), linters, scope, packaging, real CLI, restart stability and the floor/ceiling versions are clean; 359 of my 452 mutations are red, including all 13 the brief mandates.
- What keeps this from a plain PASS — all cheap, and (1) expensive once `001` is frozen:
  1. `messages.run_id`, the ninth pointer column of round-3 finding 11, is still bare `TEXT` (finding 1).
  2. Three behaviours added in cycle 3 are pinned by no test: the exit check, `in_immediate` needing an open transaction, `schema_migrations.filename NOT NULL` (finding 2).
  3. Seven statements in the commit message / Activity Log do not reproduce (finding 3, section 6).

## 2. Blocking findings

None.

## 3. Non-blocking findings

Ordered by what becomes expensive once `001_init.sql` is frozen. Paths are relative to the lane; outputs are quoted in section 7.

### 1 (medium-low) — `messages.run_id` is the ninth pointer column of round-3 finding 11 and is still unguarded

- Where: `semantica/workbench/db/migrations/001_init.sql:350` (`run_id TEXT,`); header `:6-8`; `tests/workbench/test_migrations.py:1137` (`== 32`).
- What is wrong: round 3 listed nine ULID pointer columns with neither a `typeof` guard nor a foreign key; cycle 3 guarded eight and reports "the eight pointer columns". `data-model.md` Entity 14 declares this one `ULID | None`. The header sentence written in cycle 3 now says "every column that holds one says typeof(col) = 'text' AND length(col) = 26".
- Reproduced on 3.47.1 and on the 3.24.0 and 3.51.0 shells: `UPDATE messages SET run_id = x'00…00'` (26 bytes) → ACCEPTED; `= 'abc'` → ACCEPTED. The other eight reject both.
- Expected fix: the same `CHECK` as the other eight (then `_identifier_columns()` finds 33); qualify the header sentence — foreign-key columns carry no such `CHECK` either, the key protects them.

### 2 (medium-low) — Three cycle-3 behaviours are pinned by no test

- (a) `TransactionClosedInsideBlock` (`semantica/workbench/db/connection.py:425-429`). No test names the exception; with the check removed the suite is green (194 passed). The behaviour is right — `INSERT OR ROLLBACK` with the error swallowed, and `SQLITE_FULL`, both raise it at exit, the block's write is discarded, all flags clear — but round 3's "silent normal exit" is closed in code only.
- (b) `in_immediate` needs an open transaction (`connection.py:271`). Round 3 recorded this as pinned; cycle 3 replaced that test, and the pin is gone: `in_immediate = self._immediate` alone leaves the suite green, and so does a second operator that makes the authorizer consult the raw flag. What the guard protects, shown by applying that change at run time: after SQLite rolled the block's transaction back and the block swallowed the error, a later `conn.execute(UPDATE …)` is refused by the real code; under the mutant it runs in autocommit and is stored (`B-after-the-rollback`) while the block still raises "nothing was committed".
- (c) `schema_migrations.filename NOT NULL` (`semantica/workbench/db/migrations.py:69`). Right in behaviour (`INSERT … VALUES (NULL, 'x', 't')` → `NOT NULL constraint failed`); "nullable again" leaves the suite green.
- Expected fix: three short tests — `pytest.raises(TransactionClosedInsideBlock)` around an `INSERT OR ROLLBACK` whose error is swallowed, asserting a write after it is refused; `INSERT INTO schema_migrations VALUES (NULL, …)`.

### 3 (low-medium) — Seven statements of the cycle-3 records do not reproduce

The commit title says "honest records"; these are not, as written (detail in section 6):

| Statement | Observed |
|-----------|----------|
| "refuses every BEGIN/COMMIT/ROLLBACK the context manager did not ask for — through `conn.execute` …" | `conn.execute("BEGIN IMMEDIATE")` outside a block runs on any connection that has already finished one block (finding 5) |
| "the eight pointer columns that had neither a type guard nor a foreign key" | nine were named; `messages.run_id` is still bare (finding 1) |
| "every enum and boolean `CHECK` (40)" | 42 in the file; `runs."trigger"` and `audit_events.assurance` unprobed (finding 4a) |
| "both `base_uri` checks are probed" | probed with inputs that cannot tell them apart; removing the `#` check leaves the suite green (finding 4b) |
| "`wal_flush` [is an action]" | not a pragma of any SQLite here (finding 8) |
| "pinned as a documented choice" (the `_require_tx` fallback) | pinned; documented only in the test and the log |
| "code 33/38 … the 5 survivors each remove one guard layer whose other layer still refuses"; "hardening 89/96 (6 guards another constraint enforces …)" | not reproducible; in my run four survivors remove a cycle-3 behaviour that no other layer or test covers |

### 4 (low) — The new schema tests leave unpinned what they say they probe

- (a) `_enum_and_boolean_checks()` (`tests/workbench/test_migrations.py:1162-1174`): the regex `CHECK \((\w+) IN \(` sees 40 of the 42 `IN` checks in the file. `runs."trigger"` (`001_init.sql:270`, a quoted identifier) and `audit_events.assurance` (`:529`, `col IS NULL OR col IN (…)`) are not seen, and removing either leaves the suite green. `assert len(probes) >= 40` cannot notice.
- (b) `test_cross_column_and_format_checks` (`:1227`) reuses the two inputs round 3 called non-discriminating. Mutations: drop `CHECK (instr(base_uri, '#') = 0)` → survives; drop the `http://*/` alternative → survives; loosen either `GLOB` to `http*://*/` → survives. Only dropping the `https://*/` alternative is red, and that is the fixture's own URI. The schema itself is right: `https://example.org/x/#/` and `https://example.org/a#b/` are rejected.
- (c) `test_identifiers_must_be_text` (`:1134-1159`) probes a 26-byte BLOB only. The `length(col) = 26` half survives removal on 31 of the 32 columns (the eight pointers included); only `projects.id` is pinned, elsewhere.
- (d) `:1200-1209`: dead code — an `immediate()` block whose body is `( … if False else None )`.
- Expected fix: regex `CHECK \(("?\w+"?)(?: IS NULL OR \1)? IN \(` and `== 42`; inputs `https://example.org/x/#/` and `httpx://example.org/x/`; add `'abc'` and a 27-character text to the identifier probe; delete the dead block.

### 5 (low) — `conn.execute("BEGIN IMMEDIATE")` outside a block: refused on a fresh connection, runs on a warm one

- Where: `connection.py:339`. `_begin_immediate` goes through the public `execute`, so the text enters Python's statement cache; the authorizer runs when a statement is prepared, not when it is replayed.
- Reproduced: fresh connection → `DatabaseError: not authorized`; after one `immediate()` on it → RAN, `in_transaction True`, `in_immediate False`. Then `conn.rollback()` → `not authorized`, `conn.execute("ROLLBACK")` → `WriteOutsideTransaction`, `immediate(conn)` → `NestedTransaction`. Writes stay refused; the connection holds the write lock until `close()`.
- Expected fix: issue the `BEGIN` through `sqlite3.Connection.execute` under `_beginning` and let `_guard` refuse `BEGIN` unconditionally, so it never enters the cache; let `rollback()` clear an open transaction that is not the block's.

### 6 (low) — A COMMIT that fails leaves a transaction nothing but `close()` can end

- Where: `connection.py:430-433`. Reproduced by making the commit fail (a deferred-foreign-key violation, reached through the test-only `_raw` bypass): afterwards `in_transaction True`, flag `False`; `conn.rollback()`, `sqlite3.Connection.rollback(conn)` and a base-class `ROLLBACK` all answer `not authorized`. In cycle 2 `conn.rollback()` worked here.
- Expected fix: on an exception from `_end("commit")`, roll back through `_end("rollback")` if a transaction is still open, then re-raise.

### 7 (low) — Round-3 finding 9 is two spellings short

- `` PRAGMA `foreign_keys` ``, `PRAGMA foreign_keys /* = */`, `PRAGMA table_info /* c */ (identities)`, `PRAGMA table_list /* c */`: refused by the text layer, allowed by the authorizer alone (`_PRAGMA`, `connection.py:63-67`). Fail-closed; no workbench code uses them.

### 8 (low) — Small inaccuracies in the new text and lists

- `"wal_flush"` in `_PRAGMA_ACTIONS` (`connection.py:92`) is not a pragma of SQLite 3.24.0, 3.45.3, 3.47.1 or 3.51.0 (`pragma_list` holds only `wal_autocheckpoint` and `wal_checkpoint`; a plain connection returns no rows). Harmless and fail-closed; it came from the round-3 report, which was wrong there.
- The `_authorize` docstring (`connection.py:215-222`) says a table-valued `pragma_x()` "whose `x` is not a known query is refused". The code refuses the acting pragmas only, and on 3.47.1 even that branch is redundant: removing it leaves the suite green because the `SQLITE_PRAGMA` branch refuses `pragma_optimize()` first.
- The `_require_tx` docstring (`semantica/workbench/repositories/base.py:46-52`, untouched in cycle 3) does not mention the plain-connection fallback.
- `conn.autocommit = False` raises `not authorized` and leaves the attribute `False`.
- `_project(workspace.connect())` at `tests/workbench/test_persistence.py:1074` never closes its connection.

### 9 (low, pre-existing; outside round 3's list) — Other checks no test pins

- 41 of the 42 `json_valid` checks (only `projects.default_thresholds` is pinned).
- The cross-column checks on `proposals` (`kind`/`action`, `action`/`params`), `threads` (`scope`) and `judgments` (`applied`).
- `except BaseException` → `except Exception` in `immediate()` survives: no KeyboardInterrupt case.

### Notes (no action)

- The authorizer is consulted when a statement is prepared. A plain cursor or a base-class call therefore re-executes, without either layer, any statement text that has already run on the connection — the path the module docstring already excludes. `executescript` through the base class is refused (it prepares afresh), inside a block too.
- `_beginning`, `_ending` and `_setup` are instance attributes, cleared in `finally`; a `BEGIN` that fails on a busy database, a `COMMIT` that fails and a closed connection all leave them clear.
- Python code that SQLite calls back into while a flag is set (a trace callback, a progress handler) can issue that flag's statement through the base class. Shown with a trace callback issuing `ROLLBACK` inside the `COMMIT` step: the block's work was rolled back and an error raised. Contrived, and outside the guard's stated purpose.
- `RELEASE` of the outermost savepoint inside `BEGIN IMMEDIATE` leaves the transaction open on 3.47.1.
- A stale raw flag (the exception path not clearing `_immediate`) survives; its effects are that `commit()` and `rollback()` after a failed block raise instead of being a no-op.

## 4. Round-3 verification table

All evidence produced in this review; probe output in section 7.

| # | Round-3 finding | Status | Evidence |
|---|-----------------|--------|----------|
| 1 | `EXPLAIN PRAGMA <flag> = <value>` passes and is applied | **fixed** | 41 forms (`EXPLAIN`, `EXPLAIN QUERY PLAN`, mixed case, leading comments, `main.`, quoted name, `(OFF)`, comment before `=`, trailing `;`; `foreign_keys`, `ignore_check_constraints`, `writable_schema`, `query_only`, `defer_foreign_keys`, `journal_mode`, `user_version`, `schema_version`, 30 more) × {`conn.execute`, plain cursor, base class}: all `not authorized`; fingerprint of every pragma value, both schemas and `in_transaction` unchanged after each. Also `EXPLAIN` of `INSERT`/`UPDATE`/`DELETE`/`CREATE`/`DROP`/`COMMIT`/`ROLLBACK`/`BEGIN`/`SAVEPOINT`/`ATTACH` refused. Mutations: authorizer not installed → RED; PRAGMA branch always OK → RED. |
| 2 | `SELECT … FROM pragma_optimize()` writes `sqlite_stat1` | **fixed** | 9 spellings (bare, `(0xfe)`, `WHERE arg = 0xfe`, `WHERE arg IS NULL`, scalar subquery, unquoted/quoted identifier, `main.`, in a join, `EXPLAIN QUERY PLAN`) × three paths: refused (`access to pragma_optimize.optimize is prohibited`, the scalar form `not authorized`); `sqlite_stat1` count 0. Control on an unguarded plain connection in a separate workspace: `sqlite_stat1` created. 36 other acting `pragma_*()` spellings (`pragma_wal_checkpoint(…)`, `pragma_incremental_vacuum(…)`, `pragma_journal_mode('off')`, 33 more): refused by SQLite itself (`no such table`, `too many arguments`, `unknown database`). 17 read forms still run. |
| 3 | `COMMIT;` and glued spellings end the block's transaction; silent normal exit after SQLite's rollback | **fixed; the exit check is unpinned (finding 2a)** | Inside `immediate()`, 32 spellings (`COMMIT`, `COMMIT;`, `commit;`, `END;`, `END TRANSACTION;`, `COMMIT TRANSACTION`, `COMMIT--`, `COMMIT-- x`, `COMMIT/* x */`, `COMMIT/* x */;`, `/* c */ COMMIT;`, `-- c\nCOMMIT;`, `COMMIT ;`, tab, newline, form feed, NBSP, `cOmMiT;`, `EnD;`, `ROLLBACK;`, `ROLLBACK-- x`, `ROLLBACK/* c */;`, `ROLLBACK TRANSACTION;`, `COMMIT; -- c`, leading BOM, `COMMIT;;`, `END;;`, …) × three paths: every one refused, `in_transaction` still `True`, the block's own write committed at exit, `(_immediate, _ending, _beginning, _setup)` all `False` afterwards; 0 leaks. `INSERT OR ROLLBACK` and `SQLITE_FULL` with the error swallowed → `TransactionClosedInsideBlock`, write discarded. Multi-statement text (`ROLLBACK TO s; COMMIT;`, `SELECT 1; COMMIT`, …): refused. Mutations: authorizer's transaction branch always OK → RED; `_ending` leaking past the block → RED. |
| 4 | Hash length not pinned on `fingerprint` / `entry_hash` | **fixed** | `test_hash_columns_are_lowercase_hex` runs `"a" * 63` / `"a" * 65` on all three columns; removing `length(col) = 64` on `content_hash`, `fingerprint`, `entry_hash` → 3/3 RED. |
| 5 | 28 of 31 ranges probed | **fixed** | `_range_checks()` returns 36 distinct entries; my own count of numeric lower bounds in the file is 36 (30 integer, 6 unit intervals). Operators: lower bound removed 30/30 RED, `BETWEEN` upper bound 2/2 RED, unit-interval lower 6/6 and upper 6/6 RED. |
| 6 | `TABLE` in the read list | **fixed** | `_READ = ^(SELECT\|VALUES\|EXPLAIN)\b`; no `TABLE` left in `connection.py` or the tests. |
| 7 | Header: split bullet, wrong `view_states` claim | **fixed** (a new sentence overclaims — finding 1) | `001_init.sql:26-35`: the pointer sentence is back under its bullet; "WP24 adds the run/step link and the undone marker with its own numbered migration". |
| 8 | `_require_tx` flag semantics unpinned; `ROLLBACK TO` refused with a wrong reason | **partly fixed** | `ROLLBACK TO sp` runs inside a block and is pinned (removing the exemption → RED). The base-class openers `BEGIN DEFERRED`, `BEGIN`, `SAVEPOINT s` are refused and tested. On our connection an unflagged transaction can no longer be opened through SQL, so the old mutation (`in_transaction` only) is now equivalent there — it survives, as do the two that drop `in_transaction` from `in_immediate` (finding 2b). The fallback for a plain connection is pinned (removing it → RED) but not documented in `base.py`. |
| 9 | Over-refusals; `incremental_vacuum` and `wal_flush` allowed | **partly fixed** | Now read: `PRAGMA "foreign_keys"`, `PRAGMA foreign_keys; -- c`, `PRAGMA foreign_keys -- c`, `PRAGMA table_list(identities)`. Still refused: backticks and `/* */` (finding 7). `PRAGMA incremental_vacuum` refused. `wal_flush` is not a pragma (finding 8). |
| 10 | Docstring overclaims; `close()` inside a block masks the error | **fixed** | Module docstring `connection.py:18-22` names the bypasses. `conn.close()` then `raise RuntimeError("boom")` → the block's error; after a normal exit → `sqlite3.ProgrammingError: Cannot operate on a closed database.` (obvious, and the docstring says so). Removing the `except sqlite3.Error` on the rollback path → RED. |
| 11 | Nine pointer columns take a BLOB; five integer columns take negatives | **partly fixed** | Eight pointers reject a 26-byte BLOB and `'abc'`, accept 26 characters and `NULL`; `messages.run_id` accepts both (finding 1). `suspended_step`, `duration_ms` ×2, `prompt_tokens`, `completion_tokens` reject `-5`, `-0.5`, `1.5`, `'abc'`, BLOB and accept `0`, `2**40`, `True`, `False`, `NULL`; `typeof` removed 5/5 RED, whole `CHECK` removed 5/5 RED. |
| 12 | Enum, boolean, cross-column and format checks unpinned | **partly fixed** | The 40 probed `IN` checks: 40/40 RED when removed; 2 more in the file unprobed (finding 4a). `modeled_triples <= source_triples` RED; `budgets.period` RED; `base_uri`: 1 of 5 operators RED (finding 4b). |
| 13 | `schema_migrations.filename` accepts NULL | **fixed; unpinned (finding 2c)** | `INSERT INTO schema_migrations VALUES (NULL, 'x', 't')` → `NOT NULL constraint failed: schema_migrations.filename`; the live database of the CLI run carries `filename TEXT PRIMARY KEY NOT NULL`. |
| 14 | Test nits: vacuous assertion, repeated loop, bare keywords only | **fixed** (a new dead block — finding 4d) | The old test is replaced; nine spellings are exercised; no `KeyboardInterrupt` case exists. |
| 15 | Five untrue statements of cycle 2 | **all five now true** | Section 6.3. |

## 5. Verification checklist

### 5.1 Per-task 验证 items

| Task | Item | Status | Evidence |
|------|------|--------|----------|
| T006 | `pytest tests/workbench/test_persistence.py -q -k "connection or transaction or ulid"` passes | reproduced | `13 passed, 33 deselected` (was 11) |
| T006 | `BEGIN IMMEDIATE` → `BEGIN DEFERRED` turns the concurrent read-modify-write case red | reproduced | RED `::test_concurrent_transactions_lose_no_update` (with the text check relaxed as well; the strict variant fails at the first workspace opened) |
| T006 | write guard removed → "事务外写语句被拒" red | reproduced | RED for `Cursor.execute`, `Cursor.executemany`, `Connection.execute`/`executemany` routed to the base class, `cursor()` with the plain factory (all `::test_writes_outside_a_transaction_are_refused_but_reads_pass`) and for `executescript` allowed at either level (`::test_guard_covers_cursors_comments_cte_ddl_and_pragmas`) |
| T007 | `pytest tests/workbench/test_migrations.py -q` passes | reproduced | `44 passed` |
| T007 | hash re-check removed → `MigrationChanged` case red | reproduced | RED `::test_changing_an_applied_file_is_a_migration_changed_error` |
| T007 | per-statement autocommit → "no half schema" red | reproduced | RED `::test_a_failing_migration_leaves_neither_half_a_schema_nor_a_record` |
| T008 | `pytest tests/workbench/test_migrations.py -q -k "schema or unique or trigger"` passes | reproduced | `24 passed, 20 deselected` |
| T008 | remove any unique constraint or trigger → red | reproduced | 7/7 unique indexes, 6/6 other indexes, 6/6 table-level `UNIQUE`, 1/1 column-level `UNIQUE`, 6/6 table-level primary keys, 27/27 column-level keys (primary key and `NOT NULL` each), 8/8 triggers |
| T008 | drop a table → table-set assertion red | reproduced | 34/34 |
| T009 | `pytest tests/workbench/test_artifacts.py -q` passes | reproduced | `29 passed` |
| T009 | `os.replace` → direct write → "no temp file under artifacts/" red | reproduced | RED `::test_object_is_complete_from_the_moment_it_exists`; restart `[artifact.temp_written]` RED too |
| T009 | hit check removed → corrupted-object case red | reproduced | RED `::test_corrupted_object_is_an_error_not_a_silent_reuse` |
| T010 | `pytest tests/workbench/test_persistence.py -q -k "repository or audit or counter"` passes | reproduced | `24 passed, 22 deselected` |
| T010 | drop trigger, edit a row → `verify()` reports its `seq` | reproduced | `verify()` ignoring `entry_hash` → RED `::test_audit_verify_reports_a_row_edited_behind_the_triggers`; ignoring the link → RED `::test_audit_verify_reports_a_rewritten_link` |
| T010 | `prune` resets counter → red | reproduced | RED `::test_event_numbers_come_from_a_counter_that_prune_never_touches` |
| T011 | `pytest tests/workbench/test_restart.py -q` passes | reproduced | `9 passed`; 10 sequential runs (0.84–0.97 s), 3 × (restart + persistence) in parallel `55 passed` each, 3 × whole suite in parallel `198 passed` each; `/tmp` listing identical before and after |
| T011 | `put_bytes` direct write → `[artifact.temp_written]` red | reproduced | exactly that case RED |
| T011 | `immediate()` auto-commit → `[row.before_commit]` "行不存在" red | reproduced | auto-commit after every `execute()` → exactly `[row.before_commit]` RED |
| T011 step 6 | guard, CLI + skeleton + packaging, policy | reproduced | `11 passed` (in the lane), `70 passed`, `14 passed` |

### 5.2 Definition of Done

| Item | Status | Evidence |
|------|--------|----------|
| Six 验证 sets hold, commands and outputs logged | reproduced | section 5.1 |
| Four WP02 test files green | reproduced | `128 passed` (persistence 46, migrations 44, artifacts 29, restart 9) |
| `pytest tests/workbench/guard -q`, `pytest tests/test_python_support_policy.py -q` pass; nothing outside the owned list except recorded allowances | reproduced | `11 passed`, `14 passed`; `git diff d14e2311 420519cf --name-only -- . ':!semantica/workbench' ':!tests/workbench'` is empty (23 files); outside `owned_files` only `app.py` (+19/−3) and `tests/workbench/test_app_skeleton.py` (+5/−1), both recorded |
| `001_init.sql` builds Entity 1–30 in one go; table set asserted | reproduced | 34 tables, 348 columns, 13 named indexes, 8 triggers, 0 views; every one of the 33 entity tables of `data-model.md` matches field-for-field (346 columns; the other two are `event_counters`); `PRAGMA table_info` identical to `ac6a3223` for every table, no foreign key changed (cycle 3 touched `CHECK` text in six tables); applies whole on 3.24.0 and 3.51.0 |
| Conventional Commits; no real company names, no real order numbers | reproduced | `fix(WP02): …`; the 452 added lines of cycle 3 carry no company/order/LEI/secret-shaped token; the only URL added is `https://example.org/x#` |
| No UI, no demo (C-010) | n.a. | backend-only package |

### 5.3 The coordinator's Part B list

| Area | Result |
|------|--------|
| Authorizer: a write outside `immediate()` or transaction control inside a block | None found. Read-action statements that write: `load_extension` → `not authorized`; `writefile`, `sqlite_dbpage`, `sqlite_stmt`, `sqlite_dbdata` not compiled in; `dbstat` and `json_each` read-only. `VALUES((PRAGMA …))`, `SELECT (PRAGMA …)`, subquery `EXPLAIN`: syntax errors. `VACUUM`, `VACUUM INTO`, `ATTACH`, `ANALYZE`, `REINDEX`, temp tables/triggers/views/virtual tables: refused by the authorizer alone (`authorization denied` / `not authorized`); no `VACUUM INTO` file created. 43 direct PRAGMA spellings (bracket-quoted name, tab and newline between the parts, `"OFF"` as value, `= false`, schema-qualified, comments in three places): 41 refused by both layers, 2 harmless reads, no state change. |
| Flags leaking, re-entrancy, threads | Cleared in `finally` on a busy `BEGIN`, a failed `COMMIT`, a closed connection; per-connection instance attributes. Trace-callback re-entrancy exists and ends safely (Notes). |
| Authorizer versus legitimate work | Whole suite, restart ×10, three parallel suites and three parallel restart+persistence runs green; `PRAGMA foreign_key_check`, `foreign_key_check(t)` and `integrity_check` run inside a transaction; `sqlite3.Row` rows and `executemany` as before; the migration runner's DDL and triggers apply. Cost 1.43 µs per `execute("SELECT ?", (1,))` against 0.61 µs for plain `sqlite3` (round 3: 1.22 / 0.57). |
| `TransactionClosedInsideBlock` | Raised when SQLite rolled the transaction back (`INSERT OR ROLLBACK`, `SQLITE_FULL`) — right to raise; before, the block returned silently. The exception path with the transaction gone skips the rollback and re-raises the block's error. `RELEASE` of the outermost savepoint keeps the transaction open. Edge: a failed `COMMIT` (finding 6). |
| Schema: the 13 new guards | Reject nothing legitimate: 26-character text and `NULL` for the pointers; `0`, `2**40`, `True`, `False`, `NULL` for the five integers. Same results on 3.24.0 and 3.51.0; 3.24.0 rejects `pipeline_stage = 3.0` where 3.51.0 accepts it, the difference the header documents. Header reads correctly apart from the overclaim in finding 1. |
| New tests vacuous? | No. Each is killed by an operator: base-class transaction control (2 operators), plain-connection fallback (1), savepoints (1), closed connection (1). Weak spots: findings 2, 4. |
| Scope | `git diff d14e2311 420519cf --stat`: 23 files, all under `semantica/workbench/` and `tests/workbench/`. Against `5795ba50…` outside `kitty-specs`/`semantica/workbench`/`tests/workbench`: `.kittify/config.yaml`, `.kittify/memory/available_tooling.md`, `MANIFEST.in`, `pyproject.toml`, `uv.lock` — the same five files with the same content as at WP01's `d14e2311`. |

## 6. Claims check

### 6.1 Commit message `420519cf`

| Claim | Status |
|-------|--------|
| Authorizer installed on every connection as the backstop behind the text check | true |
| Refuses, also behind `EXPLAIN` and behind a table-valued function, any PRAGMA that assigns a value or acts (`pragma_optimize()` included) | true |
| Refuses every `BEGIN`/`COMMIT`/`ROLLBACK` the context manager did not ask for — through `conn.execute`, a cursor, or the base class | **false for one spelling**: `conn.execute("BEGIN IMMEDIATE")` outside a block runs on a connection that has already finished a block (finding 5); true for the 32 endings × 3 paths and the base-class openers |
| Inside `immediate()` the text check matches `COMMIT`/`END`/`ROLLBACK` in every spelling; `ROLLBACK TO` stays allowed | true |
| A block whose transaction was closed inside it cannot exit normally (`TransactionClosedInsideBlock`) | true in behaviour; pinned by no test |
| `TABLE` was never a statement and is dropped | true |
| The docstring names what the guard cannot cover | true |
| The eight pointer columns that had neither a type guard nor a foreign key now require `TEXT` of length 26 | **false**: nine were named; `messages.run_id` is still bare `TEXT` |
| The five nullable integer columns are `>= 0` | true |
| `schema_migrations.filename` is `NOT NULL` | true; pinned by no test |
| Header's split bullet repaired, `view_states` note corrected | true; a new header sentence overclaims (finding 1) |
| Hash length pinned on all three hash columns; the cycle-2 claim was wrong | true (3/3 red) |
| Range probe covers all four spellings — 36 ranges (was 28 of 31) | true |
| Every enum and boolean `CHECK` (40) probed | **false**: 42 in the file; two unprobed |
| The cross-column and format checks are probed | partly: `modeled_triples <= source_triples` and `budgets.period` yes; `base_uri` no (4 of 5 operators survive) |
| The pointer columns join the BLOB probe | true (32 columns, 32/32 red) |
| Savepoints inside `immediate()` and the plain-connection fallback of `_require_tx` are pinned | true |
| The transaction-control refusals are tested through the base class | true |
| 223 tests | true exactly: `tests/workbench` 209 (persistence 46, migrations 44, artifacts 29, restart 9, skeleton 44, cli 22, packaging 4, guard 11) + policy 14 |
| Mutations: code 33/38, the 5 survivors each remove one guard layer whose other layer still refuses the same statement | **not reproducible** (the operators are not in the lane). My 53 code operators: 42 red, 11 survive; four of the survivors remove a cycle-3 behaviour nothing else covers (section 7) |
| Schema 61/61 | reproduced with my operators: 34 tables, 8 triggers, 13 indexes, 13 inline keys, 27 key columns — all red |
| Hardening 89/96 (6 guards another constraint enforces, 1 comment line) | **not reproducible as a count.** My 274 hardening operators: 192 red, 82 survive, and none of the survivors is a guard another constraint enforces — they are unpinned checks (findings 4, 9). The guards cycle 2 called equivalent (`pipeline_stage` upper bound, `modeled_triples`, the unit intervals, `audit_events.seq`) are all red now |
| The schema applies on SQLite 3.24.0 and 3.51.0 with the new guards probed | true |

### 6.2 Activity Log entry of 2026-11-29T20:38:40Z

| Claim | Status |
|-------|--------|
| The five untrue cycle-2 statements, corrected | true (6.3) |
| Authorizer refuses `PRAGMA … = v`, bare action pragmas, `pragma_optimize()` behind `EXPLAIN` or a table-valued function | true |
| … and every `BEGIN`/`COMMIT`/`ROLLBACK` the context manager did not ask for, through `execute`, a cursor or the base class | **false for `BEGIN IMMEDIATE` on a warm connection** (finding 5) |
| Text check matches every spelling; `ROLLBACK TO <savepoint>` stays allowed | true |
| A block whose transaction was closed inside it raises `TransactionClosedInsideBlock` on exit | true; unpinned |
| A block that closes its connection keeps its own error | true (exception path, tested; a normal exit after `close()` raises `ProgrammingError`) |
| (4) Hash length pinned on all three; both length mutations verified red by hand | true (3/3 red here) |
| (5) 36 ranges | true |
| (6) `TABLE` dropped | true |
| (7) Header repaired | true |
| (8) Transaction control through the base class refused and tested | true |
| (8) Savepoints inside `immediate()` allowed and tested | true |
| (8) The `_require_tx` fallback for a plain connection is pinned as a documented choice | pinned: true. Documented: only in the test's docstring and this log — `base.py:46-52` is unchanged and silent |
| (9) Quoted pragma names, `table_list` and trailing comments read | partly: `"…"`, `'…'` and `--` comments yes; backticks and `/* */` no |
| (9) `incremental_vacuum` and `wal_flush` are actions | `incremental_vacuum` yes. **`wal_flush` is not a pragma** of 3.24.0, 3.45.3, 3.47.1 or 3.51.0 |
| (10) The module docstring names what the guard cannot cover | true |
| (11) The eight pointer columns without a foreign key require `TEXT` of length 26 | **false**: nine without a foreign key; one missed |
| (11) The five nullable integer columns are `>= 0` | true |
| (12) Every enum and boolean `CHECK` (40) plus the three cross-column/format checks are probed | **false** for the two unprobed `IN` checks and for `base_uri` |
| (13) `schema_migrations.filename` is `NOT NULL` | true; unpinned |
| (14) The vacuous assertion and the repeated loop are gone | true; a new dead block was added (`test_migrations.py:1200-1209`) |
| Deliberately unchanged and recorded: first-open race, failed-startup registry entry, `app.py` +19/−3 | true (`app.py` is not in the cycle-3 diff; `19 3` by `--numstat`) |

### 6.3 The five cycle-2 statements, re-checked

| Statement | Now |
|-----------|-----|
| `COMMIT;` / `END;`-style spellings were not refused | true then; 32 spellings refused now |
| The hash-length test for `fingerprint` / `entry_hash` had not landed | true then; landed, 3/3 red |
| 28 of 31 ranges were probed | true then; 36 of 36 now |
| `TABLE t` is not a statement | true; dropped |
| The six "equivalent survivors" were killed by other tests | true: lower and upper bound removed on the five unit intervals (10 red) and the lower bound of `audit_events.seq` (red) |

## 7. Commands and key outputs (trimmed)

```text
$ cd <scratch> && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<scratch> <venv>/python -m pytest tests/workbench -q -p no:cacheprovider
209 passed (198 without guard + guard 11, run in the lane)      $ … tests/test_python_support_policy.py -q   14 passed
$ … test_{persistence,migrations,artifacts,restart}.py -q      46 / 44 / 29 / 9 passed (128);  skeleton 44, cli 22, packaging 4
$ … -k "connection or transaction or ulid"     13 passed, 33 deselected     $ … -k "repository or audit or counter"  24 passed, 22 deselected
$ … -k "schema or unique or trigger"           24 passed, 20 deselected
$ ruff check --no-cache …   All checks passed!   black: 35 files unchanged   isort / flake8: silent
$ mypy --cache-dir=/dev/null --ignore-missing-imports semantica/workbench   Success: no issues found in 23 source files

# G  guard probe (pristine copy; G = text + authorizer, P = plain cursor, B = sqlite3 base class)
41 x EXPLAIN PRAGMA <flag> = v / action pragma                 G,P,B: not authorized; every pragma value, both schemas, in_transaction unchanged
 9 x SELECT … pragma_optimize()                               G,P,B: refused; sqlite_stat1 absent (control on a plain connection: created)
43 x direct PRAGMA spellings                                  41 refused by G and by the authorizer alone (P, B); 2 harmless reads
32 x transaction endings inside immediate(), x {G, P, B}      refused; in_transaction True; block commits its own write; flags all False
INSERT OR ROLLBACK (swallowed) / SQLITE_FULL (swallowed)      -> TransactionClosedInsideBlock; write discarded
SAVEPOINT sp; UPDATE; RELEASE sp                               transaction stays open; committed at exit
conn.execute("BEGIN IMMEDIATE")  fresh connection: not authorized | after one block: RAN, in_transaction True, in_immediate False
   then rollback() / ROLLBACK: not authorized / WriteOutsideTransaction; immediate(): NestedTransaction; only close() clears it
commit that fails (deferred FK via the test-only _raw)         in_transaction True; rollback() not authorized; only close() clears it
base-class executescript   outside a block: not authorized | inside a block: not authorized, transaction intact, block commits
conn.close() inside a block  then raise: block's error kept | normal exit: ProgrammingError (closed database)
conn.autocommit = False       DatabaseError: not authorized; attribute left False
plain cursor, UPDATE text already run in a block             RAN in autocommit (documented bypass; statement cache)
PRAGMA foreign_key_check / integrity_check inside a block    run
PRAGMA `foreign_keys` / foreign_keys /* = */ / table_info /* c */ (x) / table_list /* c */   G: refused, P,B: run
cost: 1.43 us/call vs 0.61 us plain sqlite3

# S  schema
34 tables, 348 columns, 13 named indexes, 8 triggers; table_info identical to ac6a3223; data-model.md 33 entity tables field-for-field
IN checks in the file 42 (40 + runs."trigger" + audit_events.assurance); _enum_and_boolean_checks() 40;   ranges 36 (independent count 36)
8 pointer columns: BLOB26 / 'abc' rejected, text26 / NULL accepted;   messages.run_id: BLOB26 ACCEPTED, 'abc' ACCEPTED
suspended_step, duration_ms x2, prompt_tokens, completion_tokens: -5 / -0.5 / 1.5 / 'abc' / BLOB rejected; 0 / 2**40 / True / False / NULL accepted
base_uri: https://example.org/x/#/ rejected, https://example.org/a#b/ rejected, httpx://… rejected, ftp://… rejected, http://a/ accepted
schema_migrations: INSERT (NULL, 'x', 't') -> NOT NULL constraint failed: schema_migrations.filename
floor 3.24.0 (rebuilt) / 3.51.0 (/usr/bin): file applies whole; 34 tables, 13 named indexes, 8 triggers, integrity ok;
   64 probes, the 13 new guards identical on both; 3.24.0 rejects pipeline_stage = 3.0, 3.51.0 accepts it; foreign_key_check empty
wal_flush: pragma_list of 3.24.0 / 3.45.3 / 3.47.1 / 3.51.0 = wal_autocheckpoint, wal_checkpoint only

# mutations (scratch copies; every edit verified to change the file; each file restored and checked by SHA-256)
code 53        : 42 RED, 11 survive   brief-mandated 13: 13 RED (restart: [artifact.temp_written], [row.before_commit])
  survivors: exit check removed; raw flag instead of in_immediate (x2 operators); schema_migrations.filename nullable;
             raw flag left set; except Exception only; _require_tx in_transaction only (equivalent now);
             text layer x3 and the pragma_*() read branch (the other layer still refuses)
schema 396     : 314 RED, 82 survive
  tables 34/34, triggers 8/8, indexes 13/13, inline keys 13/13, key columns 27/27                 RED
  typeof integer 30/30, whole CHECK 30/30, lower bounds 30/30, BETWEEN upper 2/2, typeof text 32/32,
  typeof real 6/6, unit lower 6/6, unit upper 6/6, hash GLOB 3/3, hash length 3/3,
  IN checks 40/42, budgets.period 1/1, modeled<=source 1/1, base_uri 1/5, json_valid 1/42          RED
  survive: length(col) = 26 on 31 of 32 identifier columns; json_valid 41; runs."trigger"; audit_events.assurance;
           base_uri x4 (the # check, the http alternative, either GLOB loosened); 4 other cross-column checks

# stability (pristine copy)
restart: 10 sequential, 9 passed each (0.84–0.97 s); 3 parallel (restart + persistence) 55 passed each;
3 x suite in parallel 198 passed each; /tmp listing identical before and after

# real CLI from the pristine copy (temp root, free port)
GET /api/health 200 | GET / -> FRONTEND_NOT_BUILT | non-local Host 403 | SIGTERM: "Application shutdown complete."
workspace.db: journal_mode wal, integrity ok, 35 tables, [('001_init.sql',)], 8 triggers; schema_migrations.filename … NOT NULL
root = {artifacts, sources, tmp, workspace.db}

# scope
git diff d14e2311 420519cf --stat                 23 files, all under semantica/workbench/ and tests/workbench/
git diff 5795ba50… 420519cf --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'
  .kittify/config.yaml  .kittify/memory/available_tooling.md  MANIFEST.in  pyproject.toml  uv.lock   (= the set and content at d14e2311)
```
