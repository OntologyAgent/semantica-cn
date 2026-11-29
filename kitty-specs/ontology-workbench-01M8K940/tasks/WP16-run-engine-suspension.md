---
work_package_id: WP16
title: 运行引擎：审批前暂停、五种唤醒、重新计划与转人工
dependencies:
- WP10
- WP15
requirement_refs:
- FR-103
- FR-104
- FR-105
- FR-107
- FR-108
- FR-119
- NFR-003
- NFR-010
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T086
- T087
- T088
- T089
- T090
- T091
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/services/run_engine/suspension.py
create_intent:
- semantica/workbench/services/run_engine/suspension.py
- semantica/workbench/services/run_engine/wake.py
- semantica/workbench/services/run_engine/replan.py
- semantica/workbench/services/run_engine/handoff.py
- semantica/workbench/routes/run_control.py
- tests/workbench/run_engine/test_suspension.py
- tests/workbench/run_engine/test_wake_events.py
- tests/workbench/run_engine/test_replan.py
- tests/workbench/run_engine/test_handoff.py
- tests/workbench/run_engine/test_state_matrix.py
- tests/workbench/run_engine/test_restart_waiting.py
- tests/workbench/routes/test_run_control.py
execution_mode: code_change
owned_files:
- semantica/workbench/services/run_engine/suspension.py
- semantica/workbench/services/run_engine/wake.py
- semantica/workbench/services/run_engine/replan.py
- semantica/workbench/services/run_engine/handoff.py
- semantica/workbench/routes/run_control.py
- tests/workbench/run_engine/test_suspension.py
- tests/workbench/run_engine/test_wake_events.py
- tests/workbench/run_engine/test_replan.py
- tests/workbench/run_engine/test_handoff.py
- tests/workbench/run_engine/test_state_matrix.py
- tests/workbench/run_engine/test_restart_waiting.py
- tests/workbench/routes/test_run_control.py
priority: P1
role: implementer
tags:
- M2
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP16 – 运行引擎：审批前暂停、五种唤醒、重新计划与转人工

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

本工作包以 `StepGate` 钩子接入 WP09 的运行引擎：在 L2/L3 步骤之前暂停进入 `waiting_approval`；五种唤醒事件（批准、改一下、拒绝、超时、停止）各有确定的迁移；批准后凭一次性执行授权执行该步骤一次并继续；改一下则重新计划；失败的步骤可转人工并由持所需角色的人接手；提供运行控制接口。纯后端，**没有界面**（不需要演示）。完成即满足：

- 表驱动覆盖运行状态机的全部迁移：每条合法迁移各一例，全部非法迁移都被拒；五种唤醒事件各有一例，事件序列与 `contracts/sse-events.md` 的「典型序列」一致。
- 等待审批期间 `SIGKILL` 重启后，运行原样保留（状态、暂停在哪一步、提案编号不变），截止时刻按原值生效，仍可批准并继续；被暂停的那一步只执行一次。
- L0/L1 步骤没有任何确认：不产生提案，不发 `approval.required`，不停顿。
- 计划指纹（步骤与参数）绑定批准：重新计划、追加要求、带参数重试都会让指纹变化，旧批准失效、需重批。
- 没有「停下了却无法继续」的状态（被拒绝、被取消的除外），也没有「批准了却不知由谁执行」的状态：批准之后、执行之前就能从授权读出执行身份。
- 恢复表的四行补充（截止时刻在停机期间已过、批准后执行前被中断、重新计划中被中断、计划预览中被重启）各有一例，且被中断的步骤不会被做两次。

对应需求：FR-103、FR-104、FR-105、FR-107、FR-108、FR-119、NFR-003、NFR-010。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：

- `plan.md`：Architecture 的「运行状态机」「审批发生在一个步骤之前」「恢复表」「输入旁路按运行状态的处理」「事件流与重连」；不变量 I-11、I-16、I-20、I-22；Key Tradeoffs 的「遇到审批」；Risks 的 R-20、R-21；Test Strategy 的「暂停与恢复」「执行身份与授权」「重新计划与数据已变化」「恢复表与折叠函数」「失败、无进展与预算」。
- `contracts/rest-api.md`：「运行（任务）」一节。
- `contracts/sse-events.md` 全文：帧格式、事件类型表、典型序列、流的归属、「需要你」的取值。
- `contracts/a2ui-catalog.md`：「直达动作（不经模型）」里的 `stop` 与 `continue`（后者只有 `POST /runs/{id}/resume` 一个入口，作者或评审者可点）。
- `data-model.md`：Entity 11–12（Plan、Run、RunStep、ToolCall）；Entity 7 的提案迁移表；「事务边界」里「进入暂停」「批准 / 改一下 / 拒绝」「执行被批准的步骤」三行；运行的不变量（状态只由运行引擎改变、重启后的处置、续跑以游标为准）。
- `research.md`：§人在环上返工的 H-01、H-02、H-04、H-06、H-12、H-15、H-16、H-17；D-T34、D-T35、D-T39。
- `spec.md`：FR-103–FR-108、FR-119、NFR-003、NFR-010；US4 的验收场景 1–6 与 9；US12 的场景 1 与 4；Edge Cases 的「运行中断」「一步失败」「审批超时」「用户停止」。
- `quickstart.md`：M2 的步骤 2、4、5、6、9、10。

**依赖的工作包已交付什么、本包如何接上**：

- WP09（`services/run_engine/`）：`engine.py`（按计划逐步执行、游标持久化）、`steps.py`（每一步声明 `reentrant` 与 `safe_point`）、`hooks.py`（扩展协议：`EventSink`、`StepGate`、`EffectProbe`、`Clock`）、`recovery.py`（恢复表的通用机制：先探测效果，再补记、重做或标记失败）、`scanner.py`（超时、无进展与截止时刻的扫描器，重启后重排）、`worker.py`、`compose.py`（组装根，以关键字注入可选组件）；`repositories/plans.py`、`repositories/runs.py`；测试辅助 `tests/workbench/run_engine/{__init__.py,conftest.py}` 与 `helpers/**`（只复用，不修改）。
- WP10：`eventbus.py`——事件先落库再下发；`EventSink` 的实现。
- WP15：`services/proposal.py`（`create_for_step`、`complete_replanning`、`reopen_waiting`）、`services/approval.py`（`stop_waiting`、`expire_if_due`；`on_decided` 回调由本包注入）、`services/execution.py`（`execute_approved`、`register_action`——本包执行被批准的步骤只经它）。
- WP03：`domain/run_state.py`（状态集合、迁移表、「需要你」取值）、`domain/recovery.py`（恢复表）、`domain/risk_policy.py`（风险级别与所需角色）、`domain/roles.py`。

**不得修改 WP09 拥有的文件**（`engine.py`、`steps.py`、`hooks.py`、`recovery.py`、`scanner.py`、`worker.py`、`compose.py`、`repositories/{plans,runs}.py` 及其测试辅助）——只通过 `hooks.py` 的协议接入；确需在 `compose.py` 加一行注册时，在活动日志记录理由。

正文里的函数名是本包内部的约定，实现者可以改名；跨工作包的名字以被调方工作包文件里写的为准，对不上时以交付的代码为准，不要各写一份。

硬性约束：

- **开闭原则（C-001）**：只新增文件，全部落在路径白名单内；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`——本包预期不需要动它们。
- **运行的状态只由运行引擎改变**：本包的迁移全部在开始立即事务里完成，守卫（状态、提案状态、游标、角色）在事务内读；进入 `waiting_approval` 的同一事务里创建提案并写入停止时刻；离开它只能因为对应提案的决定、超时或停止。
- **领域规则只在 `domain/`**：迁移表、恢复表、「需要你」取值、风险级别都取自 WP03，本包不另写一份。
- **续跑以游标为准**：序号小于游标的步骤不重跑；不可重入步骤必须声明效果探测，没有声明的不得进入计划；无法判定效果时标记为失败并交给人工。
- **暂停的运行不执行任何步骤**；截止时刻按原值生效（停机期间已过期的转为超时停止）；无进展计时从最后一个事件起算、不因重启清零。
- **「从这里继续」只有 `POST /api/runs/{id}/resume` 一个入口**；被拒绝或被取消的运行返回 409。
- 仓库工程规范：惰性导入、测试按模块运行、Conventional Commits、环境用 `uv`；不写真实企业名、真实单号（C-004）。

本工作包**不做**：

- 计划预览、创建运行与 `/start`、`/edit-plan`、`/cancel`（WP19）；出计划本身的模型或脚本化实现（WP19）——本包只经注入的 `plan_fn` 调用它。
- 线程与输入旁路的服务和路由（WP20）：处置表里「挂起到安全点后并入计划」由本包的 `replan.schedule_append` 提供，WP20 调用。
- 预算暂停与用量（WP17 的 `budget_gate.py`）；重试策略与无进展暂停本身（WP09）。
- 提案对象、决定、执行授权（WP15）；审批卡与任务台界面（WP21、WP22）；回放夹具（WP18 以本包的暂停与唤醒为录制对象）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

本工作包依赖 WP10、WP15，两者合入 `feature/ontology-workbench` 之后再开始：

```bash
spec-kitty agent action implement WP16 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T086 – 审批前暂停：`suspension.py`

- **Purpose**: 审批发生在一个步骤**之前**：运行引擎在每一步之前问一次 `StepGate`，L2/L3 就在这里停下、建提案、把三问的服务端字段发出去。
- **Steps**:
  1. 开工先读 WP09 的 `hooks.py` 与 `compose.py`，确认 `StepGate` 协议的方法签名与组装根的注入方式；`suspension.py` 按该协议实现审批门（方法名以 WP09 交付为准），不复制引擎逻辑。
  2. 判定：取这一步的工具名，**在那一刻**从 `domain/risk_policy.py` 解析风险级别（不信任计划里存的那一份）；L0/L1 直接放行——不建提案、不发事件、不写任何「等待」状态。
  3. L2/L3 且该步尚未凭当前计划指纹获批时，在一个开始立即事务内完成：复核风险级别（策略哈希随事件记录）→ 调 WP15 的 `proposal.create_for_step(run_id, step_seq, …)` 并直接进入 `proposed`（任务内的步骤以发起者为作者）→ 写停止时刻（`now` + 策略里的超时分钟数，默认 15）→ 运行 → `waiting_approval`，写 `suspended_step`、`proposal_id`、`pause_reason = awaiting_approval` → 步骤行写 `proposal_id` → 审计。
  4. 提交后经 `EventSink`（WP10）发 `approval.required` 与 `run.suspended`。`approval.required` 的字段齐全：`run_id, step, proposal_id, kind, risk, what, impact{}, basis{from_step, excluded, evidence_refs, evidence_version}, timeout{stop_at}, options[], eligible_approvers[], at`——`what` 的文字可由模板或模型写但不含数量；`impact` 与 `basis` 的数量和引用全部由服务端从差异、快照与步骤产物取值；`excluded` 要交代此前步骤跳过的数量。`run.suspended` 带 `reason: awaiting_approval, step, proposal_id, stop_at`。它们进哪些流由 WP10 的 `eventbus.py` 按事件类型决定，本包不分别投递。
  5. 暂停的运行不执行任何步骤：审批门返回「暂停」后引擎交还控制权，工作线程结束；状态、计划与游标都已落库。
  6. `tests/workbench/run_engine/test_suspension.py`：L2 步骤前停下（提案 `proposed`、`suspended_step` 正确、两条事件字段齐全、`stop_at` 等于暂停时刻加策略分钟数）；L3 步骤的 `required_approvals` 与 `eligible_approvers` 来自策略与身份（两名互不相同）；L0/L1 连续通过（没有提案行、没有 `approval.required`）；等待中的步骤没有 `step.started`、`executed_by` 为空；把策略里该工具改成 L1 后同一步不再停。
- **Files**: `semantica/workbench/services/run_engine/suspension.py`、`tests/workbench/run_engine/test_suspension.py`。
- **Parallel?**: 否——是 T087 的前提。
- **Notes**: 任务的 L2/L3 步骤、页面的提交、L3 的计划批准产生的是同一个提案对象（WP15），差别只在 `kind` 与 `run_id`/`step_seq`。L3 的计划批准在 `planning` 阶段由 WP19 的 `/start` 建提案并进入 `waiting_approval`；计划批准之后运行里**每一个 L3 步骤仍在步骤之前暂停**（`plan.md` 的运行状态机与恢复表都这么写），不要在本包里自行放宽。若 WP09 的 `compose.py` 没有可用的注入点，见 Risks 第一条。另：`contracts/sse-events.md` 自身有一处不一致——事件类型表的「流」列写着 `approval.required` 与 `run.updated` 进项目流，「流的归属」表的项目流一栏却没有列它们；开工时以 WP10 的 `eventbus.py` 实际的归属为准，并把出入写进活动日志交评审。
- **验证**: `pytest tests/workbench/run_engine/test_suspension.py -q`；把风险级别的解析改成读计划里存的值，或在 L1 分支上也建提案，「L0/L1 没有任何确认」的用例必须变红。

### Subtask T087 – 五种唤醒：`wake.py`

- **Purpose**: 暂停的运行只由五种事唤醒，每一种都要有确定的迁移、确定的事件，和确定的执行身份。
- **Steps**:
  1. 实现 `on_decided(outcome)`，并在组装根把它注入 WP15 的 `services/approval.py`（回调在决定提交之后被调用，不在决定的事务内）。
  2. **批准**：事务内重读运行与提案——运行必须是 `waiting_approval` 且等的就是这张提案，提案 `approved` 且有有效授权 → 运行 → `running`，发 `run.resumed (from_step = k, reason = approved)` → 以授权的 `executed_as` 身份调用 WP15 的 `execution.execute_approved(proposal_id, action_name = 该步的工具, triggered_by = 最后一票批准者, trigger = "run")`，该步骤只执行这一次 → 步骤行 `executed_by = executed_as` → 游标推进到 `k + 1` → 交回引擎继续后面的步骤。`kind = plan` 的提案获批时，动作换成「开始执行已批准的计划」（T081 的注册表里由本包注册）：先核对计划指纹——提案 `basis.plan_fingerprint` 与当前计划的不一致就不开始，保持 `waiting_approval`、写审计并提示需要重批；一致则运行从游标开始执行，同样经 `execute_approved`，所以计划批准也只生效一次。授权无效（已作废）时**不得执行**：运行留在 `waiting_approval`，发 `run.updated` 并写审计。
  3. **改一下**：`waiting_approval → replanning`，发 `replan.started (from_step, change_note)` → 调 T088 的 `replan` → 完成后 `replanning → waiting_approval`，依次出现 `proposal.updated`、新的 `approval.required`（`evidence_version` 递增）与 `run.suspended`。
  4. **拒绝**：这一步与其后步骤各发 `step.finished (skipped)`（`skip_reason` 写明被拒绝），运行 → `stopped`、`stop_reason = rejected`，发 `run.finished (stopped, stop_reason = rejected)`；不可继续。
  5. **超时**：向 WP09 的 `scanner.py` 登记截止时刻回调——到点提案仍是 `proposed` 就调 WP15 的 `expire_if_due`，这一步不执行，后续步骤标为已跳过，运行 → `stopped (approval_timeout)`；可继续。
  6. **用户停止**：`POST /runs/{id}/stop` 在等待审批时落到这里——提案经 WP15 的 `stop_waiting` → `stopped`，运行 → `stopped (by_user)`，后续步骤标为已跳过；可继续。运行中的停止在当前步骤的安全点生效（`steps.py` 的 `safe_point` 声明）；不在安全点就记下停止请求、下一步开始前生效。
  7. **从这里继续**（`resume`，唯一入口），按 `domain/recovery.py` 与 `plan.md` 的恢复表：`stopped`（`approval_timeout` 或 `by_user`）且有等待中的步骤——调 WP15 的 `reopen_waiting` 重新校验依据、给出新的停止时刻，把此前标为已跳过的后续步骤恢复为未开始，运行 → `waiting_approval`，发 `run.resumed (reason = continue)`、`approval.required`、`run.suspended`；校验不过返回 409 `EVIDENCE_CHANGED`。`stopped`（`rejected` 或 `canceled`）→ 409 `RUN_NOT_RESUMABLE`。`stopped (by_user)` 而没有等待中的提案（运行中被停止）→ 从游标继续；`paused` → 从游标继续；`failed` → 按恢复表（先探测效果，再补记、重做或标记失败）。
  8. `tests/workbench/run_engine/test_wake_events.py`：五种唤醒各一例，断言状态、`stop_reason`、步骤状态与事件序列；拒绝与取消之后 `resume` 返回 409；超时与用户停止之后 `resume` 回到等待，新的 `stop_at` 晚于原来那个，被标为已跳过的步骤恢复为未开始；批准之后、执行之前就能从授权读出 `executed_as`，执行后步骤行的 `executed_by` 等于它，工具只被调用一次。
- **Files**: `semantica/workbench/services/run_engine/wake.py`、`tests/workbench/run_engine/test_wake_events.py`。
- **Parallel?**: 与 T088 串行（改一下要调它）；与 T089 并行。
- **Notes**: `run.resumed` 的 `reason` 字面量以 `contracts/sse-events.md` 的典型序列为准（`start`、`approved`、`continue`）。`execute_approved` 返回「授权已作废」时运行怎么走，文档只写了授权作废、没写提案的迁移：执行身份失去角色的情况**不要**临场发明迁移，写进活动日志交评审；依据变化的情况卡面自然进入「数据已变化」，等用户采用新依据版本后重批。进程若在「批准已提交、执行尚未开始」之间被强制终止，不靠回调兜底，由 T090 的恢复规则负责。
- **验证**: `pytest tests/workbench/run_engine/test_wake_events.py -q`；把「拒绝」分支里的 `stop_reason` 改成 `by_user`，「拒绝之后不可继续」的用例必须变红；把批准分支里执行前的授权复核删掉，「授权无效时不得执行」的用例必须变红。

### Subtask T088 – 计划指纹与重新计划：`replan.py`

- **Purpose**: 批准绑定的是一份具体的计划：步骤或参数一变，旧批准就不该再算数。
- **Steps**:
  1. `plan_fingerprint(plan) -> str`：对「每个步骤的序号、工具名、参数」的规范 JSON（键排序、无空白）取 SHA-256；不含估计值、时间戳这类易变字段。指纹在计划批准时写进计划类提案的 `basis.plan_fingerprint`，比较时对当前计划重算。
  2. `replan(run_id, change, *, plan_fn)`：`change` 是「改一下」的参数修改、追加的要求文本或重试带的新参数；`plan_fn` 由组装根注入——WP19 交付后是 `agent/planner.py` 或 `agent/scripted.py`，本包的测试里是一个固定的假出计划函数（WP19 依赖本包，不能反过来导入）。
  3. 顺序：运行 → `replanning` → 用 `plan_fn` 按改动出新计划 → 写回 `plans`（更新这次运行的计划，不改历史步骤行）→ 调 WP15 的 `proposal.complete_replanning`（依据版本递增、写明改了什么、回到等待、新的停止时刻）→ 运行 → `waiting_approval`。
  4. 三个会让指纹变化的入口都走这里：`request_changes`（改一下）、`schedule_append(run_id, text)`（运行中或已暂停时的追加要求：先挂起，在下一个安全点并入计划；供 WP20 的线程服务调用）、`retry_with_params(run_id, seq, params)`（带参数重试）。L3 的计划已获批而指纹变化时：旧批准失效，重新出一张计划类提案，两名互不相同的评审者重批之后才开始。
  5. 不改参数的重试指纹不变，不需要重批。
  6. `tests/workbench/run_engine/test_replan.py` 表驱动：改一下、追加要求、带参数重试三件事各自让指纹变化，旧批准失效（开始被拒或需重批）；不带参数的重试指纹不变；改一下之后依据版本从 1 变 2，新依据版本的 `diff_id` 与 `quality_report_id` 都重算，`change_note` 写明改了什么，旧批准标记为已被取代；`schedule_append` 在安全点之前不改动计划。
- **Files**: `semantica/workbench/services/run_engine/replan.py`、`tests/workbench/run_engine/test_replan.py`。
- **Parallel?**: 在 T087 之后；与 T089 并行。
- **Notes**: `data-model.md` 的 Plan 实体没有指纹列，所以存在提案的 `basis` 里——不要为此加列。重新计划中被中断的恢复在 T090。重新计划出的计划仍要满足「不可重入的步骤必须声明 `effect_probe`」，不满足的不得写回。
- **验证**: `pytest tests/workbench/run_engine/test_replan.py -q`；把 `plan_fingerprint` 改成只对工具名取哈希（不含参数），「带参数重试让旧批准失效」的用例必须变红。

### Subtask T089 – 转人工、接手完成与放弃：`handoff.py`

- **Purpose**: 一步失败且重试用尽后，人要有确定的出路：转交、由持所需角色的人接手完成，或者放弃。
- **Steps**:
  1. `handoff(run_id, seq)`：只对失败的步骤；运行 → `handed_off`，发 `run.handed_off (run_id, step, required_role, at)`，进项目流；现场保留（步骤的 `error`、`result`、产物引用都不动）；运行出现在「需要你」（`needs_you` 为真）。
  2. `takeover(run_id, identity)`：运行必须是 `handed_off`，身份必须持有该步骤工具所需的 `required_role`（从策略按工具名解析；不是就 403 `FORBIDDEN_ROLE`）→ 该步骤标为已完成、`executed_by` 写接手的人、结论注明人工完成 → 运行 → `running`，从下一步（游标 = `seq + 1`）继续，发 `run.resumed`。
  3. `abandon(run_id, identity)`：只有作者（`initiated_by`）；运行是 `handed_off` 或 `failed` → `stopped`，发 `run.finished (stopped)`。
  4. `tests/workbench/run_engine/test_handoff.py`：失败步骤转人工 → `handed_off`、事件带 `required_role`、`needs_you` 为真、现场未动；持所需角色者接手 → 下一步执行且只执行一次；不持角色者接手 → 403；作者放弃 → `stopped`；非作者放弃 → 403；对未失败的步骤转人工 → 被拒。
- **Files**: `semantica/workbench/services/run_engine/handoff.py`、`tests/workbench/run_engine/test_handoff.py`。
- **Parallel?**: 是——只依赖 WP09 的状态机与 WP03 的策略。
- **Notes**: 重试策略（首次立即，之后 2/4/8 秒退避，最多 3 次）与「权限不足时该步骤失败、其余只读步骤可以继续」在 WP09，本包不重写。放弃后的运行 `stop_reason` 记为 `by_user`；它还能不能「从这里继续」文档没有明写——默认按恢复表对 `stopped (by_user)` 的规则处理（可以继续，回到失败的那一步等待重试或转人工），判定标准是不出现无法继续的停下；评审若另有裁定只改这一处。被转人工的步骤若属于 L2/L3 动作，接手完成是否要再走审批文档也没有写：写进活动日志交评审，不要临场发明迁移。
- **验证**: `pytest tests/workbench/run_engine/test_handoff.py -q`；把 `takeover` 里的角色校验删掉，「不持角色者接手 → 403」的用例必须变红。

### Subtask T090 – 状态矩阵与等待期间重启

- **Purpose**: 「没有停下了却无法继续」「没有批准了却不知由谁执行」「已完成的步骤不重跑」要由表驱动的测试与真实的强制终止来证明。
- **Steps**:
  1. `tests/workbench/run_engine/test_state_matrix.py`：迁移表直接取 WP03 的 `domain/run_state.py`（不手抄一份），对每条合法迁移写一例，经本包与 WP09 的真实代码路径驱动；对每条非法迁移断言被拒（如 `waiting_approval → completed`、`replanning → running`、被拒绝后的 `stopped → running`、`handed_off → completed`）。
  2. 三条全表不变量：除 `rejected`、`canceled` 两种停止原因外，每个非终态都至少有一条合法出路；`waiting_approval` 的运行必有 `proposal_id` 与 `suspended_step`；执行被批准步骤的那一刻，执行身份必可从授权读出。
  3. 五种唤醒各一例并入同一张表；`plan.md`「输入旁路按运行状态的处理」里引起运行迁移的两格（运行中追加 → 在安全点并入、等待审批时说怎么改 → 转为改一下）经 `replan.schedule_append` 与 `wake.on_decided` 各有一例。整张处置表的逐行用例在 WP20。
  4. `tests/workbench/run_engine/test_restart_waiting.py` 用子进程与注入点（复用 `tests/workbench/conftest.py` 与 `tests/workbench/run_engine/helpers/**` 的辅助，不模拟）：(a) 进入 `waiting_approval` 之后 `SIGKILL` → 重启 → 状态、`suspended_step`、提案、`deadline_at` 原样 → 用发布者密钥批准 → 该步执行一次、运行继续到结束；(b) 恢复表四行补充各一例——截止时刻在停机期间已过（注入的时钟越过 `stop_at` 后重启 → 提案 `timed_out`、运行 `stopped (approval_timeout)`、该步未执行、可继续）；批准后执行前被中断（注入点停在「批准已提交、执行未开始」→ 重启 → 效果探测为未发生且授权未用 → 凭授权重做一次，工具只被调用一次）；重新计划中被中断（停在 `replanning` → 重启 → 标记为 `failed (interrupted)` → 从修改后的参数重新开始计划 → 回到等待）；计划预览中被重启（停在 `planning` → 重启 → 运行与计划原样保留，可以开始执行或先改计划）。
  5. 与审批相关的恢复行由本包实现（`wake.py` 里一个按恢复表分派的重启恢复函数，命名由实现者定），经 WP09 `compose.py` 的关键字注入接入——先读 `recovery.py`，确认它给效果探测（`EffectProbe`）与外部恢复钩子留了什么口子。
- **Files**: `tests/workbench/run_engine/test_state_matrix.py`、`tests/workbench/run_engine/test_restart_waiting.py`。
- **Parallel?**: (4) 的 (a) 在 T087 后即可写；其余在 T087–T089 之后。
- **Notes**: 时间一律用注入的 `Clock` 推进，不 `sleep`；无进展计时从最后一个事件起算、不因重启清零；截止时刻按原值生效（停机期间已过期的转为超时停止）。效果探测是每个不可重入步骤必须声明的能力（例如发布：提案是否已 `executed`、已发布版本是否存在）——没有声明的不可重入步骤不允许进入计划，测试里要有一例。
- **验证**: `pytest tests/workbench/run_engine/test_state_matrix.py tests/workbench/run_engine/test_restart_waiting.py -q`；把恢复规则里「效果探测为已发生 → 补记」改成「一律重做」，「批准后执行前被中断」的用例必须因工具被调用两次而变红；把重启后对已过截止时刻的处理删掉，「截止时刻在停机期间已过」的用例必须变红。

### Subtask T091 – 运行控制接口：`routes/run_control.py`

- **Purpose**: 人在任务台上点的停止、从这里继续、重试、转人工、接手、放弃，落到的就是这六个端点。
- **Steps**:
  1. `routes/run_control.py` 暴露 `router`（由 `routes/__init__.py` 自动发现，**不改 `app.py`**）：`POST /api/runs/{id}/stop`（L0）、`/resume`（L0；作者或评审者）、`/steps/{seq}/retry`（取决于该步；请求体 `{params?}`）、`/steps/{seq}/handoff`（L0）、`/takeover`（L1；持所需角色）、`/abandon`（L0；作者）。
  2. 成功统一返回 `202 {run_id, status, plan_id, thread_id}`；状态机拒绝按契约——运行不在可恢复的状态 409 `RUN_NOT_RESUMABLE`，依据已变化 409 `EVIDENCE_CHANGED`，角色不符 403，对象不存在 404。被拒的已认证请求在回滚后写审计。
  3. 等待审批时调 `/stop`：提案转为「用户停止」（经 WP15 的 `stop_waiting`）。
  4. `tests/workbench/routes/test_run_control.py` 用 TestClient：六个端点各一例正常路径；被拒绝的运行上 `/resume` → 409；`/takeover` 角色不符 → 403；`/abandon` 非作者 → 403；等待中 `/stop` 之后 `/resume` → 回到等待且新的 `stop_at` 更晚；对未失败的步骤 `/handoff` → 被拒；不带密钥 → 401 且审计行数不变。
- **Files**: `semantica/workbench/routes/run_control.py`、`tests/workbench/routes/test_run_control.py`。
- **Parallel?**: 在 T087–T089 之后。
- **Notes**: 计划类接口（`POST /api/projects/{id}/runs`、`/start`、`/edit-plan`、`/cancel`）在 WP19，不在这里。`GET /api/runs/{id}` 等读取接口在 WP11，事件流在 WP10，回放导出在 WP18。「从这里继续」只有 `/resume` 一个入口——提案接口没有继续（`contracts/openapi.yaml` 对 `{action}` 的描述里残留的 `continue` 以 `contracts/rest-api.md` 为准）。
- **验证**: `pytest tests/workbench/routes/test_run_control.py -q`；`grep -rn "resume" semantica/workbench/routes/` 的结果里不应出现第二个继续端点；把 `/resume` 对被拒绝运行的判断删掉，「被拒绝的运行返回 409」的用例必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/run_engine/test_suspension.py tests/workbench/run_engine/test_wake_events.py -q
pytest tests/workbench/run_engine/test_replan.py tests/workbench/run_engine/test_handoff.py -q
pytest tests/workbench/run_engine/test_state_matrix.py -q
pytest tests/workbench/run_engine/test_restart_waiting.py -q        # 子进程 + SIGKILL，较慢
pytest tests/workbench/routes/test_run_control.py -q
pytest tests/workbench/run_engine tests/workbench/routes/test_run_control.py -q   # 卡片规定的整组命令
pytest tests/workbench/services/test_proposal_service.py tests/workbench/services/test_approval_service.py tests/workbench/services/test_execution_service.py -q   # WP15 不受影响
```

夹具与数据：临时工作区与三个预置身份；计划用 WP09 `steps.py` 的声明方式自造一个两三步的小计划（一个 L0 步骤、一个 L2 发布步骤、一个 L1 步骤），工具用测试里的假工具并计数调用次数；注入的 `Clock` 推进截止时刻与重试退避，不 `sleep`。

既有测试不受影响：WP09 的 `test_engine_core.py`、`test_recovery_table.py`、`test_retry_policy.py`、`test_scanner.py` 在 `tests/workbench/run_engine` 里一并跑过。

## Risks & Mitigations

- **为了接钩子而改了 WP09 的文件** → 只通过 `hooks.py` 的协议与 `compose.py` 的关键字注入；确需在 `compose.py` 加一行注册时在活动日志记录理由。若开工时发现没有可用的注入点，不要改 `engine.py` 或 `recovery.py`：把缺口写进活动日志并交评审。
- **批准与执行之间被强制终止，步骤做两次或一次都没做** → 回调不在决定的事务内，恢复不依赖回调；「批准后执行前被中断」有子进程用例；效果探测为已发生就补记、不重做（R-20）。
- **两个「继续」入口互相改对方的状态** → 只有 `/resume`；评审时对 `semantica/workbench/routes/` 全量搜 `resume`。
- **审批疲劳（R-21）** → 只有 L2/L3 出卡，L3 先批计划；本包不新增任何确认。若评审认为 L3 计划批准之后其步骤不应再逐步出卡，那是规格变更，不在本包里放宽。
- **计划指纹没有专门的列** → 存在计划类提案的 `basis.plan_fingerprint`；不要为此加列或改 `001`。
- **恢复表、一次性执行授权、折叠函数三处在对抗性复核之后没有再复核**（`research.md` 如实写明）→ 实现中遇到表格没覆盖的组合（如执行身份失去角色后提案怎么走、放弃之后能否继续），写进活动日志交评审，不临场发明迁移。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/run_engine tests/workbench/routes/test_run_control.py -q` 全绿；WP15 与 WP09 的既有测试仍然通过。
- [ ] 没有修改 WP09 归属的文件（或只有活动日志里记录了理由的一行注册）。
- [ ] 「批准后执行前被中断」的变异由实现者自己跑过一次，并记入活动日志。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；归属清单之外没有改动。
- [ ] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 相对基线的差异里，WP09 归属的文件没有改动，或只有活动日志里记了理由的那一行注册。
2. 五种唤醒的事件序列与 `contracts/sse-events.md` 的典型序列逐条对得上；被暂停的步骤在等待期间没有 `step.started`。
3. 恢复表四行补充各有一例；评审者自己跑一次「一律重做」的变异。
4. 「从这里继续」只有 `/resume`；被拒绝与被取消的运行 409。
5. 执行身份：步骤行的 `executed_by` 等于授权的 `executed_as`，工具调用计数为 1。
6. 状态矩阵直接取自 `domain/run_state.py`，测试里没有手抄的第二份迁移表。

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
