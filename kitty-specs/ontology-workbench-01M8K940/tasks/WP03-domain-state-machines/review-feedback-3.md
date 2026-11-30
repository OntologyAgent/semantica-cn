# WP03 (domain state machines, risk policy, key identities, audit tamper guard) — independent review, round 3 (conditions-only)

- Reviewed: lane `kitty/mission-ontology-workbench-01M8K940-lane-c`, HEAD `38ceea60` on top of `f6291d48` (round-2 state). Diff `f6291d48..38ceea60`: 9 files, 199 insertions / 13 deletions — `semantica/workbench/domain/models.py` plus 8 files under `tests/workbench/`. Scope verified: `git diff --stat f6291d48 38ceea60 -- . ':!semantica/workbench' ':!tests/workbench'` is empty. No accepted ground re-opened; nothing outside the four conditions and the two cosmetic items was re-litigated.
- Method: every statement below was reproduced by the reviewer. Gates in the lane (`PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`); five mutants/probes, one at a time, on a fresh scratch copy `/tmp/sk-review-wp03-r3` made with `rsync -a --exclude='/.git' …`, restored after each and removed at the end (scratch baseline: guard subset 3 failed / 21 passed — the 3 are the git-dependent `test_upstream_untouched` tests, expected without `.git`). Python 3.13.3 at `/Users/luofisher/ToolsChain/semantica-cn/.venv/bin/python`. An empirical audit-event probe (standalone `sys.addaudithook` script) established which pathlib/os calls raise events on this interpreter.
- Integrity: lane untouched — `git status --porcelain` empty before and after, HEAD `38ceea60`. The only files newer than the review's start inside the lane are the implementer's pre-commit `__pycache__` entries (mtime 08:34, before the 08:35:19 commit; every reviewer run used `PYTHONDONTWRITEBYTECODE=1`). The only write outside /tmp is this file.

## 1. Verdict

**PASS** — all four round-2 conditions are genuinely fixed, each verified by reproduction (probe re-applied or mutant re-applied and killed), and both cosmetic items (R2-5, 5.5) are done. Two cosmetic record blemishes in the round-2 log entry are noted (R3-1) for the next touch of that file; neither hides anything (both numbers are real totals of real, passing commands) and neither blocks.

## 2. The four conditions — each verified

### C1 (R2-1, metadata/directory probes) — fixed, verified at both layers

- Runtime hook: `IO_EVENTS` gained `os.listdir` and `os.scandir` (`tests/workbench/domain/conftest.py`). Frame walk rewritten: `_first_interesting` + a loop now searches the **whole stack** for a domain frame; `_INTERNAL_ROOTS` gained `pathlib`, `subprocess`, `sqlite3`, `socket`, `ctypes`, `tempfile`, `shutil`, `glob`, `contextlib`, `stat`, `fnmatch` so machinery frames are skipped and the walk reaches the caller. The docstring now claims exactly what each layer sees (content I/O, listings, processes, sockets, SQLite, ctypes at runtime; metadata probes statically) — the round-2 overclaim is gone.
- Static layer: `IO_CALLS` gained 24 names (the log says "20" — see R3-1b): `cwd, exists, getatime, getctime, getmtime, getsize, glob, home, is_block_device, is_char_device, is_dir, is_fifo, is_file, is_mount, is_socket, is_symlink, iterdir, listdir, lstat, rglob, samefile, scandir, stat, walk`. `policy.resolve` is correctly absent (a domain method call, not I/O) — confirmed by reading the set and by the suite staying green.
- Empirical layering check (CPython 3.13.3, standalone audit hook): `Path.exists / stat / is_dir / is_file / is_symlink / lstat / samefile / cwd / home`, `os.lstat`, `os.path.getsize/getmtime/getatime/getctime`, `os.getcwd` raise **NO audit event**; `Path.iterdir / glob / rglob / walk` and `os.listdir / scandir / walk` raise `os.listdir`/`os.scandir` (iterdir from pathlib's generator frame, exactly as the log describes). So the two-layer split is the only sound design and each probe lands in its intended layer.
- Reproduction of the reviewer's round-2 R2-1 probe on the scratch copy — appended to `domain/proposal_state.py`:

  ```python
  import pathlib
  def _probe_meta(p):
      q = pathlib.Path(p)
      q.exists(); q.stat(); list(q.iterdir()); list(q.glob("*"))
  ```

  plus a temp domain test calling `_probe_meta(tmp_path)` → `pytest tests/workbench/guard/test_domain_purity.py tests/workbench/domain/test_probe_tmp.py tests/workbench/domain/test_proposal_state.py` → **both layers fail**: `test_domain_modules_never_touch_files_or_databases` and `test_metadata_and_directory_probes_are_call_offences` red (clean-source loop finds `['exists', …, 'iterdir', 'stat']` in the domain file), and the runtime autouse assertion red with two recorded `('os.scandir', <tmp_path>)` events (iterdir + glob). Round 2 the same probe passed 62/62.
- Metadata-only variant (`exists; stat; is_dir; is_file; is_symlink` only): static tests red, domain tests stay green (no runtime records) — exactly the claimed split; the static scan is genuinely their only layer and it holds.
- New pins verified present and discriminating: `test_metadata_and_directory_probes_are_call_offences` (name-by-name probe-set assertion **and** a clean-source loop over `_domain_files()` guarding against drift) and `test_a_directory_listing_from_a_domain_frame_is_recorded` (runtime, asserts exactly `["os.scandir"]`).
- No false positives: full lane suite green; `-m "not purity_probe"` deselects exactly the 6 self-checks (5 + the new one), 997 pass; `--strict-markers` accepted.

### C2 (R2-2, atomic copy pin) — fixed, verified by mutation

- `test_an_interrupted_policy_copy_leaves_no_policy_and_the_next_start_repairs` (tests/workbench/test_auth.py) monkeypatches `os.replace` to raise, asserts `pytest.raises(RuntimeError)` around `bootstrap`, then (patch undone) asserts no policy file exists and the next bootstrap repairs it and the watcher loads.
- Green on clean code (test_auth.py 28 passed on scratch). Mutation — staging write + `os.replace` replaced by a plain `shutil.copyfile` → **KILLED** by exactly this test (1 failed, 27 passed; the patch does not touch the copyfile path, so the non-atomic implementation lets bootstrap succeed and the `pytest.raises` fails). The round-2 survivor is dead.

### C3 (R2-3, `card_state(decisions)` required) — fixed, verified by mutation

- `test_decisions_is_a_required_parameter_of_card_state` asserts `inspect.signature(card_state).parameters["decisions"].default is Parameter.empty` and that omitting the keyword raises `TypeError`.
- Mutation — `decisions: tuple[Decision, ...] = ()` restored → **KILLED** (test_display_state.py: 1 failed, 522 passed). The round-2 survivor is dead.

### C4 (R2-4, `diff_id`/`quality_report_id` required) — fixed, verified by mutation; fixtures and comment check out

- `Proposal.diff_id: str` / `quality_report_id: str` now sit **before** the defaulted group with no defaults; the comment now says the service layer (WP15) writes a real diffs row (a void row for an action proposal) and a real quality_reports row and passes their ids, and that `""` is not a key and is rejected by `PRAGMA foreign_keys=ON` — the round-2 schema contradiction is resolved in the comment.
- `test_diff_and_quality_report_are_required_constructor_arguments` asserts both defaults are `Parameter.empty` and that positional construction without them raises `TypeError`.
- Mutation — both fields back to `str = ""` → **KILLED** (test_models_roles.py + test_migrations.py: 1 failed, 83 passed). The round-2 survivor is dead.
- Fixtures: exactly 5 `Proposal(` construction sites exist, all in tests. The 4 fixture sites (`test_display_state._proposal`, `test_models_roles._proposal`, `test_proposal_state._proposal`, `test_risk_policy` presets test) each pass explicit non-empty ids (`01DIFF…`/`01QREPORT…`); the 5th is the new negative test, which omits them deliberately. No `diff_id = ""` / `== ""` reliance anywhere in `semantica/` or `tests/`; no production code constructs a `Proposal` yet. Nitpick, no action: the fixture id strings are ULID-shaped but 29 chars, not the 26 of real ULIDs — harmless today (no proposal INSERT exists; `test_migrations.py` uses real 26-char ids; SQLite `TEXT` enforces no length).

### C5 (R2-5 + 5.5, cosmetic) — done

- `reasons-canvas.md` line 79 now starts cleanly with `- 2026-11-30 — WP04 — Node 版本钉…`; the stray literal `\n` is gone (grep for it over the whole canvas: nothing).
- The round-1 log's N5 sentence now reads "the data model's two (`evidence_incremented`, `change_note_present`) plus two recorded additions beyond the row — `author_finishes_replan` … and `new_target_present` …"; all four guard names exist in `proposal_state.py` (lines 467/484/491/496). The 5.5 overstatement is corrected.

## 3. Gates (all reproduced in the lane)

| Command | Result | Note |
|---|---|---|
| `pytest tests/workbench -q` | **1003 passed** (25.05s) | the log's "1017" is this **plus** the policy suite — see R3-1a |
| `tests/test_python_support_policy.py -q` | 14 passed | true |
| `pytest tests/workbench -q -m "not purity_probe"` | 997 passed, **6 deselected** | exactly the 6 `purity_probe` self-checks (5 + the new runtime listing probe) |
| same with `--strict-markers` | accepted | marker registered |
| `pytest tests/workbench/guard -q` | **24 passed** | the log's "guard 30" is guard **plus** `test_purity_runtime.py` — see R3-1a |
| `pytest tests/workbench/guard tests/workbench/domain/test_purity_runtime.py -q` | 30 passed | the command the log's 30 actually corresponds to |
| `pytest tests/workbench tests/test_python_support_policy.py -q` | 1017 passed | the command the log's 1017 actually corresponds to |
| ruff / black / isort / flake8 (`--max-line-length=88 --extend-ignore=E203,W503`) / mypy (`--ignore-missing-imports --cache-dir=/dev/null`) | All checks passed! / 63 files unchanged / exit 0 / exit 0 / Success: no issues found in 35 source files | true |

## 4. Records check (Activity Log entry 2026-11-30T00:36:00Z)

| Claim | Result |
|---|---|
| Frame-walk description (whole stack; `Path.iterdir` raises `os.scandir` from pathlib's generator frame; machinery roots skipped so the walk reaches the caller) | true — code matches, and the runtime self-check + my probe runs demonstrate the attribution empirically |
| "metadata probes (`Path.exists`/`stat`/`is_dir` raise NO audit event in CPython 3.13 — verified empirically)" | true — reproduced with a standalone audit hook (a wider set of calls than named also raises nothing, e.g. `lstat`/`samefile`/`cwd`/`home`) |
| "`IO_CALLS` gained 20 names" | **false as a number** — it gained 24 (see C1 list); conservative understatement, R3-1b |
| "five mutants (R2-1 ×2, R2-2, R2-3, R2-4) each killed by their new tests" | true — all five reproduced by the reviewer (C1 full probe = the runtime+static pair; C1 metadata-only variant = the static-only case; C2/C3/C4 above) |
| "conftest docstring now claims exactly what each layer sees" | true |
| "`pytest tests/workbench -q` → 1017 passed (guard 30)" | **does not reproduce as worded** — that command gives 1003 and the guard directory 24; the numbers are real totals of two other commands (R3-1a) |
| policy suite → 14; ruff/black/isort/flake8/mypy clean | true |

### R3-1 (cosmetic, records) — two blemishes in the round-2 log entry, to correct at the next touch of that file

- **R3-1a**: the quality-gate line misattributes its counts. As written ("`pytest tests/workbench -q` → 1017 passed (guard 30)") it does not reproduce: 1003 and 24. The 1017 is `tests/workbench` + `tests/test_python_support_policy.py` in one invocation (1003 + 14), and the 30 is `tests/workbench/guard` + `tests/workbench/domain/test_purity_runtime.py` (24 + 6). Nothing is hidden — every test in both pairings passes — but the mission's own standard (round-1 corrected the same class of guard-count mismatch) is that a recorded command and its number must match. Append a one-line correction naming the commands that produce 1017/30 (or record 1003/guard 24 with the pairings called out).
- **R3-1b**: "`IO_CALLS` gained 20 names" — it is 24. One word to fix in the same appended correction.
- Per the round-2 precedent (5.5 and R2-5 were cosmetic, "do them with the next touch"), these are non-blocking.

## 5. C-004 and scope

- C-004: clean. No company-name pattern in the diff (`公司|集团|有限公司|Inc|Ltd|Corp|GmbH|LLC`, and `fibo-lei` unreferenced). The `[0-9]{10,}` scan matches only the synthetic test fixture ids (`01DIFF00000000000000000000000` etc.) — obviously invented placeholders, not order numbers.
- Scope: 9 files, all under `semantica/workbench/**` / `tests/workbench/**`; the exclusion-stat is empty. The `purity_probe` marker was already registered in round 2; `pyproject.toml` is not touched by this diff.

## 6. Integrity

- Lane `git status --porcelain` empty at start and end; HEAD `38ceea60` throughout; no tracked or untracked file modified by the review (ignored `__pycache__` entries present all predate the commit or are prevented by `PYTHONDONTWRITEBYTECODE=1`). Scratch copy removed; `__pycache__` in it never reached the lane. The only write outside /tmp is this file.
