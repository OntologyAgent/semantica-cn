# WP03 (domain model, state machines, identities, risk policy, audit tamper guard) — independent review, round 1

- Reviewed: lane `kitty/mission-ontology-workbench-01M8K940-lane-c`, commit `cc8ff217` on top of `cb4c4611` (WP02 final). The commit touches **32** files (the review brief says 31).
- Method: every statement below was reproduced by the reviewer — suite, linters, about 160 mutations (the brief's 19, the log's five more, about 135 of the reviewer's), 30-odd probes, one real-process smoke on loopback. Nothing was taken from the Activity Log without re-running. Python 3.13.3, toolchain `/Users/luofisher/ToolsChain/semantica-cn/.venv/bin/python`.
- Integrity: the lane is untouched — `git status --porcelain` empty before and after, `HEAD cc8ff217`; no file in the lane (ignored caches included) has a modification time after the review began. The only write anywhere is this feedback file in the feature worktree. Gates were run in the lane with `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, `ruff --no-cache`, `mypy --cache-dir=/dev/null`. Mutations and probes ran on a scratch copy `/tmp/sk-review-wp03` (copied without the `.git` pointer so no git state could be touched); it has been removed, so every reproduction below is inlined as the exact edit plus command. The scratch directory the brief prescribes (`cp -R <lane>`) would have copied the worktree's `.git` file, which points back at the real repository's worktree metadata; I used `rsync --exclude='/.git'` instead.
- Not touched, for the coordinator's attention: a workbench server left over from an earlier smoke test is still running on this machine (`python -m semantica.workbench --workspace /tmp/sk-ws3-M5gQ --no-browser --port 8797`, pid 76589 when seen). It is not part of this review; I did not stop it.

## 1. Verdict

**FAIL** — four blocking findings (B1–B4).

The domain code itself is in good shape and the core tests are real: 957 + 14 tests green, all five linters clean, the tamper tests (a)–(f) each depend on the check they claim to test, 17 of the brief's 19 mutations die exactly as recorded, and the proposal/run/recovery/bypass/needs-you/pipeline tables match the documents row for row (differences are listed in section 5). The blockers are narrow and cheap: one function WP01's wiring contract expects and WP03 did not deliver (a health endpoint that now answers a false fact), two guards whose records claim more than they pin, and one Activity Log statement that does not reproduce because the named test passes for the wrong reason.

## 2. Blocking findings

### B1. `auth.is_configured` is missing — `GET /api/health` reports `identity_configured: false` after a successful bootstrap

- Where: `semantica/workbench/auth.py:394-409` (`__all__`; the module defines no `is_configured`), `semantica/workbench/app.py:395-401`, `semantica/workbench/routes/meta.py:50`.
- What is wrong: WP01 recorded the wiring contract for this package (reasons-canvas, WP01 entry: "WP03 提供 `auth.bootstrap(settings)`、`auth.is_configured(settings) -> bool` 与 FastAPI 依赖 `auth.current_identity()`"), and `app.identity_configured` documents itself as "whether WP03's identity module is delivered and reports identities". With the real module, `getattr(auth, "is_configured", None)` is `None`, so `identity_configured` is `False` forever. `quickstart.md` M0 (line 25), rest-api.md (`/health`: "是否已配置身份") and WP04's overview page all read this field.
- Reproduced in process (scratch copy):

  ```python
  from semantica.workbench import auth
  from semantica.workbench.app import create_app, identity_configured
  from tests.workbench.conftest import make_settings
  settings = make_settings(Path(tempfile.mkdtemp())); auth.bootstrap(settings, out=_Out())
  print(hasattr(auth, "is_configured"), identity_configured(settings))   # False False
  with TestClient(create_app(settings, frontend_dir=None), base_url="http://127.0.0.1:8765") as c:
      print(c.get("/api/health").json()["identity_configured"])          # False
      print(c.get("/api/identity", headers={"X-API-Key": key}).status_code)  # 200
  ```

  and with the real CLI (`python -m semantica.workbench --workspace <tmp> --port 8799 --no-browser`, three keys printed, then):

  ```
  curl -s http://127.0.0.1:8799/api/health
  {"status":"ok","capabilities":{"serialization":true,"shacl":false},"identity_configured":false,"frontend_present":false,"decision_model":true}
  curl -s -o /dev/null -w '%{http_code}' -H "X-API-Key: <printed publisher key>" http://127.0.0.1:8799/api/identity   -> 200
  ```

- Not caught because `tests/workbench/test_app_skeleton.py:439-453` only reaches `is_configured` through a fake module (`setattr(fake_auth, "is_configured", lambda cfg: True)`); no test uses the real one.
- Expected fix: add and export `is_configured(settings) -> bool` in `auth.py` (count identities through a short-lived connection; never bootstrap inside it; `False` when the workspace cannot be read), and add a test with the real module asserting `/api/health` flips `identity_configured` from `false` to `true` across a bootstrap.

### B2. The domain-purity guard does not pin what the records say it pins

- Where: `tests/workbench/guard/test_domain_purity.py:35` (relative imports are skipped: `ast.ImportFrom and node.level == 0`), `:29-37` (only `Import`/`ImportFrom` nodes are seen), `:25-26` and `:40-61` (file use is detected by five call names plus literal `sqlite3`/`socket` imports).
- What is wrong: the Activity Log says `domain/` is "pure — … pinned by a new guard"; the commit message repeats "pinned by a new guard". The guard sees only absolute `import`/`from … import` statements and five spellings of a file call. The code under `domain/` **is** pure today (I listed every import: standard library, `yaml`, `domain.*`), but a later package can break that with ordinary Python and the suite stays green.
- Reproduced: each line below was appended to `domain/proposal_state.py` in the scratch copy, then `pytest tests/workbench -q --ignore=tests/workbench/guard/test_upstream_untouched.py` (950 tests). Every row marked "survives" stayed `950 passed`; the first row shows that the guard does see the plain absolute spelling.

  | Added code | Result |
  |---|---|
  | `from semantica.workbench.repositories.identities import IdentityRepository` (module level) | killed (sanity check) |
  | `def _lazy():` / `    from ..repositories.identities import IdentityRepository` | **survives** |
  | `from ..db.connection import immediate` | **survives** |
  | `from .. import auth` | **survives** |
  | `importlib.import_module('semantica.workbench.repositories.identities')` | **survives** |
  | `__import__('semantica.workbench.db.connection', fromlist=['immediate'])` | **survives** |
  | `getattr(sys.modules['semantica.workbench.repositories.identities'], 'IdentityRepository')` | **survives** |
  | `importlib.import_module('sqlite3').connect(path)` | **survives** |
  | `importlib.__import__('sqlite3').connect(path)` | **survives** (purity tests only) |
  | `fd, tmp = tempfile.mkstemp(...)`; `os.write(fd, data)`; `os.replace(tmp, dest)` (the repository's own atomic-write idiom) | **survives** |
  | `shutil.copyfile(src, dst)` | **survives** |
  | `io.FileIO(p, 'r').read()` | **survives** |
  | `operator.attrgetter('read_text')(Path(p))()` | **survives** |
  | `Path(p).mkdir(...)`, `Path(p).touch()`, `os.remove(p)`, `os.listdir`, `os.stat` | **survives** (purity tests only) |
  | `open` obtained through `getattr(__builtins__, 'open')` | **survives** (purity tests only) |
  | `subprocess.run(cmd, capture_output=True)` | **survives** |

  The same hole exists in `tests/workbench/test_risk_policy.py:341-360`: a public `def persist(raw, dest)` using `tempfile.mkstemp`/`os.write`/`os.replace` in `domain/risk_policy.py` passes `test_no_public_function_of_the_policy_module_writes_anything` and both purity tests (the brief's "writing public function must turn it red" holds only for a name containing update/set/save/write/edit/modify or the literal strings `write_text`/`open(`/`shutil.`).
- Expected fix: (1) resolve `ImportFrom` with `level > 0` against the module's own package before applying the allowlist; (2) switch to an allowlist of imported modules by name (`dataclasses`, `datetime`, `enum`, `typing`, `collections.abc`, `hashlib`, `yaml`, `pathlib`) and reject `importlib`, `subprocess`, `ctypes`, `__import__`, `sys.modules` outright; (3) for file and database use, add a runtime check that does not depend on spelling — e.g. a test that installs `sys.addaudithook` and fails on the `open`, `socket.*` and `subprocess.*` events while the domain test modules run. Keep the AST scan as the fast path.

### B3. The "no identity switching" guard is a name regex; the DoD's "only `GET /api/identity`" is not asserted

- Where: `tests/workbench/routes/test_identity.py:82-94`.
- What is wrong: the test rejects route paths matching `switch|impersonat|simulat|become|login-as|su/` and function definitions matching the first three words in `routes/*.py` only. The DoD line is "服务端只有 `GET /api/identity` 一个身份端点". The delivered code satisfies it (I grepped the whole package: the only registrations are `GET /api/identity`, `GET /api/health` and the static routes in `app.py`), but nothing would fail if it stopped being true. The brief itself asked for the name-based check, so this is the brief's weak form carried over.
- Reproduced (scratch copy): with any one of the following appended to `semantica/workbench/routes/identity.py`, `pytest tests/workbench -q --ignore=tests/workbench/guard/test_upstream_untouched.py` → `950 passed`:

  ```python
  @router.post("/identity/keys")            # mints a key for any identity
  def issue_key(target_id: str, identity: Identity = Depends(current_identity)): ...
  @router.post("/identities/{target_id}/token")
  @router.get("/identity/as/{target_id}")   # answers as any identity
  ```

  The brief's own mutation (`POST /api/identity/switch`) is killed as recorded.
- Expected fix: assert the exact set — e.g. `{(r.path, tuple(r.methods)) for r in app.routes if "identit" in r.path or "token" in r.path or "key" in r.path} == {("/api/identity", ("GET",))}` — and scan the whole package (`semantica/workbench/**/*.py`), not only `routes/*.py`.

### B4. An Activity Log statement does not reproduce: the T014 verification test stays green, and passes for the wrong reason

- Where: Activity Log (last entry): "`stopped → running` removed → `test_every_paused_status_can_return_to_running`"; brief T014 验证: "从 `RUN_TRANSITIONS` 删掉 `stopped → running` 后「每个暂停态都能回到 running」用例必须变红"; `tests/workbench/domain/test_run_state.py:129-146`.
- What is wrong: the test searches for any path back to `running`. With the direct edge deleted, `stopped → waiting_approval → running` still reaches it, so the test does not notice. The mutation is killed by two other tests, but neither is the one the brief and the log name, and the DoD requires "六个子任务的「验证」逐条成立，命令与输出记入活动日志".
- Reproduced (scratch copy): delete `(RunStatus.stopped, RunStatus.running),` from `RUN_TRANSITIONS` and its `EDGE_CONDITIONS` entry in `semantica/workbench/domain/run_state.py`, then:

  ```
  pytest tests/workbench/domain/test_run_state.py::test_every_paused_status_can_return_to_running -q
  1 passed
  pytest tests/workbench/domain/test_run_state.py -q
  FAILED test_the_transition_set_is_the_diagram_plus_the_three_text_edges
  FAILED test_a_stopped_run_continues_only_after_a_timeout_or_a_user_stop
  ```

- Expected fix: correct the log entry (name the two tests that actually fail, and state that the brief's item cannot hold as worded); make the test assert what its name and the brief mean — for each paused status, the direct edges it relies on (at least `stopped → running` for a resumable stop reason), not merely reachability.

## 3. Non-blocking findings

### Medium

**N1. The `PolicyWatcher` is unreachable from the running application.**
- Where: `semantica/workbench/auth.py:279-294`.
- What: `bootstrap` builds the watcher, with the audit callback as a local closure, calls `load_initial()` and returns only the loaded policy. `BootstrapResult` has no watcher field and the lifespan hook discards the result. `grep -rn "PolicyWatcher" semantica/` finds the constructor only here (plus tests); nothing in the package calls `.current()`. "运行中文件被改则写审计并重新加载" therefore exists only in unit tests; a later package that needs it must rebuild both the watcher and the audit callback.
- Fix: expose the watcher (e.g. `BootstrapResult.watcher` plus a module-level accessor such as `auth.policy_watcher(settings)`), and turn `on_event` into a reusable function.

**N2. Who may adopt a new evidence version contradicts the REST contract, and a test pins the contradiction.**
- Where: `semantica/workbench/domain/proposal_state.py:424-428` (`_author_adopts`: author and modeler); `tests/workbench/domain/test_proposal_state.py:587-594` asserts a reviewer gets `FORBIDDEN_ROLE`.
- Document: rest-api.md line 127, `POST /proposals/{id}/adopt-evidence` … 角色 评审者. Under the presets the author is the modeler and never a reviewer, so the documented role can never call it and the undocumented role can.
- Reproduced: `transition(ProposalState.proposed, ProposalAction.adopt_evidence, p, facts(REVIEWER, new_evidence_version=2))` → `ProposalRejected FORBIDDEN_ROLE`; the same with `facts(MODELER, …)` → `proposed`.
- Fix: decide (reviewer per the contract, or author per the code) and reconcile code, test and contract; if the code stays, record the deviation in the canvas.

**N3. A voter who lost the role after voting still counts toward the quorum.**
- Where: `semantica/workbench/domain/proposal_state.py:276-292` (`valid_approvers` filters by action, superseded, evidence version and author only) and `:563-567`.
- Document: data-model.md `proposed → approved` "且**每一名**批准者都持有 `required_role`"; brief: "每一票合格批准都要求批准者持有 `required_role`".
- Reproduced: L3 proposal (`required_role=reviewer`), identities 建模者/评审者/发布者/第二评审者. 评审者 votes, then loses the reviewer role (or is deleted from the identity table). When 发布者 votes: `next_state=approved, approvals_complete=True`. The whole-set sufficiency check in `_approver_eligible` hides this only while fewer than two eligible identities remain.
- Fix: intersect the voters with the currently eligible identity ids in `transition` (`(valid_approvers(...) & eligible_ids) | {actor.id}`), and add the case to the tests.

**N4. The page-proposal re-submit path in rest-api.md is `ILLEGAL_TRANSITION`.**
- Where: `semantica/workbench/domain/proposal_state.py:73` (`submit` only from `draft`), `:118-126`.
- Document: rest-api.md line 176: "不属于任何运行、由页面提交的提案，在超时或停止之后由作者重新提交（`POST /proposals/{id}/submit`，产生新的停止时刻）".
- Reproduced: `transition(ProposalState.timed_out, ProposalAction.submit, …)` → `ProposalRejected ILLEGAL_TRANSITION`. The only way back is `continue_run`, which has no author, role, non-empty or baseline guard at all (probe: an `admin` who is neither author nor reviewer continues a timed-out proposal).
- Fix: decide whether `timed_out/stopped → proposed` is reached by `submit` for run-less proposals (then open `(timed_out, submit)`/`(stopped, submit)` with the submit guards) or document that the route maps to `continue_run`, and pin it.

**N5. `replan_done` carries two guards the data model does not list, and one of them blocks the normal "改一下" outcome.**
- Where: `semantica/workbench/domain/proposal_state.py:107-115` (`quality_passed`, `draft_is_target`), `:344-348`.
- Document: data-model.md `revised → proposed`: "重新计划完成：依据版本递增，写明改了什么". sse-events.md: the replan produces "重算的差异与质量" as a new evidence version.
- What: `_draft_is_target` compares the draft pointer with the proposal's **pre-replan** target. A replan whose new parameters produced a new draft can never finish unless the caller passes a half-updated `Proposal` (new target, old evidence version); `Transition` carries no new target either. Neither guard is tested (both survive removal against the whole suite).
- Reproduced: `transition(ProposalState.revised, ProposalAction.replan_done, revised, facts(new_evidence_version=2, change_note="narrowed", pointers=ProjectPointers(<new draft>, …)))` → `ProposalRejected EVIDENCE_CHANGED`.
- Fix: drop `draft_is_target` from this row (the card shows `data_changed` and `approve` is guarded anyway), or evaluate it against the new evidence version's target; return the adopted target in `Transition`; add a test with a moved draft.

**N6. Guards the documents list are not pinned by any test (each survives removal against the whole suite).**
- `proposed → rejected` minus `not_timed_out` (`proposal_state.py:87-90`; data-model row: 未超时) — after the deadline a reject succeeds and stops the run as non-resumable.
- `timed_out → proposed` minus `evidence_revalidated` (`:123-126`; data-model row: 重新校验依据（指针未变、质量报告仍有效）) — `test_continue_from_here_revalidates_the_evidence` covers the `stopped` path only.
- `approved → stopped` minus `may_stop` (`:131-134`) — the row the canvas adds is unguarded in effect: any identity can stop an approved proposal.
- `proposed → proposed (adopt_evidence)` minus `newer_evidence` (`:103-106`) — adopting the current or an older version marks the existing votes superseded.
- Same row minus `author_adopts` (tested on the `approved` path only).
- Also unpinned, but these guards are additions of this package rather than document rows: `not_timed_out` on `request_changes`, and the two `replan_done` guards of N5.
- Reproduced on the scratch copy with the three document-listed guards removed: reject after the deadline → `next_state=rejected, run_stops_with=rejected` (not resumable); `timed_out → proposed` with moved pointers and `quality_report_valid=False` → `proposed`; `adopt_evidence` on a `proposed` proposal with `new_evidence_version` equal to the current one → `proposed, evidence_version=1, supersede_decisions=True` (the existing votes are wiped with no new evidence).
- Fix: one negative case each in `test_proposal_state.py`.

**N7. "None of these failures writes an audit row" is not pinned for the 503 and the role-403 branches.**
- Where: `semantica/workbench/auth.py:365-367` (503), `:374-376` (403); `tests/workbench/test_auth.py:249-267` (the 503 test never counts rows); `tests/workbench/guard/test_audit_tamper.py:112-136` ((f) covers 401 and Host/Origin only, and its Origin case accepts `in (401, 403)`).
- Reproduced: adding an `AuditEventRepository(...).append(...)` inside `immediate(...)` to either branch leaves `pytest tests/workbench/test_auth.py tests/workbench/routes/test_identity.py tests/workbench/guard/test_audit_tamper.py -q` at `30 passed`. (The 401 branch is pinned: the same edit there fails (f).) The code is correct today — my probe counted rows before and after fourteen refusals, all unchanged (`2->2`).
- Fix: count rows in the 503 test, add a roleless-identity case to (f), pin the Origin status.

**N8. "已存在则不动" for the workspace policy is not pinned.**
- Where: `semantica/workbench/auth.py:273-277`.
- Reproduced: replacing `if not policy_path.exists():` with `if True:` (the package default overwrites the person's edited policy on every start) leaves the whole suite green (`950 passed`).
- Fix: edit the copied policy in the test, bootstrap a second time, assert the edit survives.

**N9. Eight of the fifteen `source:` citations in the default policy point at the wrong requirement.**
- Where: `semantica/workbench/policy/risk_policy.default.yaml:33, 35, 40, 41, 42, 43, 47, 49`.
- What: all eight cite "FR-024 …". FR-024 is 双模型协同 (generator/auditor cross-review); it says nothing about opening sources or snapshots, import, text generation, draft editing, creating or submitting a change set, or deleting a class. Accurate places: FR-003 and FR-075 (来源与打开, 打开产物), rest-api `POST /projects/{id}/ingest` L1, FR-023, `PATCH /projects/{id}/draft` L1, `POST /projects/{id}/proposals` L1, `POST /proposals/{id}/submit` L2 modeler, FR-050 (删除类). The seven others are right (`run_quality`, `ask`, `run_generation`, `publish`, `export_delivery`, `adjudicate`, `batch`). The brief itself named FR-024; the citations were copied rather than checked, so the commit's "every action citing its source" is formally true and substantively wrong for eight actions.
- Fix: correct the eight citations (YAML only; no test reads them except the `publish` string used as an anchor in `test_risk_policy.py`).

**N10. `identities.yaml` is parsed with plain `yaml.safe_load`.**
- Where: `semantica/workbench/auth.py:167`.
- Reproduced: `identities:\n  - display_name: 审计员\n    roles: [reviewer]\n    roles: [admin]\n` → bootstrap succeeds and the identity is stored with `['admin']`. The policy loader refuses duplicate keys for exactly this reason. Also `invalid UTF-8` → `UnicodeDecodeError` (a `ValueError`, fine) but a directory in place of the file → `IsADirectoryError`, although the docstring promises `ValueError`.
- Fix: use `load_yaml` from `domain/risk_policy.py`; wrap `OSError`/`UnicodeDecodeError` into `ValueError`; add the duplicate-key case to `test_a_malformed_identities_file_is_refused`.

**N11. No stage map ships, although T016 step 4 asks the implementer to fill one in.**
- Where: `semantica/workbench/policy/stage_maps/` (README only); canvas entry "没有随包提供任何阶段映射文件".
- What: D-09 ("另设显式映射表，把外部方法论的 13 个阶段映射到内置 9 步") and D-10 still have no instance after the only package that owns `stage_maps`. The refusal to invent a map is defensible (the 13 stages live in the external directory that research.md R5 describes, and naming it raises a C-004 question), but then the item needs an owner and a ruling, not only a recorded deviation. `README.md:17` also documents `load_stage_map(path)` while the function takes text or bytes.
- Fix: coordinator decision (which package delivers the 13→9 map, and how the methodology may be named under C-004); correct the README signature.

### Low

**N12. `PolicyWatcher` details.** `domain/risk_policy.py:339-342`: an unreadable or deleted policy file keeps the old policy silently, with no `policy.changed_on_disk` row. `auth.py:273-277`: the first-start copy is a plain `shutil.copyfile`; a crash mid-copy leaves a truncated file that is never repaired and makes every later start fail (reproduced: `PolicyError: <policy>: the policy is missing [...]`, file still truncated) — write to a temporary file and rename. `risk_policy.py:313`: the default loader records `path="<policy>"`, not the watcher's path. `DEFAULT_TIMEOUT_MINUTES` and `DEFAULT_BATCH_THRESHOLD` (`:27-28`) are unused (20 → 200 survives).

**N13. `ProjectPointers.published_snapshot_id` defaults to `None`.** `domain/models.py:200`. With `published_head_version_id` set and the snapshot forgotten, a first-release proposal (base `None`) is judged `current` (reproduced), although data-model.md makes that `base_moved`. Make the field required or treat the inconsistent pair as `base_moved`.

**N14. Execution does not check that the grant belongs to this proposal.** `domain/proposal_state.py:311-320` (`_live_grant`) ignores `grant.proposal_id`: a grant of another proposal executes this one (reproduced). `:483-490` (`_executor_has_role`) does not require the executor to be among the approvers of the current evidence version: a grant naming the author (who holds the role) executes (reproduced). Both match the data model's re-check list, so this is hardening: one comparison each.

**N15. Default policy under the preset identities.** `delete_class` (L2, modeler) and `submit_change_set` (L2, modeler) have **zero** eligible approvers (no preset is both modeler and reviewer), so a proposal requiring either can never be approved locally and `delete_class: delegable` is moot (reproduced by listing `eligible_approvers` per action). All L0 actions are pinned to `required_role: modeler` while rest-api marks L0 reads 任意. `RiskPolicy.batch_level(n)` (`risk_policy.py:86-90`) is an escalation helper (≥ threshold → L3, otherwise L1 whatever the action) that the brief said not to invent; it is unused.

**N16. Recovery table details.** `domain/recovery.py:127-142`: rows 1–2 do not test the proposal-state column (plan.md: `proposed`), so `waiting_approval` with an `approved` proposal (approved, not yet executed when the process died) yields `keep` (reproduced). `CONTINUE_FROM_CURSOR` (`:20`) is exported but no row yields it. The owner split (row 5 WP09 although it reads the proposal, row 10 WP16 although it does not) is the implementer's assignment and not derivable from the plan — fine, but worth a line in the canvas.

**N17. Scope.** 32 files: 26 in `owned_files`, 6 outside. `app.py` is 5 insertions / 3 deletions (recorded, within ≤5). `conftest.py`, `test_app_skeleton.py`, `test_persistence.py` are recorded (canvas). Not recorded or contrary to the brief: `tests/workbench/guard/test_domain_purity.py` is outside `owned_files` (mentioned in the log, not as an out-of-list change); `tests/workbench/routes/__init__.py` contradicts the T017 note "本包不在那里建文件" (WP08 is to add it). The brief's allowance for `app.py` was a bootstrap call in the lifecycle; what was changed is the `require_identity` signature (WP01's note says `auth.current_identity()` is called without arguments, the brief defines it with two — the conflict is real and the recorded resolution is reasonable).

**N18. Test quality.**
- `tests/workbench/test_auth.py:40-48` is named "…verification_is_constant_time" but cannot observe timing: `hmac.compare_digest(a, b)` → `a == b` survives the whole suite. Check the source (`"compare_digest" in inspect.getsource(verify_api_key)`) or drop the claim from the name.
- `tests/workbench/domain/test_pipeline.py:118-124` `test_no_real_organisation_is_named_in_shipped_maps` checks nothing about organisation names (the loop body only asserts `"stage:" in text`) — vacuous.
- `test_pipeline.py:84` `bad-step` passes for the wrong reason: with `seq in STEP_NUMBERS` removed from the loader it still fails through the coverage rule (`test_malformed_stage_maps_are_errors` stays green).
- `RunKind`, `RunTrigger`, `PlanSource` have no golden rows; removing a value from any of them survives, although brief and log say "任一枚举".
- `repr=False` on `BootstrapResult.keys` and the length checks in `identity_id_of` are unpinned (both survive).
- `test_run_state.py:73-74` says three edges are "not in the diagram", but `replanning → failed` and `failed → stopped` are drawn in plan.md (lines 345, 356) and are in the test's own `DIAGRAM`; `run_state.py:15-18` repeats it. The edge count (27) is right.
- `test_risk_policy.py:17-35` says "copied from contracts/rest-api.md and data-model.md"; only `run_quality`, `run_generation`, `publish`, `adjudicate` (and the role of `submit_change_set`) are there — the other rows are the brief's or the implementer's.
- `test_one_verification_stays_under_50_ms_here` failed once in my runs while other processes were busy (wall-clock assertion); a flake risk on a loaded runner.
- Golden tables that do match the documents: enum values, recovery rows, needs-you, input bypass, pipeline steps.

**N19. Delegation.** `domain/delegation.py:17-46`: `initiator_id` is accepted and never used; given only other initiators' approvals the count is 2 (reproduced) — "同一发起者" is left to the caller. `automatic_execution_allowed` (`:60-80`) has no role input, so I-19's "必须持有 required_role，否则照旧出卡" is also the caller's job.

**N20. Small domain mismatches.**
- `stop` may be issued by any modeler (`proposal_state.py:417-421`); rest-api.md: 作者.
- `execute` (`:135-143`) does not re-check the quality gate; plan.md's diagram and I-3 list "质量门有效". The brief's guard list omits it too.
- `Proposal.diff_id` / `quality_report_id` are optional (`models.py:231-232`) but NOT NULL in data-model.md and in `001_init.sql`.
- `RiskLevel.default_approvals` (`models.py:38-42`) duplicates `risk_policy.LEVEL_APPROVALS`.
- `card_state(..., decisions=())` (`display_state.py:103`): a caller that omits `decisions` shows the approver `handled_by_others` for their own approved proposal (reproduced). Make it required.
- `run_state.can_transition` (`:146-170`) does not enforce "进入 `waiting_approval` 必须带提案" (`True` for a run without a proposal — reproduced), and its second stop-reason block (`:164-169`) is dead code.
- `ThrottledLog._last` (`auth.py:300-319`) is bounded per source, not in size: 5000 distinct sources inside ten seconds keep 5000 entries. Acceptable on loopback.

## 4. Verification table

Run on the scratch copy unless noted. "Whole suite" = `pytest tests/workbench -q --ignore=tests/workbench/guard/test_upstream_untouched.py` (950 tests; the 7 git-dependent guard tests need the lane).

| Item | Result | Evidence |
|---|---|---|
| Whole workbench suite (lane) | reproduced | `957 passed, 3 warnings in 15.20s` |
| `tests/test_python_support_policy.py` (lane) | reproduced | `14 passed` |
| Brief's DoD command (lane) | reproduced | `735 passed, 3 warnings in 4.28s` |
| `pytest tests/workbench/guard -q` (lane) | reproduced | `20 passed` — 7 tamper + 2 purity + 4 layering + 7 upstream |
| ruff / black / isort / mypy / flake8 (lane) | reproduced | `All checks passed!` / `61 files would be left unchanged.` / exit 0 / `Success: no issues found in 35 source files` / exit 0 |
| T012 — publisher preset without reviewer | reproduced | `PRESET_ROLES["publisher"]={Role.publisher}` → 8 tests red, incl. the named `test_a_preset_publisher_can_approve_a_release` |
| T012 — an enum value removed | reproduced for the 12 listed enums; **not** for `RunKind`/`RunTrigger`/`PlanSource` | `ToolCallStatus.denied` removed → `test_enum_values_match_the_data_model` red; `RunKind.export` removed → whole suite green |
| T013 — approvals counted by decisions | reproduced | `test_two_votes_by_one_person_do_not_reach_two` red; same for `count_approvals` |
| T013 — deadline check added to execute, literal | equivalent mutant (as the log states) | `950 passed` with `"not_timed_out"` added to the execute row |
| T013 — same, state-agnostic (the form the log took) | reproduced | `test_an_approved_proposal_stays_executable_after_its_deadline` and `test_the_deadline_binds_only_the_proposed_phase` red |
| T013 — baseline rule removed | reproduced | `test_a_baseline_is_needed_exactly_when_the_project_has_a_release` red |
| T014 — `stopped → running` removed | **not reproduced as recorded** | whole suite red, but via `test_the_transition_set_is_the_diagram_plus_the_three_text_edges` and `test_a_stopped_run_continues_only_after_a_timeout_or_a_user_stop`; the named test passes (`1 passed`) — B4 |
| T014 — recovery default `continue_from_cursor` | reproduced | `test_unknown_combinations_go_to_a_human` red (9 cases) |
| T015 — data-changed / final-minutes swapped | reproduced | `test_data_changed_outranks_the_final_minutes` + 24 combination cases red |
| T015 — `awaiting_approval` ignores `suspended_step` | reproduced | `test_step_states_are_stored_except_awaiting_approval` red (also red when it ignores the run status or the step status) |
| T016 — watcher loads before auditing | reproduced | `test_a_changed_file_is_audited_before_it_is_loaded` red |
| T016 — `publish` at L0 | reproduced | `test_the_default_policy_matches_the_golden_rows` + 5 red |
| T016 — a writing public function | reproduced for `write_text`; another spelling survives | `save_policy` → red; `persist` via `tempfile`/`os.write`/`os.replace` → whole suite green — B2 |
| T017 — `prev_hash` link check removed | reproduced | `test_verify_reports_a_rewritten_link` red (and the deleted-row case) |
| T017 — 401 branch writes an audit row | reproduced | `test_unauthenticated_requests_never_reach_the_audit_chain` red |
| T017 — `POST /api/identity/switch` added | reproduced | `test_no_route_switches_or_impersonates_an_identity` red; three other spellings survive — B3 |
| Log — `deadline_for` ignoring the two minutes; self-approval allowed; wrong key verifying; keys committed before printing; throttle forgetting its window; unlisted actions defaulted; delegation sparing a non-delegable action | reproduced | each kills the corresponding test (`test_deadline_and_final_minutes`, `test_who_may_approve_an_l2_publisher_proposal[self-approval]`, `test_identity_matrix`, `test_keys_are_printed_before_their_hashes_are_committed`, `test_denials_are_logged_throttled_and_never_contain_the_key`, `test_an_unlisted_action_is_an_error_not_a_default`, `test_approvals_required[publish-True-1]`) |
| Tamper (a) depends on the triggers | reproduced | update trigger removed from `001_init.sql` → (a)[UPDATE] red; delete trigger removed → (a)[DELETE] red |
| Tamper (b), (c), (d) each depend on their check | reproduced | `entry_hash` check removed → (b) red; `prev_hash` check removed → (c) red; `seq` check removed → (d) red |
| DoD — "只有 `GET /api/identity` 一个身份端点" | true of the code, not of the tests | package-wide grep; B3 |
| DoD — "`domain/` 不读写数据库与文件" | true of the code | every import under `domain/` listed; no file or database call |
| DoD — "没有任何修改策略的入口" | reproduced | no writing function; `approvals_required`/`resolve`/`current` only |
| DoD — C-004 | clean | no company or order-number pattern in the 6427 added lines; `examples/fibo-lei/records/` not referenced |
| Review Guidance 5 — nothing new outside the allowlist | reproduced | `git diff cb4c4611 cc8ff217 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'` empty |
| Review Guidance — "BEGIN 处的守卫加到执行上" | n.a. | WP02 code |

Reviewer mutations beyond the brief's and the log's: about 135. 38 survive the whole suite — B2 (12 spellings in `domain/` plus the `risk_policy.py` writer; three more survive the purity tests only), B3 (3), N6 (8), N7 (2), N8 (1), N18 (7: three enums, `compare_digest`, `identity_id_of`, `repr`, the `bad-step` stage-map case), N15 (1), N16 (1), and two that are practically equivalent (recovery row 9 without the resumable-stop-reason test, which needs facts that cannot occur together; the redundant front rule "executed and approver"). Two further survivors were run against their module only and are equivalent: `not_timed_out` added to execute, and the dead second stop-reason block.

## 5. Spec fidelity table

| Document | Code | Match |
|---|---|---|
| data-model.md 持久化迁移, 12 rows (`draft→proposed`, `proposed→approved/rejected/revised/timed_out/stopped`, `revised→proposed`, `timed_out→proposed`+`stopped→proposed`, `approved→proposed` adopt, `approved→stopped`, `approved→executed`, `revised→draft`+`rejected→draft`) | `PROPOSAL_TRANSITIONS`, 16 rows | all present; nothing beyond them plus `stopped → draft` (plan.md diagram) and `proposed → proposed (adopt_evidence)` (recorded). Guard differences: N2, N4, N5, N6, N20 |
| plan.md proposal diagram | same | consistent (`approved → rejected` closed in both) |
| Guard names per brief step 4 (submit, approve, reject, request changes, continue, adopt, execute) | `GUARDS`, 21 functions | present; `execute` without a quality re-check (N20) |
| Card nine states, data-model order, two brief rules in front | `display_state.card_state` | order matches; the front rule "executed and approver" is redundant with rule 6 (harmless); `decisions` optional (N20) |
| Project lifecycle, step `awaiting_approval` (eight step states) | `project_lifecycle`, `step_display` | match |
| plan.md run diagram | `RUN_TRANSITIONS` | 27 of 27 edges. Comment and test say `queued→failed`, `replanning→failed`, `failed→stopped` are "not in the diagram"; all three are drawn (plan.md lines 332, 345, 356) — comment only |
| Edge conditions as a table | `EDGE_CONDITIONS` | 27 entries; "进入 waiting_approval 必须带提案与停止时刻" is prose only (N20) |
| sse-events.md 「需要你」 | `needs_you` | exact, all 11 statuses × stop reasons |
| Brief: `resumable` | `resumable` | match |
| plan.md 输入旁路 (6 rows × 3) | `INPUT_DISPOSITION` (33 cells) | exact cell by cell; `handed_off` = `paused` row (addition, recorded) |
| plan.md 恢复表, 11 rows | `RECOVERY_ROWS`, 12 `_Row`s (row 6 split) | actions and row numbers match; rows 1–2 ignore the proposal-state column (N16); owners are the implementer's |
| Brief: nine recovery actions incl. `continue_from_cursor` | `RECOVERY_ACTIONS` | all defined; `continue_from_cursor` never produced |
| data-model.md enums (12 in the brief) | `models.py` | values verbatim |
| Brief T016 step 1: levels, timeout 15, batch 20 (待校准), delegation 3/5 (待校准), 15 actions, only `export_delivery`/`delete_class` delegable | `risk_policy.default.yaml` | match, thresholds as the user confirmed them; `source:` citations 8/15 wrong (N9); two L2 actions un-approvable under presets (N15) |
| rest-api.md "发布：L2；覆盖或批量时 L3" | `publish` L2 only | as the brief instructs (no escalation rule); `batch_level` helper exists (N15) |
| FR-051 / FR-115 / FR-024 action classes | policy + `delegation.py` | levels as the brief; "同一发起者" not enforced (N19) |
| research.md R7 nine steps (executor, exit criterion, landing, capability) | `PIPELINE` | verbatim; step 6 "手工/部分" recorded as `manual` |
| D-09 / D-10 explicit 13→9 stage map | loader only | no map shipped (N11) |
| Entity 8/9/11/12/18/22 fields | dataclasses | all fields present; `diff_id`/`quality_report_id` optional (N20); `PlanStep` nine keys exact |
| Brief: key `wbk_<ULID>_<base64url of 32 bytes>`, stored `pbkdf2_sha256$iterations$salt$hash`, one hash per check, `compare_digest` | `auth.py` | match (2000 keys: shape, 256-bit, unique; 500 hashes: 500 salts) |
| rest-api.md: 401 invalid key, 503 no identity, 403 missing role, failures never audited, bounded throttled log without key material | `current_identity` | match (fourteen refusal paths, audit rows unchanged; no key in DB/WAL/log/`repr`); 503/403 unpinned (N7); `is_configured` missing (B1) |
| rest-api.md `Identity` schema / openapi.yaml | `GET /api/identity` | exact |
| WP01 canvas wiring contract: `auth.bootstrap`, `auth.is_configured`, `auth.current_identity()` | `bootstrap` ✓, `is_configured` ✗, `current_identity(request, x_api_key)` | B1; signature conflict resolved by the recorded `app.py` change |
| Brief: bootstrap prints before committing; second start prints nothing | `bootstrap` | reproduced in process and with the real CLI (crash mid-print → 0 identities committed) |
| Brief: `identities.yaml` adds identities, presets unaffected | `extra_identities` | match; duplicate keys accepted (N10) |
| Brief: `PolicyWatcher` injected `read`, audit before load, error keeps old policy | `risk_policy.py` | match; unreachable from the app (N1) |
| FR-004 stage and lifecycle independent | `project_lifecycle` takes no stage | match |

## 6. Claims check

| Claim (source) | Result |
|---|---|
| "brief's command → 735 passed" (log) | true |
| "whole suite → 971 passed" (log, commit) | true (957 + 14) |
| "957 workbench" (log, commit) | true |
| "14 policy" (log, commit) | true |
| "incl. 15 guard tests" (log) / "incl. 13 guard tests" (commit) | **false** — both; `tests/workbench/guard` collects 20 |
| "ruff/black/isort clean" | true |
| "flake8 `--max-line-length=88 --extend-ignore=E203,W503` clean" | true |
| "mypy … clean (35 files)" | true |
| "the wheel built with the CI-pinned `uv==0.13.7`" | not reproducible — no pinned uv here and no network; built offline with uv 0.7.3 from the scratch copy |
| "the wheel carries the new modules and the default policy" | true — wheel lists `auth.py`, the nine `domain/*.py`, `routes/identity.py`, `policy/risk_policy.default.yaml` |
| "pure — … pinned by a new guard" (log) / "pinned by a new guard" (commit) | **false as a guarantee** — code is pure; the guard misses 15 ordinary spellings (B2) |
| "run state machine (27 edges)" | true |
| "the brief's 19 mutations for this package are each red" | true for 17; one red only in the state-agnostic form (said so in the log); one red, but not via the named test (B4). The log lists exactly 19 |
| "`stopped → running` removed → `test_every_paused_status_can_return_to_running`" | **false** — that test passes (B4) |
| "Adding only the state-gated `not_timed_out` guard to `execute` is an equivalent mutant" | true |
| "the calibration aims at 80 % of the budget and rounds down" | true |
| "`choose_iterations()` → 200 000 iterations, one verification 38 ms" | partly — 10 runs: 200 000 ×1, 180 000 ×8, 160 000 ×1 (single 20 000-iteration probe, noisy); 200 000 iterations verify in 38.8–39.9 ms median, inside the 50 ms budget |
| "app.py … (5 lines, within the brief's allowance)" / canvas "改了 5 行" | true — `git diff --numstat`: 5 insertions, 3 deletions |
| "every action citing its source" (commit) | formally true; 8 of 15 citations wrong (N9) |
| "keys wbk_<ULID><base64url>" (commit) | shape is `wbk_<ULID>_<base64url>`; underscore dropped in the message only |
| "Tests of WP01/WP02 that encoded 'WP03 not delivered' were updated to the delivered state" | true (canvas entry; diffs read) |
| "Deviation: no stage map shipped" | true, recorded (N11) |
| "Deviations recorded in `reasons-canvas.md`" (9 entries) | true — all nine read; the un-recorded ones are in N17 |
| "first start prints three keys once; later starts print nothing" | true — real CLI: 3 lines `name<TAB>id<TAB>key`, second start 0 |
| "failures … never audited (a throttled, key-free warning log)" | true of the code; 503/403 branches unpinned (N7) |
| "no endpoint switches or impersonates anyone" | true of the code; the test does not pin it (B3) |

## 7. Commands and key outputs (trimmed)

```
# lane (read-only)
cd <lane> && export PYTHONDONTWRITEBYTECODE=1 UV_OFFLINE=1
PYTHONPATH="$PWD" .venv/bin/python -m pytest tests/workbench -q -p no:cacheprovider            # 957 passed, 3 warnings in 15.20s
PYTHONPATH="$PWD" .venv/bin/python -m pytest tests/test_python_support_policy.py -q -p no:cacheprovider   # 14 passed
PYTHONPATH="$PWD" .venv/bin/python -m pytest tests/workbench/domain tests/workbench/test_auth.py tests/workbench/test_risk_policy.py \
    tests/workbench/guard/test_audit_tamper.py tests/workbench/routes/test_identity.py -q -p no:cacheprovider   # 735 passed
PYTHONPATH="$PWD" .venv/bin/python -m pytest tests/workbench/guard -q -p no:cacheprovider      # 20 passed
ruff check --no-cache semantica/workbench tests/workbench                                     # All checks passed!
.venv/bin/black --check semantica/workbench tests/workbench                                   # 61 files would be left unchanged.
.venv/bin/isort --check-only semantica/workbench tests/workbench                              # exit 0
.venv/bin/mypy --ignore-missing-imports --cache-dir=/dev/null semantica/workbench              # Success: no issues found in 35 source files
.venv/bin/flake8 --max-line-length=88 --extend-ignore=E203,W503 semantica/workbench tests/workbench   # exit 0
git diff --numstat cb4c4611 cc8ff217 -- semantica/workbench/app.py                             # 5	3
git diff cb4c4611 cc8ff217 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'   # (empty)
git status --porcelain                                                                         # (empty)

# scratch copy
rsync -a --exclude='/.git' --exclude='.mypy_cache' --exclude='.ruff_cache' --exclude='__pycache__' <lane>/ /tmp/sk-review-wp03/
cd /tmp/sk-review-wp03 && PYTHONPATH=/tmp/sk-review-wp03 .venv/bin/python -m pytest tests/workbench -q -p no:cacheprovider --ignore=tests/workbench/guard/test_upstream_untouched.py   # 950 passed (baseline for mutations)

# B1 (in process)            hasattr(auth, "is_configured") False; identity_configured(settings) False; /api/health identity_configured False; /api/identity 200
# B2/B3                      15 + 3 spellings appended; each: 950 passed
# B4                         test_run_state.py::test_every_paused_status_can_return_to_running -> 1 passed under the mutation; whole file -> 2 failed (other tests)
# N3                         next_state=approved, approvals_complete=True with one live and one stale vote
# N7                         503 branch audits -> 30 passed; 403 branch audits -> 30 passed; 401 branch audits -> 1 failed (f)
# N8                         policy overwritten every start -> 950 passed
# identity probes            14 refusal paths: audit rows 2->2 each; malformed 1.8 ms, unknown identity 1.5 ms, wrong secret 38.4 ms, correct 38.6 ms
#                            keys in workspace files: none; second start stdout: 0; auth log at DEBUG: 0; repr(BootstrapResult): 0
#                            identities.yaml duplicate roles -> ['admin']; truncated policy -> app does not start (PolicyError)
# PBKDF2                     choose_iterations x10: [200000, 180000*8, 160000]; 200000 iterations: median 39.9 ms (min 38.8, max 42.7)
# wheel (offline, uv 0.7.3)  UV_OFFLINE=1 uv build --wheel -> contains auth.py, domain/*.py (9), routes/identity.py, policy/risk_policy.default.yaml
```

Timing side channel, stated as requested: a malformed key and a well-formed key naming an unknown identity are answered in about 2 ms without any hashing; only a key that names an existing identity costs one PBKDF2 (about 38 ms). This reveals whether an identity id exists, which is acceptable — identity ids are not secrets (they are printed next to the key and appear in every approver list) and the 256-bit secret cannot be probed that way.
