---
work_package_id: WP15
title: 提案、审批、一次性执行授权与统一执行入口
dependencies:
- WP03
- WP08
- WP09
requirement_refs:
- FR-050
- FR-054
- FR-055
- FR-056
- FR-105
- FR-106
- FR-118
- FR-121
- FR-064
- NFR-004
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T079
- T080
- T081
- T082
- T083
- T084
- T085
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/services/proposal.py
create_intent:
- semantica/workbench/services/proposal.py
- semantica/workbench/services/approval.py
- semantica/workbench/services/publish.py
- semantica/workbench/services/execution.py
- semantica/workbench/repositories/proposals.py
- semantica/workbench/repositories/decisions.py
- semantica/workbench/repositories/execution_grants.py
- semantica/workbench/repositories/evidence_versions.py
- semantica/workbench/repositories/published_versions.py
- semantica/workbench/routes/proposals.py
- tests/workbench/services/test_proposal_service.py
- tests/workbench/services/test_approval_service.py
- tests/workbench/services/test_publish_service.py
- tests/workbench/services/test_execution_service.py
- tests/workbench/routes/test_proposals.py
- tests/workbench/test_transaction_discipline.py
- tests/workbench/guard/test_execution_gate.py
execution_mode: code_change
owned_files:
- semantica/workbench/services/proposal.py
- semantica/workbench/services/approval.py
- semantica/workbench/services/publish.py
- semantica/workbench/services/execution.py
- semantica/workbench/repositories/proposals.py
- semantica/workbench/repositories/decisions.py
- semantica/workbench/repositories/execution_grants.py
- semantica/workbench/repositories/evidence_versions.py
- semantica/workbench/repositories/published_versions.py
- semantica/workbench/routes/proposals.py
- tests/workbench/services/test_proposal_service.py
- tests/workbench/services/test_approval_service.py
- tests/workbench/services/test_publish_service.py
- tests/workbench/services/test_execution_service.py
- tests/workbench/routes/test_proposals.py
- tests/workbench/test_transaction_discipline.py
- tests/workbench/guard/test_execution_gate.py
priority: P1
role: implementer
tags:
- M2
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP15 – 提案、审批、一次性执行授权与统一执行入口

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

本工作包把「需要人拍板的一件事」做成统一对象：提案由任务的 L2/L3 步骤、页面的提交或 L3 的计划产生；批准达到人数的同一事务里产生一枚一次性执行授权；「改一下」重新计划并递增依据版本；拒绝跳过；从这里继续；数据已变化可查看并采用新版本；页面发布与运行内执行走同一个执行函数。纯后端，**没有界面**（不需要演示）。完成即满足：

- 两个并发的批准请求只有一个成功：另一个在写事务内读到已变化的状态而被拒，不留下第二条有效决定，也不产生第二枚授权。
- 发起者只有建模者角色而步骤需要发布者时，执行身份是投出最后一票合格批准、持有发布者角色的那个人；执行审计同时含发起者、批准者、执行身份、触发执行者与依据版本五项。
- 一次性执行授权只能用一次：第二次取用被拒；依据变化、提案被拒绝或停止、执行身份失去角色都会作废它；执行前复核执行身份仍持有角色。
- 依据已变化返回 409（`EVIDENCE_CHANGED`），自批与角色不符返回 403（`SELF_APPROVAL`、`FORBIDDEN_ROLE`、`NOT_ELIGIBLE_APPROVER`）；被拒绝的请求在业务事务回滚之后仍写审计。
- AST 导入门：在 `services/execution.py` 之外调用被批准动作的处理函数（或取用执行授权）会使 `tests/workbench/guard/test_execution_gate.py` 变红。
- 发布以目标快照整体替换当前已发布版本并生成不可变的已发布版本；期间已有别的版本发布则本次执行被拒；首次发布以空本体为基线。

对应需求：FR-050、FR-054、FR-055、FR-056、FR-105、FR-106、FR-118、FR-121、FR-064、NFR-004。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：

- `plan.md`：Architecture 的「提案状态机」「从批准到执行的授权链」，以及「恢复表」里提案为 `approved`/`executed` 的行；不变量 I-2、I-3、I-6、I-10、I-16；Key Tradeoffs 的「审批路径」「身份」「依据是否变化」「发布语义」「卡面状态」；Risks 的 R-20；Test Strategy 的「状态机」「事务纪律」「执行身份与授权」「重新计划与数据已变化」「审计完整性」五行。
- `contracts/rest-api.md`：「约定」（错误形态与状态码表）与「提案与审批（不经模型）」全节，以及「关键请求/响应形态」里 `GET /proposals/{id}` 的样例。
- `contracts/sse-events.md`：`proposal.updated` 与 `approval.required` 的字段，以及「流的归属」（`proposal.updated` 始终进项目流，提案挂在运行上时同时进运行流）。
- `contracts/a2ui-catalog.md`：「直达动作（不经模型）」——本包的端点就是表里的 `approve`、`edit`、`reject`、`stop`、`adopt_evidence` 与页面的 `publish`。
- `data-model.md`：Entity 7（Diff 与 Proposal：依据是否变化的判定表、持久化迁移表、卡面九态）、Entity 9（Decision）、Entity 10（PublishedVersion）、Entity 17（AuditEvent）、Entity 22–23（ExecutionGrant、EvidenceVersion），以及「事务边界（原子性）」一表。
- `research.md`：§对抗性证据的 F-04、F-12、R-06、R-07、R-29 与「分歧裁决」（超时是需要落盘与审计的状态，惰性落盘加兜底）；§人在环上返工的 H-01、H-03、H-11、H-15；D-T12、D-T27、D-T31、D-T36。
- `spec.md`：FR-050–FR-056、FR-105、FR-106、FR-118、FR-121、FR-064、NFR-004；US3 的验收场景 2–5；Edge Cases 的「首次发布」「审批期间依据变化」「审批超时」「他人已处理」。
- `quickstart.md`：M2 的步骤 3、4、5（它们经界面触发，落到的就是本包的接口）。

**依赖的工作包已交付什么、本包如何接上**：

- WP02：`db/connection.py` 的「开始立即事务」助手；`repositories/base.py` 的仓储约定（连接注入、不自行提交）；`repositories/{projects,snapshots,quality_reports,diffs,audit_events,event_log,identities}.py`；`artifacts.py`；`001_init.sql` 里已建好提案、审批决定、执行授权、依据版本、已发布版本五张表。本包不写迁移、不改 `001`。
- WP03：规则只在 `domain/`——`domain/proposal_state.py`（提案状态机与守卫）、`domain/display_state.py`（卡面九态与 `evidence_current`，服务端唯一的推导函数）、`domain/risk_policy.py`（风险级别、所需角色、所需人数、超时分钟数的唯一来源）、`domain/roles.py`；`auth.py` 的 `current_identity`。本包**不重写这些规则**，只在事务里取数、调用它们、按结果落库。
- WP07 与 WP08：`kernel/diff.py` 的 `diff`、`services/quality.py`（目标快照的质量报告）、`services/export.py` 与 `services/project.py`（两个指针）；`tests/workbench/services/` 与 `tests/workbench/routes/` 下的 `conftest.py`（临时工作区、TestClient 工厂）。具体函数名以它们交付的代码为准。
- WP09：`repositories/runs.py` 与 `repositories/plans.py`——提案挂到运行上时从中读 `initiated_by` 与步骤的工具名。运行状态只由运行引擎改变，本包的代码不写 `runs` 表。
- WP10：`eventbus.py`——事件先落库再下发，本包用它发 `proposal.updated`。

下游怎么接（本包要留出的口子，WP16、WP19、WP29 会调用）：

- `services/proposal.py` 的三个创建入口：页面草稿 `create_draft`、任务步骤暂停时的 `create_for_step(run_id, step_seq, …)`（WP16 的 `suspension.py` 调用）、L3 计划的 `create_plan_proposal(run_id, …)`（WP19 的 `routes/plans.py` 调用）。
- `services/approval.py` 的每个决定在提交**之后**调用可注入的回调 `on_decided(outcome)`（默认空实现）：WP16 的 `wake.py` 靠它唤醒运行。回调不在决定的事务内运行；进程若在两步之间被强制终止，由 WP16 的恢复规则兜住。
- `services/execution.py` 维护被批准动作的注册表：本包只注册 `publish`；WP16 注册「开始执行已批准的计划」，WP29 的导出交付到时注册自己的处理函数。

正文里的函数名是本包内部的约定，实现者可以改名；跨工作包的名字以被调方工作包文件里写的为准，对不上时以交付的代码为准，不要各写一份。

硬性约束：

- **开闭原则（C-001）**：只新增文件，全部落在路径白名单 `semantica/workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**` 内；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`——本包预期不需要动它们（不新增依赖）。
- **守卫全部在写事务内求值**：凡带守卫的写入都走「开始立即事务」助手，守卫读取（指针、决定数、截止时间、依据版本）必须在事务开始之后、同一个连接上读。依据是否变化只看项目指针（当前草稿、当前已发布版本对应的快照），**不要比较快照哈希**——快照不可变，比较哈希恒真。
- 领域规则只在 `domain/`：状态迁移、九态、风险级别、人数、超时都不在本包出现第二份。
- 身份只认每请求的 `X-API-Key`；决定与审计带 `assurance: "local"`；已认证身份被拒的操作在业务事务回滚之后以独立事务写审计；未通过鉴权的请求不进审计链。
- 审批类端点**不经模型**：不出现在模型的工具目录里（WP19 的 `agent/tools.py` 负责不注册），本包不提供任何「由模型代为审批」的入口。
- 「从这里继续」只有 `POST /runs/{id}/resume` 一个入口（WP16 交付）；本包的提案接口不提供继续。
- 工件先落盘后提交：交付物在事务外写好并逐一校验，事务内只做一次提交。
- 仓库工程规范：惰性导入、测试按模块运行、Conventional Commits、环境用 `uv`；测试用临时工作区与三个预置身份，不写真实企业名、真实单号（C-004）。

本工作包**不做**：

- 运行的暂停、唤醒、重新计划、从这里继续，以及超时与无进展的扫描（WP16）；预算暂停（WP17）。
- 创建运行、计划预览与 `/start`、`/edit-plan`、`/cancel`（WP19）。
- 审批卡界面（WP21）；`GET /artifacts/{hash}` 的凭据预览（WP11）；任务队列（WP22）。
- 导出交付等其它被批准动作的处理函数（WP29 起注册进本包的执行函数）；逐步放权对批准人数的免除（WP28）——本包的批准人数只来自策略文件。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

本工作包依赖 WP03、WP08、WP09，三者合入 `feature/ontology-workbench` 之后再开始：

```bash
spec-kitty agent action implement WP15 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T079 – 提案服务与依据版本

- **Purpose**: 提案是「需要人拍板的一件事」的唯一对象；依据版本让每次重新计划或采用新依据都可追溯，并让旧批准有明确的作废点。
- **Steps**:
  1. `repositories/proposals.py`：按 `repositories/base.py` 的约定写提案仓储（连接注入、不自行提交）——`insert`、`get`、`list_by_project`、`update_state`（只改状态、`decided_by`、`decided_at`、`decision_note`、`submitted_at`、`deadline_at`、`final_minutes_at`、`evidence_version`、目标与基线快照、`published_version_id`）；不提供删除。
  2. `repositories/evidence_versions.py`：只增不改——`append(proposal_id, version, base_snapshot_id, target_snapshot_id, diff_id, quality_report_id, change_note)`、`list(proposal_id)`、`latest(proposal_id)`；主键 `(proposal_id, version)`，版本从 1 起。
  3. `services/proposal.py` 的三个创建入口 `create_draft`（页面：建模者，L1）、`create_for_step`（任务步骤：以运行的 `initiated_by` 为作者，带 `run_id`、`step_seq`）、`create_plan_proposal`（`kind = plan`，绑定计划）共用一个 `create(...)`。`create_draft` 落在 `draft`（页面发起，等待提交）；`create_for_step` 与 `create_plan_proposal` 没有人执行「提交」这一步，直接以 `proposed` 建立并写入停止时刻。`create(...)`：按动作名从策略文件取 `risk_level`、`required_role`、`required_approvals`；算出第 1 个依据版本（变更集类：`kernel/diff.py` 的 `diff(base, target)` 与目标快照的质量报告；首次发布 `base` 为空，即空本体基线）；写入 `what`（文字里不写数量）、`impact`（变更的类数与属性数、受影响实例数、是否可撤回、下游——全部由服务端从差异与快照取值）、`basis`。`draft` 状态不发事件。
  4. `submit(proposal_id, identity)`：开始立即事务 → 取提案与项目两个指针 → 调 `domain/proposal_state.py` 的提交守卫（建模者且为作者；差异或动作非空；目标快照质量门通过；当前草稿仍是目标快照；项目已有已发布版本时变更集必须提供基线）→ `proposed`，写 `submitted_at`、`deadline_at`（`submitted_at` + 策略里的超时分钟数，默认 15）、`final_minutes_at`（`deadline_at − 2 分钟`）→ 审计 → 提交后发 `proposal.updated`。
  5. 依据版本与「数据已变化」：`capture_new_evidence(proposal_id)`——项目指针不再指向最新依据版本的那两个快照时，重算「当前草稿相对当前已发布版本」的差异与质量报告，作为第 `N+1` 个依据版本附在提案上并保留旧版本；最新版本已与当前指针一致就不重复产生。`adopt_evidence(proposal_id, version, identity)`：评审者；提案目标更新为该版本的目标、基线同步为当前已发布版本、`evidence_version` 写为该版本、回到 `proposed`、重新给出停止时刻、作废既有授权（作废原因写依据变化）、把此前的决定标记为已被取代（`superseded`）。`list_evidence_versions(proposal_id)` 返回每个版本的差异摘要、质量结论与改动说明。
  6. 重新计划与继续的两个提案侧迁移（WP16 调用）：`complete_replanning(proposal_id, *, change_note)`——`revised → proposed`，依据版本递增（哪怕目标快照没变也产生新版本）、写明改了什么、重新给出停止时刻；`reopen_waiting(proposal_id, identity)`——`timed_out`/`stopped → proposed`，重新校验依据（指针未变、质量报告仍有效），给出新的停止时刻，校验不过返回 409 `EVIDENCE_CHANGED`。
  7. 读取时的惰性求值：`get_detail(proposal_id, viewer)` 先在一个短的写事务里做两件事——`now > deadline_at` 且状态为 `proposed` 就落盘为 `timed_out`（写审计与事件）；再按需 `capture_new_evidence`——然后用 `domain/display_state.py` 按当前查看者算出 `display_state` 与 `evidence_current`，并算出 `eligible_approvers`（持有 `required_role` 且非作者的身份；为空时批准不可用）。响应字段与 `GET /proposals/{id}` 的样例一致。
- **Files**: `semantica/workbench/repositories/proposals.py`、`semantica/workbench/repositories/evidence_versions.py`、`semantica/workbench/services/proposal.py`、`tests/workbench/services/test_proposal_service.py`。
- **Parallel?**: 否——是其余子任务的前提。
- **Notes**: 三类来源产生同一个对象，差别只在 `kind`（`change_set`、`action`、`plan`）与是否带 `run_id`/`step_seq`。截止时间只约束 `proposed` 阶段：已批准的提案不因截止时间过去而失效（否则它不可发布又没有出口）。`capture_new_evidence` 对页面发起、没有运行的提案也要成立——不能只靠运行引擎来发现指针变化。卡面状态与 `eligible_approvers` 按查看者计算、只在服务端算。
- **验证**: `pytest tests/workbench/services/test_proposal_service.py -q`；把 `adopt_evidence` 里「作废旧授权、把旧决定标记为已被取代」的两处写入去掉，或让 `capture_new_evidence` 在指针已变时不再产生新版本，该测试必须变红。

### Subtask T080 – 审批服务与一次性执行授权

- **Purpose**: 批准不是一个布尔值：达到人数的那一刻要原子地产生一枚绑定提案、依据版本与执行身份的一次性授权，后台引擎才「有据可依」地以批准者身份执行。
- **Steps**:
  1. `repositories/decisions.py`：只增不改——`append`（`actor_id`、`action`、`note`、决定时的基线与目标快照、`evidence_version`、`assurance: "local"`、`policy_hash`）与唯一的一个更新 `mark_superseded(proposal_id, below_version)`；没有其它更新，没有删除。
  2. `repositories/execution_grants.py`：`insert`、`get_valid(proposal_id, evidence_version)`（未用且未作废）、`consume(grant_id, used_at)`——一条条件更新 `WHERE used_at IS NULL AND voided_reason IS NULL`，受影响行数不是 1 就抛错；`void(grant_id, reason)`、`void_for_proposal(proposal_id, reason)`。「每个提案每个依据版本至多一枚未作废的授权」由唯一约束兜底。
  3. `services/approval.py` 的 `approve(proposal_id, identity, note)`：开始立即事务 → 重读提案、项目指针、此提案的有效决定 → 逐项守卫：状态为 `proposed`（否则 400）；`now` 不晚于 `deadline_at`（否则 400）；当前草稿仍是目标快照（否则 409 `EVIDENCE_CHANGED`）；身份持评审者角色且不是作者（否则 403 `SELF_APPROVAL` 或 `FORBIDDEN_ROLE`）；身份持有 `required_role`（否则 403 `NOT_ELIGIBLE_APPROVER`）；该身份没有对本依据版本批准过（批准按互不相同的评审者计，不按决定数计）→ 追加一条 `approve` 决定（记 `evidence_version` 与 `policy_hash`）→ 互不相同的合格批准数达到 `required_approvals` 时，**同一事务**内把提案置为 `approved`、写 `decided_by`，并 `insert` 一枚执行授权（`executed_as` 与 `granted_by` 都是投出这最后一票合格批准的人，`evidence_version` 是本版本）→ 审计（发起者、批准者、依据版本）→ 提交 → 调用 `on_decided(outcome)`。
  4. 同一文件里的另外三个决定：`request_changes(proposal_id, params, identity)`（「改一下」：评审者且非作者；追加 `request_changes` 决定；提案 → `revised`；新参数随决定保存，见 Notes）；`reject(proposal_id, identity, note)`（评审者且非作者；未超时；→ `rejected`，写 `decided_by`）；`stop_waiting(proposal_id, identity)`（作者；→ `stopped`）。三者都在提交后调用 `on_decided`。`expire_if_due(proposal_id, now)` 供惰性求值与扫描器兜底调用：`proposed → timed_out`，写审计与事件。
  5. 没有合格批准者时不降级：事务开始后先数「持有 `required_role` 且非作者」的身份数；它小于 `required_approvals` 时批准请求返回 403（`INSUFFICIENT_APPROVALS`），回滚后写审计并写明原因（评审身份不足的最高级动作被拒绝，而不是降级放行）。
  6. 被拒绝的请求一律：抛出带错误码的异常 → 事务回滚 → 以独立事务写一条 `outcome = denied` 的审计（只限已认证身份）。
- **Files**: `semantica/workbench/repositories/decisions.py`、`semantica/workbench/repositories/execution_grants.py`、`semantica/workbench/services/approval.py`、`tests/workbench/services/test_approval_service.py`。
- **Parallel?**: 与 T079 串行（用到提案仓储）；之后可与 T082 并行。
- **Notes**: 批准者必须持有 `required_role`（`data-model.md` 迁移表与 `contracts/rest-api.md` 一致：每一名批准者都要持有）。「改一下」的新参数写进这条决定的 `params`（JSON；`data-model.md` Entity 9，`action = request_changes` 时非空），随 `on_decided` 原样交给 WP16；判定标准是进程重启后重新计划仍能从库里读到同一份参数。`on_decided` 是关键字注入的回调，默认空实现；WP16 在组装根把它换成 `wake.on_decided`。提案从 `approved` 走到 `executed` 不在本子任务，在 T081。
- **验证**: `pytest tests/workbench/services/test_approval_service.py -q`；把产生执行授权的 `insert` 挪到事务提交之后，或让 `approve` 在事务开始前读指针，「同一事务产生授权」与「并发只有一个成功」的用例必须变红。

### Subtask T081 – 唯一的执行函数

- **Purpose**: 运行内的执行与页面上的发布必须走同一个入口、同一套守卫；「只有一个地方能执行被批准的动作」要靠结构保证，而不是靠约定。
- **Steps**:
  1. `services/execution.py` 定义被批准动作的协议与注册表：`ApprovedAction` 有一个名字和两个阶段——`prepare(context)`（事务外：落盘并校验该动作的全部工件，可重入）与 `commit(tx, context)`（事务内：写该动作自己的行）；`register_action(name, ApprovedAction)`、`resolve_action(name)`。处理函数只能经 `execute_approved` 被调用。
  2. `execute_approved(proposal_id, *, action_name, triggered_by, trigger) -> ExecutionResult`（`trigger` 取 `"page"` 或 `"run"`），顺序固定：(a) 事务外 `prepare`；(b) 开始立即事务；(c) `consume` 授权——受影响行数不是 1 即 409（授权已用或已作废）；(d) 事务内复核两个指针仍是依据快照（变更集类：当前草稿仍是目标快照；已有已发布版本时其对应快照仍是基线；首次发布时项目仍没有已发布版本），否则作废授权（依据变化）并返回 409 `EVIDENCE_CHANGED`；(e) 复核 `executed_as` 仍持有 `required_role`，否则作废授权（角色失去）并返回 403 `FORBIDDEN_ROLE`；(f) 调用 `action.commit`；(g) 提案 → `executed`（同一提案至多执行一次，由唯一约束兜底）；(h) 审计一条 `proposal.execute`，`detail` 同时写发起者、批准者（列表，各带依据版本）、执行身份、触发执行者、依据版本、`policy_hash`、`trigger`；(i) 提交；返回 `{proposal_id, evidence_version, executed_as, triggered_by, outputs}`。
  3. 执行身份与触发执行者分两列：执行身份永远取自授权的 `executed_as`；触发执行者在页面上是点按钮的人，在运行内是投出最后一票批准的人（是这票批准触发了执行），并用 `trigger` 区分两种来源。
  4. `services/execution.py` 不改运行状态：运行内执行时由 WP16 的 `wake.py` 在「以执行身份执行该步骤」时调用它，再由运行引擎推进游标；页面执行时由 T085 的 `/publish` 直接调用它。
  5. `tests/workbench/services/test_execution_service.py` 用一个最小的假动作（只写一张测试表或只在 `context` 里留痕）覆盖：授权只能用一次（第二次 409）；批准后执行前指针被改 → 409 且授权被作废；执行身份的角色在执行前被移除 → 403 且授权被作废；审计五方齐全且 `trigger` 正确；`prepare` 抛错时事务没有开启、授权没有被动过。
- **Files**: `semantica/workbench/services/execution.py`、`tests/workbench/services/test_execution_service.py`。
- **Parallel?**: 否——T082 与 T083 都以它为准。
- **Notes**: 「运行内执行的触发执行者」文档没有明写，上面是采用的做法；判定标准是审计能分出一次执行是页面点的还是运行内发生的（H-11）。`kind = plan` 的提案经同一套机制生效：WP16 注册的「开始执行已批准的计划」也是一个 `ApprovedAction`，计划批准同样只能生效一次、审计形态一致。若发现 `001_init.sql` 里没有「同一提案至多一条 `executed`」或「每个依据版本至多一枚未作废授权」的唯一约束，不要改 `001`：在活动日志记录，并按 Risks 的第三条处理。
- **验证**: `pytest tests/workbench/services/test_execution_service.py -q`；把 (c) 的条件更新改成无条件更新，「授权只能用一次」的用例必须变红；把 (d) 挪到事务开始之前，T084 里「指针在事务内被并发改动时后到者失败」的用例必须变红。

### Subtask T082 – 发布动作

- **Purpose**: 发布是第一个被批准动作：整体替换、不可变交付物、并发发布时的指针守卫，都要落在一个只被 `execute_approved` 调用的处理函数里。
- **Steps**:
  1. `repositories/published_versions.py`：只增不改——`insert`、`get`、`list_by_project`；`version_label` 在项目内唯一（违反即由唯一约束拒绝）。
  2. `services/publish.py` 实现 `ApprovedAction`，名字 `publish`，在本模块导入时 `register_action`：`prepare(context)` 用 WP08 的 `services/export.py` 与 `artifacts.py` 写出目标快照的序列化与交付清单工件并逐一校验（清单至少含快照哈希、来源指纹、质量报告编号、审批记录、审计链头、工具版本）；`commit(tx, context)` 在事务内再做一次指针守卫（期间已有别的版本发布即拒绝），插入 `PublishedVersion`（`version_label`、`proposal_id`、`snapshot_id` 为目标快照、`published_by` 为执行身份、`manifest_ref`、`audit_chain_head`），把 `project.published_head_version_id` 指向这一行——**整体替换**，不把差异叠加到旧版本上。
  3. 首次发布：基线为空，守卫只复核「项目仍没有已发布版本」；发布后建立第一个已发布版本。非首次发布：守卫复核「当前已发布版本对应的快照仍是基线快照」。
  4. 版本号：取自动作参数里的 `version_label`（步骤参数或 `/publish` 请求体），缺省取项目的 `version_label`；项目内重复即拒绝。
  5. `tests/workbench/services/test_publish_service.py`：首次发布后 `published_head_version_id` 非空且指向目标快照；第二次发布整体替换；在 `approve` 之后、`execute_approved` 之前经另一条路径发布一个别的版本 → 执行被拒（409 `EVIDENCE_CHANGED`），已发布版本仍是先发布的那个；清单工件的哈希与 `manifest_ref` 一致。
- **Files**: `semantica/workbench/repositories/published_versions.py`、`semantica/workbench/services/publish.py`、`tests/workbench/services/test_publish_service.py`。
- **Parallel?**: 是——只依赖 T081 的协议；与 T083、T084 互不相干。
- **Notes**: 发布只改 `published_head_version_id` 这一个指针，不动 `draft_head_snapshot_id`。`publish.py` 里不做守卫之外的状态判断——守卫全在 T081 的事务里。`prepare` 写出的工件在提交前就可能落盘，这是预期的：工件按内容寻址，事务回滚后它只是一份没人引用的工件。
- **验证**: `pytest tests/workbench/services/test_publish_service.py -q`；把 `commit` 里的指针守卫删掉，「期间已有别的版本发布则本次执行被拒」的用例必须变红；把整体替换改成只在没有已发布版本时才写指针，「第二次发布」的用例必须变红。

### Subtask T083 – AST 导入门：只有一个执行入口

- **Purpose**: 让「被批准动作的处理函数只允许从 `execution.py` 调用」成为一条会失败的检查；出现第二个入口即变红。
- **Steps**:
  1. `tests/workbench/guard/test_execution_gate.py`：受保护清单写死在测试里的一个常量——`semantica/workbench/services/publish.py` 里的处理函数（类或函数，按 T082 实际命名）与 `semantica/workbench/repositories/execution_grants.py` 的 `consume`；唯一允许的调用方是 `semantica/workbench/services/execution.py`。
  2. 判定逻辑写成纯函数（输入「路径 → 源码」的映射与受保护清单，输出违规列表）：用 `ast` 遍历 `semantica/workbench/**/*.py`，解析 `import x as y`、`from x import f as g` 的别名，找出所有调用受保护函数的 `Call` 节点，调用方不是允许的那个文件就报路径、函数名与行号；`getattr(模块, "名字")` 这类字面量动态调用，能识别的都识别。
  3. 测试对真实的包源码跑这个纯函数并断言违规列表为空；变异验证：对一个在内存里构造的样例（`routes/proposals.py` 里直接调用发布处理函数）调用同一个纯函数，断言它报告了这条违规。
  4. 后续工作包注册新的被批准动作时（WP16 的计划开始、WP29 的导出交付），把处理函数加进受保护清单——清单每加一项，变异样例同步加一项。
- **Files**: `tests/workbench/guard/test_execution_gate.py`。
- **Parallel?**: 是。
- **Notes**: 与 WP01 的 `test_layering.py` 同一套路：判定是纯函数，测试与变异验证都调用它，守卫才不会恒真。别名导入是最常见的绕过方式，必须覆盖；经 `__init__.py` 转发再调用的，按解析到的原始模块算。评审时评审者要自己跑一次变异。
- **验证**: `pytest tests/workbench/guard/test_execution_gate.py -q`；在 `semantica/workbench/routes/proposals.py` 里临时加一行直接调用发布处理函数的代码，测试必须变红（改完撤回，并把这次变异记入活动日志）。

### Subtask T084 – 事务纪律测试

- **Purpose**: 「两个并发批准只有一个成功」「守卫读到的指针不会被并发改动绕过」必须被真线程、真连接证明，而不是靠代码看起来对。
- **Steps**:
  1. `tests/workbench/test_transaction_discipline.py` 的并发用例：两个线程、各自独立的连接、用 `threading.Barrier` 对齐起点，对同一张 L2 提案同时 `approve`（两个不同的合格评审者）→ 恰好一个成功、另一个失败；`decisions` 里只有一条有效批准，`execution_grants` 只有一行。
  2. 指针竞态用例：线程 A 在事务内（借测试钩子在「写之后、提交之前」停住）改掉项目的当前草稿指针；线程 B 此时 `approve` → A 提交后 B 必须失败并返回 409 `EVIDENCE_CHANGED`，不留下决定行。
  3. 静态检查：用 `ast` 扫 `services/{proposal,approval,execution,publish}.py`，每个会写库的函数必须先取得「开始立即事务」的连接，之后才允许出现仓储的读取或写入调用——出现「事务外的读」即失败。
  4. 留痕用例：作者批准自己的提案 → 403 `SELF_APPROVAL`，提案与决定表都没变，审计里恰有一条 `proposal.approve`、`outcome = denied`、原因写明自批；不带密钥的同一请求 → 401，审计行数不变。
- **Files**: `tests/workbench/test_transaction_discipline.py`。
- **Parallel?**: 是——T079、T080 完成后即可写。
- **Notes**: 并发测试最怕假绿：确认两个线程真的重叠（断言 `Barrier` 两方都到达），并给每个线程设超时，避免测试挂死。SQLite 的写锁是库级的，第二个事务会等第一个提交——这正是要验证的行为，不要用重试把等待掩盖掉。
- **验证**: `pytest tests/workbench/test_transaction_discipline.py -q`；把 `approve` 里的「开始立即事务」临时换成普通连接（读在事务外），并发用例与静态检查必须至少有一个变红（改完撤回并记入活动日志）。

### Subtask T085 – 提案与审批的路由

- **Purpose**: 审批卡直接调用的那一组端点：不经模型、错误码与契约一致、按查看者下发卡面状态。
- **Steps**:
  1. `routes/proposals.py` 暴露 `router`（由 `routes/__init__.py` 自动发现，**不改 `app.py`**）：`POST /api/projects/{id}/proposals`、`GET /api/projects/{id}/proposals`、`GET /api/proposals/{id}`、`GET /api/proposals/{id}/evidence-versions`、`POST /api/proposals/{id}/adopt-evidence`、`POST /api/proposals/{id}/{action}`（`action` 取 `submit`、`approve`、`edit`、`reject`、`stop`、`publish`）。
  2. 请求体：`{note?, params?, version_label?}`；`adopt-evidence` 为 `{version}`。响应统一为提案详情（`GET /proposals/{id}` 的形态）；`adopt-evidence` 返回 202。
  3. 错误码映射写在一处：状态机拒绝 400；依据已变化 409 `EVIDENCE_CHANGED`；批准人数不足或没有合格批准者 403 `INSUFFICIENT_APPROVALS` 或 `NOT_ELIGIBLE_APPROVER`；越权 403 `FORBIDDEN_ROLE` 或 `SELF_APPROVAL`；对象不存在 404；请求体不符 422。每个被拒的已认证请求在服务层回滚后已有审计，路由层不再写。
  4. `/publish`：只对 `approved` 且 `kind = change_set` 的提案；请求者必须持有所需角色**并且**是该提案有效授权的执行身份，否则 403、只能查看；通过则调用 `execution.execute_approved(..., trigger = "page")`。
  5. 每个改变提案状态或项目指针的端点在提交后经 `eventbus.py` 发 `proposal.updated`（进项目流；提案挂在运行上时同时进运行流）。
  6. `tests/workbench/routes/test_proposals.py` 用 TestClient 与三个预置身份走一遍：建模者建草稿并提交；建模者批准自己的提案 → 403 `SELF_APPROVAL` 且审计有留痕；评审者（无发布者角色）批准发布类提案 → 403 `NOT_ELIGIBLE_APPROVER`；发布者批准 → 200、`state = approved`，同一事务里查到执行授权且 `executed_as` 是发布者；等待期间改掉当前草稿指针再批准 → 409 `EVIDENCE_CHANGED`；发布者点 `/publish` → 200 且项目指针更新；评审者点 `/publish` → 403。
- **Files**: `semantica/workbench/routes/proposals.py`、`tests/workbench/routes/test_proposals.py`。
- **Parallel?**: 与 T083、T084 并行；必须在 T079–T082 之后。
- **Notes**: 这组端点**不经模型**：`tests/workbench/agent/test_tools.py`（WP19）会断言模型工具目录里没有它们，本包不要为它们提供任何模型可调用的包装。`GET /proposals/{id}` 的 `display_state`、`evidence_current`、`final_minutes_at`、`deadline_at`、`eligible_approvers`、`approvals` 全部由服务端给出，前端不推导。`contracts/openapi.yaml` 对 `{action}` 的描述里还留着一句 `continue`——以 `contracts/rest-api.md` 为准，继续只有 `/runs/{id}/resume`，本包不实现 `continue`。
- **验证**: `pytest tests/workbench/routes/test_proposals.py -q`；把 `/publish` 里「请求者必须是有效授权的执行身份」的判断删掉，「评审者点 `/publish` → 403」的用例必须变红；把 `/approve` 路由改成绕过服务层的裸写入，「自批被拒」与「审计留痕」的用例必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/services/test_proposal_service.py tests/workbench/services/test_approval_service.py -q
pytest tests/workbench/services/test_execution_service.py tests/workbench/services/test_publish_service.py -q
pytest tests/workbench/routes/test_proposals.py tests/workbench/test_transaction_discipline.py tests/workbench/guard/test_execution_gate.py -q
# 卡片规定的整组命令（提交前必须整体再跑一次）
pytest tests/workbench/services/test_proposal_service.py tests/workbench/services/test_approval_service.py tests/workbench/services/test_publish_service.py tests/workbench/services/test_execution_service.py tests/workbench/routes/test_proposals.py tests/workbench/test_transaction_discipline.py tests/workbench/guard/test_execution_gate.py -q
```

夹具与数据：临时工作区（`tests/workbench/conftest.py`）与三个预置身份的密钥（建模者、评审者、发布者；发布者同时具备评审者角色）；两个快照取自 WP08 的虚构小样本数据集（`tests/workbench/fixtures/`）；截止时间相关的用例注入固定的时钟推进 `now`，不要 `sleep`。

既有测试不受影响：`pytest tests/workbench/guard -q`（上游零改动、分层导入门、审计防篡改）与 `pytest tests/test_python_support_policy.py -q` 必须仍然通过。

## Risks & Mitigations

- **先查后写的竞态让两个批准都成功，或让依据已变的提案被执行** → 所有带守卫的写入走「开始立即事务」、守卫在事务内读；T084 用真线程证明，评审时由评审者跑一次变异。
- **出现第二个执行入口（某个路由或服务绕开 `execution.py` 直接调用发布）** → T083 的 AST 导入门加变异验证；评审清单固定一项。
- **`001_init.sql` 缺少「同一提案至多执行一次」「每个依据版本至多一枚未作废授权」的唯一约束** → 开工时先核对；缺失时不要改 `001`，也不要自行新增迁移文件（不在归属清单内）：在活动日志记录并交评审决定由哪个工作包补 `002_*.sql`；在此之前以条件更新的受影响行数为准，并在测试里断言第二次被拒。
- **提案没有记录「动作名」的字段**（`data-model.md` 的 Proposal 只有 `kind`）→ `kind = change_set` 的动作就是发布；`kind = action` 的提案经 `run_id + step_seq` 对应的 `RunStep.tool_name` 定位动作；M2 页面发起的提案只有变更集一类（`ProposalCreate` 只有快照字段）。若实现中发现页面需要发起单动作提案，不要自行加列，写进活动日志交评审。
- **页面发布的触发者规则两处说法不完全一致**：`plan.md` 只说触发执行者与执行身份分列，`contracts/rest-api.md` 与 `data-model.md` 另要求点按钮的人是有效授权的执行身份 → 按更严的契约做；评审若裁定放宽，只改 T085 第 4 步的一处判断。
- **超时只靠惰性求值会让没人读的提案一直停在 `proposed`** → 批准时的守卫本身会拒绝已过截止时间的请求（不会自动批准）；后台兜底由 WP09 的 `scanner.py` 调 `expire_if_due` 完成（WP16 接线）。另：`research.md` 如实写明人在环上设计修正之后**没有再做复核**，实现中遇到文档自相矛盾的边界，写进活动日志交评审，不要临场发明状态或迁移。

## Definition of Done

- [ ] 七个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 卡片规定的整组 `pytest` 全绿；`pytest tests/workbench/guard -q` 与 `pytest tests/test_python_support_policy.py -q` 通过。
- [ ] 一次性执行授权：与达到人数的批准同一事务产生、只能用一次、依据变化即作废；执行审计五方齐全（以测试输出为证）。
- [ ] AST 导入门与事务纪律的变异由实现者自己各跑过一次，并记入活动日志。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；归属清单之外没有改动（或已按「允许清单外的小改动」记录理由）。
- [ ] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `approve` 的那一个事务：决定、提案状态、执行授权、审计、事件要么全有要么全无；授权只在达到人数时产生。评审者把 T080 的变异自己跑一遍。
2. 执行审计五方齐全：发起者、批准者、执行身份、触发执行者、依据版本；`trigger` 能区分页面与运行内。
3. 本包的四个服务文件里没有任何对 `runs` 表的写入，也没有任何状态机规则（规则都在 `domain/`）。
4. 每个带守卫的写入都以「开始立即事务」开头，守卫读取在事务内；静态检查与并发用例都真的会红。
5. AST 导入门覆盖了别名导入，受保护清单与 `register_action` 的注册项一致。
6. 路由的错误码与 `contracts/rest-api.md` 一致；没有 `continue` 端点；没有任何审批端点出现在模型的工具目录里。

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

---

### Updating Status

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task <WPID> --to <status>` to change WP status.
