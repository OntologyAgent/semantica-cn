# WP02 (persistence layer) — independent review, round 3 (closing verification)

- Reviewed: lane `kitty/mission-ontology-workbench-01M8K940-lane-b`, commit `ac6a3223` (cycle 2) on `b8ae6e45` on `e1192512` on `d14e2311` (WP01).
- Method: every statement below was reproduced by the reviewer — the suite, the linters, 337 mutations, nine probe scripts, the schema on SQLite 3.24.0 / 3.47.1 / 3.51.0, the real CLI. Nothing was taken from the Activity Log or the commit message without re-running; where the two disagree with what I observed, the observation is reported. Python 3.13.3, SQLite 3.47.1, toolchain `/Users/luofisher/ToolsChain/semantica-cn/.venv/bin/python`.
- Integrity: the lane is untouched — `git status` empty before and after, HEAD `ac6a3223` unchanged, SHA-256 fingerprint of the 38 tracked files under `semantica/workbench/` and `tests/workbench/` `5e2a57e8…be7dec` before and after, no file in the lane with an mtime after the review began (newest: 03:52, the commit). Mutations ran on the scratch copy `/tmp/sk-review-wp02-r3`, probes on a second pristine copy; both, the `skp3-*` workspaces they created and the four pytest session directories of this review are removed. Every run in the lane used `PYTHONDONTWRITEBYTECODE=1`, `ruff --no-cache`, `mypy --cache-dir=/dev/null`. The 22 other `sk-*` entries in `/tmp` (including the round-1/2 scratch copies and the two `sk-tmp-*` from 03:08) were left alone; the main checkout was only read.

## 1. Verdict

**CONDITIONAL PASS** — no blocking finding.

- Everything round 1 blocked on still holds. Of the 15 round-2 items: 8 are fixed and verified (1, 2 for the direct spellings, 4, 7, 8 for the named columns, 9, 10 for the named reads, 11), 3 are deliberately not changed and recorded (12, 13, 14), 3 are partly fixed (3, 5, 15) and **1 is not fixed although the commit message and Activity Log say it is (6)**. Suite, linters, packaging, real CLI, restart stability and scope are clean; 316 of my 337 mutations are red, including every brief-mandated one.
- What keeps this from a plain PASS — all cheap now, and (c) impossible after `001` is frozen:
  1. The read-only guard, patched for the second time, still has three ways through: `EXPLAIN PRAGMA foreign_keys = OFF` is applied when the statement is *prepared*; `SELECT … FROM pragma_optimize()` writes `sqlite_stat1`; `COMMIT;` (trailing semicolon) ends an `immediate()` block's transaction (findings 1–3).
  2. Finding 6 is not fixed, and three ranges added or named in cycle 2 are pinned by no test (findings 4, 5).
  3. The `001_init.sql` header now carries a wrong claim about WP24 and a split bullet (finding 7).
  4. Five statements in the commit message / Activity Log are not true as written (finding 15).

## 2. Blocking findings

None.

## 3. Non-blocking findings

Ordered by severity. Paths are relative to the lane. Probe outputs are quoted in section 6.

### 1 (medium) — `EXPLAIN PRAGMA <flag> = <value>` passes the read guard and is applied

- Where: `semantica/workbench/db/connection.py:70` (`_READ` admits any `EXPLAIN`), `:116-117`.
- What is wrong: `_is_read` classifies every `EXPLAIN` statement as a read. SQLite's flag pragmas take effect while the statement is parsed, not when the program runs — so `EXPLAIN` of the assignment applies it. Verified for `foreign_keys = OFF`, `ignore_check_constraints = ON`, `query_only = ON` (later writes then fail with "attempt to write a readonly database") and `writable_schema = ON`; the same mechanism covers the other flag pragmas by SQLite's design. The direct `PRAGMA foreign_keys = OFF` is refused (cycle-2 fix), the same effect is not.
- Reproduced on a pristine copy, guarded `conn.execute`, no transaction open:

  ```text
  conn.execute("EXPLAIN PRAGMA foreign_keys = OFF")      RAN | PRAGMA foreign_keys = 0
     INSERT … project_id = '01NOPE…' inside immediate():  ACCEPTED (row written); foreign_key_check: 1 row
  conn.execute("EXPLAIN PRAGMA ignore_check_constraints = ON")   RAN
     bad enum / 'abc' in an integer column / 26-byte BLOB id inside immediate():  ACCEPTED ×3
  control, nothing done: the same three writes were rejected (FOREIGN KEY / CHECK constraint failed)
  direct forms: REFUSED.  Same effect via "EXPLAIN QUERY PLAN PRAGMA …", mixed case, "/* reads only */ eXpLaIn …"
  EXPLAIN PRAGMA journal_mode = OFF / user_version = 7: no effect (those run in the VDBE program, which EXPLAIN does not execute)
  ```

  The second line switches off every CHECK that T008 added (typeof, ranges, enums, `json_valid`) for that connection, in later `immediate()` blocks too. The `EXPLAIN` allowance dates from cycle 1; the cycle-2 PRAGMA work did not reach it. No workbench query uses `EXPLAIN`, and nothing in the suite depends on it (`G-READ-NOPRAGMA`, which drops `EXPLAIN` from `_READ`: 197 passed).
- Expected fix: drop `EXPLAIN` from `_READ` (or admit only `EXPLAIN SELECT|VALUES`), and refuse any statement that contains the token `PRAGMA` unless it is the first keyword and parses as a read. Preferably fix findings 1–3 together with the authorizer round 2 proposed (`conn.set_authorizer`: refuse every `SQLITE_PRAGMA` that carries a value and every write action code) instead of a third pass over the regex — it classifies with SQLite's own parser.

### 2 (medium-low) — `SELECT … FROM pragma_optimize()` passes the read guard and writes to the database

- Where: `semantica/workbench/db/connection.py:70`, `:101-126` (docstring: "`SELECT`/`VALUES`/`EXPLAIN`/`TABLE` read").
- Reproduced (79 `SELECT` forms tried, each on a fresh connection):

  ```text
  SELECT * FROM pragma_optimize()        RAN | sqlite_stat1 created; schema_version 56 -> 57; page_count 100 -> 101
                                         in_transaction False/False; durable — a second plain connection sees sqlite_stat1
  also: pragma_optimize(0xfe) · WHERE arg = 0xfe · WHERE arg IS NULL · in a join with pragma_user_version / pragma_table_info ·
        as a scalar subquery SELECT (SELECT 1 FROM pragma_optimize())
  SELECT * FROM pragma_journal_mode('off'), pragma_user_version(7), pragma_writable_schema(1), … (72 more forms): read-only or
        refused by SQLite ("too many arguments", "unknown database"); PRAGMA optimize directly: REFUSED
  ```

  `PRAGMA optimize` runs `ANALYZE`, which cycle 2 correctly lists as a write — the table-valued form of the same pragma is not covered. Existing since cycle 1; harmless for data, but it is a schema change made outside `BEGIN IMMEDIATE` by a statement the guard calls a read.
- Expected fix: refuse `pragma_<name>` in a `SELECT` unless `<name>` is one of the read-only pragmas (`table_info`, `table_xinfo`, `index_list`, `index_info`, `index_xinfo`, `foreign_key_list`, `foreign_key_check`, `integrity_check`, `quick_check`, `function_list`, `pragma_list`, `module_list`) — no workbench query uses any — or the authorizer (it sees the inner `PRAGMA main.optimize=?` prepare).

### 3 (medium-low) — Round-2 finding 3 is only half closed: `COMMIT;` and comment-glued spellings end the block's transaction

- Where: `semantica/workbench/db/connection.py:181-182` (keyword taken from a whitespace split), `:183-189`, `:280-289` (`immediate()` exit paths).
- What is right now: `in_immediate` needs an open transaction (`:173`), so after *any* end of the transaction later writes are refused by the connection and by `_require_tx` — the round-2 scenario (later statements running unguarded in autocommit) is closed, and a base-class commit is pinned by a test.
- What is still wrong: inside `immediate()`,

  ```text
  REFUSED (transaction still open): COMMIT · commit · COMMIT TRANSACTION · COMMIT ; · END · END TRANSACTION · ROLLBACK TO s ·
                                   -- c\nCOMMIT · /* c */ COMMIT · COMMIT\n · COMMIT\x0c · COMMIT\xa0
  RAN, in_transaction = False afterwards:  COMMIT; · commit; · END; · COMMIT-- · COMMIT-- x · COMMIT/* x */ · END/* c */
                                           ROLLBACK; · ROLLBACK/* c */
       later conn.execute(UPDATE)  -> WriteOutsideTransaction;  repository write -> TransactionRequired   (good)
       the block then raises        -> name after the failed block: 'in-block'   (control: 'p')   — the early commit persisted
  the block returns instead         -> "block exited NORMALLY" (commit() is a no-op; immediate() raises nothing)
  SQLite's own rollback (reproduced: SQLITE_FULL via max_page_count, error swallowed in the block) -> block exits NORMALLY,
       nothing committed, no signal
  ```

  The trailing semicolon is the ordinary way to write SQL, so the refusal catches the habit-free spelling only. Round 2's second recommendation — on the normal exit path raise when `not conn.in_transaction` — was not implemented.
- Expected fix: test the keyword with `re.match(r"(COMMIT|END|ROLLBACK)\b", text)` on the comment-stripped text; on the normal exit path of `immediate()` raise `WriteOutsideTransaction` when `not conn.in_transaction`; add the glued spellings to the refused list.

### 4 (medium-low) — Round-2 finding 6 is not fixed, although reported as fixed

- Where: `tests/workbench/test_migrations.py:575-591` — unchanged in cycle 2; `plans.fingerprint` and `audit_events.entry_hash` are still probed with `"z" * 64` / `"A" * 64` only. Commit message: "hash length pinned on fingerprint and entry_hash"; Activity Log 19:52: "(6) hash length pinned on `fingerprint` and `entry_hash`".
- Reproduced: `H-HASH-LEN fingerprint` → 151 passed, `H-HASH-LEN entry_hash` → 151 passed (length half removed from each CHECK); `H-HASH-LEN content_hash` → RED.
- Expected fix: run the `"a" * 63` / `"a" * 65` cases on all three hash columns.

### 5 (low-medium) — Round-2 finding 5 is partly fixed: 28 ranges are probed and pinned, 3 of the 31 in the SQL are not

- Where: `tests/workbench/test_migrations.py:1008-1036` (`_range_checks()`), `:1041` (`assert len(RANGES) >= 28`).
- What was verified: the SQL carries 31 pinned ranges (25 integer lower bounds, 6 unit intervals). `_range_checks()` returns 28 of them — 23 integer and 5 column-level REAL; its entries are real constraints, and `test_every_pinned_range_is_enforced` drops the append-only triggers first (`:1053-1054`), so its UPDATE probes reach the CHECK: all 28 entries are RED when their range is removed (also the lower-only and upper-only variants of the unit intervals, and the `BETWEEN` upper bound via the `pipeline_stage = 10` case).
- Not probed: `proposals.step_seq >= 1` and `judgments.step_seq >= 1` (both added in cycle 2; the nullable spelling `col IS NULL OR (typeof(col) = 'integer' AND col >= n)` does not match the regex) and the lower bound of `term_maps.confidence` (table-level CHECK). Mutations `H-RANGE proposals.step_seq`, `H-RANGE judgments.step_seq`, `H-RANGE-LOW term_maps.confidence` → 151 passed each. Not equivalent: the real schema rejects `0`, `-1` and `-0.5` there (section 6, schema probe).
- The commit message's "6 survivors are guards that another constraint already enforces: the five [0, 1] ranges and the audit rowid alias" does not reproduce: all five unit intervals and `audit_events.seq >= 1` are killed in my run. They are not equivalent either — the `seq >= 1` mutant accepts `INSERT INTO audit_events (seq, …) VALUES (0, …)`, the real schema rejects it.
- Expected fix: extend the two regexes (nullable step form, table-level `CHECK (col IS NULL OR (typeof(col) IN (…) AND col >= 0.0 …`), assert `== 31`.

### 6 (low) — `TABLE` in the read list is not a statement

- Where: `semantica/workbench/db/connection.py:70`, docstring `:104`; commit message "`SELECT*/SELECT(…)/TABLE …` count as reads"; Activity Log "`TABLE t` read".
- Observed: the guard admits `TABLE identities`; SQLite has no such statement — `near "TABLE": syntax error` on 3.24.0, 3.47.1 and 3.51.0. (The round-2 report listed it as a wrongly refused read; that was the reviewer's error.) Harmless — no valid statement starts with that token — but dead code and a wrong sentence in three places.
- Expected fix: remove `TABLE` from `_READ` and from the two texts.

### 7 (low) — The `001_init.sql` header now carries a wrong WP24 claim and a split bullet — permanent once the file is frozen

- Where: `semantica/workbench/db/migrations/001_init.sql:14-22`.
- (a) The cycle-2 insertion was placed inside an existing bullet: line 14 ("the two project pointers are plain columns by the convention below;") continues at line 22 ("only ProjectRepository's transaction-only setters may change them"), which now reads as the tail of the `view_states` bullet.
- (b) Lines 20-21: "`view_states` already carries every column of Entity 31; WP24 needs no migration to extend it". The eight columns do match Entity 31's table, but Entity 31's invariant needs the record to be marked as undone, and WP24's brief (step 1) asks the repository to record `关联的运行与步骤（若有）` and `是否已撤销` — neither a run/step link nor an undone marker exists. T008 step 8 asked the header to say "待 WP24 用自己的迁移补列"; round-2 finding 15 asked for that one line. The new note says the opposite.
- Expected fix: one comment edit — move line 22 back under line 14 and replace the `view_states` note with "carries Entity 31's columns; WP24 adds its run/step link and undone marker with its own migration".

### 8 (low) — `_require_tx`'s flag semantics are still pinned by no test; `ROLLBACK TO` refused with a wrong reason

- Where: `semantica/workbench/repositories/base.py:46-56`; `tests/workbench/test_persistence.py:1001-1019`; `semantica/workbench/db/connection.py:183-189`.
- Reproduced: `G-REQUIRETX` (`open_ = self._conn.in_transaction`, i.e. any transaction accepted) → 197 passed. The new test covers a raw commit only; round 2's second case (open `BEGIN DEFERRED` / `SAVEPOINT` through `sqlite3.Connection.execute(conn, …)` and expect `TransactionRequired` from a repository) was not added.
- `ROLLBACK TO s` inside a block is refused with "the context manager ends the transaction" — `ROLLBACK TO` keeps the transaction open. Fail-closed, so harmless; the message is wrong.
- Expected fix: one test; adjust the message or let `ROLLBACK TO` through.

### 9 (low) — Fail-closed over-refusals and two allowed non-reads in the PRAGMA branch

- Refused although harmless: `PRAGMA "foreign_keys"`, `` PRAGMA `foreign_keys` ``, `PRAGMA table_list(identities)`, `PRAGMA foreign_keys; -- c`, `PRAGMA foreign_keys -- c`, `PRAGMA foreign_keys /* = */`.
- Allowed although not a read: bare `PRAGMA incremental_vacuum` (a no-op here, `auto_vacuum` is off) and `PRAGMA wal_flush` (3.47+; flushes committed WAL pages). No workbench code uses any of these.

### 10 (low) — The explicit bypasses are still undocumented; closing the connection inside a block masks the block's exception

- `conn.cursor(factory=sqlite3.Cursor)`, `sqlite3.Connection.execute/commit/rollback(conn, …)` bypass the guard (as in round 2); the `Connection` docstring (`connection.py:152-157`) says every cursor the connection hands out is guarded. (`conn.cursor(factory=None)` raises `TypeError` — not a bypass.)
- `conn.close()` inside `immediate()`: the exit path reads `conn.in_transaction` (`:283`) on a closed connection and raises `ProgrammingError`, replacing the block's own exception.

### 11 (low, optional while `001` can still change) — Typing residue beyond round-2 finding 8

- Nine ULID pointer columns with neither a `typeof` guard nor a foreign key accept a 26-byte BLOB: `projects.draft_head_snapshot_id`, `projects.published_head_version_id`, `runs.plan_id`, `runs.thread_id`, `runs.proposal_id`, `proposals.published_version_id`, `run_steps.proposal_id`, `messages.run_id`, `threads.active_input_id`.
- Integer columns without a lower bound accept negatives: `runs.suspended_step` (a step number — "step sequences are `>= 1` on every table that has one" in the commit message is not quite true), `run_steps.duration_ms`, `usage.duration_ms`, `usage.prompt_tokens`, `usage.completion_tokens`.

### 12 (low) — Schema checks outside round 2's list that no test pins (all pre-existing; found while counting)

- Boolean `IN (0, 1)` on 6 of 7 columns (only `projects.archived` is probed): `H-BOOL` 1/7 RED.
- Enum lists other than the few probed: adding `'bogus'` to `runs.status` or `'L1'` to `proposals.risk_level` → 151 passed.
- `CHECK (modeled_triples <= source_triples)` → 151 passed (round 2 named it as the protection of `modeled_triples`); `budgets.period` GLOB → 151 passed.
- The two `base_uri` checks cannot be told apart by their test cases: `https://example.org/x#` has no trailing slash, so the GLOB alone rejects it; `ftp://…` is also rejected by a loosened `http*://`. Discriminating inputs: `https://example.org/x/#/` and `httpx://example.org/x/`.

### 13 (low) — `schema_migrations.filename TEXT PRIMARY KEY` accepts NULL

- Where: `semantica/workbench/db/migrations.py:67-70`, verbatim from T007 step 2 — the SQLite quirk behind round-1 B1, in the one table the brief did not ask to harden. Reproduced: `INSERT INTO schema_migrations VALUES (NULL, 'x', 't')` is accepted. Unreachable through `migrate()` (it always writes a file name), and the next open would stop at that row (`verify_applied`, `:114-118`, looks the name up among the files — by inspection, not run); `NOT NULL` is free while the table is created from code.

### 14 (low) — Test nits introduced in cycle 2

- `test_the_immediate_flag_never_outlives_its_transaction` (`test_persistence.py:1001-1019`) writes nothing before the raw commit, so its last assertion (`name == "示例项目"`) holds whatever the commit did; the `commit()`/`rollback()` loop at `:886-892` repeats three times.
- `assert len(RANGES) >= 28` cannot notice the three unpinned ranges (finding 5); the `COMMIT`/`END`/`ROLLBACK` cases at `:886-888` cover the bare keywords only (finding 3).

### 15 (low) — Five statements of the cycle-2 commit message / Activity Log are not true as written

| Statement | Observed |
|-----------|----------|
| "commit(), rollback() and the COMMIT/END/ROLLBACK statements are refused inside immediate()" | not `COMMIT;`, `COMMIT--`, `END;`, `ROLLBACK;` … (finding 3) |
| "hash length pinned on fingerprint and entry_hash" | not pinned (finding 4) |
| "every pinned range (28) is probed below its minimum" | true for 28; the SQL has 31 (finding 5) |
| "`SELECT*/SELECT(…)/TABLE …` count as reads" / "`TABLE t` read" | `TABLE t` is a syntax error in SQLite (finding 6) |
| "6 survivors are guards that another constraint already enforces: the five [0, 1] ranges and the audit rowid alias" | not reproduced — all six killed; not equivalent in principle (finding 5) |

Everything else in the two texts was reproduced (section 5.3).

## 4. Round-2 verification table

All evidence produced in this review; probe output in section 6.

| # | Round-2 finding | Status | Evidence |
|---|-----------------|--------|----------|
| 1 | Cursors from `execute()`/`executemany()` unguarded | **fixed** | `type(conn.execute('SELECT 1'))` and the cursor from `executemany` are `semantica.workbench.db.connection.Cursor`; `.execute(INSERT)`, `.executemany(INSERT, [])`, `.executescript(…)` on them, and `conn.cursor().executemany/executescript`, all `WriteOutsideTransaction` outside and inside a block; 0 rows changed. Mutations: guard removed on `Cursor.execute` → RED (4 tests), on `Cursor.executemany` → RED (2), `Cursor.executescript` allowed → RED, `Connection.executescript` allowed → RED, `Connection.execute`/`executemany` back to the base class → RED (4 / 2), `cursor()` with the plain factory → RED (4). |
| 2 | PRAGMA assignments pass in every spelling but `name=value` | **fixed for the direct spellings** | 62 spellings (`= OFF`, `=OFF`, `= OFF`, `(OFF)`, `"foreign_keys"`, `` `foreign_keys` ``, `main.`, `--c\n=`, tabs, `/*c*/=`, trailing `;`, comment after, newline, NBSP, comments in front, `journal_mode` in 6 forms, `user_version`, `application_id`, `writable_schema`, `schema_version`, `ignore_check_constraints`, `query_only`, `wal_checkpoint` ×3, `optimize` ×2, `incremental_vacuum(n)`, `shrink_memory`, `reset_database`, `cache_size`, `max_page_count`, `page_count`, `synchronous`, …) × {`execute`, `cursor().execute`, `executemany`}: all REFUSED; `fk=1 jm=wal uv=0 …` unchanged. Mutations: value check removed, action list removed, argument check removed, "any parseable PRAGMA is a read", "unparseable PRAGMA is a read" → 5/5 RED. Docstring corrected. **Two other routes to the same effects were found and are not covered: findings 1 and 2.** |
| 3 | `_immediate` outlives its transaction | **partly fixed** | `in_immediate` now requires `in_transaction` (`G-INIMMEDIATE` → RED by the new test). `conn.commit()`, `conn.rollback()`, and `COMMIT`/`END`/`ROLLBACK` as bare tokens are refused inside the block (`G-KEYWORD`, `G-COMMIT`, `G-ROLLBACK` → RED). After a base-class commit later writes are refused and the test pins it. **Not closed:** `COMMIT;` and comment-glued spellings; nothing raised on the normal exit path after an implicit rollback (finding 3). `_require_tx` flag semantics still unpinned (finding 8). |
| 4 | "4 survivors equivalent" held for one column | **fixed** | The integer probe uses `'abc'`, `1.5`, `x'00'` over 38 columns (`checked == 38`), triggers dropped so the UPDATE reaches the CHECK; `run_steps.seq` / `tool_calls.step_seq` are probed on INSERT. Mutations: `typeof` guard removed → 30/30 RED (round 2: 26/30), whole CHECK removed → 30/30 RED (round 2: 27/30). My schema probe: `0`, `-1`, `1.5`, `'abc'`, `x'30'` rejected on INSERT for proposals, judgments, usage, tool_calls, run_steps. The "6 equivalent survivors" statement does not reproduce (finding 5). |
| 5 | 19 of 21 ranges unpinned | **partly fixed** | 31 pinned ranges in the SQL; 28 probed, 28/28 RED when removed (round 2: 2 RED of 21). Unpinned: `proposals.step_seq`, `judgments.step_seq`, lower bound of `term_maps.confidence` (finding 5). |
| 6 | Hash length pinned only on `content_hash` | **not fixed (reported fixed)** | `test_hash_columns_are_lowercase_hex` unchanged; `H-HASH-LEN fingerprint` / `entry_hash` → 151 passed (finding 4). |
| 7 | Floor 3.24.0 rejects integral REALs / numeric TEXT | **fixed (documented)** | Header `001_init.sql:16-18` states it accurately. Re-measured: 3.24.0 refuses `3.0`, `'3'`, `3.0`, `1.0`, `0.0`, `'1'`, `' 1 '`; 3.47.1 and 3.51.0 accept them as integers. |
| 8 | Typing looser than the data model | **fixed for the named columns** | `typeof(id) = 'text'` on the 24 id columns (`H-TEXT` 24/24 RED; BLOB id → `CHECK constraint failed`); `step_seq >= 1` on usage, tool_calls, judgments, proposals; `typeof(col) IN ('integer','real') AND col BETWEEN 0 AND 1` on 6 REAL columns (`H-REALTYPE` 6/6, `H-RANGE-UNIT` 6/6 RED); `'abc'`, blob, `-0.5`, `1.5`, `inf` rejected by INSERT, `1`, `0`, `0.5`, `True` accepted and stored as REAL. Residue: finding 11. |
| 9 | `verify()` returns `None` | **fixed** | `verify()` returns `True` (annotated `-> bool`), still raises `ArtifactCorrupted` / `FileNotFoundError`; all five test call sites assert `is True` (`test_artifacts.py:35,211`, `test_restart.py:173,227`); the only production caller is `put_bytes`. `F-VERIFY-NONE` → 11 failed. |
| 10 | Allow-list refuses reads | **fixed for `SELECT*FROM`, `SELECT(1)`; `WITH` deliberately refused** | Both run; `SELECT 1;`, comments in front, 40 `PRAGMA` read forms run. `WITH … SELECT` refused by design (tested); grep: no `WITH` in any workbench SQL. `TABLE t`: admitted but not a statement (finding 6). |
| 11 | Socket test writes into `/tmp` and leaks | **fixed** | `test_clear_tmp_handles_every_kind_of_leftover(tmp_path)` (`test_persistence.py:944-967`) binds the socket at a short `/tmp/sk-sock-*` path, moves it under `tmp_path`, removes the directory in `finally`. Suite + stability runs: 22 `sk-*` entries in `/tmp` before and after, no new entry in `/tmp` at all. `F-CLEARTMP-UNLINK`, `F-CLEARTMP-FOLLOW` → RED. |
| 12 | Two processes opening a fresh workspace | **deliberately not changed; disclosure accurate** | 16 trials: `{OK/OK: 3, OK/ERR: 7, ERR/OK: 6}`, 13 × `OperationalError: database is locked`; winner intact (35 tables, `001` applied, integrity ok, WAL); nothing left in `tmp/`. |
| 13 | `_require_tx` accepts any transaction on a plain connection | **deliberately not changed; recorded in the Activity Log only** | `sqlite3.connect(":memory:", isolation_level=None)` + migrate + `BEGIN DEFERRED` → `ProjectRepository.update_fields` returns without `TransactionRequired`. The `_require_tx` docstring (`base.py:47-52`) still does not mention the fallback. |
| 14 | Failed startup leaves the registry populated | **deferred to WP03; recorded** | Unchanged (`app.py:366-375`: the hook loop is outside the `try/finally`); after hook 1 the registry holds one entry. |
| 15 | Notes | **partly** | `app.py` +19/−3 recorded ✓. `checked == 38` ✓. `put_bytes` cleanup: `contextlib.suppress(OSError)` around the unlink ✓ (`F-TMP-NOFIN`, `F-TMP-ONLYEXC` → RED). Header note for WP24: replaced by the opposite claim ✗ (finding 7). Entity 9 wording: data-model issue, n.a. |

Round-1 table (B1, B2, N1–N15), re-confirmed by mutation rather than re-listed: `NOT NULL` removed from each of the 28 text key columns → 28/28 RED; `PRIMARY KEY` removed (28 column-level + 6 table-level) → 34/34 RED; 7 unique indexes (+7 de-unique'd variants), 7 inline `UNIQUE`, 6 other indexes, 8 triggers, 34 tables → all RED; the 18 cycle-1 fix mutations → 18/18 RED.

## 5. Verification checklist

### 5.1 Per-task 验证 items

| Task | Item | Status | Evidence |
|------|------|--------|----------|
| T006 | `pytest tests/workbench/test_persistence.py -q -k "connection or transaction or ulid"` passes | reproduced | `11 passed, 32 deselected` (was 10; the new flag test matches "transaction") |
| T006 | `BEGIN IMMEDIATE` → `BEGIN DEFERRED` turns the concurrent read-modify-write case red | reproduced | RED `::test_concurrent_transactions_lose_no_update` (and `::test_guard_covers_cursors_comments_cte_ddl_and_pragmas`); as in round 2 the mutation must also relax `_is_begin_immediate`, else every write is refused |
| T006 | write guard removed → "事务外写语句被拒" red | reproduced | RED for `Cursor.execute` (4 tests), `Cursor.executemany` (2), `Cursor.executescript` (1), `Connection.executescript` (1), and for `Connection.execute`/`executemany` routed back to the base class (4 / 2) — always including `::test_writes_outside_a_transaction_are_refused_but_reads_pass` or `::test_guard_covers_cursors_comments_cte_ddl_and_pragmas` |
| T007 | `pytest tests/workbench/test_migrations.py -q` passes | reproduced | `42 passed` |
| T007 | hash re-check removed → `MigrationChanged` case red | reproduced | both comparisons removed → RED `::test_changing_an_applied_file_is_a_migration_changed_error` (+ `::test_a_file_recorded_by_another_runner_is_skipped_not_replayed`); up-front check alone → RED as well now (the second test counts `applied_migrations` calls) |
| T007 | per-statement autocommit → "no half schema" red | reproduced | RED `::test_a_failing_migration_leaves_neither_half_a_schema_nor_a_record` |
| T008 | `pytest tests/workbench/test_migrations.py -q -k "schema or unique or trigger"` passes | reproduced | `24 passed, 18 deselected` |
| T008 | remove any unique constraint or trigger → red | reproduced | 7/7 unique indexes, 7/7 de-unique'd variants, 7/7 inline `UNIQUE`, 8/8 triggers, 6/6 table-level + 28/28 column-level primary keys |
| T008 | drop a table → table-set assertion red | reproduced | 34/34 |
| T009 | `pytest tests/workbench/test_artifacts.py -q` passes | reproduced | `29 passed` |
| T009 | `os.replace` → direct write → "no temp file under artifacts/" red | reproduced | RED `::test_object_is_complete_from_the_moment_it_exists` (+ `::test_a_failed_rename_leaves_no_object_and_no_temp_file`, `::test_writes_are_fsynced_before_the_rename_and_the_directory_after`, restart `temp_written`) |
| T009 | hit check removed → corrupted-object case red | reproduced | RED `::test_corrupted_object_is_an_error_not_a_silent_reuse` |
| T010 | `pytest tests/workbench/test_persistence.py -q -k "repository or audit or counter"` passes | reproduced | `24 passed, 19 deselected` |
| T010 | drop trigger, edit a row → `verify()` reports its `seq` | reproduced | `::test_audit_verify_reports_a_row_edited_behind_the_triggers` × 12 passes; `verify()` ignoring `entry_hash` → 12 failed, ignoring the link → 3, ignoring `seq` → 2 |
| T010 | `prune` resets counter → red | reproduced | RED `::test_event_numbers_never_come_from_the_retained_rows` |
| T011 | `pytest tests/workbench/test_restart.py -q` passes | reproduced | `9 passed`; 10 sequential runs (0.71–0.99 s), 3 parallel, 3 × (restart + persistence) in parallel `52 passed` each, 3 × whole suite in parallel `197 passed` each — all clean, nothing left in `/tmp` |
| T011 | `put_bytes` direct write → `[artifact.temp_written]` red | reproduced | RED `::test_artifact_and_row_survive_together_or_not_at_all[artifact.temp_written]` |
| T011 | `immediate()` auto-commit → `[row.before_commit]` "行不存在" red | reproduced | exactly the three `before_commit` cases RED: `row.before_commit`, `audit.before_commit-40`, `events.before_commit-40` |

### 5.2 Definition of Done

| Item | Status | Evidence |
|------|--------|----------|
| Six 验证 sets hold, commands and outputs logged | reproduced | section 5.1; the log summarises rather than shows output, so everything was re-run |
| Four WP02 test files green | reproduced | `123 passed` (persistence 43, migrations 42, artifacts 29, restart 9); `tests/workbench` 204, policy 14 |
| `pytest tests/workbench/guard -q`, `pytest tests/test_python_support_policy.py -q` pass; nothing outside the owned list except recorded allowances | reproduced | `11 passed`, `14 passed`; `git diff d14e2311 ac6a3223 --name-only -- . ':!semantica/workbench' ':!tests/workbench'` is empty (23 files); outside `owned_files` only `app.py` (+19/−3, recorded) and `tests/workbench/test_app_skeleton.py` (+5/−1, recorded) |
| `001_init.sql` builds Entity 1–30 in one go; table set asserted | reproduced | 34 tables, 348 columns, 13 named indexes, 8 triggers; `PRAGMA table_info` identical to `b8ae6e45` for every table (cycle 2 changed CHECK text only, in 24 id columns + term_maps, judgments, proposals, tool_calls, usage); Entities 12 and 31 spot-checked against `data-model.md`; applies whole on 3.24.0 and 3.51.0 (55 statements) |
| Conventional Commits; no real company names, no real order numbers | reproduced | `fix(WP02): …`; scan of all 5,216 added lines: no company/order/LEI-shaped/secret tokens; the only hit is `'FIBO'` as a vocabulary label in a test fixture; URLs are `https://example.org` (10) and a placeholder `https://x` |
| No UI, no demo (C-010) | n.a. | backend-only package |

### 5.3 Activity Log / commit-message claims for cycle 2

| Claim | Status |
|-------|--------|
| cursors from `execute()`/`executemany()` guarded; no `executescript` through them | reproduced |
| every PRAGMA assignment spelling, `journal_mode(DELETE)`, `wal_checkpoint`, `optimize`, `shrink_memory` refused | reproduced for the direct spellings — not through `EXPLAIN PRAGMA …` or `pragma_optimize()` (findings 1, 2) |
| `SELECT*FROM`, `SELECT(1)` read; `WITH` refused (fail-closed) | reproduced; `TABLE t` is not a statement (finding 6) |
| `in_immediate` needs an open transaction; a test pins the flag against a raw base-class commit | reproduced |
| `commit()`, `rollback()`, `COMMIT`/`END`/`ROLLBACK` refused inside `immediate()` | **not reproduced for `COMMIT;`-style spellings** (finding 3) |
| identifiers TEXT; step sequences `>= 1`; probabilities etc. numbers in `[0, 1]` or NULL; header notes | reproduced (the `view_states` note is wrong — finding 7) |
| every pinned range (28) probed; every typeof guard probed with text, number, blob; run_steps/tool_calls on INSERT | reproduced for the 28 and the 30; 3 ranges outside the 28 unpinned (finding 5) |
| hash length pinned on `fingerprint` and `entry_hash` | **not reproduced** (finding 4) |
| socket test leaves nothing under `/tmp` | reproduced |
| `verify()` returns `True`; a failed temp-file cleanup no longer hides the outcome | reproduced |
| `218 tests` | reproduced exactly (204 + 14) |
| "175 of 181 mutations caught (6 survivors … equivalent)" | **not reproduced as stated**: in my run all six named are killed; the mutation operators behind the 181 are not in the lane, so only the six could be checked (finding 5) |

### 5.4 The coordinator's Part B list

| Area | Result |
|------|--------|
| `_is_read` / `_PRAGMA` | `PRAGMA table_info(t); DELETE …` — refused (regex requires the whole text) and `sqlite3.execute` refuses a second statement anyway (`SELECT 1; COMMIT` → `ProgrammingError: You can only execute one statement at a time`). A comment holding `=` (`PRAGMA foreign_keys /* = */ = OFF`, `--c\n= OFF`) → refused. Unicode/odd whitespace: Python's `\s` covers every byte SQLite treats as whitespace; NBSP/U+2028/\x1c are matched by Python and make SQLite fail with a syntax error; zero-width space and BOM → refused. `PRAGMA writable_schema` bare → returns 0, harmless; `PRAGMA temp.<name>` → read. **Ways through: `EXPLAIN PRAGMA <flag> = v` (applied at prepare), `SELECT … FROM pragma_optimize()` (findings 1, 2).** `_READ` and `\b`: `SELECTED`, `SELECT_1`, `TABLET` are not reads; Unicode case folding (`ſELECT`) is classed as a read but is a syntax error in SQLite; no write keyword folds to SELECT/VALUES/EXPLAIN/TABLE. `TABLE` itself is dead (finding 6). |
| `_guard`'s COMMIT/END/ROLLBACK refusal | Does not break `immediate()`: `_immediate` is cleared before `commit()`/`rollback()` (`:280-289`); `G-EXIT-NO-COMMIT` → RED, suite green. `executescript`: both overrides raise unconditionally, no use in `semantica/workbench`. `COMMIT` with no transaction open falls through to the generic branch and is refused ("COMMIT outside an immediate transaction") — harmless either way. **Glued spellings pass (finding 3).** |
| `Connection.execute()` via `self.cursor()` | `row_factory` inherited (`sqlite3.Row`), `lastrowid`/`rowcount`/return type as before (now the subclass); the only behaviour change is `executescript` on a returned cursor (refused). Cost: 1.22 µs/call vs 0.57 µs for plain `sqlite3` (+0.65 µs). |
| Schema on 3.47.1 / floor / 348 columns | Suite 204 passed; no legitimate value refused — ints, bools, `1`/`0`/`True` in REAL columns accepted (probe + suite); whole suite ×3 in parallel clean; restart ×10, ×3 parallel clean. 348 columns, `table_info` identical to cycle 1. |
| `artifacts.py` `verify() -> True` | all five test call sites updated; production caller `put_bytes` only. |
| Scope | `d14e2311..ac6a3223`: 23 files, all under `semantica/workbench/` and `tests/workbench/`; `5795ba50…` excluding `kitty-specs`, `semantica/workbench`, `tests/workbench`: `.kittify/config.yaml`, `.kittify/memory/available_tooling.md`, `MANIFEST.in`, `pyproject.toml`, `uv.lock` — identical to the set at WP01's `d14e2311`. |
| Test quality | No vacuous test. `_range_checks()` parses what it looks like (23 `CHECK (typeof(col) = 'integer' AND col >= n | BETWEEN …)`, 5 column-level unit intervals), its 28 entries are real constraints, and the range test drops triggers first so its probes reach the CHECK. Weak spots: findings 3, 4, 5, 8, 14. |

## 6. Commands and key outputs (trimmed)

```text
$ cd <lane> && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD" <venv>/python -m pytest tests/workbench -q -p no:cacheprovider
204 passed, 2 warnings in 9.57s
$ … tests/test_python_support_policy.py -q          14 passed          $ … tests/workbench/guard -q          11 passed
$ … test_{persistence,migrations,artifacts,restart}.py -q               43 / 42 / 29 / 9 passed (123)
$ … -k "connection or transaction or ulid"     11 passed, 32 deselected
$ … -k "repository or audit or counter"        24 passed, 19 deselected
$ … -k "schema or unique or trigger"           24 passed, 18 deselected
$ ruff check --no-cache …   All checks passed!   black: 35 files unchanged   isort / flake8: silent
$ mypy --cache-dir=/dev/null --ignore-missing-imports semantica/workbench   Success: no issues found in 23 source files

# G  guard probe (pristine copy)
type(conn.execute('SELECT 1')) = semantica.workbench.db.connection.Cursor;  executemany cursor: Cursor
conn.execute('SELECT 1').execute(INSERT) / .executemany(INSERT, []) / .executescript(INSERT; COMMIT); conn.cursor().executemany /
  .executescript; conn.executescript                                      -> WriteOutsideTransaction; rows 1/1
62 PRAGMA assignment/action spellings x {execute, cursor, executemany}: all REFUSED; end state fk=1 jm=wal uv=0 aid=0 ws=0 …
PRAGMA incremental_vacuum / wal_flush                RAN, state unchanged      (bare, not reads)
PRAGMA "foreign_keys" / table_list(identities) / foreign_keys; -- c          REFUSED                   (harmless reads)
TABLE identities  -> OperationalError: near "TABLE": syntax error   (3.24.0 shell, 3.47.1 module, 3.51.0 shell)
inside immediate():
  COMMIT commit COMMIT\ TRANSACTION "COMMIT ;" END END\ TRANSACTION --c\nCOMMIT /*c*/COMMIT COMMIT\n COMMIT\x0c COMMIT\xa0   REFUSED; open
  COMMIT; commit; END; COMMIT-- COMMIT--x COMMIT/*x*/ END/*c*/   RAN -> in_transaction=False _immediate=True
        later write REFUSED, repository write REFUSED, name after the failed block 'in-block' (control 'p')
  ROLLBACK; ROLLBACK/*c*/                                    RAN (the block's work is discarded)
  sqlite3.Connection.commit(conn), block returns            -> block exited NORMALLY
  SQLITE_FULL via max_page_count, error swallowed in block  -> block exited NORMALLY, name 'p'
  conn.close() inside the block                             -> exit path raises ProgrammingError (masks the block's error)

# X  statements that pass as reads and change state (Part B)
EXPLAIN PRAGMA foreign_keys = OFF            RAN | PRAGMA foreign_keys = 0 | dangling project_id in immediate(): ACCEPTED
EXPLAIN PRAGMA ignore_check_constraints = ON RAN | bad enum, 'abc' in an int column, BLOB id in immediate(): ACCEPTED x3
EXPLAIN PRAGMA journal_mode = OFF / user_version = 7   RAN, no effect        direct forms: REFUSED
SELECT * FROM pragma_optimize()              RAN | sqlite_stat1 created, schema_version 56 -> 57, page_count 100 -> 101,
                                                 in_transaction False/False, visible from a second connection (7 spellings)
72 other pragma_*() SELECT forms: read-only or refused by SQLite;  SELECT load_extension(…): not authorized

# S  schema probe
34 tables, 348 columns, 13 named indexes, 8 triggers; table_info identical to b8ae6e45 for all tables
step columns (proposals, judgments, usage, tool_calls, run_steps): 0 / -1 / 1.5 / 'abc' / x'30' on INSERT -> rejected
judgments.{gate,none_probability,threshold_used,probability,confidence}, term_maps.confidence:
  'abc' / blob / -0.5 / 1.5 / inf -> rejected;  1 / 0 / 0.5 / True -> accepted, stored REAL
projects.id = 26-byte BLOB -> CHECK failed;  modeling_governance.project_id = BLOB -> FOREIGN KEY failed
ACCEPTED: runs.suspended_step = -5; run_steps/usage.duration_ms = -5; usage.prompt_tokens/completion_tokens = -5
ACCEPTED: 26-byte BLOB in the two project pointers, runs.plan_id/thread_id/proposal_id, proposals.published_version_id,
          run_steps.proposal_id, messages.run_id, threads.active_input_id
floor 3.24.0 : 55 statements; 34 tables / 13 indexes / 8 triggers; NULL key, BLOB id, 'abc', 3.0, '3', 1.5, stage 10 refused;
               stage 0 accepted
      3.51.0 : same, except 3.0 and '3' accepted (stored as integer)  — the difference the header documents
schema_migrations: INSERT … VALUES (NULL, 'x', 't') ACCEPTED
conn.execute("SELECT ?", (1,)) 1.22 us/call vs 0.57 us plain sqlite3

# N  notes
fresh workspace, 2 processes x 16 trials  -> {OK/OK: 3, OK/ERR: 7, ERR/OK: 6}; 13 x "database is locked"; winner intact
plain sqlite3.Connection + BEGIN DEFERRED -> ProjectRepository.update_fields accepted; docstring silent
verify(intact) is True; verify(corrupted) -> ArtifactCorrupted; put_bytes on it -> ArtifactCorrupted

# mutations (scratch copy; every edit verified non-trivial; each file restored and checked by SHA-256)
337 mutations: 316 RED, 21 survived            (code 56: 52 RED, 4 survived | schema 281: 264 RED, 17 survived)
  brief-mandated 13        : 13 RED   (14 mutations — executescript is refused at two levels; see section 5.1)
  cycle-1 fixes 18 + 2     : 20 RED
  guard, cycle 2 (22)      : 18 RED   survivors G-REQUIRETX (unpinned); G-READ-PREFIX, G-READ-NOPRAGMA (stricter),
                                        G-EXIT-ROLLBACK-ALWAYS (harmless).  One RED is only a non-importing mutant (quoted-name regex).
  keys        : NOT NULL 28/28, PRIMARY KEY 34/34                      RED
  structural  : triggers 8/8, unique indexes 7/7 (+7 de-unique'd), inline UNIQUE 7/7, other indexes 6/6, tables 34/34   RED
  hardening   : typeof integer 30/30, whole CHECK 30/30, typeof text 24/24, REAL typeof 6/6,
                integer ranges 21/23 (survivors proposals.step_seq, judgments.step_seq),
                unit intervals 6/6 (+ bound-only variants RED), term_maps lower bound 0/1,
                hash GLOB 3/3, hash length 1/3 (survivors fingerprint, entry_hash)
  other, pre-existing: boolean 1/7, enum 0/2, base_uri 0/2, modeled<=source 0/1, budgets.period 0/1, json 1/1

# stability (scratch copy)
restart: 10 sequential 9 passed each (0.71–0.99 s); 3 parallel 9 passed each; 3 x (restart + persistence) 52 passed each;
3 x suite 197 passed each; /tmp sk-* entries 22 before, 22 after

# real CLI from the scratch copy (temp root, free port)
GET /api/health 200 | GET / 503 FRONTEND_NOT_BUILT | non-local Host 403 | SIGTERM: "Application shutdown complete."
workspace.db: journal_mode wal, integrity ok, 35 tables, [('001_init.sql',)], 8 triggers; root = {artifacts, sources, tmp, workspace.db}

# scope
git diff d14e2311 ac6a3223 --stat                 23 files, all under semantica/workbench/ and tests/workbench/
git diff 5795ba50… --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'
  .kittify/config.yaml  .kittify/memory/available_tooling.md  MANIFEST.in  pyproject.toml  uv.lock   (= the set at d14e2311)
```
