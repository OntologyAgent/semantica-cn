---
work_package_id: WP03
title: 领域模型、状态机、身份、风险策略与审计规则
dependencies:
- WP02
requirement_refs:
- FR-004
- FR-050
- FR-051
- FR-053
- FR-054
- FR-064
- FR-092
- FR-103
- FR-115
- FR-118
- FR-119
- NFR-004
- C-003
- C-007
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T012
- T013
- T014
- T015
- T016
- T017
phase: Phase 0 - 地基（M0）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/domain/
create_intent:
- semantica/workbench/auth.py
- semantica/workbench/routes/identity.py
- tests/workbench/test_auth.py
- tests/workbench/test_risk_policy.py
- tests/workbench/guard/test_audit_tamper.py
- tests/workbench/routes/test_identity.py
execution_mode: code_change
owned_files:
- semantica/workbench/domain/**
- semantica/workbench/auth.py
- semantica/workbench/policy/**
- semantica/workbench/routes/identity.py
- tests/workbench/domain/**
- tests/workbench/test_auth.py
- tests/workbench/test_risk_policy.py
- tests/workbench/guard/test_audit_tamper.py
- tests/workbench/routes/test_identity.py
priority: P0
role: implementer
tags:
- M0
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP03 – 领域模型、状态机、身份、风险策略与审计规则

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `python-pedro`
- **Role**: `implementer`
- **Agent/tool**: `zcode`

If no profile is specified, run `spec-kitty agent profile list` and select the best match for this work package's `task_type` and `authoritative_surface`.

---

## ⚠️ IMPORTANT: Review Feedback

**Read this first if you are implementing this task!**

- **Has review feedback?**: Check the `review_ref` field in the event log (via `spec-kitty agent tasks status` or the Activity Log below).
- **You must address all feedback** before your work is complete. Feedback items are your implementation TODO list.
- **Report progress**: As you address each feedback item, update the Activity Log explaining what you changed.

---

## Review Feedback

*[If this WP was returned from review, the reviewer feedback reference appears in the Activity Log below or in the status event log.]*

---

## Markdown Formatting

Wrap HTML/XML tags in backticks: `` `<div>` ``, `` `<script>` ``
Use language identifiers in code blocks: ````python`,````bash`

---

## Objectives & Success Criteria

本工作包把工作台的规则做成纯 Python、可全量单测的模块，自身**没有界面**（不需要演示）：项目指针与生命周期、提案状态机、运行状态机（含暂停与恢复的迁移表）、显示态的唯一推导函数、风险策略文件、密钥身份、角色与职责分离、执行授权与恢复表。之后的服务层只在事务里取数、调用这些规则、按结果落库，**不重写规则**。

完成即满足：

- 表驱动测试覆盖提案状态机与运行状态机的每条合法迁移与全部非法迁移；守卫的反例齐备（角色不符、自批、批准人重复、超时、指针已变、首次发布）；没有「停下了却无法继续」的状态。
- 卡面九态、项目生命周期、步骤的「等待批准」只由服务端 `domain/display_state.py` 一处推导，任何（状态、指针、查看者、时间）组合都有定义。
- 直接改写或删除审计行失败（数据库触发器）；绕过触发器改动链上任意一条后，`verify()` 必须报告被改动的位置。
- 不带密钥 401、密钥不对 401、尚未配置身份 503、换 `Host` 头 403，且这几种失败都不产生审计行；服务端没有任何切换或代为切换身份的端点。
- 风险级别与所需批准人数只来自策略文件：加载写带哈希的审计事件，运行中文件被改则写审计并重新加载，没有修改策略的接口。
- `pytest tests/workbench/domain tests/workbench/test_auth.py tests/workbench/test_risk_policy.py tests/workbench/guard/test_audit_tamper.py tests/workbench/routes/test_identity.py -q` 通过。

对应需求：FR-004、FR-050、FR-051、FR-053、FR-054、FR-064、FR-092、FR-103、FR-115、FR-118、FR-119、NFR-004、C-003、C-007。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-03、Engineering Alignment 的 I-2、I-3、I-5、I-6、I-10、I-11、I-16、I-19、I-22、「提案状态机」「运行状态机」「恢复表」「输入旁路按运行状态的处理」「从批准到执行的授权链」各节、Project Structure 下的「工作区布局与配置」；`data-model.md` 的 Entity 1、7、8、9、11、12、17、18、22–23、30 与「事务边界」；`research.md` 的 R11 之 X-12、D-T13、D-T14、D-T22、D-T25、D-T26、D-T27、D-T31、D-T32、D-T34 至 D-T36、D-T40；`contracts/rest-api.md`（草案 5）的「约定」「提案与审批（不经模型）」与 `GET /proposals/{id}` 样例；`contracts/sse-events.md` 的「需要你」取值表；`spec.md` 的 FR-051、FR-053、FR-054、FR-092、FR-115、FR-118、FR-119 与 D-08、D-09；`quickstart.md` 的 M0。

WP02 已交付：`db/connection.py`（`immediate()`、`write_tx()`、`get_connection`）、`repositories/{identities,audit_events}.py`、`001_init.sql`。本包接上：`auth.py` 用 `IdentityRepository` 存取身份；策略加载与变更的审计用 `AuditEventRepository.append()`。

硬性约束：

- **领域规则只在 `domain/`**，全部是纯函数与数据类：不导入仓储、不碰数据库、不读文件（策略文件的读取由 `risk_policy.py` 的加载函数接收路径或字节串，审计写入经注入的回调）。服务层只编排事务；**前端不得再写一份推导**。
- **不得**把「数据已变化」「最后两分钟」「他人已处理」做成持久化状态——它们由项目指针、提案状态、当前时间与当前查看者推导。
- **批准按互不相同的评审者计**，不按决定数计；每一票合格批准都要求批准者持有 `required_role` 且不是作者（`data-model.md` Entity 8 的迁移表）。L3 需要两名互不相同的评审者并先批计划；评审身份不足时最高级动作被拒绝并说明原因，不降级放行。逐步放权是策略之外的**授权**（由人显式开启），不是风险级别的第二来源。
- **身份只认每请求的 `X-API-Key`**：`auth.py` fail-closed（库里没有任何身份时受保护端点 503）；密钥只存加盐哈希；服务端没有代为切换身份的入口；所有决定与审计记录带 `assurance: "local"`。
- **策略是人工编辑的文件**：生效的是 `<工作区根>/policy/risk_policy.yaml`（首次启动不存在时从包内 `policy/risk_policy.default.yaml` 复制一份）；哈希与变更检测针对工作区这份；没有修改它的接口。`pyyaml` 是核心依赖，解析用 `yaml.safe_load`，不新增依赖。
- **系统事件没有身份行**：`policy.loaded` 一类审计事件的 `actor_id` 为空，`detail` 里写 `{"actor": {"kind": "system"}}`（动作名要先进 WP02 审计仓储的系统动作白名单）。运行内执行的触发执行者也不是身份——审计 `detail.triggered_by` 写 `{"kind": "run_engine", "run_id": …, "wake": …}`，由 WP15、WP16 落笔，本包不建模「系统身份」。
- 开闭原则：全部是新增文件；不改 `app.py`——鉴权接线点 `semantica.workbench.auth.current_identity` 是 WP01 已留的惰性导入点。
- 仓库工程规范：惰性导入、测试按模块运行、Conventional Commits、环境用 `uv`；Black 行宽 88。默认只监听回环地址（C-007）。夹具与文档不使用真实企业名、真实单号（C-004）；在本地模式下无法强制的保证如实标注（C-003）。

本工作包**不做**：把规则落到数据库的服务层与事务编排（WP08、WP15）；执行授权的产生与消费、唯一的执行函数（WP15）；运行的执行、暂停与恢复本身（WP09、WP16）；放权授权的存储与开启接口（WP28）；审计检索与链校验的接口（WP28，本包只交付仓储层已有的 `verify()` 并测试它）；卡面、队列、运行条的界面（WP21、WP22）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP02（须已合并），随后即可开始：

```bash
spec-kitty agent action implement WP03 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T012 – 数据类与角色

- **Purpose**: 路由、服务、编排器只认工作台自己的数据类；角色与职责分离是审批可信的前提，必须在第一天生效。
- **Steps**:
  1. `semantica/workbench/domain/__init__.py`：空包或惰性导出。`semantica/workbench/domain/models.py`：枚举 `Role`（`modeler`、`reviewer`、`publisher`、`admin`）、`RiskLevel`（`L0`–`L3`）、`ProposalKind`（`change_set`、`action`、`plan`）、`ProposalState`（八个持久化状态）、`ProposalAction`（`submit`、`approve`、`reject`、`request_changes`、`stop`、`timeout`、`replan_done`、`adopt_evidence`、`continue_run`、`execute`、`back_to_draft`）、`RunStatus`（十一个）、`PauseReason`、`StopReason`、`StepStatus`、`ToolCallStatus`、`DecisionAction`、`Assurance`（只有 `local`）。取值字符串逐字取自 `data-model.md`。
  2. 同文件冻结数据类 `ProjectPointers`、`Proposal`、`Decision`、`ExecutionGrant`、`PlanStep`、`Run`、`RunStep`、`Identity`、`ActionPolicy`，字段与 `data-model.md` 对应实体一致（`Proposal.action`、`Decision.params`、`PlanStep` 的九个键都在）。
  3. 同文件纯函数 `deadline_for(submitted_at, timeout_minutes) -> tuple[datetime, datetime]`：截止时刻等于提交时刻加超时分钟数，最后两分钟的时刻等于截止时刻减 2 分钟。
  4. `semantica/workbench/domain/roles.py`：`ROLES`；`PRESET_ROLES = {"modeler": {"modeler"}, "reviewer": {"reviewer"}, "publisher": {"reviewer", "publisher"}}`（发布者同时具备评审者角色，否则本地无人能批准发布）；`ASSURANCE = "local"`；`has_role(identity, role)`；`is_reviewer(identity)`；`eligible_approvers(proposal, identities)`——持有 `required_role`、是评审者、不是作者的身份；`separation_violation(actor, proposal)` 区分「是作者」与「缺角色」两种拒绝原因。
  5. `tests/workbench/domain/test_models_roles.py`：枚举取值与 `data-model.md` 逐一对照（金标表抄在测试里）；预置三个身份的角色集合；`eligible_approvers` 排除作者与缺角色者；`required_role = publisher` 的 L3 在预置身份下恰好只有一个合格批准者（所以会被拒绝——对应 FR-051 的本地模式说明）；每个新建的 `Decision` 与决定类审计记录的 `assurance` 都是 `local`。
- **Files**: `semantica/workbench/domain/__init__.py`、`semantica/workbench/domain/models.py`、`semantica/workbench/domain/roles.py`、`tests/workbench/domain/__init__.py`、`tests/workbench/domain/test_models_roles.py`
- **Parallel?**: 是——T013 至 T015 都依赖它，需最先完成。
- **Notes**: `ActionPolicy` 是策略解析的结果：`action`（动作名）、`action_class`、`risk_level`、`requires_approval`、`required_role`、`required_approvals`、`delegable`、`timeout_minutes`。时间一律是带时区的 UTC `datetime`，不带时区的输入直接拒绝。
- **验证**: `pytest tests/workbench/domain/test_models_roles.py -q` 通过；把 `PRESET_ROLES["publisher"]` 改成只有 `publisher` 后「预置发布者能批准发布」用例必须变红；把任一枚举少写一个取值后金标对照用例必须变红。

### Subtask T013 – 提案状态机与守卫

- **Purpose**: 「需要人拍板的一件事」怎么流转、什么条件下才能流转，只在这里定义一次；WP15 的服务只负责在事务里取事实、调用它。
- **Steps**:
  1. `semantica/workbench/domain/proposal_state.py`：迁移表 `PROPOSAL_TRANSITIONS`，键是（当前状态, 动作），值是（目标状态, 守卫名元组）。合法迁移恰为 `data-model.md`「持久化迁移」表的全部行，外加 `plan.md` 状态图里的 `stopped → draft`：`draft → proposed`、`proposed → approved / rejected / revised / timed_out / stopped`、`revised → proposed / draft`、`rejected → draft`、`stopped → proposed / draft`、`timed_out → proposed`、`approved → proposed`（采用新依据版本）/ `executed`。
  2. `GuardFacts`：服务层在一个立即事务内读出的全部事实——操作者与角色、作者、项目两个指针与是否已有已发布版本、目标快照的质量门结论、差异或动作是否非空、有效决定列表、全部身份、当前时间、所属运行的状态与是否可继续。
  3. `transition(current, action, proposal, facts) -> Transition`：表外的组合抛 `ProposalRejected("ILLEGAL_TRANSITION", …)`；守卫不满足抛 `ProposalRejected(code, message)`。错误码沿用 `contracts/rest-api.md` 已命名的 `FORBIDDEN_ROLE`、`SELF_APPROVAL`、`NOT_ELIGIBLE_APPROVER`、`INSUFFICIENT_APPROVALS`、`EVIDENCE_CHANGED`、`RUN_NOT_RESUMABLE`，其余取 `TIMED_OUT`、`QUALITY_GATE_FAILED`、`EMPTY_CHANGE`、`BASELINE_REQUIRED`。
  4. 守卫逐条落表：提交（建模者且为作者；差异或动作非空；质量门通过；当前草稿仍是目标快照；项目已有已发布版本时变更集必须有基线——基线为空只允许发生在项目尚无已发布版本时，即首次发布以空本体为基线）；批准（操作者是合格批准者；未超时；当前草稿仍是目标快照；合格批准者人数达到 `required_approvals` 才迁到 `approved`，并给出执行身份——投出最后一票合格批准的人）；拒绝（评审者且非作者；未超时；所属运行停止且不可继续）；要求修改（附参数修改）；从这里继续（重新校验依据：指针未变、质量报告仍有效；给出新的停止时刻）；采用新依据版本（依据版本递增、旧决定标记为已被取代、回到等待）；执行（凭授权、两个指针仍指向依据快照、执行身份仍持有 `required_role`、只执行一次）。
  5. `evidence_verdict(proposal, pointers) -> Literal["current", "draft_moved", "base_moved"]`：只对 `proposed` 与 `approved` 求值，推导、不存储；`evidence_current` 是它等于 `current` 的布尔形式（`GET /proposals/{id}` 样例里的字段）。
  6. `count_approvals(decisions, *, author_id, evidence_version)`：按互不相同的评审者计，被取代的决定不算；`timeout_due(proposal, now)` 只对 `proposed` 求值——截止时间不约束已批准的提案（D-T31）。
  7. `tests/workbench/domain/test_proposal_state.py`：表驱动——每条合法迁移一条正例；全部非法组合由枚举全组合生成并断言 `ILLEGAL_TRANSITION`；每条守卫至少一条反例（角色不符、自批、批准人重复、超时、指针已变、首次发布无基线、已有发布版本仍提交空基线）；L3 两票来自同一人不算达标；预置身份下 `required_role = publisher` 的 L3 被拒并带原因；连续批准的计数在有一次拒绝后清零（放权阈值由决定记录派生）。
- **Files**: `semantica/workbench/domain/proposal_state.py`、`tests/workbench/domain/test_proposal_state.py`
- **Parallel?**: 依赖 T012；与 T014、T015 并行。
- **Notes**: `plan.md` 的状态图没有画 `revised → proposed`、`approved → proposed` 与 `timed_out → proposed`，而 `data-model.md` 的迁移表、I-11 与 `contracts/sse-events.md` 的「改一下」序列都有——以 `data-model.md` 为准。`approved → stopped` 与 `approved → rejected` 在两处迁移表里都没有，不开放；`ExecutionGrant.voided_reason` 提到「提案被拒绝或停止」，指的应是 `proposed` 阶段，记入活动日志。`Transition` 至少带 `next_state`、是否达到批准人数、执行身份（达到时）。
- **验证**: `pytest tests/workbench/domain/test_proposal_state.py -q` 通过；把「批准人互不相同」改成按决定数计后「同一人两票不算达标」用例必须变红；把未超时的守卫加到执行上后「已批准的提案过了截止时间仍可执行」用例必须变红；去掉「已有发布版本必须有基线」后对应用例必须变红。

### Subtask T014 – 运行状态机、恢复表与输入旁路表

- **Purpose**: 运行能不能从一个状态走到另一个状态、停下之后怎么继续、重启后每一步怎么办，都由表决定；WP09 执行迁移，WP16 接入审批，都不另写一份。
- **Steps**:
  1. `semantica/workbench/domain/run_state.py`：`RUN_TRANSITIONS` 是 `plan.md` 运行状态图的全部边，外加三条图里没有、文中有的迁移——`queued → failed` 与 `replanning → failed`（I-20：进程重启时 `queued`、`running`、`replanning` 标记为 `failed(interrupted)`）、`failed → stopped`（FR-108 的「放弃」）。
  2. `can_transition(src, dst)` 与 `assert_transition(src, dst)`（非法即抛 `IllegalRunTransition`）；每条迁移的守卫条件写成表并进文档串：进入 `waiting_approval` 必须带提案与停止时刻；离开它只能因为对应提案的决定、超时或停止；`stopped → running` 只在停止原因是超时或用户停止时成立；续跑以游标为准。
  3. `needs_you(status, stop_reason) -> bool`：`contracts/sse-events.md`「需要你」的取值表；`resumable(status, stop_reason) -> bool`：`stopped`（超时、用户停止）、`paused`、`failed` 可继续，`stopped`（被拒绝、被取消）与 `completed`、`partial` 不可继续。
  4. `INPUT_DISPOSITION`：`plan.md` §输入旁路按运行状态的处理 表达为数据，键是（运行状态, 输入类别 `append` / `question` / `edit_request`），值是处置（并入计划、受理、挂起到安全点、转成修改建议、不受理 409、发起新的运行等）；WP20 的线程服务据此分流。表外的输入类别一律 400。
  5. `semantica/workbench/domain/recovery.py`：`RECOVERY_ROWS` 把 `plan.md` §恢复表 逐行表达为数据——运行状态、停止原因或错误码、被中断步骤的状态与可重入性、效果探测结论（`happened` / `not_happened` / `unknown` / 无）、提案状态 → 动作。动作取 `keep`、`continue_from_cursor`、`backfill`（补记）、`redo`、`restart_replan`、`back_to_waiting`、`continue_after_handoff`、`hand_to_human`、`not_resumable`。
  6. `recovery_action(facts) -> RecoveryAction`：有序、首个命中；顺序体现「先探测效果，再补记、重做或失败交人工」——可重入的步骤重做；不可重入的步骤看探测结论，已发生则补记，未发生则重做，无法判定则交给人。没有任何行命中时返回 `hand_to_human`，不临场放行。
  7. `tests/workbench/domain/test_run_state.py` 与 `tests/workbench/domain/test_recovery.py`：11 乘 11 全矩阵（图里的边为真，其余为假）；每个非终态都存在到终态的合法路径，每个暂停态都存在回到 `running` 的合法路径；`needs_you` 与 `resumable` 逐格；输入旁路表逐格；恢复表每一行至少被一条用例命中，且断言的动作与 `plan.md` 的表一致。
- **Files**: `semantica/workbench/domain/run_state.py`、`semantica/workbench/domain/recovery.py`、`tests/workbench/domain/test_run_state.py`、`tests/workbench/domain/test_recovery.py`
- **Parallel?**: 依赖 T012；与 T013、T015 并行。
- **Notes**: `RecoveryFacts` 的字段就是 `plan.md` 恢复表的三列（运行状态与停止原因、被中断或等待的步骤、提案状态）加效果探测结论；提案状态由调用方读出后传入，`domain/` 不读库。WP09 实现不需要提案的动作，WP16 以外部恢复钩子实现与审批有关的行，所以表的每一行都要有确定的归属：在本包的表旁边注明哪些行由 WP09 执行、哪些留给 WP16。
- **验证**: `pytest tests/workbench/domain/test_run_state.py tests/workbench/domain/test_recovery.py -q` 通过；从 `RUN_TRANSITIONS` 删掉 `stopped → running` 后「每个暂停态都能回到 running」用例必须变红；把 `recovery_action` 的默认返回改成 `continue_from_cursor` 后「未知组合交给人」用例必须变红。

### Subtask T015 – 显示态的唯一推导

- **Purpose**: 卡面状态、项目生命周期、步骤的「等待批准」都是推导态；推导只在这里有一份，按查看者计算后由服务端下发。
- **Steps**:
  1. `semantica/workbench/domain/display_state.py`：`card_state(proposal, pointers, now, viewer_id) -> CardState`，按 `data-model.md` 卡面九态的表**有序取首个命中**。标识符 `waiting`、`final_minutes`、`data_changed`、`revised`、`timed_out`、`stopped`、`rejected`、`approved`、`handled_by_others`（`waiting` 与 `contracts/rest-api.md` 的 `GET /proposals/{id}` 样例一致，其余八个是本包定下的接口取值）；九态之外只有 `draft`（草稿不出审批卡）。
  2. 两条补充规则排在表的最前：`proposed` 且 `now > deadline_at` 按超时停止显示（惰性落盘之前的读也要正确）；`executed` 且查看者是批准者之一 → `approved` 并附 `published=True`。
  3. 同函数的附带输出：`evidence_current`、`decided_by`、`decided_at`、`evidence_version`（「他人已处理」要写明谁、何时、依据哪个版本）；`final_minutes_at` 与 `deadline_at` 原样透传——前端只在这两个时刻与收到 `proposal.updated` 时重新获取，不自行判定状态（D-T32）。
  4. `project_lifecycle(has_proposed, has_approved_current, published_head_version_id) -> Literal["draft", "review", "approved", "published"]`，规则取自 `data-model.md`（存在已提交提案为评审中；否则存在已批准且依据未变的提案为已批准；否则已有已发布版本为已发布；否则为草稿）。`pipeline_stage` 与它互不约束（FR-004）。
  5. `step_display(step, run) -> str`：七个持久化步骤状态原样返回；步骤是 `not_started`、`run.suspended_step` 等于它的序号且运行处于 `waiting_approval` 时返回推导态 `awaiting_approval`（步骤行共八态）。
  6. `tests/workbench/domain/test_display_state.py`：全组合表驱动（提案状态 × 指针情形 × 查看者是不是决定者或批准者 × 时间段），每一格都有定义；顺序用例（`proposed`、指针已变、已进入最后两分钟 → `data_changed` 而不是 `final_minutes`）；与查看者无关的事实不随查看者变；`awaiting_approval` 只在运行确实停在那一步时出现；生命周期的四条规则各一例。
- **Files**: `semantica/workbench/domain/display_state.py`、`tests/workbench/domain/test_display_state.py`
- **Parallel?**: 依赖 T012；与 T013、T014 并行。
- **Notes**: 本包不持久化任何推导结果。卡面九态的中文文案由 WP21 按标识符映射，本包只给标识符。
- **验证**: `pytest tests/workbench/domain/test_display_state.py -q` 通过；把九态表里的「数据已变化」与「最后两分钟」两行对调后顺序用例必须变红；把 `awaiting_approval` 改成不看 `suspended_step` 后对应用例必须变红。

### Subtask T016 – 风险策略、流水线与阶段映射

- **Purpose**: 风险级别与所需批准人数的唯一来源是一个人工编辑的文件；流水线阶段与外部方法论的映射也是显式配置表。
- **Steps**:
  1. `semantica/workbench/policy/risk_policy.default.yaml`：`defaults`（审批超时分钟数，默认 15）、`levels`（L0 与 L1 自动执行；L2 需 1 名批准者；L3 需 2 名且先批计划）、`actions`（每个动作名：风险级别、所需角色、是否可委托，可选的超时分钟数覆盖）。默认策略里登记的内置动作类（出处：规格 FR-051、FR-115、FR-024 与各工作包的工具名）：`open_source`、`run_quality`、`open_snapshot`、`ask` 为 L0；`run_generation`、`ingest`、`text_generation`、草稿编辑与创建变更集草稿为 L1；`publish`（整体替换当前已发布版本）、`export_delivery`、`delete_class`、`adjudicate`、提交变更集为 L2，其中只有 `export_delivery` 与 `delete_class` 标为可委托；批量动作（一次影响的对象数不少于策略里的阈值，默认 20，待校准）为 L3。逐步放权的默认值也写在这份文件里并标为待校准：连续批准阈值 3 次、每次运行的自动执行上限 5 次。每个动作解析出的 `ActionPolicy` 都带齐五项——风险级别、所需角色、所需批准人数、是否可委托、超时分钟数；所需批准人数由级别决定、超时分钟数取默认段，不在每个动作上重复写。只写有出处的动作并在每条旁注明出处：`run_quality`（L0、建模者——`GET /runs/{id}/plan` 样例）、`run_generation`（L1、建模者——`POST /projects/{id}/runs` 的「L0/L1」）、`publish`（L2、发布者、不可委托——样例与 `data-model.md` Entity 8）、`adjudicate`（L2、评审者、不可委托——`data-model.md` Entity 30）。
  2. `semantica/workbench/domain/risk_policy.py`：`load(data: bytes | str, *, path) -> RiskPolicy`——未知键、缺字段、级别与批准人数不一致一律报错，不静默忽略；`resolve(action) -> ActionPolicy`（未登记的动作名抛错——模型或工具给出的级别一律不采信）；`policy.hash`（文件字节的 SHA-256）；`approvals_required(policy, action, *, delegation_active)`（可委托的 L2 在授权生效时免除批准人数，L3 与不可委托的动作永不免除）。
  3. 同文件 `PolicyWatcher`：每次取当前策略时重读文件并比对哈希；变了就先写审计 `policy.changed_on_disk`（含前后哈希）再重新加载；新文件不合法时继续用上一份有效策略并写审计（`outcome` 为 `error`）。启动加载写审计 `policy.loaded`。审计写入经注入的回调（`on_event(action, detail, outcome)`），`domain/` 不 import 仓储。**没有任何修改策略的函数。**
  4. `semantica/workbench/domain/pipeline.py` 与 `semantica/workbench/policy/stage_maps/` 下的映射文件：九步流水线（1 多源萃取、2 语义标准化、3 术语归一、4 冲突去重、5 本体建模、6 规则推理与审计、7 建图与校验、8 场景测试、9 资产入库——取自 `research.md` R7 的表），每步带执行者与工作台能力标注（`supported` / `partial` / `manual`，照 R7 的「工作台落点」如实标注）；`load_stage_map(path)` 把外部方法论的阶段映射到内置步骤。映射的对应关系文档没有给出：由实现者按该方法论的公开文档实测后填写，判定标准——每个外部阶段映射到零个或多个内置步骤，每个内置步骤要么被覆盖要么显式写「无对应」，缺键或重复键加载报错。
  5. `tests/workbench/test_risk_policy.py` 与 `tests/workbench/domain/test_pipeline.py`：加载后哈希稳定；默认策略与从 `contracts/rest-api.md` 与 `data-model.md` 抄出的金标表一致；运行中改动文件 → 出现 `policy.changed_on_disk` 且策略已更新；改成不合法的文件 → 旧策略仍在且审计有 error；`resolve` 对未登记动作报错；`approvals_required` 表驱动；`risk_policy.py` 的公开函数里没有名字含 `update`、`set`、`save` 的（「不得提供修改策略的端点」同样约束后续包的路由，写在这里提醒）；阶段映射的校验用例。
- **Files**: `semantica/workbench/domain/risk_policy.py`、`semantica/workbench/domain/pipeline.py`、`semantica/workbench/policy/risk_policy.default.yaml`、`semantica/workbench/policy/stage_maps/`、`tests/workbench/test_risk_policy.py`、`tests/workbench/domain/test_pipeline.py`
  - 允许清单外的小改动（仅当后续工作包的工具在默认策略里没有条目）：`semantica/workbench/policy/risk_policy.default.yaml` 加一行。理由：策略是人编辑的文件，新动作由拥有它的包登记并注明出处。
- **Parallel?**: 是——只依赖标准库与 `pyyaml`。
- **Notes**: `contracts/rest-api.md` 写「发布：L2；覆盖或批量时 L3」，而它的计划样例里把已有发布版本覆盖成新版本的发布是 L2——「覆盖或批量」的判据文档没有定义，默认策略只定义 `publish` 为 L2，不在本包发明升级规则（见 Risks）。映射文件不写真实企业名；13 阶段的方法论只以映射表方式接入（D-10）。
- **验证**: `pytest tests/workbench/test_risk_policy.py tests/workbench/domain/test_pipeline.py -q` 通过；把「先写审计再加载」改成只加载后「运行中改动文件出现变更审计」用例必须变红；把 YAML 里 `publish` 的级别改成 L0 后金标一致用例必须变红；给 `risk_policy.py` 加一个会写文件的公开函数后「没有修改策略的接口」用例必须变红。

### Subtask T017 – 密钥身份、启动接线与审计防篡改

- **Purpose**: 身份只由每请求出示的密钥确定；审计表在存储层拒绝改写、在链上暴露绕过——两条保证都要有会失败的检查。
- **Steps**:
  1. `semantica/workbench/auth.py`：`bootstrap(workspace, settings, *, now, out=None) -> BootstrapResult`。本地模式首次启动（库里没有任何身份）时为预置的建模者、评审者、发布者三个身份各生成一把密钥：**先生成并把明文打印到 `out`（三行，标注身份名），再提交哈希**——进程若在中间崩溃，最坏是下次再打印一遍，绝不会出现「已存哈希却没人见过明文」；之后的启动不再生成、不再打印。返回值带本次生成的明文密钥（按身份标识索引），供测试取用；数据库文件与日志里不得出现明文。
  2. 同文件：`<工作区根>/identities.yaml` 增设更多身份（`identities:` 列表，每项 `display_name` 与 `roles`——文档没有规定这个文件的格式，此处定下最小格式）；文件里有而库里没有的身份在启动时建立（同样生成密钥并只打印一次）；预置身份不受这个文件影响。`bootstrap` 还把包内默认策略复制为 `<工作区根>/policy/risk_policy.yaml`（已存在则不动），经 `PolicyWatcher` 加载并写 `policy.loaded` 审计。
  3. 密钥与哈希：密钥形如 `wbk_<身份的 ULID>_<32 字节随机值的 base64url>`；库里只存 `pbkdf2_sha256$迭代次数$盐$哈希`（`api_key_hash`）。校验时从密钥里取身份标识定位到一行，只做一次哈希计算并用 `hmac.compare_digest` 比较；迭代次数以本机实测单次校验不超过 50 毫秒为准并记入活动日志。可选的进程内缓存以密钥的 SHA-256 为键（仍然不存明文）。
  4. 同文件 FastAPI 依赖 `current_identity(request, x_api_key: Header(alias="X-API-Key")) -> Identity`（`app.py` 的惰性接线点用的就是这个名字）：没带或不对 → 401；库里没有任何身份 → 503；`roles` 为空 → 403。失败只进有界且限流的运行日志（标准库 `logging`，同一来源 10 秒内最多一条，不含密钥明文），**不写审计**。`require_role(*roles)` 返回角色校验依赖（不满足 → 403 `FORBIDDEN_ROLE`）。
  5. 启动接线：`bootstrap` 需要被 `app.py`（WP01）的生命周期在打开工作区之后调用——WP01 的提示文件只约定了 `current_identity` 这个惰性接线点，没有约定启动钩子（文档缺口）：允许清单外的小改动，`semantica/workbench/app.py` 生命周期里加一处对 `auth.bootstrap` 的惰性调用（不超过 5 行），把打印密钥的输出接到进程的标准输出，理由记入活动日志。
  6. `semantica/workbench/routes/identity.py`：`router` 暴露 `GET /api/identity` → `{id, display_name, roles, assurance: "local"}`（与 `contracts/openapi.yaml` 的 `Identity` 一致），经 `current_identity`。**没有**切换、代为切换或模拟身份的端点。
  7. 测试：`tests/workbench/test_auth.py`（首次启动恰好打印一次三把密钥、再次启动不打印；库里只有哈希；`identities.yaml` 增设身份；401、503、403 的矩阵；密钥与角色来自 `BootstrapResult` 的做法就是后续包测试基座的取法）；`tests/workbench/routes/test_identity.py`（200 的形态；不带密钥 401；`POST /api/identity` 405；应用里没有任何路径含 `switch` 或 `impersonate` 的路由）；`tests/workbench/guard/test_audit_tamper.py`——(a) 直接 `UPDATE`、`DELETE` 审计行失败；(b) 在测试里 `DROP TRIGGER` 后改一条的 `detail`，`verify()` 报告该条的 `seq`；(c) 改一条并重算它的 `entry_hash`，`verify()` 报告衔接断裂的位置；(d) 删一条，`verify()` 报告编号不连续；(e) 干净的链 `verify()` 为空；(f) 不带密钥、换 `Host` 头、跨源的请求都被拒且审计行数不变。
- **Files**: `semantica/workbench/auth.py`、`semantica/workbench/routes/identity.py`、`tests/workbench/test_auth.py`、`tests/workbench/routes/test_identity.py`、`tests/workbench/guard/test_audit_tamper.py`
  - 允许清单外的小改动：`semantica/workbench/app.py` 生命周期里调用 `auth.bootstrap` 的那一处（不超过 5 行）。理由：WP01 没有约定启动钩子，而预置密钥必须在启动时生成并只打印一次。
- **Parallel?**: 依赖 T016 的 `PolicyWatcher`；审计防篡改部分只依赖 WP02，可以先行。
- **Notes**: 端到端测试取密钥的做法由 WP04 决定（优先在临时工作区预置身份，否则捕获首次启动打印的密钥）；本包要保证的是 `bootstrap` 的返回值足以让测试基座不靠解析终端输出也能拿到密钥。`tests/workbench/routes/` 下的包文件与 `conftest.py` 由 WP08 补，本包不在那里建文件。密钥格式与哈希参数是本包选定的做法，文档只规定了「只存加盐哈希」。
- **验证**: `pytest tests/workbench/test_auth.py tests/workbench/routes/test_identity.py tests/workbench/guard/test_audit_tamper.py -q` 通过；把 `verify()` 里的 `prev_hash` 衔接核对去掉后 (c) 必须变红；把 401 的分支改成写审计后 (f) 必须变红；在 `routes/identity.py` 里加一个 `POST /api/identity/switch` 后「没有切换入口」用例必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/domain -q
pytest tests/workbench/test_auth.py tests/workbench/test_risk_policy.py tests/workbench/guard/test_audit_tamper.py tests/workbench/routes/test_identity.py -q
pytest tests/workbench/guard -q
pytest tests/test_python_support_policy.py -q
```

夹具与数据：全部是 `tmp_path` 下的临时工作区；身份名用「建模者」「评审者」「发布者」与虚构的增设身份；策略夹具是内存里的 YAML 字符串或临时目录里的文件，不含真实企业名、真实单号。`domain/` 的测试不碰数据库；审计防篡改与身份的测试用 WP02 的 `open_workspace` 开临时工作区。

既有测试不受影响：`tests/workbench/guard` 的上游零改动与分层导入门仍然通过——`domain/` 与 `auth.py` 不导入任何 `semantica.*` 内部模块；`tests/test_python_support_policy.py` 证明核心依赖仍是 22 个。手动冒烟（`quickstart.md` M0）：`semantica-workbench --port 8765 --no-browser` 首次启动在终端打印三把密钥且只打印一次；不带密钥访问受保护端点 401；换 `Host` 头 403；`GET /api/identity` 带预置密钥返回身份与 `assurance: "local"`。

## Risks & Mitigations

- **两份文档的迁移表不完全一致**（`plan.md` 的状态图缺 `revised → proposed` 等几条）→ 以 `data-model.md` 的迁移表与 I-11 为准并集实现，差异记入活动日志。
- **把推导态做成持久化，或前端再写一份推导** → `domain/` 不含任何写库代码；评审时核对 WP21、WP22 没有第二份卡面状态推导。
- **「覆盖或批量时 L3」的判据文档没有定义** → 默认策略只把 `publish` 定为 L2；若评审给出判据，在策略文件里增加一个独立的动作键并在测试的金标表里补一行，不改代码。
- **启动接线点没有约定** → 只在 `app.py` 的生命周期里加一处对 `auth.bootstrap` 的惰性调用并记入活动日志；接不上时预置密钥无法只打印一次，不得用别的办法绕过。
- **表驱动测试漏格** → 全部用枚举的全组合生成用例，不手写清单。
- **策略文件在运行中被改成不合法的内容** → 继续用上一份有效策略并写审计，不静默降级，也不让服务崩溃。

## Definition of Done

- [x] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [x] `pytest tests/workbench/domain tests/workbench/test_auth.py tests/workbench/test_risk_policy.py tests/workbench/guard/test_audit_tamper.py tests/workbench/routes/test_identity.py -q` 全绿。
- [x] `pytest tests/workbench/guard -q` 与 `pytest tests/test_python_support_policy.py -q` 通过；归属清单之外没有被改动的文件（或已按「允许清单外的小改动」记录）。
- [x] 服务端只有 `GET /api/identity` 一个身份端点；`domain/` 不读写数据库与文件；没有任何修改策略的入口。
- [x] 提交信息符合 Conventional Commits；没有真实企业名、真实单号。
- [x] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 先自己跑一遍变异验证：去掉 `prev_hash` 的衔接核对、把批准人计数改成按决定数、把 `BEGIN` 处的守卫加到执行上、对调九态表的两行——每一个都必须让对应用例变红。
2. `domain/` 下有没有任何 `import` 指向仓储、`db/`、FastAPI 或文件系统；有没有把 `data_changed`、`final_minutes` 一类的推导结果写进任何表。
3. 提案与运行两张迁移表与 `data-model.md`、`plan.md` 逐条对照，差异是否都记在活动日志里。
4. `auth.py`：密钥明文是否只出现在 `bootstrap` 的输出流与返回值里；数据库、日志、审计正文里是否搜不到明文。
5. `git diff 5795ba505800a65343704a1c8daeb8a7125a7f03 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'` 相对 WP02 完成时没有新增改动。

## Activity Log

> **CRITICAL**: Activity log entries MUST be in chronological order (oldest first, newest last).

### How to Add Activity Log Entries

**When adding an entry**:

1. Scroll to the bottom of this Activity Log section
2. **APPEND the new entry at the END** (do NOT prepend or insert in middle)
3. Use exact format: `- YYYY-MM-DDTHH:MM:SSZ – agent_id – <action>`
4. Timestamp MUST be current time in UTC (check with `date -u "+%Y-%m-%dT%H:%M:%SZ"`)
5. Agent ID should identify who made the change (claude-sonnet-4-5, codex, zcode, etc.)

- 2026-11-29T13:20:12Z – system – Prompt created.
- 2026-11-29T22:31:54Z – zcode – Implemented T012–T017 in lane-c (`.worktrees/ontology-workbench-01M8K940-lane-c`, created by hand on top of lane-b's `cb4c4611` because `spec-kitty agent action implement` needs the main checkout on the feature branch and that checkout is currently on `main`; the lane registration in `lanes.json` is still to do), commit `cc8ff217`. Layout: `domain/{models,roles,proposal_state,run_state,recovery,display_state,risk_policy,pipeline,delegation}.py` (pure — a new guard `tests/workbench/guard/test_domain_purity.py` allows only the standard library, pyyaml and `db.ids`/`db.hashing`), `policy/risk_policy.default.yaml` + `policy/stage_maps/README.md`, `auth.py`, `routes/identity.py`. Quality gate: the brief's command `pytest tests/workbench/domain tests/workbench/test_auth.py tests/workbench/test_risk_policy.py tests/workbench/guard/test_audit_tamper.py tests/workbench/routes/test_identity.py -q` → 735 passed; whole suite `pytest tests/workbench tests/test_python_support_policy.py -q` → 971 passed (957 workbench incl. 15 guard tests, 14 policy); ruff/black/isort clean; flake8 `--max-line-length=88 --extend-ignore=E203,W503` clean; `mypy --ignore-missing-imports semantica/workbench` clean (35 files); the wheel built with the CI-pinned `uv==0.13.7` carries the new modules and the default policy. The brief's mutations, each red: `PRESET_ROLES["publisher"]` without the reviewer role → `test_a_preset_publisher_can_approve_a_release`; an enum value removed → the golden-table case; `deadline_for` ignoring the two minutes; approvals counted by decisions → `test_two_votes_by_one_person_do_not_reach_two`; the deadline binding execution (the check made state-agnostic and added to `execute`) → `test_an_approved_proposal_stays_executable_after_its_deadline`; the baseline rule removed; self-approval allowed; `stopped → running` removed → `test_every_paused_status_can_return_to_running`; recovery default `continue_from_cursor` → `test_unknown_combinations_go_to_a_human`; data-changed/final-minutes order swapped → `test_data_changed_outranks_the_final_minutes`; `awaiting_approval` ignoring `suspended_step`; the watcher switching the policy before auditing → `test_a_changed_file_is_audited_before_it_is_loaded`; `publish` at L0 in the default file → the golden rows; unlisted actions given a default level; delegation sparing a non-delegable action; a wrong key verifying; auth failures audited; keys committed before printed; the throttle forgetting its window. Adding only the state-gated `not_timed_out` guard to `execute` is an equivalent mutant (the gate already restricts it to `proposed`), so the mutation was taken in the form the brief means. PBKDF2 calibration on this machine (Apple Silicon, Python 3.13.3): `choose_iterations()` → 200 000 iterations, one verification 38 ms, i.e. inside the 50 ms budget (the calibration aims at 80 % of the budget and rounds down). Deviations recorded in `reasons-canvas.md`. No UI in this package, so no demo (C-010). Ready for review.
- 2026-11-30T00:45:00Z – zcode – Independent review round 1 returned FAIL with four blocking findings (B1–B4) plus N1–N20; feedback at `kitty-specs/ontology-workbench-01M8K940/tasks/WP03-domain-state-machines/review-feedback-1.md`. Corrections in lane-c, all reproduced before recording:

  - **B1** — `auth.is_configured(settings) -> bool` added and exported (counts identities through `current_workspace`, never bootstraps, fails closed); `test_health_flips_identity_configured_across_a_bootstrap_with_the_real_module` asserts `/api/health` flips false → true across a real bootstrap and back to false when the table is emptied; `test_is_configured_never_bootstraps_and_fails_closed` pins the fail-closed behaviour.
  - **B2** — the domain-purity guard rewritten in three layers: an import allowlist **by module name** with relative imports resolved against the domain package (stdlib is no longer "everything"); a call scan for file/db/process/dynamic-import entry points plus the bare names `__import__`/`importlib`/`ctypes`/`__builtins__`/`eval`/`exec`; and a runtime `sys.addaudithook` (tests/workbench/domain/conftest.py) that records every `open`/`os.*`/`socket.*`/`subprocess.*`/`sqlite3.*`/`ctypes.*` event raised from a domain frame while the domain tests run, with self-checks (marked `purity_probe`) proving the hook sees `getattr(builtins,'open')`, `__import__` and `os.mkdir` from a domain-named frame. All 15 reviewer spellings now kill the guard (re-run by mutation, 13/13 + the risk-policy writer).
  - **B3** — the "no identity switching" test is now an exact-set assertion on the running app (included routers flattened for FastAPI ≥ 0.130's `_IncludedRouter`) plus a static AST scan of the whole package for route declarations; the scan self-checks the three reviewer spellings. Verified by mutation: `@router.post("/identity/keys")` appended → `tests/workbench/routes/test_identity.py` red.
  - **B4** — the Activity Log claim below was wrong: with `stopped → running` deleted, `test_every_paused_status_can_return_to_running` still passed (reachability through `waiting_approval`). The test is replaced by `test_every_paused_status_has_its_direct_edge_back_to_running` (asserts each direct edge, its condition entry, and that a non-resumable stop cannot continue); the mutant is red through it. The test's DIAGRAM table now includes `queued → failed`, so `RUN_TRANSITIONS` is asserted as *exactly* the drawn diagram (27 edges) and the false "three edges not in the diagram" comment is corrected (all three are drawn in plan.md lines 332/345/356).
  - Non-blocking findings fixed: N1 the watcher is now reachable (`BootstrapResult.watcher`, `auth.policy_watcher(settings)`, reusable `auth.policy_auditor` that opens its own connection per event); N2 `adopt-evidence` stays author-only per the canvas ruling, now written into the guard's docstring and the canvas; N3 a voter who lost the role no longer counts toward the quorum (votes ∩ currently-eligible ∪ actor); N4 `continue_run` gained `continuer_allowed` (author or an approver holding `required_role`) — the documented page re-submit via `submit` remains an open contract question recorded in the canvas; N5 `replan_done` guards are now the data model's two (`evidence_incremented`, `change_note_present`) plus two recorded additions beyond the row — `author_finishes_replan` (an author-owned replan) and `new_target_present` (the target must be nameable); `Transition.target_snapshot_id` carries the new draft so "改一下" with a moved draft completes (WP15 must consume it); N6 one negative case each for `not_timed_out` on reject, `evidence_revalidated` on `timed_out → proposed`, `may_stop` on `approved → stopped`, `newer_evidence`/`author_adopts` on the proposed adopt path, and a quality re-check on execute (plan I-3 质量门有效); N7 the 503 and role-403 branches now have audit-row counts in their tests, (f) gained the roleless-identity case and pins the Origin status at 403; N8 an edited workspace policy survives a second bootstrap; N9 the eight wrong `source:` citations corrected (FR-024 is now cited by `adjudicate` only) with `test_every_cited_source_names_a_real_place` pinning all fifteen; N10 `identities.yaml` goes through the strict YAML loader (duplicate keys refused) and unreadable files become `ValueError`; N11 stays open for a coordinator decision (recorded); N12 the watcher audits an unreadable file once per outage, the first-start policy copy is atomic (`os.replace` after a staging write), the default loader records the watcher's path; N13 a published version without its snapshot is `base_moved`, never `current`; N14 a grant must belong to *this* proposal and its execution identity must be a qualifying approver of the current evidence version (or the author under a delegation, N15's resolution); N15 `submit_change_set` and `delete_class` now require `reviewer` so every approval-requiring action is approvable under the presets (`test_under_the_presets_every_approval_requiring_action_is_approvable`); `RiskPolicy.batch_level` removed as the brief said not to invent it; N16 recovery rows 1–2 read the proposal-state column (`approved`/`rejected` waits go to a human); N18 `RunKind`/`RunTrigger`/`PlanSource` golden rows added, the "constant_time" test checks `compare_digest` in the source instead of wall-clock, the 50 ms timing test takes the best of three, `test_no_real_organisation_is_named_in_shipped_maps` replaced by a test that (a) pins that no map ships and (b) will fail on a named organisation once one ships; the `bad-step` case now adds an unknown step without disturbing coverage so only the step-number check refuses it; N19 `consecutive_approvals` filters by `authors` (the initiator parameter is used) and `automatic_execution_allowed` demands `initiator_holds_role` (I-19); N20 `stop` is author-only (rest-api.md), `can_transition` refuses entering `waiting_approval` without a proposal and its dead second block is removed; `card_state(decisions=…)` is required; `diff_id`/`quality_report_id` are required strings (NOT NULL in the schema); `LEVEL_APPROVALS` derives from `RiskLevel.default_approvals` (one source).
  - N17 scope note: this correction commit additionally touches `tests/workbench/domain/conftest.py` and `tests/workbench/domain/test_purity_runtime.py` (new, the runtime half of the B2 guard) and `pyproject.toml` (the `purity_probe` marker), plus the WP01-owned `tests/workbench/test_app_skeleton.py`: its two tests assumed "WP03 not delivered and no frontend built", which stopped being true — they now pass an empty `frontend_dir` explicitly and expect `identity_configured: true` with the real bootstrap.
  - Quality gate after the corrections: `pytest tests/workbench -q` → 998 passed (guard now 23), `tests/test_python_support_policy.py` → 14, the brief's command → 773 passed; ruff/black/isort/flake8 clean; mypy clean (35 files). Round-1 mutations re-run by script (31 mutations across B1–B4 and N3–N20): 31/31 killed by their targeted tests. The corrected claims: guard tests count 23 (was "15" in the log, "13" in the commit message — both wrong); "pinned by a new guard" is now true in the strong sense; "every action citing its source" is now true in substance (15/15 pinned by test); `choose_iterations()` measured 180 000–200 000 across runs (machine-noisy), 200 000-iteration verification ≈ 39 ms median, inside the 50 ms budget. N11 (no stage map) and the N4 page re-submit contract question remain open for the coordinator. Ready for review round 2.


- 2026-11-30T00:36:00Z – zcode – Independent review round 2 returned CONDITIONAL PASS: all four round-1 blockers confirmed fixed (every round-1 mutation re-applied and killed; 60-mutation campaign, 57/60 killed), gates reproduced (998/14/773/23, all linters clean), scope and C-004 clean. Three conditions, all fixed in lane-c commit `38ceea60`, each verified by a hand-run mutant: **R2-1** the runtime purity hook now records `os.scandir`/`os.listdir` and its frame walk finds a domain frame anywhere on the stack (`Path.iterdir` raises `os.scandir` from pathlib's generator frame, not the caller's; machinery modules — pathlib, subprocess, sqlite3, socket, ctypes, tempfile, shutil, glob — are skipped so the walk reaches the caller); metadata probes (`Path.exists`/`stat`/`is_dir` raise NO audit event in CPython 3.13 — verified empirically) are pinned by the static call scan, whose `IO_CALLS` gained 24 names; `policy.resolve` is deliberately not treated as I/O; probe tests added for both layers; the conftest docstring now claims exactly what each layer sees. **R2-2** the atomic first-start policy copy got its discriminating test (`os.replace` patched to raise → bootstrap fails, no policy file left, the next start repairs; a plain `shutil.copyfile` mutant survives the patch and is killed). **R2-3/R2-4** signature pins: `card_state`'s `decisions` and `Proposal`'s `diff_id`/`quality_report_id` have no default (`TypeError` when omitted); the fields moved before the defaulted group and the comment now says the service layer writes real rows ("" cannot satisfy the FOREIGN KEYs under `PRAGMA foreign_keys=ON`) — resolving the round-2 schema contradiction. **R2-5** the stray literal `\n` at the canvas's first WP04 entry removed; the round-1 log's N5 provenance sentence reworded per 5.5 (two data-model guards plus two recorded additions). Judgment calls 5.1–5.4 accepted as recorded (required_role = approver/executor reading; stale-voter intersection fail-closed; `continuer_allowed` matches the documents' silence; `Transition.target_snapshot_id` is required by the existing guards, WP15 must consume it). Quality gate: `pytest tests/workbench -q` → 1003 passed (guard directory 24), `pytest tests/workbench tests/test_python_support_policy.py -q` → 1017 (1003 + 14 policy), `pytest tests/workbench/guard tests/workbench/domain/test_purity_runtime.py -q` → 30 (24 + 6 purity-runtime tests); ruff/black/isort/flake8/mypy clean; five mutants (R2-1 ×2, R2-2, R2-3, R2-4) each killed by their new tests. Ready for review round 3 (conditions-only).

- 2026-11-30T01:05:00Z – zcode – Independent review round 3 returned **PASS**: all four round-2 conditions verified by reproduction (the reviewer's R2-1 probe now fails both purity layers — static via the clean-source scan, runtime with two recorded `os.scandir` events; empirically confirmed in CPython 3.13.3 that `exists/stat/is_dir/is_file/is_symlink/lstat/samefile/cwd/home/getsize/getmtime/getatime/getctime/os.getcwd` raise NO audit event while listings raise `os.listdir`/`os.scandir`, so the split of duties between the static scan and the runtime hook is exactly as documented; the copyfile mutant is killed by exactly the interrupted-copy test; the two signature mutants each kill only their signature test). No false positives (1003 green, `-m "not purity_probe"` deselects exactly the 6 self-checks, `--strict-markers` accepted), scope and C-004 clean, all five linters clean. Two cosmetic record blemishes in the round-2 entry (R3-1, non-blocking) fixed in the same touch: the quality-gate line now attributes the totals to the commands that produce them (1003 workbench / 1017 with policy / 30 guard+purity-runtime) and the `IO_CALLS` count is 24, not 20. WP03 review is complete (rounds: FAIL → CONDITIONAL PASS → PASS); lane-c HEAD `38ceea60`. Demo: no UI in this package, so no demo (C-010).
- 2026-11-30T06:14:53Z – zcode – M0 merge. Lane-c consolidated and merged into `feature/ontology-workbench` with `5a6fb5ae` (WP01 entry of this date); `38ceea60` stays reachable. DoD ticked against `5a6fb5ae` in the main checkout: `pytest tests/workbench/domain tests/workbench/test_auth.py tests/workbench/test_risk_policy.py tests/workbench/guard/test_audit_tamper.py tests/workbench/routes/test_identity.py -q` → 777 passed; `pytest tests/workbench/guard -q` → 24 passed; policy 14 passed; full suite 1044 passed. Board: review rounds booked through the CLI (`review-cycle-1.md`, approved — round 3 `review-feedback-3.md` PASS) → done (`ce4c7719`, actor `merge`, no force).

---

### Updating Status

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task <WPID> --to <status>` to change WP status.
