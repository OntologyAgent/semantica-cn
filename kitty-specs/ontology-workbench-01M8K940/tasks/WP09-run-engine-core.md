---
work_package_id: WP09
title: 运行引擎核心：计划、游标、步骤、重试与恢复表
dependencies:
- WP02
- WP03
requirement_refs:
- FR-103
- FR-108
- FR-119
- NFR-003
- NFR-010
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T046
- T047
- T048
- T049
- T050
- T051
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/services/run_engine/
create_intent:
- semantica/workbench/services/run_engine/__init__.py
- semantica/workbench/services/run_engine/engine.py
- semantica/workbench/services/run_engine/steps.py
- semantica/workbench/services/run_engine/hooks.py
- semantica/workbench/services/run_engine/recovery.py
- semantica/workbench/services/run_engine/scanner.py
- semantica/workbench/services/run_engine/worker.py
- semantica/workbench/services/run_engine/compose.py
- semantica/workbench/repositories/plans.py
- semantica/workbench/repositories/runs.py
- tests/workbench/run_engine/__init__.py
- tests/workbench/run_engine/conftest.py
- tests/workbench/run_engine/test_engine_core.py
- tests/workbench/run_engine/test_recovery_table.py
- tests/workbench/run_engine/test_retry_policy.py
- tests/workbench/run_engine/test_scanner.py
execution_mode: code_change
owned_files:
- semantica/workbench/services/run_engine/__init__.py
- semantica/workbench/services/run_engine/engine.py
- semantica/workbench/services/run_engine/steps.py
- semantica/workbench/services/run_engine/hooks.py
- semantica/workbench/services/run_engine/recovery.py
- semantica/workbench/services/run_engine/scanner.py
- semantica/workbench/services/run_engine/worker.py
- semantica/workbench/services/run_engine/compose.py
- semantica/workbench/repositories/plans.py
- semantica/workbench/repositories/runs.py
- tests/workbench/run_engine/__init__.py
- tests/workbench/run_engine/conftest.py
- tests/workbench/run_engine/helpers/**
- tests/workbench/run_engine/test_engine_core.py
- tests/workbench/run_engine/test_recovery_table.py
- tests/workbench/run_engine/test_retry_policy.py
- tests/workbench/run_engine/test_scanner.py
priority: P1
role: implementer
tags:
- M1
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP09 – 运行引擎核心：计划、游标、步骤、重试与恢复表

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

本工作包让运行引擎**拥有运行的状态**，自身**没有界面**（不需要演示）：持久化的计划与游标、在工作线程里逐步执行、重试策略、安全点停止、无进展与截止时刻的扫描器，以及按公开的恢复表处理重启与中断（含不可重入步骤的效果探测）。它同时定下扩展协议与组装根——本包之后，审批前暂停、重新计划、转人工（WP16）、预算暂停（WP17）、运行事件（WP11）、回放场景（WP18）都只通过 `hooks.py` 的协议与 `compose.py` 接入，**不改 `engine.py`**。

完成即满足：

- 恢复表的每一行各一例：不需要提案的行用真实代码路径覆盖（原样保留、补记、重做、交人工、不可继续），需要提案的行用「假的外部恢复钩子」证明机制成立；「截止时刻在停机期间已过、批准后执行前被中断」等由 WP16 补。
- 效果探测为「已发生」时补记而不重做：执行器没有被再次调用，游标推进到下一步。
- 重试策略按 `data-model.md` 的口径成立：退避计划 `(0, 2, 4, 8)` 秒、`max_retries = 3` 不含首次执行，即至多 4 次尝试、实际等待 0、2、4 秒；用尽后运行停下并保留现场（已完成的步骤行、工具调用与工件一概不动）。
- 长时间无进展的运行被暂停（原因 `no_progress`），计时从持久化行推出、重启不清零；截止时刻的定时器在重启后重排。
- 恢复后已完成的步骤不重跑；子进程在步骤中途被 `SIGKILL` 后重启，运行被标记为 `failed(interrupted)`，续跑只重做被中断的那一步。
- 协议可接入：只在本包测试里登记的假门、假汇、假探测、假执行器，不改 `engine.py` 就能改变引擎的行为。
- `pytest tests/workbench/run_engine/test_engine_core.py tests/workbench/run_engine/test_recovery_table.py tests/workbench/run_engine/test_retry_policy.py tests/workbench/run_engine/test_scanner.py -q` 通过，WP02、WP03 的既有测试仍然通过。

对应需求：FR-103、FR-108、FR-119、NFR-003、NFR-010。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-17、Engineering Alignment 的 I-11、I-20、I-22、「运行状态机」「恢复表」「从批准到执行的授权链」「审批发生在一个步骤之前」各节；`data-model.md` 的 Entity 11（Plan、Run、RunStep、ToolCall 与不变量，尤其是重试口径）、Entity 12 的输入旁路说明、Entity 15 的事件不变量与「事务边界」一节；`contracts/sse-events.md` 的事件类型表与「需要你」取值表；`contracts/rest-api.md`（草案 5）的「运行（任务）」与 `GET /runs/{id}/plan` 样例；`research.md` 的 R11 之 X-8、D-T34、D-T35、D-T41，以及「人在环上设计的对抗性复核」的 H-02、H-15、H-16、H-17；`quickstart.md` 的 M2 第 9 步。

WP02 已交付 `db/connection.py`（`immediate()`、`write_tx()`）与仓储约定；WP03 已交付 `domain/run_state.py`（`RUN_TRANSITIONS`、`assert_transition`、`needs_you`、`resumable`、`INPUT_DISPOSITION`）、`domain/recovery.py`（`RECOVERY_ROWS`、`recovery_action`）与 `domain/models.py` 的枚举。本包只执行迁移、不另写一份状态机。

硬性约束：

- **运行的状态只由运行引擎改变**（`data-model.md` Entity 12）：每次写 `runs.status` 之前调 `domain.run_state.assert_transition`；门与执行器都不得改它。
- **游标持久化**：每一步的开始、结束都落库；序号小于游标的步骤不重跑。执行一次的动作靠数据库的唯一约束兜底（WP02 已建）。
- **每一步声明是否可重入、是否为安全点**（`steps.py`）；不可重入的步骤必须声明 `effect_probe`，否则不得进入计划。「停止」只在安全点生效，不能中途截断不可重入的步骤。
- **写事务短小**（SQLite WAL）：步骤的执行体在事务之外运行；每个线程一条连接；引擎只在自己的短事务里写状态与事件。
- **事件先落库再下发**：引擎在自己的立即事务里经 `EventSink.emit(conn, event)` 交出去，不自己编号、不自己建事件表；翻译成契约事件并下发是 WP10、WP11 的事。
- **后续工作包不改本包文件**：所有扩展经 `hooks.py` 的协议与 `compose.py`（登记表里每个组件一行）。
- 时间一律经 `Clock` 取；测试不 `sleep`。
- 开闭原则：全部是新增文件；不改 `pyproject.toml`。仓库工程规范：惰性导入、测试按模块运行、Conventional Commits、环境用 `uv`；Black 行宽 88、Google 风格 docstring。夹具与文档不使用真实企业名、真实单号（C-004）。

本工作包**不做**：审批前暂停、五种唤醒、重新计划、转人工与运行控制接口（WP16）；预算门与用量记录（WP17——本包只提供两个询问点与 `paused` 状态的落实）；创建运行与计划预览的接口（WP19）；事件到契约的翻译与 SSE（WP10、WP11）；被批准步骤的执行函数（WP15）；任何具体工具的执行体（WP08 等）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP02、WP03（须已合并），随后即可开始：

```bash
spec-kitty agent action implement WP09 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T046 – 步骤声明、计划校验、执行器协议与计划仓储

- **Purpose**: 引擎不知道任何一步「怎么做」，只知道每一步的声明与执行体的接口；声明里的 `reentrant`、`effect_probe`、`safe_point` 是恢复表的输入。
- **Steps**:
  1. `semantica/workbench/services/run_engine/__init__.py`：惰性导出 `Engine`、`build_engine`、`engine_for`。
  2. `semantica/workbench/services/run_engine/steps.py`：冻结数据类 `StepSpec`，键与 `data-model.md` Plan 的 `steps` 一致——`seq, title, tool, action_class, risk_level, requires_approval, reentrant, effect_probe, safe_point`。`safe_point` 的语义：可在这一步之前安全停止，且执行器在步骤内的检查点也可以停；`reentrant = False` 的步骤一旦开始就不被中途截断。
  3. 同文件 `validate_plan(steps, *, probes, executors)`：序号从 1 连续递增；不可重入的步骤必须声明 `effect_probe` 且名字已登记；每个 `tool` 都有已登记的执行器；违反抛 `InvalidPlan`（带步骤序号与原因）。
  4. 同文件执行器协议与结果：`StepExecutor` 是 `def __call__(self, ctx: StepContext) -> StepResult`；`StepResult(status: completed | partial | failed, conclusion, result, artifacts, error)`，`error = {code, message, retryable, fatal}`；`fatal = False` 表示这一步失败后运行继续其后步骤（权限不足的情形）；`status = partial` 时 `result` 必须带被跳过或失败的数量（`found`、`skipped` 一类），否则按失败处理。
  5. 同文件 `StepContext`：`run`、`step`；`before_model_call()`（每次模型调用之前必须调用）；`stop_requested()`（协作式停止）；`tool_started(tool_name, args, risk_level) -> ToolCallHandle`（句柄上 `completed`、`failed`、`denied` 三个收尾方法）；`emit(event_type, payload, stream_id=None)`（执行器自产的事件，如产物卡片批次）；`now()`。
  6. 同文件重试策略：`RETRY_SCHEDULE_SECONDS = (0.0, 2.0, 4.0, 8.0)` 与 `MAX_RETRIES = 3`；第 i 次重试之前等待 `RETRY_SCHEDULE_SECONDS[i - 1]` 秒（i 从 1 起），等待经 `Clock.sleep`；至多 3 次重试，即至多 4 次尝试。
  7. `semantica/workbench/repositories/plans.py`：`PlanRepository` 的 `insert`、`get`、`for_run`、`steps(run_id) -> list[StepSpec]`、`mark_approved(plan_id, proposal_id)`；写方法遵循 WP02 的 `write_tx`；`fingerprint` 由调用方算好传入（WP16、WP19）。
  8. 测试辅助与用例：`tests/workbench/run_engine/conftest.py`（临时工作区、三个预置身份、`FakeClock`、`RecordingSink`、`build_engine` 工厂）；`tests/workbench/run_engine/helpers/` 下放 `fake_clock.py`、`recording_sink.py`、`scripted_executors.py`、`plan_builders.py`；计划校验与退避计划的字面值断言分别写进 `test_engine_core.py` 与 `test_retry_policy.py`。
- **Files**: `semantica/workbench/services/run_engine/__init__.py`、`semantica/workbench/services/run_engine/steps.py`、`semantica/workbench/repositories/plans.py`、`tests/workbench/run_engine/__init__.py`、`tests/workbench/run_engine/conftest.py`、`tests/workbench/run_engine/helpers/`、`tests/workbench/run_engine/test_engine_core.py`、`tests/workbench/run_engine/test_retry_policy.py`
- **Parallel?**: 与 T047 并行。
- **Notes**: 退避计划里的 8 秒一档只在 `MAX_RETRIES` 被配置调高时才会用到，但常量要写全并有用例断言它在计划里。`RecordingSink` 除了在内存里记录事件，还要能把事件行经 WP02 的 `EventLogRepository` 写进同一条连接，用来断言「状态与事件在同一事务」。`FakeClock` 的 `sleep` 立即返回并记录被请求的秒数。
- **验证**: `pytest tests/workbench/run_engine/test_engine_core.py tests/workbench/run_engine/test_retry_policy.py -q -k "plan or schedule"` 通过；让不可重入而没有 `effect_probe` 的步骤通过校验后用例必须变红；把 `MAX_RETRIES` 改成 2 后退避序列的字面值断言必须变红。

### Subtask T047 – 扩展协议与运行仓储

- **Purpose**: 协议是后续所有工作包接入引擎的唯一入口；它要在本包里一次定清楚——方法签名与语义都写进 `hooks.py` 的文档串，后来的实现者只读这个文件。
- **Steps**:
  1. `semantica/workbench/services/run_engine/hooks.py`：只导入标准库与 `domain.models`，不做任何 I/O。四个协议与配套类型如下（签名照此，标识符不得改）：

     ```python
     class Clock(Protocol):
         def now(self) -> datetime: ...
         def sleep(self, seconds: float) -> None: ...
         def monotonic_ms(self) -> int: ...

     @dataclass(frozen=True)
     class EngineEvent:
         type: str              # contracts/sse-events.md 里的事件名
         project_id: str
         stream_id: str | None  # 运行流事件写运行标识
         payload: Mapping[str, Any]
         at: datetime

     class EventSink(Protocol):
         def emit(self, conn: sqlite3.Connection, event: EngineEvent) -> None: ...

     @dataclass(frozen=True)
     class GateDecision:
         proceed: bool = True
         status: RunStatus | None = None
         pause_reason: PauseReason | None = None
         stop_reason: StopReason | None = None
         suspended_step: int | None = None
         proposal_id: str | None = None
         approved: bool = False
         code: str = ""
         message: str = ""
         detail: Mapping[str, Any] = field(default_factory=dict)

     class StepGate(Protocol):
         def before_step(self, ctx: GateContext, step: StepSpec) -> GateDecision: ...
         def before_model_call(self, ctx: GateContext, step: StepSpec) -> GateDecision: ...
         def before_resume(self, ctx: GateContext) -> GateDecision: ...
         def pending_deadlines(self, run_id: str) -> Sequence[Deadline]: ...
         def on_deadline(self, ctx: GateContext, deadline: Deadline) -> GateDecision: ...

     class EffectProbe(Protocol):
         def probe(self, ctx: GateContext, step: StepSpec) -> EffectVerdict: ...
     ```

  2. 同文件 `GateContext`（`conn`、`run`、`now()`、`emit(type, payload, stream_id=None)`、`resume_options`、`approved`——本次执行是否以批准者身份执行、`actor_id`——发出继续请求的身份）、`Deadline(run_id, token, at)`、`EffectVerdict`（`happened`、`not_happened`、`unknown`）、`GateDefaults`（五个门方法的默认实现：全部继续、无截止时刻）与 `NullSink`。实现门时继承 `GateDefaults`，只覆盖需要的方法。
  3. 同文件给每个协议方法写 Google 风格文档串，语义如下。`GateContext.conn` 是引擎已 `BEGIN IMMEDIATE` 的连接：门在同一个事务里写自己需要的行（例如提案），但**不改 `runs.status`**；`run.suspended`、`run.paused`、`run.updated`、`run.resumed` 由引擎在落实裁决的同一事务里发出，门不要重复发。门按登记顺序求值，首个「不继续」胜出，其后的门不再求值——会写行又返回「继续」的门（如 WP28 的放权门）必须排在不写行的门之后，并对「这一步已有有效授权」幂等。`status` 为空且 `proceed` 为假表示拒绝本次请求：引擎回滚并抛 `ResumeRejected(code, message)`。`before_step` 与 `before_model_call` 的「不继续」必须带 `status`。
  4. `before_model_call`：执行器每次模型调用之前调用 `ctx.before_model_call()`；门不继续时，引擎把当前步骤记为 `stopped`（游标不动）并落实暂停，执行器收到 `StepInterrupted` 且不得吞掉它。不可重入的步骤、以及本次执行带 `approved = True` 的步骤一旦开始，引擎不再就这个询问点询问任何门——不得中途截断正在执行的已批准步骤。`before_resume` 在「从这里继续」的事务里先于恢复表求值。`pending_deadlines` 与 `on_deadline`：门为运行声明截止时刻，扫描器在启动时与每次暂停后向所有门重新收集，到点在事务里回调。`EffectProbe` 只读、无副作用，返回 `unknown` 一律交给人。`EventSink.emit` 在调用方的事务内把事件行写到同一条连接，抛错即让整个事务回滚；下发由 sink 自己在提交后做。
  5. `semantica/workbench/repositories/runs.py`：`RunRepository`（`insert`、`get`、`get_locked`、`set_status`、`set_cursor`、`pause`、`stop`、`finish`、`list_by_status`、`last_progress_at`）、`RunStepRepository`（`ensure_rows`、`start`、`finish`、`list_for_run`）、`ToolCallRepository`（`start`、`finish`）；每个改状态的方法内部都先 `assert_transition`。
  6. `tests/workbench/run_engine/test_engine_core.py` 的仓储部分：合法迁移写入成功；非法迁移（如 `replanning → running`、`waiting_approval → completed`）抛 `IllegalRunTransition` 且行未变；`list_by_status`、`last_progress_at` 的取值。
- **Files**: `semantica/workbench/services/run_engine/hooks.py`、`semantica/workbench/repositories/runs.py`、`tests/workbench/run_engine/test_engine_core.py`
- **Parallel?**: 与 T046 并行；T048 依赖二者。
- **Notes**: WP16 的审批门（`suspension.py`）、WP17 的预算门（`budget_gate.py`）、WP28 的放权门都实现 `StepGate`；WP11 的运行事件汇实现 `EventSink`；WP16 的重启恢复经 T049 的外部恢复钩子接入。这些包的实现者开工时只读 `hooks.py`——所以文档串要写到「不看 `engine.py` 也能正确实现」的程度。
- **验证**: `pytest tests/workbench/run_engine/test_engine_core.py -q -k "repository or transition"` 通过；把 `set_status` 里的 `assert_transition` 去掉后「非法迁移被拒」用例必须变红。

### Subtask T048 – 引擎主循环：逐步执行、游标、门与重试

- **Purpose**: 引擎按计划逐步执行，状态、游标与事件在同一个个短事务里落库；暂停与否只问门，怎么做只问执行器。
- **Steps**:
  1. `semantica/workbench/services/run_engine/engine.py` 的 `Engine`，公开方法：`submit(plan, run) -> RunView`（同一立即事务写 Plan 与 Run——`queued` 或 `planning`——并发 `run.started`，随后 `enqueue`）；`enqueue(run_id)`（调度到线程池，同一运行在进程内绝不并发）；`resume(run_id, *, actor_id, options=None) -> RunView`；`request_stop(run_id)`；`startup() -> RestartReport`；`shutdown()`。
  2. 一次执行从游标开始。步骤边界是一个立即事务：`get_locked(run)` → 按登记顺序问各门 `before_step` → 有「不继续」就落实（写 `status`、`suspended_step`、`pause_reason` 或 `stop_reason`、`proposal_id`，发 `run.suspended` 或 `run.paused` 与 `run.updated`）并结束本次执行 → 全部「继续」则步骤行置 `running`、`attempts = 1`、`executed_by`（发起者；裁决带 `approved` 时是裁决给出的执行身份，并把 `approved` 记在本次执行的上下文里），发 `step.started`。
  3. 步骤的执行体在事务之外运行：`executor(ctx)`。工具调用经 `ctx.tool_started` 落 `tool_calls` 行（`in_progress`）并发 `tool.called`，收尾时发 `tool.completed`。
  4. 步骤结束是一个立即事务：写终态、`duration_ms`、`attempts`、`result`、`artifacts`、`conclusion`；发 `step.finished`；完成或部分完成则游标推进到下一步。
  5. 失败与重试：`retryable` 的失败按 T046 的策略重试（每次尝试都计 `attempts`，等待经 `Clock.sleep`）；用尽则步骤 `failed`、运行 `failed`、`error` 写 `{code, message, retryable}`，现场保留。`fatal = False` 的失败：步骤 `failed`，运行继续其后步骤。每次尝试结束——无论成败——都经 sink 发一条引擎内部事实 `step.attempt_finished`（`run_id, step, attempt, duration_ms, status, error`）：它不在契约事件表里，翻译契约事件的汇（WP11）忽略它，按尝试记账的汇（WP17 的用量记录）据它落每一行。
  6. 停止：停止请求是进程内的协作信号，不持久化。执行器在检查点调 `ctx.stop_requested()`；`safe_point` 为真的步骤看到它就返回 `stopped`（「正在发送的批次发完当前这一批」），引擎把步骤记为 `stopped`、运行 `stopped(by_user)`、游标不动。`safe_point` 为假或不可重入的步骤不被中途截断：做完当前这一步，在下一步开始前停下。
  7. 结束：全部步骤完成 → `completed`；有步骤被跳过或非致命失败 → `partial`；写 `summary`（步数、跳过数、失败数、耗时——数字与步骤记录一致）与 `finished_at`，发 `run.updated` 与 `run.finished`。引擎自己发的事件限于 `run.started`、`run.resumed`、`run.updated`、`run.paused`、`run.suspended`、`run.finished`、`step.started`、`step.finished`、`tool.called`、`tool.completed`、`error`（另有第 5 步的内部事实 `step.attempt_finished`），载荷字段照 `contracts/sse-events.md`；`run.updated` 的 `needs_you` 取自 `domain.run_state.needs_you`。
  8. `tests/workbench/run_engine/test_engine_core.py` 的引擎部分：按序执行、每一步的开始与结束各落库；门在步骤之前被问到、「不继续」后没有 `step.started`；`before_model_call` 返回不继续时执行器的模型调用计数停在原地；`approved` 的步骤不被中途截断；停止的两种生效位置；重试用尽后现场保留；`fatal = False` 后运行以 `partial` 结束；同一运行 `enqueue` 两次只执行一遍。
- **Files**: `semantica/workbench/services/run_engine/engine.py`、`tests/workbench/run_engine/test_engine_core.py`、`tests/workbench/run_engine/test_retry_policy.py`
- **Parallel?**: 依赖 T046、T047；与 T050 并行起草。
- **Notes**: 「已批准的单步执行完」在这里的落点是第 6 步与 T047 的 `before_model_call` 语义：预算门（WP17）由此做到不截断正在执行的已批准步骤。`planning` 的进入与离开（计划预览、L3 计划批准）由 WP19、WP16 驱动，本包的引擎只保证 `planning → running`、`planning → stopped` 这两条迁移经 `assert_transition` 可用。
- **验证**: `pytest tests/workbench/run_engine/test_engine_core.py tests/workbench/run_engine/test_retry_policy.py -q` 通过；把步骤结束事务里的游标推进删掉后「已完成的步骤不重跑」用例必须变红；把「不可重入的步骤一旦开始不被中途截断」的判断去掉后对应用例必须变红；把重试次数上限去掉后「重试用尽后停下」用例必须变红。

### Subtask T049 – 重启处置与恢复表的执行

- **Purpose**: 进程重启或人工继续之后，每一步该补记、重做还是交给人，由 `plan.md` 的恢复表决定，不靠临场判断。
- **Steps**:
  1. `semantica/workbench/services/run_engine/recovery.py`：`RestartPass`（由 `Engine.startup()` 调用，进程内只跑一次）。对每个 `queued`、`running`、`replanning` 的运行：经 `assert_transition` 迁到 `failed`，`error = {code: interrupted, retryable: true}`；正在执行的步骤置 `failed` 并写 `result.reason = interrupted`；`in_progress` 的工具调用置 `failed`。`planning`、`waiting_approval`、`paused`、`stopped`、`failed`、`handed_off` 原样保留。发 `run.updated`。
  2. 效果探测：对每个被中断的不可重入步骤，在事务之外调用已登记的 `EffectProbe`，结论在一个短事务里落库——`happened` 则补记（步骤 `completed`，`result = {backfilled: true, effect_probe: 名字}`，游标推进到 k 加 1）；`not_happened` 则留待续跑时重做；`unknown` 则步骤保持 `failed`、`error.code = effect_unknown`，交给外部恢复钩子或留给人。
  3. 同文件 `RecoveryHook` 协议：`handle(ctx, run, facts, action) -> bool`——返回真表示已按恢复表处置（回到等待、重新开始计划、接手后从下一步继续这类需要提案的行）。`resolve(facts)` 先调 `domain.recovery.recovery_action`，再把动作依次交给钩子；没有钩子处理时，由本包执行 `keep`、`backfill`、`redo`、`continue_from_cursor`、`not_resumable`、`hand_to_human`。
  4. `Engine.resume`：一个立即事务里 `get_locked(run)` → `resumable()` 为假抛 `RunNotResumable` → 依次问各门 `before_resume` → 把恢复动作交给钩子 → 目标状态 `running`、游标不动（重做的步骤从第 1 次尝试重新计）→ 提交 → `enqueue`。
  5. `tests/workbench/run_engine/test_recovery_table.py`：恢复表每一行各一例。本包用真实路径覆盖——`planning` 与 `paused` 重启后原样保留、`paused` 续跑从游标继续；探测「已发生」→ 补记而不重做（执行器调用次数不增加）；「未发生」→ 续跑重做一次；「无法判定」→ 交给人、不自动继续；可重入 → 重做；`stopped(rejected)`、`stopped(canceled)` 不可继续。需要提案的行（回到等待、重新开始计划、接手后继续、计划批准）用假钩子证明「引擎交出动作与事实、钩子处理后引擎不再自行处置」。子进程用例：`tests/workbench/run_engine/helpers/restart_child.py` 在第 2 步执行途中对自己发 `SIGKILL`；父进程新建引擎 `startup()`，断言运行 `failed(interrupted)`、第 1 步仍是 `completed`；`resume()` 后第 1 步不重跑、第 2 步重做。
- **Files**: `semantica/workbench/services/run_engine/recovery.py`、`tests/workbench/run_engine/test_recovery_table.py`、`tests/workbench/run_engine/helpers/`
- **Parallel?**: 依赖 T046、T047、T048。
- **Notes**: 行的归属写在这里，评审时逐行核对：WP09 执行第 3、4、5、7、10 行与第 6 行的探测分支；第 1、2、8、9、11 行由 WP16 以 `RecoveryHook` 实现（「截止时刻在停机期间已过」「批准后执行前被中断」「重新计划中被中断」「计划预览中被重启」四个补充场景也在 WP16）。本包没有提案仓储，所以提案状态作为 `RecoveryFacts` 的一列由钩子一侧补齐。
- **验证**: `pytest tests/workbench/run_engine/test_recovery_table.py -q` 通过；把探测为「已发生」时的动作改成重做后「补记而不重做」用例必须变红；把重启处置里对 `running` 的标记去掉后子进程用例必须变红；去掉续跑时的游标检查后「第 1 步不重跑」用例必须变红。

### Subtask T050 – 扫描器与线程池

- **Purpose**: 定时器不能只在内存里：重启后截止时刻与无进展计时都要按持久化的事实重排。
- **Steps**:
  1. `semantica/workbench/services/run_engine/worker.py`：`WorkerPool`——守护线程池；`submit(run_id, fn)`；进程内守卫保证同一运行不并发；每个任务自己从连接工厂取连接；`shutdown()` 丢弃尚未开始的排队任务并等待在跑的任务结束。
  2. `semantica/workbench/services/run_engine/scanner.py`：`Scanner.tick(now)` 做两件事。无进展：对每个 `running` 的运行取 `RunRepository.last_progress_at(run_id)`——取 `runs.started_at`、`run_steps` 的 `started_at` 与 `finished_at`、`tool_calls.created_at` 中的最大值，从持久化行推出，所以重启不清零；超过阈值就在一个立即事务里迁到 `paused(no_progress)` 并发 `run.paused` 与 `run.updated`。截止时刻：向各门收集 `pending_deadlines`（启动时与每次暂停后各一次），到点在事务里回调 `on_deadline` 并落实裁决。
  3. 生产环境由一条守护线程按固定间隔调用 `tick(clock.now())`；测试直接调 `tick` 配假时钟。
  4. 阈值与间隔是 `build_engine` 的关键字；默认值由实现者实测后定并写进活动日志——无进展阈值要长于最慢的单步（5 万实体生成的端到端 p95 是 60 秒）并留余量，扫描间隔要让截止时刻在 1 秒内被处理（NFR-010）。
  5. `tests/workbench/run_engine/test_scanner.py`：推进假时钟越过阈值后运行 `paused(no_progress)`；步骤开始或工具调用会刷新计时；新建引擎（模拟重启）后计时不从零开始；`paused`、`stopped` 的运行不被扫描；假门声明的截止时刻在重启后仍会触发，且触发时门拿到的是事务内的 `GateContext`。
- **Files**: `semantica/workbench/services/run_engine/scanner.py`、`semantica/workbench/services/run_engine/worker.py`、`tests/workbench/run_engine/test_scanner.py`
- **Parallel?**: 依赖 T047、T048 的接口；可与 T049 并行。
- **Notes**: 「超时」与「截止时刻」是同一个定时器的两面：截止时刻由门声明，到点即超时，超时后的迁移由门的裁决决定（审批超时转 `stopped(approval_timeout)` 是 WP16 的门）。扫描器自己不发起任何状态迁移，只触发裁决。
- **验证**: `pytest tests/workbench/run_engine/test_scanner.py -q` 通过；把 `last_progress_at` 改成进程内的内存值后「重启后无进展计时不清零」用例必须变红；去掉启动时对截止时刻的重新收集后「定时器重启后重排」用例必须变红。

### Subtask T051 – 组装根：关键字注入与登记表

- **Purpose**: 后续工作包不改 `engine.py` 就能接入：测试与场景脚本用关键字注入，生产装配走登记表。
- **Steps**:
  1. `semantica/workbench/services/run_engine/compose.py`：`EngineParts`（`connections`、`artifacts`、`clock`、`settings`，以及 `service(key, factory)`——按键取或建的服务定位器，供门与路由共用同一个服务实例）。
  2. 同文件 `build_engine(*, connections, artifacts, sinks=(), gates=(), probes={}, executors={}, recovery_hooks=(), clock=None, max_workers=1, scanner_interval=None, no_progress_after=None) -> Engine`——纯函数，全部可选组件以关键字注入；WP18 的场景脚本与本包的测试都走它。
  3. 同文件登记表 `COMPONENTS`：每个组件一行 `Entry(key, "模块路径:类名", order=…)`，按 `order` 升序求值；`engine_for(app)` 在首次调用时惰性导入登记的组件、组装引擎并缓存在 `app.state.run_engine`（进程内一个实例），同时执行一次 `startup()` 并把 `shutdown()` 挂到应用的关闭事件上；登记的模块不存在就跳过并记一条日志（M1 时 WP16、WP17 还没交付）。
  4. 登记表里以注释预留两行，由拥有它们的包解开或改名：`budget`（`semantica.workbench.services.run_engine.budget_gate:BudgetGate`，`order = 10`）与 `approval`（`semantica.workbench.services.run_engine.suspension:ApprovalGate`，`order = 20`）——预算门先于审批门，预算用满时不新建一张批了也执行不了的审批卡；WP28 的放权门登记为 `order = 15`。改动登记行的包在活动日志记录理由。
  5. 测试（写在 `test_engine_core.py` 末尾的「组装」一组里）：只在测试里登记的假门、假汇、假探测与假执行器改变了引擎的行为（暂停、事件、补记各一例）；`engine_for(app)` 对同一应用返回同一实例；登记表里不存在的模块被跳过而不报错；关闭应用后线程池与扫描线程不再存活（断言 `threading.enumerate()`）。
  6. 既有测试不受影响：`pytest tests/workbench/domain -q`（WP03）、`pytest tests/workbench/guard -q`、`pytest tests/workbench/test_restart.py -q`（WP02）。
- **Files**: `semantica/workbench/services/run_engine/compose.py`、`tests/workbench/run_engine/test_engine_core.py`
- **Parallel?**: 依赖 T046 至 T050。
- **Notes**: WP11、WP16、WP19 的路由经 `compose.engine_for(request.app)` 取引擎。`startup()` 幂等：同一进程里重复调用不重复标记。若应用的关闭事件在某些测试客户端下不触发，改用进程退出钩子兜底，判定标准是第 5 步的线程断言。
- **验证**: `pytest tests/workbench/run_engine -q` 通过；把 `build_engine` 改成忽略 `gates` 参数后「假门接入」用例必须变红；把 `engine_for` 改成每次新建实例后「同一应用同一引擎」用例必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/run_engine/test_engine_core.py tests/workbench/run_engine/test_recovery_table.py tests/workbench/run_engine/test_retry_policy.py tests/workbench/run_engine/test_scanner.py -q
pytest tests/workbench/domain -q
pytest tests/workbench/guard -q
pytest tests/workbench/test_restart.py -q
```

夹具与数据：全部是 `tmp_path` 下的临时工作区与三个预置身份；计划用 `plan_builders.make_plan(...)` 自造（两三步的小计划，工具名对应假执行器）；时间一律经 `FakeClock` 推进，不 `sleep`；子进程用例的子脚本只导入工作台的公开入口。不含真实企业名、真实单号。

既有测试不受影响：WP02 的重启测试、WP03 的领域测试与两道守卫必须仍然通过；`semantica/workbench/services/run_engine/` 下没有对 `semantica.*` 内部模块的导入。`quickstart.md` M2 第 9 步（事件流中途重启后等待审批的运行原样保留）要等 WP10、WP16 交付后才能手动验证，本包阶段以 `test_recovery_table.py` 的子进程用例代替。

## Risks & Mitigations

- **后续包为了接钩子而改了本包文件** → 协议与登记表已经给出全部接入点；若开工时发现没有可用的注入点，不要改 `engine.py` 或 `recovery.py`，把缺口写进活动日志并交评审。
- **幂等重入：恢复或重试时把已完成的步骤又执行一遍** → 游标持久化、每一步声明可否重入、执行一次的动作靠唯一约束；子进程用例覆盖三种被中断的状态。
- **被中断的不可重入步骤被直接重做，而效果其实已经发生** → 先探测再决定；没有声明探测的步骤进不了计划；探测不出来就交给人。
- **长步骤没有停止点，用户点了停止却停不下来** → 停止至少在步骤边界生效；执行器在检查点调 `stop_requested()` 的要求写进 `StepContext` 的文档串，WP19 的编排器据此实现。
- **定时器在重启后丢失或重复触发** → 无进展计时从持久化行推出；截止时刻在启动时与每次暂停后重新收集；两者都有「新建引擎后仍然成立」的用例。
- **扫描阈值定得不合适**（太短会把正常的长步骤判成无进展）→ 阈值是 `build_engine` 的关键字，默认值按最慢单步的实测余量定并记入活动日志。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/run_engine/test_engine_core.py tests/workbench/run_engine/test_recovery_table.py tests/workbench/run_engine/test_retry_policy.py tests/workbench/run_engine/test_scanner.py -q` 全绿。
- [ ] `pytest tests/workbench/domain tests/workbench/guard tests/workbench/test_restart.py -q` 仍然通过；归属清单之外没有被改动的文件。
- [ ] `hooks.py` 的四个协议、`GateDecision`、`GateContext` 的方法签名与文档串齐备；`compose.py` 的登记表预留了预算门与审批门两行。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号。
- [ ] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 先自己跑一遍变异验证：删掉游标推进、去掉不可重入步骤的「不截断」判断、把补记改成重做、把无进展计时改成内存值——每一个都必须让对应用例变红。
2. 通读 `hooks.py` 的文档串：一个没读过 `engine.py` 的人能不能据此正确实现一个门、一个汇、一个探测。
3. 引擎里每一处写 `runs.status` 的地方是否都先调了 `assert_transition`；门与执行器有没有任何改状态的路径。
4. 恢复表的十一行逐行核对归属，WP09 执行的每一行都有真实路径的用例。
5. `git diff 5795ba505800a65343704a1c8daeb8a7125a7f03 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'` 相对 WP03 完成时没有新增改动。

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
