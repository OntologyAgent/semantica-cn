# WP03 (domain state machines, risk policy, key identities, audit tamper guard) — independent review, round 2

- Reviewed: lane `kitty/mission-ontology-workbench-01M8K940-lane-c`, HEAD `f6291d48` on top of `cc8ff217` (round-1 state) on top of `cb4c4611` (WP02 final). Diff `cc8ff217..f6291d48`: 25 files, 1643 insertions / 228 deletions.
- Method: every statement below was reproduced by the reviewer. Gates in the lane; **60 mutations** (38 + 22, script-driven, one at a time on a scratch copy `/tmp/sk-review-wp03-r2` copied with `rsync -a --exclude='/.git' …`, restored after each) re-applying the round-1 spellings for B1–B4 and the reviewer-spelling mutations for N1–N20; three additional probes (pathlib metadata reads, a mounted Starlette sub-app, pytest marker behaviour); a frame-layout experiment for the audit hook (`sys._getframe` depths under C-raised events). Python 3.13.3 at `/Users/luofisher/ToolsChain/semantica-cn/.venv/bin/python` (the lane has no `.venv` of its own; round 1's `.venv/bin/python` form resolved through the repo root). FastAPI installed: 0.141.1.
- Integrity: lane untouched — `git status --porcelain` empty before and after, HEAD `f6291d48`. Scratch pristine after every mutation (verified by diff against backup). The only write outside /tmp is this file.

## 1. Verdict

**CONDITIONAL PASS** — all four round-1 blockers are genuinely fixed and every round-1 mutation spelling I re-applied is now killed. Three conditions remain (section 4): one real hole in the new runtime purity hook (metadata/directory reads escape all three layers, contradicting the conftest docstring), and three claimed fixes whose targeted tests do not discriminate (atomic policy copy, `card_state(decisions)` requiredness, `diff_id`/`quality_report_id` required strings) — the code is correct today; what is missing is the pin the Activity Log implies. Everything else in the correction commit verified clean: gates, records, C-004, scope.

## 2. Gates (all reproduced in the lane, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`)

| Command | Result | Claim |
|---|---|---|
| `pytest tests/workbench -q` | **998 passed, 3 warnings in 20.75s** | 998 — true |
| `pytest tests/test_python_support_policy.py -q` | **14 passed** | 14 — true |
| brief's command (domain + auth + risk + tamper + identity) | **773 passed** | 773 — true |
| `pytest tests/workbench/guard -q` | **23 passed** | 23 — true (round 1's "15"/"13" corrected) |
| `ruff check --no-cache semantica/workbench tests/workbench` | All checks passed! | true |
| `black --check` / `isort --check-only` / `flake8 --max-line-length=88 --extend-ignore=E203,W503` | 63 files unchanged / exit 0 / exit 0 | true |
| `mypy --ignore-missing-imports --cache-dir=/dev/null semantica/workbench` | Success: no issues found in 35 source files | true |

Scratch baseline: 991 passed (998 minus the 7 git-dependent `test_upstream_untouched` tests).

## 3. Blockers — each re-broken and confirmed killed

### B1 (`auth.is_configured`) — fixed, verified
- `auth.py` defines and exports `is_configured(settings) -> bool` (counts via `IdentityRepository(conn).count()` through `current_workspace`, never bootstraps, `except Exception → False`, connection closed in `finally`). `app.identity_configured` resolves it lazily as before.
- New tests: `test_health_flips_identity_configured_across_a_bootstrap_with_the_real_module` (False → bootstrap → True → `DELETE FROM identities` → `/api/health` False again) and `test_is_configured_never_bootstraps_and_fails_closed` (closed workspace → False). WP01's two `test_app_skeleton.py` tests now pass an explicit empty `frontend_dir` and expect `identity_configured: true` — recorded in the canvas.
- Mutation (rename the function, drop from `__all__`): **KILLED** — `test_health_flips_identity_configured_across_a_bootstrap_with_the_real_module`, `test_is_configured_never_bootstraps_and_fails_closed`, `test_health_works_without_a_frontend_build` red.

### B2 (domain purity guard) — fixed in three layers, verified
- Layer 1: import allowlist **by module name** (`ALLOWED_MODULES`, 9 stdlib entries + `yaml` + `db.ids`/`db.hashing`), relative imports resolved against the domain package (level-1 `from . import x` and deeper levels both handled; self-checked).
- Layer 2: `IO_CALLS` (call-name scan, 27 names incl. `mkstemp`, `write`, `connect`, `import_module`) + `FORBIDDEN_NAMES` (`__builtins__`, `__import__`, `compile`, `ctypes`, `eval`, `exec`, `importlib`, `subprocess`, `sys` — flagged as imports, names and attributes) + `IO_MODULES` (`sqlite3`, `socket`).
- Layer 3: runtime `sys.addaudithook` in `tests/workbench/domain/conftest.py` recording `open`/`os.*`/`socket.*`/`subprocess.*`/`sqlite3.*`/`ctypes.*` events and non-allowlisted `import` events raised from a domain frame; per-test assertion via an autouse fixture; 5 self-checks marked `purity_probe` (registered in `pyproject.toml`) prove the hook sees `open(p)`, `__builtins__['open']`, a first-time `__import__`, and `os.mkdir` from a domain-named frame, and does not record the same calls from a test frame.
- **All 15 round-1 spellings re-applied — every one KILLED** (plus the round-1 `risk_policy.py` public `persist` writer, 16th): lazy relative import, `from ..db.connection import …`, `from .. import auth`, `importlib.import_module(...)` (×3 forms), `__import__(...)`, `getattr(sys.modules[...], ...)`, `importlib.import_module('sqlite3').connect(...)`, the tempfile/`os.write`/`os.replace` idiom, `shutil.copyfile`, `io.FileIO`, `operator.attrgetter('read_text')`, `Path.mkdir/touch` + `os.remove/listdir/stat`, `getattr(__builtins__, 'open')`, `subprocess.run`. Kills come from the layer designed for each (import allowlist / name scan); the runtime layer is the spelling-independent backstop and its self-checks pass.
- Frame anchoring verified empirically: `_in_domain`'s `sys._getframe(2)` is the *triggering* frame (the hook consumes two levels: `_in_domain ← _audit`), so direct C-raised `open` events from a domain frame are attributed correctly; no false positives on pytest's own I/O (998 green; `test_the_same_calls_from_a_test_frame_are_not_recorded` passes).
- Marker: `-m "not purity_probe"` deselects exactly the 5 self-checks, 687 domain tests stay green; `--strict-markers` accepted (marker registered). No leak: only tests under `tests/workbench/domain/` read the records.
- **But see R2-1 (section 4): the runtime layer misses metadata/directory reads.**

### B3 (exact identity endpoint set) — fixed, verified
- Runtime exact-set on the running app (`_all_routes` flattens included routers for FastAPI ≥ 0.130's `_IncludedRouter` via `original_router`/`router`/`app`/`routes` recursion) + package-wide AST scan of route declarations (`PACKAGE_DIR.rglob("*.py")`, method attributes + `add_api_route`, path literals starting with `/`) + self-check of the registration spellings.
- Mutations **KILLED** (each → `test_the_whole_package_registers_exactly_one_identity_endpoint` red): the three round-1 spellings (`POST /identity/keys`, `POST /identities/{t}/token`, `GET /identity/as/{t}`), the brief's `POST /identity/switch`, plus three new probes: an `APIRouter(prefix='/identity')` composition included into the existing router, `router.add_api_route('/identity/switch2', …, methods=['POST'])`, and an identity route hidden inside a **mounted Starlette sub-app** (invisible to the AST scan — `Route(…)` is not an attribute call — caught by the runtime flattening, which recurses through `Mount.app.routes`).
- Residual (not a finding): a route whose *path* carries none of the nine identity words but whose handler switches identities evades any path-based scan. The DoD's "只有 `GET /api/identity` 一个身份端点" is about endpoints; the delivered pair pins that as tightly as path-scanning can.

### B4 (T014 verification test) — fixed, verified
- `test_every_paused_status_has_its_direct_edge_back_to_running` asserts, per paused status, the direct edge in `RUN_TRANSITIONS`, its `EDGE_CONDITIONS` entry, `can_transition` True with a live run, and (for `stopped`) that a non-resumable stop reason cannot continue.
- The test's `DIAGRAM` table now includes `queued → failed`; `test_the_transition_set_is_exactly_the_diagram` asserts `RUN_TRANSITIONS == DIAGRAM`, `EDGE_CONDITIONS` keys equal, 27 edges, and `DRAWN_BUT_EASY_TO_MISS ⊆ DIAGRAM`. I verified plan.md draws all three (`queued → failed` at the diagram, `replanning → failed`, `failed → stopped`) — the "three edges not in the diagram" comments are corrected in both the test and `run_state.py`.
- Mutation (delete `stopped → running` from `RUN_TRANSITIONS` and its `EDGE_CONDITIONS` entry): **KILLED** — now by `test_the_transition_set_is_exactly_the_diagram` *and* `test_every_paused_status_has_its_direct_edge_back_to_running` (and `test_a_stopped_run_continues_only_after_a_timeout_or_a_user_stop`). The brief's named test is now real.

## 3a. Non-blockers — mutations re-applied (57 of 60 killed)

All reviewer-spelling mutations below ran against their targeted test subsets; every kill names the discriminating test (no kill came from an import crash — failure lists inspected).

| Item | Mutation | Result |
|---|---|---|
| N1 | `BootstrapResult(…, None)` and no `_watchers` write | KILLED — 3 watcher tests red |
| N2 | (no mutation; ruling) author-only adopt pinned by `adopt-by-reviewer` param case; canvas entry + guard docstring record the rest-api.md line-127 conflict as a doc-side correction | verified |
| N3 | remove `& still_eligible` | KILLED — `test_a_voter_who_lost_the_role_no_longer_counts_toward_the_quorum` |
| N4 | remove `continuer_allowed` from the `timed_out` row | KILLED — `test_only_the_author_or_an_eligible_approver_may_continue`; page re-submit contract question open in canvas, as recorded |
| N5a | remove `author_finishes_replan` | KILLED — the replan test's reviewer case |
| N5b | remove `new_target_present` | KILLED — the no-target case |
| N5c | `Transition.target_snapshot_id` hardcoded `None` | KILLED — the moved-draft case |
| N6 | remove `not_timed_out` / `evidence_revalidated` / `may_stop` / `newer_evidence` / `author_adopts` / `quality_passed` from their rows (6 mutations) | KILLED — each by its `test_documented_guards_refuse[*]` param case |
| N7 | audit row injected into the 503 branch / the roleless-403 branch | KILLED — row-count assertions in `test_identity_is_503_before_any_identity_exists`, `test_an_identity_without_roles_is_403`, and tamper (f); (f) now pins Origin exactly 403 and adds the roleless-identity case |
| N8 | `if not policy_path.exists():` → `if True:` | KILLED — `test_an_edited_workspace_policy_is_not_overwritten_by_a_later_start` |
| N9 | one citation reverted to FR-024 | KILLED — `test_every_cited_source_names_a_real_place` (and `cites_024 == {"adjudicate"}`) |
| N10 | revert to plain `yaml.safe_load` + `read_text` | KILLED — duplicate-key and unreadable-file tests both red |
| N12a | unreadable policy audited on every call | KILLED — once-per-outage test |
| N12b | staging + `os.replace` → plain `shutil.copyfile` | **SURVIVED** — see R2-2 |
| N12c | default loader drops the watcher path | KILLED — `watcher.loaded.path` assertion |
| N13 | published-version-without-snapshot judged `current` | KILLED — `test_a_published_version_without_its_snapshot_is_a_moved_baseline` |
| N14a | `_live_grant` ignores `proposal_id` | KILLED — foreign-grant case |
| N14b | executor need not be a qualifying approver | KILLED — author-grant case (and the delegation variant is pinned both ways) |
| N15 | `submit_change_set` / `delete_class` back to `modeler` (2 mutations) | KILLED — golden rows + presets-approvable test |
| N16 | recovery rows 1–2 stop reading `proposal_state` | KILLED — `test_a_wait_whose_proposal_is_already_decided_is_not_kept` (approved and rejected waits → human) |
| N18 | `RunKind.export` removed / `hmac.compare_digest` → `==` / a stage map ships / loader loses the step-number check (4 mutations) | KILLED — enum golden table, source-inspection assertion, `test_no_stage_map_ships_…`, `test_malformed_stage_maps_are_errors[bad-step]` |
| N19 | `authors` filter dropped / `initiator_holds_role` dropped (2 mutations) | KILLED — both new delegation tests |
| N20 | stop back to modeler-or-author | KILLED — `approved-stop-by-other-modeler` (the reviewer case passes under both spellings; the other-modeler case discriminates) |
| N20 | entering `waiting_approval` without a proposal allowed again | (covered by B4's file — `test_entering_waiting_approval_needs_a_proposal` present; dead second stop-reason block confirmed removed in source) |
| N20 | `card_state(decisions=…)` default restored | **SURVIVED** — see R2-3 |
| N20 | `diff_id`/`quality_report_id` back to `str \| None = None` (2 mutations) | **SURVIVED** — see R2-4 |
| N11 | open for coordinator — canvas entry present | verified |
| N17 | out-of-list files: `tests/workbench/domain/conftest.py`, `tests/workbench/domain/test_purity_runtime.py`, `pyproject.toml`, WP01-owned `tests/workbench/test_app_skeleton.py` — all recorded in the canvas | verified |

`RiskPolicy.batch_level` is gone from the source (round-1 N15); `DEFAULT_TIMEOUT_MINUTES`/`DEFAULT_BATCH_THRESHOLD` are now referenced by `test_the_defaults_are_the_confirmed_ones` (removal would be an `AttributeError`, i.e. pinned).

## 4. New findings (round 2)

### R2-1 (medium) — the runtime purity hook does not see metadata and directory reads; three layers all pass
- Where: `tests/workbench/domain/conftest.py` (`IO_EVENTS`), `tests/workbench/guard/test_domain_purity.py` (`IO_CALLS`, `ALLOWED_MODULES`).
- Reproduced: appended to `semantica/workbench/domain/proposal_state.py`

  ```python
  import pathlib  # on the allowlist
  def _probe_meta(p):
      q = pathlib.Path(p)
      q.exists(); q.stat(); list(q.iterdir()); list(q.glob("*"))
  ```

  plus a temporary domain test calling `_probe_meta(tmp_path)` on a real directory, then `pytest tests/workbench/guard/test_domain_purity.py tests/workbench/domain/test_purity_probe_tmp.py tests/workbench/domain/test_proposal_state.py -q` → **62 passed**. The static layers pass (`pathlib` is allowlisted; `exists`/`stat`/`iterdir`/`glob` are not in `IO_CALLS`), and the runtime layer passes because `os.stat` / `os.listdir` / `os.scandir` events are not in `IO_EVENTS` — the autouse "touched nothing" assertion did not fire although the domain code really listed a directory during a test.
- Why it matters: the conftest docstring claims "every file / directory / socket / subprocess / SQLite event raised from a frame of `semantica.workbench.domain.*`" — this class of directory/metadata event is silently out. Content reads and writes still require `open`/`read_text`/`read_bytes`/`write_*`/`mkdir`/`touch`/`remove`/`unlink`/`rename` (all caught), so the practical exposure is probing (existence checks, directory listings, file sizes), not data access. This is the round-1 B2 pattern (record claims more than the guard pins) in a much narrower form.
- Fix (one line each): add `os.stat`, `os.listdir`, `os.scandir` (and optionally `os.getcwd`) to `IO_EVENTS` and `stat`/`exists`/`iterdir`/`glob`/`is_dir`/`is_file` to `IO_CALLS` — or scope the docstring claim to content I/O in both conftest and the Activity Log.

### R2-2 (low) — the atomic first-start policy copy is unpinned; the test name overclaims
- Where: `semantica/workbench/auth.py` (staging write + `os.replace`), `tests/workbench/test_auth.py::test_a_partial_policy_copy_is_never_left_behind`.
- Reproduced: replacing the staging+`os.replace` copy with a plain `shutil.copyfile` leaves the whole `test_auth.py` subset green (**27 passed**) — the test only proves that a *successful* bootstrap leaves no leftovers, which a completed non-atomic copy also satisfies. Round-1 N12's actual complaint (a crash mid-copy leaves a truncated policy that every later start refuses) is fixed in code but no test simulates the crash.
- Fix: a test that monkeypatches the staging write or `os.replace` to raise, asserts the policy file does not exist and a later bootstrap succeeds; or reword the test name/claim.

### R2-3 (low) — `card_state`'s required `decisions` is unpinned
- Reproduced: restoring `decisions: tuple[Decision, …] = ()` in `domain/display_state.py` leaves `tests/workbench/domain/test_display_state.py tests/workbench/domain` green (**692 passed**) — every existing call passes `decisions=` explicitly, so nothing fails when the keyword is made optional again. The code change is correct (round-1 N20: a caller omitting `decisions` showed the approver `handled_by_others` for their own approved proposal); the pin is missing.
- Fix: one test asserting `TypeError` when `decisions` is omitted (or a caller-side contract note in the docstring plus a golden test that omits it).

### R2-4 (low) — `diff_id`/`quality_report_id` as required strings: unpinned, and the `""` default contradicts the schema
- Reproduced: reverting both fields to `str | None = None` leaves `tests/workbench/domain tests/workbench/test_migrations.py` green (**740 passed**) — no test pins the change the Activity Log claims ("diff_id/quality_report_id are required strings (NOT NULL in the schema)").
- Schema conflict: `001_init.sql` declares `diff_id TEXT NOT NULL REFERENCES diffs (id)` and `quality_report_id TEXT NOT NULL REFERENCES quality_reports (id)`, and `db/connection.py:413` sets `PRAGMA foreign_keys=ON`. The `""` default therefore cannot be persisted — `""` is not a `diffs.id`/`quality_reports.id`, so the comment "an action proposal names an empty diff" describes a row the schema cannot store (the diffs/quality_reports primary keys are 26-character ULIDs). Latent only: no proposal repository exists yet (no `INSERT INTO proposals` anywhere in `semantica/`), and `test_migrations.py` inserts real ids — nothing breaks today.
- Fix: either drop the defaults (required constructor arguments) or change the comment to say the service layer must supply real rows for every proposal, and pin the required-string change with a test.

### R2-5 (records, cosmetic) — the shared reasons-canvas has a stray literal `\n`
- `…/ontology-workbench-01M8K940/reasons-canvas.md` line 79 starts with the two characters `\n` before the first WP04 entry (`\n- 2026-11-30 — WP04 — Node 版本钉…`): the WP03 correction append and the parallel WP04 append collided. The WP03 entries themselves are intact (six entries dated 2026-11-30: N2 ruling, N4 open question, N11 open, N15 ruling, N2 ruling, out-of-list files). One-character cleanup; append-only file, so whoever owns the canvas should fix the line.

## 5. Judgment calls (documents quoted verbatim; no finding unless noted)

### 5.1 `required_role=reviewer` for `submit_change_set`/`delete_class` (N15) — consistent; ambiguity is in the documents
- data-model.md Entity 8 (line 192): `| required_role | enum | 执行该动作所需的角色（如 publisher）；批准者必须持有它 |`; the `proposed → approved` row (line 225): 「…且**每一名**批准者都持有 `required_role`」; the executor clauses (lines 342/365/517): 「执行身份为…持有 `required_role` 的批准者」.
- rest-api.md: `/proposals/{id}/submit` → `| L2 | modeler（须为作者） |`; `/proposals/{id}/approve` → 角色 `reviewer`, 用途 「批准人互不相同、非作者、持有 `required_role`」.
- Reading `required_role` as **the approver's (and therefore the executor's) role** makes the change consistent with both documents: the submit actor's constraint (modeler + author) lives in `_author_submits`, matching rest-api line 128; the approver is a reviewer holding `required_role`, matching rest-api `/approve` for every L2 action. Reading it as the submit *actor's* role would (a) contradict rest-api `/approve`'s fixed reviewer and (b) leave zero eligible approvers under the presets (round-1 N15's dead end). The canvas records exactly this ruling. The only residual wrinkle: data-model line 192's first clause 「执行该动作所需的角色」 is ambiguous between route-actor and execute-time actor; under the execute-time reading (the only one compatible with the executor clauses) the code is right. No change required; the doc-work package may want to disambiguate line 192.

### 5.2 Stale-voter intersection (N3) — fail-closed, contract-compatible
`transition` computes `voters = valid_approvers(…) ∩ {ids of currently eligible approvers} ∪ {actor}`. `GuardFacts.identities` is documented "Every identity, to count eligible approvers", and `_approver_eligible` already depended on the full table (sufficiency check). With a conforming caller no legitimate quorum is rejected; with a partial caller the quorum stalls (`record_decision`, stays `proposed`) instead of approving wrongly. Acceptable.

### 5.3 `continuer_allowed` — matches the documents' silence; recorded
Author, or reviewer holding `required_role` (i.e. author or an eligible approver). plan.md's recovery row and rest-api `/runs/{id}/resume` (L0, no role column) name no owner; the rule is tested in both directions (outsider/admin and the plain reviewer rejected; author and the publisher — who holds reviewer+publisher — accepted) and recorded in the Activity Log. Note the consequence under the presets: for a publisher-role proposal the bare reviewer (roles `[reviewer]` only) cannot continue — only the author or the preset publisher can. That follows from "eligible approver" semantics and the preset design, not from a new decision.

### 5.4 `Transition.target_snapshot_id` — no contract breach
data-model's `approved → proposed`（采用新依据版本）row says 「目标更新」 explicitly; the `revised → proposed` row says only 「依据版本递增，写明改了什么」. Without persisting the replan's new target, `approve`'s `draft_is_target` guard would fail forever, so carrying the target in the `Transition` (docstring: "``None`` leaves it") is the minimal mechanism the existing guards require. WP15 must consume `target_snapshot_id` for `replan_done`/`adopt_evidence` — worth a line in the canvas or the WP15 brief, not a defect.

### 5.5 Activity Log wording (cosmetic)
The log's N5 line calls `author_finishes_replan` one of "the data model's three" guards for `revised → proposed`; the data-model row lists only 依据版本递增 + 写明改了什么 (two). `author_finishes_replan` and `new_target_present` are additions beyond the row — both defensible (an author-owned replan; the target must be nameable), but the sentence overstates provenance the way round-1 N5 criticized. Reword when convenient.

## 6. Records check

| Claim (Activity Log, 2026-11-30T00:45:00Z) | Result |
|---|---|
| `pytest tests/workbench -q` → 998 (guard 23) | true |
| policy → 14; brief's command → 773 | true |
| ruff/black/isort/flake8 clean; mypy clean (35 files) | true |
| "All 15 reviewer spellings now kill the guard (13/13 + the risk-policy writer)" | true — I re-applied 15 spellings + the writer, all killed |
| "Round-1 mutations re-run by script (31 mutations across B1–B4 and N3–N20): 31/31 killed by their targeted tests" | true for the implementer's own set, **but incomplete** — my 60-mutation campaign found three claimed fixes (R2-2, R2-3, R2-4) whose fix-mutations survive every test in the repo; had the script mutated those, they would not have been killed |
| B1/B3/B4 descriptions incl. FastAPI ≥ 0.130 flattening, 27-edge exact set, plan.md lines 332/345/356 | verified (lines confirmed in plan.md's run diagram) |
| N-item resolutions N1–N20 as listed | code verified; pins verified except R2-2/R2-3/R2-4 |
| "N11 … and the N4 page re-submit contract question remain open for the coordinator" | both in the canvas |
| reasons-canvas six 2026-11-30 WP03 entries | present and accurate; stray `\n` artifact at line 79 (R2-5) |

## 7. C-004 and scope

- C-004: clean. No company-name or order-number pattern in the diff (`公司|集团|有限公司|Inc|Ltd|Corp|GmbH|LLC` and `[A-Z]{2,}[0-9]{5,}` / `[0-9]{10,}` scans empty); `examples/fibo-lei/records/` not referenced. The replaced pipeline test now pins that **no** stage map ships and what a future map must satisfy.
- Scope: 25 files — all inside `semantica/workbench/**` / `tests/workbench/**` plus `pyproject.toml` (+2 lines: the `purity_probe` marker, recorded). `git diff --stat cc8ff217 f6291d48 -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'` → only `pyproject.toml`, recorded in the canvas. The four recorded deviations match the canvas entry verbatim. No unrecorded out-of-list file.

## 8. Conditions of the PASS

1. **R2-1**: add `os.stat`/`os.listdir`/`os.scandir` to `IO_EVENTS` and `stat`/`exists`/`iterdir`/`glob`/`is_dir`/`is_file` to `IO_CALLS`, or scope the conftest docstring and the Activity Log claim to content I/O — then pin with one probe test.
2. **R2-2 + R2-3 + R2-4**: add the missing discriminating tests (crash-mid-copy for the atomic policy write; `TypeError` for omitted `decisions`; the required-string fields) **or** amend the corresponding Activity Log claims so the record states what is actually pinned. For R2-4 also resolve the `""`-default vs `REFERENCES diffs(id)` contradiction in the comment (drop the default, or state that the service layer supplies real rows).
3. R2-5 (canvas `\n`) and the 5.5 wording fix are cosmetic — do them with the next touch of those files.

Everything else is accepted as recorded. N11 (no stage map) and the N4 page re-submit wording remain open coordinator items and are not conditions on this package.
