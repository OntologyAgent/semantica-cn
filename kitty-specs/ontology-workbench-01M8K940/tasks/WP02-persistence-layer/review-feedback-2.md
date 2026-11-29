# WP02 (persistence layer) — independent review, round 2

- Reviewed: lane `kitty/mission-ontology-workbench-01M8K940-lane-b`, commit `b8ae6e45` (review cycle 1) on `e1192512` on `d14e2311` (WP01).
- Method: every statement below was reproduced by the reviewer (suite, linters, 266 mutations, 8 probe scripts plus the SQL floor scripts, the hardened schema on SQLite 3.24.0, 3.47.1 and 3.51.0). Where something is documented SQLite behaviour rather than something I observed, the text says so. Nothing was taken from the Activity Log or the commit message without re-running. Python 3.13.3, SQLite 3.47.1, toolchain `/Users/luofisher/ToolsChain/semantica-cn/.venv/bin/python`.
- Integrity: the lane is untouched and the feature worktree differs from its HEAD only by this file. `git status` is empty in the lane before and after; the SHA-256 fingerprint of the 38 tracked files under `semantica/workbench/` and `tests/workbench/` is `bb17a444…4b535` before and after; no file in the lane has an mtime inside the review window. Mutations ran on the scratch copy `/tmp/sk-review-wp02-r2` (harness `_sk_mutate.py`, logs `_sk_mutate_run*.log`, `_sk_results_*`), probes on a second pristine copy `/tmp/sk-review-wp02-r2-probe` (`_sk_probe_*.py`); both are left in place, sources identical to the lane. Every run in the lane used `PYTHONDONTWRITEBYTECODE=1`, `ruff --no-cache` and `mypy --cache-dir=/dev/null`. The temporary directories my probes and failing mutation runs created (`skp-*`, four `sk-tmp-*`) were removed; the two `sk-tmp-*` directories from 03:08 that the implementer's pre-fix runs leaked were left alone, as were all other `sk-*` entries in `/tmp`.

## 1. Verdict

**CONDITIONAL PASS** — no blocking finding.

- B1 and B2 are fixed and pinned: every text key is `NOT NULL` (27/27 removals turn a test red, a NULL key is refused on all three SQLite versions), and every primary key is asserted (34/34 removals red).
- The schema hardening changed nothing structural: compared with the round-1 schema, all 348 columns, 56 tables/indexes/triggers, 37 enum lists and every default are identical; the only difference is the 27 key columns gaining `NOT NULL`.
- 13 of the 15 round-1 non-blocking items are fixed and verified; N2 and N6 are partly fixed.
- Suite, linters, packaging, real CLI, restart stability, scope and C-004 are all clean.

What keeps this from a plain PASS — these should be fixed before the package is closed:

1. The read-only guard, the main piece of new code in `db/connection.py`, has three reproducible holes (findings 1–3), and the commit message and Activity Log describe it more strongly than it behaves ("cursors are guarded too", "assigning PRAGMAs … are refused").
2. The statement that the 4 surviving hardening mutations are equivalent holds for one of the four named columns (finding 4), and 19 of the 21 range checks are not pinned by any test, including `per_run_cap >= 0`, which cycle 1 lists as delivered (finding 5).

The remaining findings are low: optional hardening while `001_init.sql` can still change, one floor-version difference worth recording, and test hygiene.

## 2. Blocking findings

None.

## 3. Non-blocking findings

Ordered by severity. Probe scripts are in `/tmp/sk-review-wp02-r2-probe/` and run with `cd /tmp/sk-review-wp02-r2-probe && PYTHONPATH=/tmp/sk-review-wp02-r2-probe <venv>/python _sk_probe_<name>.py`. Paths below are relative to the lane.

### 1 (medium) — Cursors returned by `Connection.execute()` / `executemany()` are plain `sqlite3.Cursor`; writes and `executescript` go through them

- Where: `semantica/workbench/db/connection.py:136-148` (`execute`, `executemany` return `super().…`, whose cursor CPython builds with the default factory), `:91-105` (`Cursor`), `:156-158` (`cursor()` sets the factory only for cursors created through it).
- What is wrong: only `conn.cursor()` yields the guarded subclass. `conn.execute(...)` — the most common way to get a cursor in `sqlite3` code — returns an unguarded one, so the claim "cursors are guarded too" (commit message, Activity Log 19:10) is false for the cursors the connection itself hands out. Through them a write runs outside any transaction, and `executescript` — which T006 step 4 says is refused unconditionally because it commits a pending transaction — runs inside an open `immediate()` block.
- Reproduced (`_sk_probe_g_guard.py` section 1, `_sk_probe_x_cursor.py` for the in-block case; trimmed in section 6):

  ```text
  type(conn.execute('SELECT 1'))   : sqlite3 Cursor  guarded: False
  ALLOWED  conn.execute('SELECT 1').execute(INSERT)                      -> rows changed: 1
  ALLOWED  conn.execute('SELECT 1').executescript(INSERT; COMMIT)        -> rows changed: 1
  ALLOWED  cursor returned by conn.executemany(INSERT, []), then .execute(INSERT) outside -> rows changed: 1
  inside immediate(): conn.execute('SELECT 1').executescript(...)  RAN
      after it: in_transaction = False  in_immediate = True   (pending row committed by the script)
      next conn.execute(INSERT) autocommits; the block then raises; 3 rows persist, rollback undoes nothing
  SURVIVED  G-CURSOR-MANY    Cursor.executemany: guard removed          200 passed
  SURVIVED  G-CURSOR-SCRIPT  Cursor.executescript allowed               200 passed
  ```
- The two surviving mutations show that the cursor-level `executemany` and `executescript` overrides have no test either (`test_guard_covers_cursors_comments_cte_ddl_and_pragmas`, `tests/workbench/test_persistence.py:806-857`, exercises `conn.cursor().execute` only).
- Expected fix: build the cursor through the guard in both methods (`cursor = self.cursor(); return cursor.execute(sql, parameters)`; likewise `executemany`), and add the three cases above plus `conn.cursor().executemany(…)` and `conn.cursor().executescript(…)` to the refused list. `conn.cursor(factory=sqlite3.Cursor)` and `sqlite3.Connection.execute(conn, …)` remain explicit bypasses like `_raw`; either drop the `**kwargs` passthrough or say so in the docstring.

### 2 (medium) — Assigning PRAGMAs passes the guard in every spelling except `name=value`

- Where: `semantica/workbench/db/connection.py:70-83`. Line 83 `return len(words) < 2 or "=" not in words[1]` only looks at the second whitespace-separated token; the docstring (71–75) states "`PRAGMA x` and `PRAGMA x(v)` query", which is wrong — `PRAGMA x(v)` assigns.
- What is wrong: the commit message says "DDL and assigning PRAGMAs … are refused"; the test (`test_persistence.py:826-827`) covers only `PRAGMA journal_mode=DELETE` and `PRAGMA foreign_keys=OFF`. With one space before `=`, or the parenthesised form, the statement is treated as a read and really changes the connection or the database.
- Reproduced (`_sk_probe_g_guard.py`):

  ```text
  REFUSED  PRAGMA foreign_keys=OFF                 (control)
  ALLOWED  PRAGMA foreign_keys = OFF    -> foreign_keys now = 0
  ALLOWED  PRAGMA foreign_keys =OFF     -> foreign_keys now = 0
  ALLOWED  PRAGMA foreign_keys(OFF)     -> foreign_keys now = 0
  ALLOWED  PRAGMA "foreign_keys" = OFF  -> foreign_keys now = 0
  ALLOWED  PRAGMA main.foreign_keys = OFF
  ALLOWED  PRAGMA foreign_keys --c
  = OFF   (comment hides the '=')
  ALLOWED  PRAGMA<TAB>foreign_keys<TAB>=<TAB>OFF
  ALLOWED  PRAGMA journal_mode = DELETE / journal_mode(DELETE) / journal_mode = off / = "delete"
  ALLOWED  PRAGMA user_version = 7 ; PRAGMA application_id(7) ; PRAGMA writable_schema = ON
  ALLOWED  PRAGMA wal_checkpoint(TRUNCATE) ; PRAGMA optimize ; PRAGMA incremental_vacuum
  ```

  `PRAGMA foreign_keys = OFF` on a per-request connection switches off the foreign-key enforcement that "数据库层的约束会让违规写入直接失败" (T010 Notes) relies on for every later `immediate()` on that connection; `journal_mode = off` removes durability. The action pragmas are not queries either; `PRAGMA optimize` can run `ANALYZE` and write `sqlite_stat1` outside a transaction (SQLite's documented behaviour; I observed only that it is allowed).
- Expected fix: treat a PRAGMA as a read only when what follows the keyword is a bare, optionally schema-qualified name — e.g. `re.fullmatch(r'PRAGMA\s+(?:\w+\.)?["`\[]?\w+["`\]]?\s*;?\s*', text, re.I)` — so that `=`, `(`, comments and anything else make it a write. Add the spellings above to the refused list and correct the docstring. (A connection authorizer — `conn.set_authorizer` with only `SQLITE_SELECT`/`SQLITE_READ`/`SQLITE_FUNCTION` and value-less `SQLITE_PRAGMA` allowed while `_immediate` is false — would classify statements with SQLite's own parser and close findings 1, 2 and 10 at once, at the cost of a Python callback per prepare.)

### 3 (medium-low) — The `_immediate` flag can outlive its transaction; later statements in the block then run unguarded in autocommit mode

- Where: `semantica/workbench/db/connection.py:128` (`_guard` trusts `self._immediate` alone), `:117-124` (`in_immediate`), `semantica/workbench/repositories/base.py:53-54` (`_require_tx` trusts the flag alone), tests `test_persistence.py:860-882` (`…flag_lives_exactly_as_long_as_the_transaction` — not what is tested).
- What is wrong: anything that ends the transaction inside the block — `conn.commit()`, `conn.execute("COMMIT")`, `executescript` on a plain cursor (finding 1) — leaves the flag set. SQLite also documents that some error classes (`SQLITE_FULL`, `SQLITE_IOERR`, `SQLITE_NOMEM`, `SQLITE_BUSY`, `SQLITE_INTERRUPT`) can roll a transaction back by themselves, which would have the same effect (documented behaviour; not reproduced here). Every later statement passes `_guard` and `_require_tx`, runs with no transaction, and is not undone by the rollback at exit. `immediate()`'s promise ("commit on success, roll back on error") is void. A stray `conn.commit()` as the last line of a block is harmless and so survives review unnoticed; it only bites when something follows or fails after it.
- Reproduced (`_sk_probe_g_guard.py` section 6):

  ```text
  with immediate(conn):
      conn.execute(INSERT); conn.commit()
      after conn.commit() inside the block: in_transaction=False in_immediate=True
      conn.execute(INSERT)   # guard trusts the flag
      raise RuntimeError("boom")
  rollback at exit undid: 0 of 2 rows  -> rows added despite the exception: 2
  SURVIVED  G-REQUIRETX  _require_tx accepts any open transaction (in_transaction)   200 passed
  SURVIVED  G-INIMMEDIATE in_immediate mirrors in_transaction                        200 passed
  ```

  The two surviving mutations also show that the flag semantics of `_require_tx` — the second half of the N2 fix — are pinned by no test: replacing the flag with `in_transaction` leaves all 200 tests green (the behaviour itself is correct, see N2 in section 4).
- Expected fix: make both checks require the transaction as well: `self._immediate and self.in_transaction` in `_guard` and in `in_immediate`; on the normal exit path of `immediate()`, if `not conn.in_transaction` raise (the block closed its own transaction) instead of calling `commit()`. Add a test with `conn.commit()` in the middle of a block, and a test that opens `BEGIN DEFERRED` / `SAVEPOINT` through `sqlite3.Connection.execute(conn, …)` and expects `TransactionRequired` from a repository.

### 4 (medium-low) — "The 4 survivors are equivalent mutants" holds for one of the four named columns

- Where: Activity Log 19:11 ("the 4 survivors are columns another constraint already protects (`pipeline_stage` by `BETWEEN`, `modeled_triples` by `modeled_triples <= source_triples`, `run_steps.seq` by the composite foreign key, `audit_events.seq` by the rowid alias)"); test `tests/workbench/test_migrations.py:939-981` probes each integer column with `'abc'` through an `UPDATE` only.
- What is wrong: I built each mutant schema and inserted values the real schema rejects.
  - `audit_events.seq`: equivalent — the mutant rejects `'abc'` and `1.5` with `datatype mismatch`, stores `'7'` as integer 7 in both.
  - `run_steps.seq`: not a survivor in my run (`test_run_step_sequences_start_at_one`, `:927-936`, inserts `'abc'` and goes red), and not equivalent — the composite foreign key does reject the integer test's probe (`UPDATE` of the referenced row → `FOREIGN KEY constraint failed`), but an `INSERT` of `'abc'` or `1.5` into an unreferenced row is accepted by the mutant and stored as text/real (`_sk_probe_fk_mutant.py`).
  - `pipeline_stage`: not equivalent — the mutant accepts `1.5`, `'1.5'` and `0.5` (REAL), which the real schema rejects.
  - `import_censuses.modeled_triples`: not equivalent — the mutant accepts `7.5` with `source_triples = 10`; with the whole CHECK removed it also accepts negatives.
- Reproduced (`_sk_probe_s2_schema.py` section S3):

  ```text
   -- run_steps.seq (claimed: protected by the composite foreign key)
      mutant rejects  UPDATE of the referenced row to 'abc' (the test's probe)   FOREIGN KEY constraint failed
      MUTANT ACCEPTS  INSERT run_steps seq='abc' (nothing references it)   stored: text
      MUTANT ACCEPTS  INSERT run_steps seq=1.5                             stored: real
   -- projects.pipeline_stage (claimed: protected by BETWEEN)
      mutant rejects  'abc'            MUTANT ACCEPTS  1.5 / '1.5' / 0.5   stored: real
   -- import_censuses.modeled_triples (claimed: protected by modeled <= source)
      mutant rejects  'abc'            MUTANT ACCEPTS  7.5                 stored: real
   -- audit_events.seq (claimed: protected by the rowid alias)
      mutant rejects  'abc', 1.5       MUTANT ACCEPTS  '7'  stored: integer   (= real schema)
  H-TYPEOF: 26 of 30 killed; survivors pipeline_stage, import_censuses.modeled_triples (not equivalent),
            audit_events.seq, tool_calls.step_seq (equivalent)
  H-CHECK : 27 of 30 killed; survivors import_censuses.modeled_triples, audit_events.seq (not equivalent),
            tool_calls.step_seq (equivalent)
  ```

  The schema as shipped is correct; only the tests do not pin these guards, and the log overstates.
- Expected fix: probe every integer column with `1.5` as well as `'abc'`, and probe by `INSERT` of an unreferenced row (or by `UPDATE` of a row nothing references); correct the Activity Log sentence.

### 5 (medium-low) — 19 of the 21 range checks are not pinned by any test

- Where: `tests/workbench/test_migrations.py` — only `test_run_step_sequences_start_at_one` (`run_steps.seq >= 1`) and the `pipeline_stage = 10` case in `test_json_enum_and_boolean_columns_reject_bad_values` cover a range.
- Reproduced (`H-RANGE` mutations: delete the `AND col >= n` / `AND col BETWEEN …` clause): all green for `projects.default_min_occurrences`, `import_censuses.source_triples`, `import_censuses.modeled_triples`, `proposals.evidence_version`, `decisions.evidence_version`, `execution_grants.evidence_version`, `evidence_versions.version`, `runs.cursor`, `run_steps.attempts`, `tool_calls.duration_ms`, `messages.seq`, `messages.through_event_seq`, `judgments.thought_tokens`, `judgments.latency_ms`, `usage.attempt`, `delegation_grants.per_run_cap`, `event_counters.last_seq`, `event_log.seq`, `audit_events.seq`. `per_run_cap >= 0` is listed as cycle-1 hardening; `event_counters.last_seq >= 0` is quoted verbatim in T008 step 6.
- Expected fix: one data-driven test in the style of the integer one — for each integer column with a lower bound, `bound - 1` (and for `BETWEEN`, the upper bound `+ 1`) must raise.

### 6 (low) — The `length(…) = 64` half of the hex checks is pinned only on `snapshots.content_hash`

- Where: `tests/workbench/test_migrations.py:555-591`; columns `plans.fingerprint` (`001_init.sql:251`), `audit_events.entry_hash` (`:528`).
- Reproduced: `H-HASH-LEN fingerprint length check removed` and `H-HASH-LEN entry_hash length check removed` → `81 passed` (the `NOT GLOB` halves are pinned: 3/3 red).
- Expected fix: run the `a * 63` / `a * 65` cases on all three columns.

### 7 (low) — On the declared floor (SQLite 3.24.0) the new `typeof` guards also reject integral REALs and numeric TEXT

- Where: `semantica/workbench/db/migrations/001_init.sql` (30 `typeof(col) = 'integer'` clauses); Activity Log 19:11 ("direct probes on 3.24.0 reject a NULL key, text in an integer column and a non-hex hash").
- What is wrong: the floor probes are accurate, but on 3.24.0 the `typeof` guards also reject integral REALs and numeric TEXT — consistent with the CHECK being evaluated before column affinity is applied, so `typeof()` sees `real`/`text`. The schema therefore behaves differently per engine for a value class the round-1 schema accepted everywhere. Plain `int` values are fine on every engine (verified on all three; what the repositories pass — Python `bool` is bound as an integer and was verified on 3.47.1); the difference is fail-closed and only reachable through a `float`/`str` in an integer column.
- Reproduced (`/tmp/sk-review-wp02-r2-probe/_sk_floor/probe4.sql` on `/tmp/sk-wp/sqlite-floor/bin/sqlite3` and `/usr/bin/sqlite3`):

  ```text
  3.24.0 : pipeline_stage 1, 0 accepted; 3.0 REJECTED; '3' REJECTED; '3.0' REJECTED
           last_seq 1 accepted; 1.0, 0.0, '1', ' 1 ' REJECTED
  3.51.0 : all of the above accepted and stored as integer; 1.5 and 'abc' rejected
  3.47.1 : same as 3.51.0 (probe S1)
  ```

  Reproduced as claimed on both engines: the file applies whole (55 statements by the runner's splitter), 34 tables, 13 named indexes, 8 triggers, NULL key refused, `'abc'` in an integer column refused, uppercase and 63-character hashes refused, `NOT GLOB '*[^0-9a-f]*'` identical, triggers refuse `UPDATE`/`DELETE` with a row present, counter UPSERT works.
- Expected fix: none in code; add the integral-REAL/numeric-TEXT rows to the floor note (or raise the floor) so the difference is a recorded decision.

### 8 (low, optional while `001_init.sql` can still change) — Typing left looser than the data model

- REAL columns have no check at all: `judgments.probability`, `confidence`, `gate`, `none_probability`, `threshold_used` (`001_init.sql:356-365`) accept `'abc'` (stored as text), a BLOB, `-1.0` and `inf` (`_sk_probe_s2_schema.py` S2). `probability` and `confidence` are probabilities by the data model.
- `CHECK (length(id) = 26)` admits a 26-byte BLOB — `identities.id` accepts 26 NUL bytes (`:39`, every `id`); the hex checks admit a BLOB of 64 ASCII hex bytes (`audit_events.entry_hash` stored as `blob`).
- Step-number columns without the new lower bound: `usage.step_seq` (`:374`, and it has no foreign key to `run_steps`), `judgments.step_seq` (`:351`), `proposals.step_seq` (`:155`) accept `0` and `-1`, while `run_steps.seq` now starts at 1.
- Expected fix if wanted: `typeof(x) IN ('integer','real') AND x BETWEEN 0 AND 1` on the two probabilities; `typeof(id) = 'text'` next to the length checks; `step_seq IS NULL OR step_seq >= 1`. Each needs a table rebuild later, hence "now is cheaper".

### 9 (low) — `ArtifactStore.verify()` returns `None` on success; T009 step 3 specifies `verify(hash) -> bool`

- Where: `semantica/workbench/artifacts.py:137-147`; Activity Log 19:10 ("N11 `verify()` returns `None`").
- What is wrong: round 1 offered "document or return `False`"; the implementer documented and changed the annotation, which closes N11 but leaves the prompt's contract behind. A later package that follows the prompt and writes `if not store.verify(h): …` treats every intact object as broken, and `assert store.verify(h)` fails on a healthy store. No caller in the repository is affected (the only callers are tests, all `is None`).
- Expected fix: return `True` on success and keep raising on mismatch/absence — satisfies both the prompt and N11 — or record the deviation where WP07/WP09/WP11 will read it.

### 10 (low) — The allow-list refuses some reads (fail-closed)

- Where: `semantica/workbench/db/connection.py:44,70-83`.
- Reproduced (`_sk_probe_g_guard.py` section 3): `WITH x AS (SELECT 1) SELECT * FROM x`, `SELECT*FROM identities`, `SELECT(1)`, `TABLE identities` and a BOM-prefixed `SELECT` all raise `WriteOutsideTransaction: "WITH outside an immediate transaction"` and the like. No repository query uses `WITH` (grep: none in `semantica/workbench`), so nothing is broken today.
- Consequence: later packages cannot run a CTE read outside a transaction; inside `immediate()` a read takes the write lock, against "纯读取不进事务" (`data-model.md` §事务边界). Expected fix: accept `WITH` when no top-level `INSERT`/`UPDATE`/`DELETE`/`REPLACE` follows, and match the first token with a regex instead of `split()`; or use the authorizer (finding 2).

### 11 (low) — `test_clear_tmp_handles_every_kind_of_leftover` writes into the system `/tmp` and leaks when it fails

- Where: `tests/workbench/test_persistence.py:906-925` (`tempfile.mkdtemp(prefix="sk-tmp-", dir="/tmp")`, line 913; cleanup only on the success path, line 924). The brief asks for `tmp_path` throughout.
- Reproduced: the test failed in four of my mutation runs (`F-CLEARTMP`, `F-CLEARTMP2`, twice each) and each failure left `/tmp/sk-tmp-*` containing `dir dirlink fifo file link socket`; I removed those four. The two from 03:08 (`/tmp/sk-tmp-6awq34ui`, `-arho2b83`, each holding only `fifo socket`) were left by runs of the pre-fix code three minutes before the fix commit — they contain exactly the two entries the old `clear_tmp` could not remove, which is also the evidence that this test did fail before the fix.
- Expected fix: create the directory under `tmp_path` (or a short `mkdtemp(dir="/tmp")` removed in a `finally`, which also meets macOS's socket-path limit).

### 12 (low) — N6 residue: two processes opening a fresh workspace at the same instant

- Where: `semantica/workbench/db/connection.py:162` (`_raw("PRAGMA journal_mode=WAL")` at `:178`). Disclosed by the implementer ("Not addressed … fail-closed").
- Reproduced (`_sk_probe_m6.py`, 12 trials of two processes): `{('OK','OK'): 4, ('OK','ERR'): 6, ('ERR','OK'): 2}`; failure `OperationalError: database is locked @ connection.py:162`; the winner's workspace intact (35 tables, `001` applied, integrity ok). On a warm database the runner is now race-free (N6 in section 4).
- Expected fix (optional): retry the WAL switch for up to the busy timeout.

### 13 (low) — `_require_tx` accepts any open transaction on a plain `sqlite3.Connection`

- Where: `semantica/workbench/repositories/base.py:53-54` (`flagged is None` → `in_transaction`).
- Reproduced (`_sk_probe_n_round1.py` N2b): `sqlite3.connect(":memory:", isolation_level=None)` + `migrate` + `BEGIN DEFERRED` → `ProjectRepository.update_fields(...)` returns without `TransactionRequired`.
- Expected fix: say so in the docstring (the repositories are typed for `sqlite3.Connection`), or refuse a connection without `in_immediate`.

### 14 (low) — A failed startup leaves the workspace registry populated and skips the shutdown hooks

- Where: `semantica/workbench/app.py:365-375` — the `STARTUP_HOOKS` loop (`:367-368`) is outside the `try/finally`, so when a later hook raises, `close_workspace` never runs.
- Reproduced (`_sk_probe_l_lifecycle.py` L2, WP03's hook made to raise): `startup raised RuntimeError`; `registry entries left after the failed startup: 1`; `current_workspace()` returns the stale workspace; DB routes answer 503 because `app.state.workbench` is never set (fail-closed). Irrelevant for a real process exit, visible in test sessions and multi-app processes. WP01's file; defer or note for WP03.

### 15 (low) — Notes

- `semantica/workbench/app.py` is +19/−3 against the "不超过 5 行" allowance; recorded in the Activity Log ("about 20 lines") — fine.
- `001_init.sql` header (`:28-36`) still carries no note that WP24 extends `view_states` by its own migration (T008 step 8 asked for one). Entity 31's invariant "恢复原状后该记录标记为已撤销" needs a column that does not exist, so WP24 will add one; the choice to follow Entity 31 is recorded in the Activity Log only. One comment line, and only now is it cheap.
- `test_every_integer_column_rejects_non_numeric_text` asserts `checked >= 25` (`test_migrations.py:981`) while 38 columns are probed; the bound would not notice thirteen columns dropping out.
- `put_bytes` cleanup (`artifacts.py:121-124`): if `tmp.unlink` itself raises after a successful rename, `put_bytes` raises although the object is stored; if it raises while another error propagates, it masks that error and the temp file stays (simulated only). `contextlib.suppress(OSError)` around the unlink on the success path, and only unlink when no exception is in flight, would avoid both.
- `data-model.md` Entity 9 is titled "只增不改" but `decisions.superseded` must be updated; the schema (no trigger on `decisions`) follows the prompt's list of three tables and is the only reading that lets `superseded` flip. A data-model wording issue, not a WP02 defect.

## 4. Round-1 verification table

| Item | Status | Evidence (all reproduced in this review) |
|------|--------|------------------------------------------|
| B1 NULL text keys | **fixed** | `PRAGMA table_info` over 34 tables: 43 key columns, 42 `NOT NULL`, the one exception `audit_events.seq INTEGER` (rowid alias). `INSERT INTO identities … VALUES (NULL, …)` → `NOT NULL constraint failed: identities.id` on 3.47.1, 3.24.0 and 3.51.0. Removing `NOT NULL` on each of the 27 text keys: 27/27 RED (26 in `test_every_primary_key_is_declared_not_null_and_enforced`, 1 in `test_json_enum_and_boolean_columns_reject_bad_values`). |
| B2 unpinned primary keys | **fixed** | `test_migrations.py:633-685` asserts declared key columns, `NOT NULL`, a duplicate row and a NULL key for all 34 tables. Removing `PRIMARY KEY` (28 column-level + 6 table-level): 34/34 RED. |
| N1 `INSERT OR IGNORE` | **fixed** | `snapshots.py:54` plain `INSERT`. In a transaction, `content_hash='abc'`, uppercase hash, `kernel_version=None`, `created_at=None`, bad enum, `id='short'`, `id=None`, dangling `project_id` each raise `IntegrityError`; 0 rows. Mutation `INSERT → INSERT OR IGNORE`: RED. |
| N2 guard breadth, `_require_tx` | **partly fixed** | Refused now (probe): `conn.cursor().execute(INSERT)`, leading `--`/`/* */` comments, `WITH … UPDATE/DELETE`, `SAVEPOINT`, `BEGIN`, `BEGIN DEFERRED`, `BEGIN TRANSACTION`, `DROP/CREATE/ALTER`, `VACUUM`, `PRAGMA name=value`, empty statement; comment stripping, case folding, BOM and Unicode whitespace, multi-statement `execute`, `EXPLAIN`, `VALUES`, non-`str` SQL are sound (refused or rejected by SQLite). `BEGIN DEFERRED`, `BEGIN` and `SAVEPOINT s` opened through the base class: `update_fields`, `set_draft_head`, `get_locked`, `audit.append`, `events.append`, `identities.insert` all raise `TransactionRequired`; a raw `INSERT` raises `WriteOutsideTransaction`. Not fixed: the cursors `conn.execute()` returns, PRAGMA spellings, flag lifetime (findings 1–3); `_require_tx` logic unpinned (finding 3). |
| N3 tamper tests | **fixed** | `TAMPERS` covers the 12 non-`seq` hashed fields with a guard test; my probe tampers all 13 behind dropped triggers: each reported at `seq 3` ("entry_hash does not match the row"; `prev_hash` also "does not link"); deleted row, renumbered row and a forged appended row reported. Mutations M07a/M07b RED. |
| N4 counter vs retained rows | **fixed** | `test_event_numbers_never_come_from_the_retained_rows`; probe: 16 events, prune all, 0 retained, counter 16, next number 17 (`MAX(seq)+1` would be 1). Mutation counter → `MAX(seq)+1`: RED. |
| N5 `updated_at` | **fixed** | `projects.py:103-128` requires `now=` and stamps `updated_at`; probe confirms; `updated_at` is still not directly editable (`ValueError`). Mutation: RED. |
| N6 concurrent open | **partly fixed** | Re-read inside each file's transaction (`migrations.py:138-143`): real 4-runner race over 3 pending files on a warm database → 4 × OK, one runner applied, three skipped, nothing replayed; another runner's different digest → `MigrationChanged`, connection clean; `continue` inside `with immediate(conn)` commits cleanly. Mutation F-REREAD RED; replay-without-`continue` RED. Remaining: the first open of a fresh workspace (finding 12), disclosed. |
| N7 FIFO/socket, symlinked `tmp/` | **fixed** | `clear_tmp` on `{dir, file, link, dirlink, fifo, socket}` → 6 removed, nothing left, targets intact; `tmp/ → elsewhere` → `WorkspaceError`, `elsewhere` intact, workspace root not populated. Mutations (rmtree everything; follow symlinks; accept symlinked `tmp/`): 3/3 RED. |
| N8 temp file leak | **fixed** | `artifacts.py:121-124`; probe: no temp file after the concurrent-hit path (also when the twin is corrupted → `ArtifactCorrupted`, temp removed), after failed `replace`/`fsync`/`open`/`write`. Mutations (no `finally`; cleanup only on exception): 2/2 RED. |
| N9 restart gaps | **fixed** | Marker equality `REACHED {point}` (`test_restart.py:146-147`); identity, project, marker snapshot with object and `draft_head` committed before every injection (`CHILD`, lines 93–105; `_committed_state` 171–182); every object under `artifacts/`, orphan or not, re-hashed (226–228); `COMMITTED = 40`; real `os.kill(os.getpid(), signal.SIGKILL)` (70–73), exit status `-9` asserted. |
| N10 closing, fsync order, indexes | **fixed** | Request connection closed on success and on handler error (`connection.py:342-345`, `test_persistence.py:754-759`); write → file fsync → rename → open dir → dir fsync asserted (`test_artifacts.py:165-203`); the 13 named indexes asserted (`test_migrations.py:206-223`). Mutations (no close; no file fsync; no dir fsync; fsync reordered): 4/4 RED. |
| N11 `verify` / `ref` shape | **fixed by documenting** | `verify()` annotated `-> None`, raises `ArtifactCorrupted`/`FileNotFoundError`; `ref()` validates (`ArtifactKeyError` for 6 bad inputs). Deviation from the T009 `-> bool` letter, see finding 9. Mutations RED. |
| N12 ULID backwards clock | **fixed** | `ids.py:45-49` pins `ms` to the last handed out; probe: 20 unique, generation order = lexical order after a 5 s and a further 10 s step back. Mutation RED. |
| N13 scope notes | **fixed / recorded** | `app.py` overage recorded; `view_states` follows Entity 31 and `tmp/` naming recorded; the documented `-k` selections now reach the tests (`-k "connection or transaction or ulid"` 10 passed, `-k "repository or audit or counter"` 24 passed). Still open: header note for WP24 (finding 15). |
| N14 typing | **fixed for integers** | 38 `INTEGER` columns, every one has `typeof … = 'integer'` or an `IN (…)`; 3 hash columns lowercase hex; `run_steps.seq >= 1`; `per_run_cap >= 0`; `find_by_key_hash` gone (no reference anywhere). No legitimate value is refused on 3.47.1/3.51.0 (`int`, `bool`, `3.0`, `'3'`, `' 3 '`, `'3.0'` stored as integer). Residual: REAL/BLOB/step columns (finding 8), unpinned ranges (finding 5), floor difference (finding 7). |
| N15 lifecycle | **fixed** | `app.state.workbench` is `None` before the shutdown hook runs (probe L1: hook sees `None`, registry 1 → 0); an in-flight request keeps its own connection and completes (L3); `write_tx` savepoint note in its docstring (`connection.py:215-220`); the second-open premise is documented (`:263-270`). New residue: failed startup (finding 14). |

## 5. Verification checklist

### 5.1 Per-task 验证 items

| Task | Item | Status | Evidence |
|------|------|--------|----------|
| T006 | `pytest tests/workbench/test_persistence.py -q -k "connection or transaction or ulid"` passes | reproduced | `10 passed, 32 deselected` |
| T006 | `BEGIN IMMEDIATE` → `BEGIN DEFERRED` turns the concurrent read-modify-write case red | reproduced | RED `::test_concurrent_transactions_lose_no_update` — the mutation must also relax `_is_begin_immediate`, otherwise every write is refused and the test fails for a different reason |
| T006 | write guard removed → "事务外写语句被拒" red | reproduced | RED separately for `execute`, `executemany`, `executescript`: `::test_writes_outside_a_transaction_are_refused_but_reads_pass` |
| T007 | `pytest tests/workbench/test_migrations.py -q` passes | reproduced | `39 passed` |
| T007 | hash re-check removed → `MigrationChanged` case red | reproduced | RED with both comparisons removed (`::test_changing_an_applied_file_is_a_migration_changed_error`). With only the up-front comparison removed the suite stays green because the in-transaction comparison (`migrations.py:141-142`) catches the same case — a second line of defence, not a gap |
| T007 | per-statement autocommit → "no half schema" red | reproduced | RED `::test_a_failing_migration_leaves_neither_half_a_schema_nor_a_record` |
| T008 | `pytest tests/workbench/test_migrations.py -q -k "schema or unique or trigger"` passes | reproduced | `24 passed, 15 deselected` |
| T008 | remove any unique constraint or trigger → red | reproduced | 8/8 triggers, 7/7 unique indexes, 7/7 inline `UNIQUE` |
| T008 | drop a table → table-set assertion red | reproduced | 34/34 |
| T009 | `pytest tests/workbench/test_artifacts.py -q` passes | reproduced | `29 passed` |
| T009 | `os.replace` → direct write → "no temp file under artifacts/" red | reproduced | RED `::test_object_is_complete_from_the_moment_it_exists` (`direct write to …/artifacts/06/…`) |
| T009 | hit check removed → corrupted-object case red | reproduced | RED `::test_corrupted_object_is_an_error_not_a_silent_reuse` |
| T010 | `pytest tests/workbench/test_persistence.py -q -k "repository or audit or counter"` passes | reproduced | `24 passed, 18 deselected` |
| T010 | drop trigger, edit a row → `verify()` reports its `seq` | reproduced | `::test_audit_verify_reports_a_row_edited_behind_the_triggers` × 12 passes; M07a/M07b RED; probe 13/13 |
| T010 | `prune` resets counter → red | reproduced | RED `::test_event_numbers_come_from_a_counter_that_prune_never_touches` |
| T011 | `pytest tests/workbench/test_restart.py -q` passes | reproduced | `9 passed`; 10 sequential runs (0.71–0.84 s), 3 parallel, 5 parallel mixed with persistence — all clean |
| T011 | `put_bytes` direct write → `[artifact.temp_written]` red | reproduced, with the same nuance as round 1 | all 9 cases RED; `artifact.temp_written` fails at `wait_for_line` ("child never printed 'REACHED'", the patched `os.replace` is no longer called) and at `test_restart.py:212` `assert False is True` |
| T011 | `immediate()` auto-commit → `[row.before_commit]` "行不存在" red | reproduced | now without neutralising anything else, exactly the three `before_commit` cases fail: `test_restart.py:222` `assert ['1f67c2…'] == []`, `:245` and `:273` `assert 41 == 40` |

### 5.2 Definition of Done

| Item | Status | Evidence |
|------|--------|----------|
| Six 验证 sets hold, commands and outputs logged | reproduced | section 5.1; the log summarises rather than shows output, so everything was re-run |
| Four WP02 test files green | reproduced | `119 passed` (persistence 42, migrations 39, artifacts 29, restart 9) |
| `pytest tests/workbench/guard -q`, `pytest tests/test_python_support_policy.py -q` pass; nothing outside the owned list except recorded allowances | reproduced | `11 passed`, `14 passed`; `git diff d14e2311 b8ae6e45 --name-only -- . ':!semantica/workbench' ':!tests/workbench'` is empty; outside `owned_files` only `app.py` (+19/−3, recorded) and `tests/workbench/test_app_skeleton.py` (recorded) |
| `001_init.sql` builds Entity 1–30 in one go; table set asserted | reproduced | 34 tables asserted exactly; 348 columns; identical to the round-1 schema except the 27 `NOT NULL`; 56/56 structural mutations RED, 61/61 key mutations RED |
| Conventional Commits; no real company names, no real order numbers | reproduced | `fix(WP02): …`; scan of all 4,898 added lines: no company/order/LEI-shaped/secret tokens, no `examples/fibo-lei`; URLs are `example.org` only |
| No UI, no demo (C-010) | n.a. | backend-only package |

### 5.3 Activity Log claims for cycle 1

| Claim | Status |
|-------|--------|
| `214 passed` | reproduced exactly (200 in `tests/workbench` + 14 policy) |
| ruff, black, isort, flake8, mypy clean | reproduced (35 files black, 23 files mypy) |
| Mutations "28/28 code, 61/61 schema" | consistent: all 18 cycle-1 fix mutations and 12 of 13 mandated ones RED in my set; 61 key and 56 structural schema mutations RED |
| Hardening "52/56 — the 4 survivors are equivalent" | **not reproduced as stated** — see finding 4: one of the four named columns is a genuine equivalent, two are non-equivalent survivors, one is not a survivor; ranges were outside that count (finding 5) |
| Floor 3.24.0 and 3.51.0: 55 statements, NULL key, text in integer column, non-hex hash refused | reproduced — plus one unreported difference (finding 7) |
| sdist and wheel carry `db/migrations/001_init.sql` | reproduced (`tests/workbench/test_packaging.py` 4 passed, builds sdist → wheel) |
| real CLI: health 200, `/` 503 `FRONTEND_NOT_BUILT`, `workspace.db` WAL, 35 tables, integrity ok | reproduced from the tree, plus graceful `SIGTERM` shutdown and 403 for a non-local `Host` |
| first-open race "not addressed" | reproduced — the disclosure is accurate (finding 12) |

### 5.4 The coordinator's Part B list

| Area | Result |
|------|--------|
| `connection.py` guard | comment stripping agrees with SQLite's tokenizer for the first keyword (line and block comments, nested-looking and quote-containing forms all refused); case folding, Unicode whitespace, BOM, zero-width characters are fail-closed; multi-statement `execute` is refused by `sqlite3` itself; `EXPLAIN`, `EXPLAIN QUERY PLAN`, `VALUES` only read; `executemany` with a non-DML statement is refused by `sqlite3`; nesting raises before the flag is touched; nothing can fail between `BEGIN IMMEDIATE` and the flag assignment; the flag is reset on both exits (mutations RED); `_raw` is used by `connect()` only. Defects: findings 1, 2, 3, 10, 12. |
| `migrations.py` re-read | correct for another runner's identical file (skip, no replay), a different digest (`MigrationChanged`, clean connection), and a real four-runner race; `continue` commits cleanly; a file becoming applied between the up-front check and another file's transaction is honoured because every file re-reads. A gap in the applied set (`002` recorded, `001` missing) is replayed and then fails closed on `table a already exists`. |
| `001_init.sql` hardening | no legitimate value refused on 3.47.1/3.51.0; `NOT GLOB '*[^0-9a-f]*'` behaves identically on 3.24.0; nullable step columns accept `int`/`None`/`1.0`; engine difference on 3.24.0 (finding 7); `run_steps.seq >= 1` and `per_run_cap >= 0` match the data model; other step columns lack the bound (finding 8). |
| `artifacts.py` | temp file removed on every exit; `verify()` callers are tests only; `ref()` has no production caller yet; masking nit (finding 15). |
| `repositories/` | no `commit`/`rollback`/`close`/`executescript`; every write and guarded read calls `_require_tx` (14 of 14); `update_fields(now=)` has test callers only; `find_by_key_hash` has no reference; every SQL f-string interpolates constant column lists or whitelisted names. Plain-connection fallback: finding 13. |
| `app.py` | `workbench = None` precedes the shutdown hooks; in-flight requests are unaffected (uvicorn runs lifespan shutdown after they finish); failed startup: finding 14. |
| Restart tests | real children, `SIGKILL`, exact marker, committed marker state, orphan re-hash, 40 units; no flakiness in 18 runs incl. 8 under load. |
| Security, C-004, scope | clean: no `print`/logging in the WP02 modules, identities store a hash only (`insert` refuses anything shorter than 32 characters), no secrets/company names/order numbers in the diff, scope confined to the two directories. |
| Test quality | no vacuous assertion found in the new tests (the round-1 `set_pointers` one is gone); weak spots: findings 1, 3, 4, 5, 6, 11, 15. |

## 6. Commands and key outputs (trimmed)

```text
$ cd <lane> && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD" <venv>/python -m pytest tests/workbench -q -p no:cacheprovider
200 passed, 2 warnings in 9.18s
$ … -m pytest tests/test_python_support_policy.py -q -p no:cacheprovider        14 passed
$ … -m pytest tests/workbench/guard -q -p no:cacheprovider                       11 passed
$ … -m pytest tests/workbench/test_{persistence,migrations,artifacts,restart}.py -q   119 passed (42 / 39 / 29 / 9)
$ … -k "connection or transaction or ulid"   10 passed, 32 deselected
$ … -k "repository or audit or counter"      24 passed, 18 deselected
$ … -k "schema or unique or trigger"         24 passed, 15 deselected
$ ruff check --no-cache semantica/workbench tests/workbench      All checks passed!
$ black --check …            35 files would be left unchanged.      isort --check-only …   (no output)
$ flake8 --max-line-length=88 --extend-ignore=E203,W503 semantica/workbench   (no output)
$ mypy --cache-dir=/dev/null --ignore-missing-imports semantica/workbench      Success: no issues found in 23 source files

# mutations (scratch copy): python _sk_mutate.py <group>; each file restored byte-for-byte and verified
  266 mutations: 231 RED, 35 survived
  code (brief-mandated)        13: 12 RED       survivor M03a (up-front digest check alone; the in-tx check catches it)
  fix (cycle-1 fixes)          18: 18 RED       OR IGNORE, MAX(seq)+1, ULID, applied-set re-read ×2, updated_at, temp cleanup ×2,
                                                   clear_tmp ×2, symlinked tmp, ref, verify, shutdown, close, fsync ×3
  guard                        30: 24 RED       survivors Cursor.executemany, Cursor.executescript (finding 1);
                                                   G-REQUIRETX, G-INIMMEDIATE (finding 3); two stricter harmless ones
  keys: NOT NULL ×27, PRIMARY KEY ×34        61: 61 RED
  structural: triggers 8, unique indexes 7, inline UNIQUE 7, tables 34   56: 56 RED
  hardening: typeof 30 (26 RED), whole CHECK 30 (27 RED), range 21 (2 RED), hash 7 (5 RED)

# G  guard probe (_sk_probe_g_guard.py)
conn.execute('SELECT 1').execute(INSERT)                              ALLOWED, 1 row
conn.execute('SELECT 1').executescript(...) inside immediate()        RAN; in_transaction=False in_immediate=True
PRAGMA foreign_keys = OFF / =OFF / (OFF) / "foreign_keys" = OFF        ALLOWED, foreign_keys = 0
PRAGMA journal_mode=DELETE (control)                                  REFUSED
WITH … SELECT / SELECT*FROM t / SELECT(1) / TABLE t                   REFUSED (reads, fail-closed)
conn.commit() inside the block, then INSERT, then raise               2 rows persist; rollback undid 0

# X  cursor returned by conn.execute() inside an open block (_sk_probe_x_cursor.py)
inside the block: in_transaction = True in_immediate = True
conn.execute('SELECT 1').executescript(INSERT; ...)                   RAN
after it: in_transaction = False in_immediate = True | rows: 2
next conn.execute(INSERT) autocommits; block raises                   rows after the failed block: 3

# M  migration runner (_sk_probe_m_migrations.py)
another runner, different digest   -> MigrationChanged: migration '002_b.sql' changed …; connection clean
another runner, same digest        -> returned []; table not replayed; in_transaction False
4 runners × 3 pending files        -> 4 x OK; applied 6/6; tables t0..t5
first open, 2 processes, 12 trials -> {OK/OK: 4, OK/ERR: 6, ERR/OK: 2}  database is locked @ connection.py:162

# S  schema (_sk_probe_s2_schema.py)
typeof guards: int, bool, 3.0, '3', ' 3 ', '3.0' accepted (integer); 3.5, '3.5', 'abc', b'3', '' rejected
judgments.probability <- 'abc' ACCEPTED (text); <- inf ACCEPTED; identities.id <- 26 NUL bytes ACCEPTED (blob)
usage/judgments/proposals.step_seq <- 0 / -1 ACCEPTED
mutant run_steps.seq: INSERT 'abc' ACCEPTED (text), 1.5 ACCEPTED (real)

# floor (_sk_floor/probe4.sql)
3.24.0 : 3.0, '3', '3.0', 1.0, 0.0, '1', ' 1 ' REJECTED by typeof guards;  3.51.0 : all accepted (integer)

# N  round-1 items (_sk_probe_n_round1.py)
insert_if_absent on 8 invalid rows -> IntegrityError x8, 0 rows
BEGIN DEFERRED / BEGIN / SAVEPOINT: 7 guarded methods -> TransactionRequired x21; raw INSERT -> WriteOutsideTransaction x3
plain sqlite3 connection + BEGIN DEFERRED: update_fields -> accepted (finding 13)
13/13 hashed fields tampered -> reported at seq 3; prune all 16 -> next number 17
clear_tmp on 6 entries -> 6, left []; tmp/ -> elsewhere -> WorkspaceError
concurrent hit -> tmp leftovers []; verify(missing) FileNotFoundError; ref(bad) x6 ArtifactKeyError
ULIDs after a 5 s and a 10 s step back: unique, generation order == lexical order

# L  lifecycle (_sk_probe_l_lifecycle.py)
shutdown hook sees app.state.workbench = None; registry 1 -> 0; in-flight request completes, connection closed
failed startup after open_workspace: registry 1 left, current_workspace() returns the stale one, DB routes 503

# restart stability (probe copy)
10 sequential: 9 passed each; 3 parallel: 9 passed each; 5 x (restart + persistence) in parallel: 51 passed each

# real CLI from the tree (probe copy, temp root, free port)
GET /api/health 200 | GET / 503 FRONTEND_NOT_BUILT | non-local Host 403 | SIGTERM: "Application shutdown complete."
workspace.db: journal_mode wal, integrity ok, 35 tables, [('001_init.sql',)], PK columns lacking NOT NULL: 0

# scope
git diff d14e2311 b8ae6e45 --stat                 23 files, all under semantica/workbench/ and tests/workbench/
git diff 5795ba50… --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'
  .kittify/config.yaml  .kittify/memory/available_tooling.md  MANIFEST.in  pyproject.toml  uv.lock   (WP01's set)
```
