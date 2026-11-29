---
work_package_id: WP17
title: 用量、预算与成本核心
dependencies:
- WP11
- WP16
requirement_refs:
- FR-109
- NFR-003
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T092
- T093
- T094
- T095
- T096
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/usage.py
create_intent:
- semantica/workbench/usage.py
- semantica/workbench/services/usage.py
- semantica/workbench/services/budget.py
- semantica/workbench/services/run_engine/budget_gate.py
- semantica/workbench/repositories/usage.py
- semantica/workbench/repositories/budgets.py
- semantica/workbench/routes/usage.py
- tests/workbench/services/test_usage_service.py
- tests/workbench/services/test_budget_service.py
- tests/workbench/run_engine/test_budget_pause.py
- tests/workbench/routes/test_usage.py
execution_mode: code_change
owned_files:
- semantica/workbench/usage.py
- semantica/workbench/services/usage.py
- semantica/workbench/services/budget.py
- semantica/workbench/services/run_engine/budget_gate.py
- semantica/workbench/repositories/usage.py
- semantica/workbench/repositories/budgets.py
- semantica/workbench/routes/usage.py
- tests/workbench/services/test_usage_service.py
- tests/workbench/services/test_budget_service.py
- tests/workbench/run_engine/test_budget_pause.py
- tests/workbench/routes/test_usage.py
priority: P1
role: implementer
tags:
- M2
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP17 – 用量、预算与成本核心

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

本工作包让「花了多少、还能不能花」成为运行记录里的事实，自身**没有界面**（不需要演示）：每次尝试记录用量与费用（步数、耗时、token、费用），预算检查接入运行引擎——用满或未知时在下一次模型调用或下一步之前暂停，已批准的单步执行完；成本条的数据来自运行记录。预算条与提额界面在 WP28。

完成即满足：

- 费用只取提供商返回的用量：有用量才按配置单价折算；缺失时记录标缺失、汇总里 token 与费用为空且 `missing_usage` 为真——不把缺失当成 0，也不估算。
- 任何一次调用的用量缺失时预算状态为「未知」而不是 0；运行在下一次模型调用或下一步之前暂停（`paused`，原因 `budget_unknown`），由人决定是否按已知部分继续，并写审计。
- 预算用满时在下一步开始前暂停（原因 `budget_exhausted`），已批准的单步执行完——正在执行的已批准步骤不被中途截断。
- 工作区总上限不可被项目预算超过；一步内多次模型调用不能绕过预算（每次调用之前都检查）。
- 成本条数据（`GET /api/runs/{id}/usage`）与用量记录逐值一致；预算暂停的最小实现成立——它是回放夹具「预算用完」一类的前提（R-23）。
- `pytest tests/workbench/services/test_usage_service.py tests/workbench/services/test_budget_service.py tests/workbench/run_engine/test_budget_pause.py tests/workbench/routes/test_usage.py -q` 通过，WP09 与 WP16 的运行引擎测试仍然通过。

对应需求：FR-109、NFR-003。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-20（D-14）、Engineering Alignment 的 I-17、I-23、Test Strategy 的「逐步放权与预算」与「失败、无进展与预算」两行、Risks 的 R-22、R-23、Project Structure 的「工作区布局与配置」；`data-model.md` 的 Entity 19（Usage 与 Budget 的字段和不变量）、Entity 12 的三条预算不变量、Entity 11 的 `RunStep.attempts`；`contracts/sse-events.md` 的 `usage.updated` 与 `run.paused`；`contracts/openapi.yaml` 的 `Usage` 与 `/projects/{project_id}/budget`；`research.md` 的 D-T42 与「人在环上设计的对抗性复核」的 H-10；`tasks/WP09-run-engine-core.md` 的 `hooks.py` 与 `compose.py` 两节（`StepGate` 协议、登记表）、`tasks/WP11-artifact-cards-and-trace.md` 里产生 `usage.updated` 的一段、`tasks/WP19-planner-and-orchestrator.md` 的 `LlmClient` 与 `before_model_call` 注入点。

WP09 已交付 `services/run_engine/hooks.py`（`StepGate`、`GateDecision`、`GateContext`、`GateDefaults`、`EventSink`）与 `compose.py`（登记表里以注释预留了 `budget` 一行，`order = 10`，先于审批门）；WP16 已交付审批门与「从这里继续」；WP02 已建好 `usage`、`budgets` 两张表；WP01 的 `Settings` 已读取 `budget_cap`（环境变量可覆盖 `workspace.yaml`）；WP11 的 `services/run_events.py` 在 M1 阶段自己产生 `usage.updated`（没有模型调用，token 与费用为空）。

硬性约束：

- **费用只取提供商返回的用量记录**：每次重试各记一行；非模型步骤也记一行（token 与费用为空），成本条的步数与耗时由此汇总。成本条显示的是实测，计划预览里的才是估计（R-22）。
- **缺失即「未知」，不把缺失当零**（I-23）：预算状态只有三值——已知、用满、未知。
- **用满或未知时在安全点暂停**：下一步开始之前、以及每次模型调用之前；**不得中途截断正在执行的已批准步骤**。
- **本期已用金额由用量记录求和**（派生，不存储）；工作区总上限是 `budget_cap`，项目预算不得超过它。
- **预算门只返回裁决**，不改运行状态（WP09 的协议：运行的状态只由引擎改变）；它登记在审批门之前。
- **预算的读写接口**（`GET`/`PUT` `/projects/{id}/budget`）与预算条、提额界面在 WP28；本包把服务做完整。
- 不改 WP09、WP16 拥有的文件——登记表的一行按 WP09 的约定解开并在活动日志记录理由；其余需要的改动都按「允许清单外的小改动」逐条写明。
- 模型不参与预算判定；测试里的模型调用全部是假实现（返回固定用量或不返回用量的假提供商），不访问网络。开闭原则、仓库工程规范（惰性导入、测试按模块运行、Conventional Commits、环境用 `uv`、Black 行宽 88）照旧；夹具与文档不使用真实企业名、真实单号（C-004）。

本工作包**不做**：预算条、提额与权限清单的界面和接口（WP28）；逐步放权（WP28）；模型调用的封装与结构化输出（WP19 的 `kernel/llm.py`）；运行结束小结（WP30，它只读本包的接口）；成本条的渲染（WP11 的 `CostStrip`）；预算之外的任何暂停原因。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP16（须已合并），随后即可开始：

```bash
spec-kitty agent action implement WP17 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T092 – 用量与费用的数据模型、单价折算与用量仓储

- **Purpose**: 「钱花在哪」只能来自提供商返回的用量；折算规则与求和口径要只有一份，并且是纯函数。
- **Steps**:
  1. `semantica/workbench/usage.py`（包顶层；只依赖标准库，不导入仓储、引擎与网页框架）：`ModelUsage(prompt_tokens, completion_tokens)`——提供商返回的用量，任一为空表示没有返回；`Price(provider, model, currency, input_per_million, output_per_million)`；`PricingTable.for_call(provider, model) -> Price | None`；`cost_of(usage, price) -> Decimal | None`——用量或单价缺失一律返回空，**不估算**；`is_missing(usage) -> bool`。金额一律用 `decimal.Decimal`，不用浮点。
  2. 同文件 `load_pricing(text) -> PricingTable`：解析 `workspace.yaml` 的 `pricing` 段（提供商、模型、币种、每百万 token 的输入与输出单价，单价写成十进制字符串）；未知键报错；没有配置就是空表。
  3. 同文件 `UsageSummary` 与 `summarize(rows, *, steps_done, steps_skipped, currency) -> UsageSummary`，字段与 `contracts/openapi.yaml` 的 `Usage` 及 `usage.updated` 事件一致：`duration_ms` 是全部尝试行的耗时之和；`prompt_tokens` 与 `completion_tokens` 在有模型调用且用量齐全时是求和，否则为空；`cost` 在每个模型调用都有用量与单价时是求和，否则为空；`missing_usage` 任一行为真即真。
  4. `semantica/workbench/repositories/usage.py`：`UsageRepository` 遵循 WP02 的仓储约定——`insert(row)`（主键 `(run_id, step_seq, attempt)`，重复抛错）、`add_tokens(run_id, step_seq, attempt, usage, cost, missing)`（同一次尝试里的多次模型调用累加到同一行；任一次缺失则 `missing_usage` 置真且 token 保持为空）、`set_duration(run_id, step_seq, attempt, duration_ms)`、`for_run(run_id)`、`for_project_period(project_id, period)`（经 `runs.project_id` 关联）、`for_workspace_period(period)`。
  5. `tests/workbench/services/test_usage_service.py` 的模型与仓储部分：有用量有单价时费用等于按单价手算的值；用量缺失时 token 与费用为空、`missing_usage` 为真；未配单价时费用为空；非模型步骤的一行 token 与费用为空而 `missing_usage` 为假；同一次尝试的两次模型调用累加；同一主键的第二次 `insert` 被拒；`0.1` 加 `0.2` 精确等于 `0.3`；跨项目的期间查询不串。
- **Files**: `semantica/workbench/usage.py`、`semantica/workbench/repositories/usage.py`、`tests/workbench/services/test_usage_service.py`
  - 允许清单外的小改动（仅当需要）：`semantica/workbench/settings.py` 的 `workspace.yaml` 模式里登记 `pricing` 与币种两个键（不超过 10 行）。理由：单价与币种的配置位置文档没有规定，而 `settings.py` 对未知键报错。
- **Parallel?**: 是——T093 至 T095 都依赖它，需最先完成。
- **Notes**: 单价的数值文档没有给（开放问题 Q-06：按配置单价折算并标注），测试里用虚构的单价；「标注」落在成本条的说明文字与 `BudgetView` 的币种上，不在用量行里另存折算依据（`data-model.md` 的 Usage 没有这一列）。
- **验证**: `pytest tests/workbench/services/test_usage_service.py -q -k "model or repository"` 通过；把 `cost_of` 在用量缺失时的返回改成 0 后「缺失不估算」用例必须变红；把金额改成浮点后十进制精度用例必须变红。

### Subtask T093 – 用量服务：每次尝试一行、成本条汇总与 `usage.updated`

- **Purpose**: 谁在什么时候写用量行、成本条的数字从哪里加出来，只在这里定义；运行结束小结（WP30）与成本条（WP11）都读它。
- **Steps**:
  1. `semantica/workbench/services/usage.py` 的 `UsageService.record_model_call(*, run_id, step_seq, usage, provider, model, at=None) -> UsageRow`：在一个立即事务里读 `run_steps.attempts` 得到当前尝试号（步骤行由 WP09 的引擎维护），费用由 `cost_of` 折算，经 `add_tokens` 落到该尝试行；`usage` 为空就是缺失。
  2. 同类 `finish_attempt(*, run_id, step_seq, attempt, duration_ms, at=None) -> UsageRow`：写入或补齐该尝试行的耗时——非模型步骤也走这里，token 与费用为空。
  3. 同类 `run_summary(conn, run_id) -> UsageSummary`：在调用方的连接上汇总（`steps_done` 是状态为 `completed` 或 `partial` 的步骤数，`steps_skipped` 是 `skipped` 的步骤数）。它是成本条数据与 `usage.updated` 载荷的**唯一来源**。
  4. 同文件 `UsageSink`（实现 WP09 的 `EventSink`）：在引擎的事务里消费两条引擎事件——`step.attempt_finished`（WP09 的内部事实）→ `finish_attempt` 落这一行；`step.finished` → 经 WP10 的 `eventbus.publish(conn, …)` 在同一事务里发 `usage.updated`，载荷取自 `run_summary`。没有模型调用的运行 token 与费用为空、`missing_usage` 为假（没有调用，不是缺失）。
  5. 同文件 `meter(call, ctx, *, provider, model)`：给模型调用处用的助手——先 `ctx.before_model_call()`（预算门在这里裁决），再执行 `call()`，最后 `record_model_call`。WP19 的编排器在每次模型调用处用它，或者自己做这三步。
  6. 接线：`UsageSink` 登记进 WP09 `compose.py` 登记表的 `sinks`（本包的一行）。WP11 的 `services/run_events.py` 在 M1 自己产生 `usage.updated`——本包交付后改由 `UsageSink` 供数：删掉那一段，或把它改成调用 `run_summary`，由实现者读 WP11 的实际代码后二选一。
  7. `tests/workbench/services/test_usage_service.py` 的服务部分（经 WP09 的 `build_engine` 跑真实引擎，执行器是假的）：重试三次后该步骤恰有 4 行用量、`attempts` 一致；一步内两次模型调用累加到同一行；`usage.updated` 的载荷与 `run_summary` 逐值相同；没有模型调用的运行 token 与费用为空、`missing_usage` 为假；用量行与 `step.attempt_finished` 在同一事务（回滚即不存在）。
- **Files**: `semantica/workbench/services/usage.py`、`tests/workbench/services/test_usage_service.py`
  - 允许清单外的小改动（本包已声明依赖 WP11）：`semantica/workbench/services/run_events.py` 里产生 `usage.updated` 的那一段改为由本包供数。理由：成本条与用量记录必须一致（I-17），载荷只能有一个来源。
- **Parallel?**: 依赖 T092；与 T094 并行。
- **Notes**: WP30 的运行小结按运行起止取耗时，成本条按尝试行之和（`data-model.md` Entity 19）——有重试时二者不相等，各自照自己的定义，不要互相改成一样。
- **验证**: `pytest tests/workbench/services/test_usage_service.py -q -k "service or summary"` 通过；把 `UsageSink` 对 `step.attempt_finished` 的处理去掉后「重试三次恰有 4 行」用例必须变红；把 `usage.updated` 的载荷改成现场另算后「与 `run_summary` 逐值相同」用例必须变红。

### Subtask T094 – 预算服务：工作区总上限、项目本期预算与预算状态

- **Purpose**: 「还能不能花」是一个三值判断；本期用量是求和出来的事实，不是另存的数字。
- **Steps**:
  1. `semantica/workbench/repositories/budgets.py`：`BudgetRepository` 的 `get(project_id, period)`、`upsert(project_id, period, limit_amount, currency, updated_by, updated_at)`、`list_periods(project_id)`；遵循 WP02 的仓储约定。
  2. `semantica/workbench/services/budget.py`：`BudgetStatus`（`known`、`exhausted`、`unknown`）与 `BudgetView`（`period`、`limit_amount`、`used_amount`、`currency`、`missing_usage`、`status`、`workspace_limit`、`workspace_used`）。
  3. 同文件 `BudgetService.view(project_id, *, at=None) -> BudgetView`：本期是 UTC 的 `YYYY-MM`；已用金额由用量记录求和（派生，不存储）。状态判定依次是——任一用量行 `missing_usage` 为真 → `unknown`；有上限生效而某个模型调用因没有配单价算不出费用 → `unknown`；项目本期上限或工作区总上限（`Settings.budget_cap`）任一被达到 → `exhausted`；否则 `known`。
  4. 同类 `set_limit(*, project_id, limit_amount, actor_id, at=None) -> BudgetView`：一个立即事务——`limit_amount` 为空表示不设预算；不得为负；不得超过 `budget_cap`，否则抛 `BudgetExceedsCap`（接口层映射为 400）——**工作区总上限不可被项目预算超过**；写 `budgets` 行；同一事务写审计 `budget.updated`（前后上限与原因）。提额的接口在 WP28，它只调用这个方法。
  5. 币种：项目预算的币种取工作区配置；`budget_cap` 与币种的具体键名以 WP01 的 `Settings` 为准，本包不另造配置来源。
  6. `tests/workbench/services/test_budget_service.py`：没有上限时 `known`；用满时 `exhausted`；用量缺失时 `unknown` 且已用金额不把缺失当 0；未配单价而有上限时 `unknown`；`set_limit` 超过 `budget_cap` 被拒且不留下行；提额成功后同一条事务里有 `budget.updated`；本期用量只计本期；另一个项目用满工作区总上限时本项目也是 `exhausted`；没有模型调用的项目已用为 0、状态 `known`。
- **Files**: `semantica/workbench/services/budget.py`、`semantica/workbench/repositories/budgets.py`、`tests/workbench/services/test_budget_service.py`
- **Parallel?**: 依赖 T092；与 T093 并行。
- **Notes**: 「未配单价算不出费用 → 未知」是本包对文档的补充（文档只规定了用量缺失的情形）；判定标准是无法判断是否用满时默认不动作。跨期结转文档没有定义：默认不结转，每期要重新设；若评审确认应结转，只改 `BudgetRepository` 取上限的一处。
- **验证**: `pytest tests/workbench/services/test_budget_service.py -q` 通过；把状态判定里缺失的分支去掉后「缺失时 `unknown` 而不是 0」用例必须变红；把 `set_limit` 对 `budget_cap` 的守卫去掉后「不超过工作区总上限」用例必须变红。

### Subtask T095 – 预算门：把预算检查接入运行引擎

- **Purpose**: 用满或未知时在下一次模型调用或下一步之前暂停，已批准的单步执行完——全部经 WP09 的 `StepGate` 协议实现，不改引擎。
- **Steps**:
  1. `semantica/workbench/services/run_engine/budget_gate.py` 的 `BudgetGate(hooks.GateDefaults)`：`before_step` 与 `before_model_call` 都走 `_decide`——取 `budgets.status(project_id, at=ctx.now())`；`known` 返回继续；`exhausted` 返回 `GateDecision(proceed=False, status=paused, pause_reason=budget_exhausted, suspended_step=step.seq, detail=…)`；`unknown` 同理，`pause_reason=budget_unknown`。门只返回裁决，运行状态由引擎落实并发 `run.paused`。
  2. `before_model_call`：`ctx.approved` 为真或步骤不可重入时直接继续（引擎本来也不再询问，门自己也守这一条）——不得中途截断正在执行的已批准步骤。
  3. `before_resume`：运行因 `budget_unknown` 暂停时，人的「继续」就是「按已知部分继续」——记下这次承认（进程内，按运行计），并在同一事务里写审计 `run.resume`（`detail` 写 `pause_reason` 与 `accepted_known_part: true`），返回继续；因 `budget_exhausted` 暂停且现在仍然用满，返回 `GateDecision(proceed=False, code="BUDGET_EXHAUSTED", message="预算已用满：请先提额或缩小范围")`（引擎回滚并抛 `ResumeRejected`，接口映射为 409）；已经提额则继续。
  4. 被承认的运行：`budget_unknown` 在承认之后按已知处理，直到运行结束或被停止；其间新出现的用量缺失不再反复暂停——人已经为这次运行做过决定。这是本包对「由人决定是否按已知部分继续」的读法，评审时确认。
  5. 登记表：解开 WP09 `compose.py` 登记表里的 `budget` 一行（`order = 10`，先于审批门与放权门）；类名或构造签名与预留的不一致时改那一行，并在活动日志记录理由。
  6. `tests/workbench/run_engine/test_budget_pause.py`（复用 WP09 的 `conftest.py` 与 `helpers/`，只读不改；执行器是会记录模型调用的假执行器，假提供商返回固定用量或什么都不返回）：(a) 预算用满 → 下一步开始前 `paused(budget_exhausted)`，其后没有任何 `step.started`；(b) 已批准的单步执行完——步骤内第一次模型调用使用满，第二次调用之前的检查不再打断，该步骤完成，运行在下一步之前暂停；(c) 用量缺失 → `paused(budget_unknown)`；(d) 一步内三次模型调用：第一次调用使用满后，第二次检查即暂停，执行器的模型调用计数停在 1；(e) 未知预算下「继续」即按已知部分继续并写审计；用满未提额时「继续」被拒；提额后继续；(f) 另一个项目用满工作区总上限时本项目的运行也暂停；(g) 没有模型调用的运行永不因预算暂停。
  7. 回放前提（R-23）：把「预算用完」的驱动写成可导入的函数 `drive_budget_exhausted(...)`（把项目本期预算设得很小，加上述假执行器），供 WP18 的场景脚本复用；不往 WP09 的 `helpers/` 或 `conftest.py` 里加文件。
- **Files**: `semantica/workbench/services/run_engine/budget_gate.py`、`tests/workbench/run_engine/test_budget_pause.py`
  - 允许清单外的小改动：`semantica/workbench/services/run_engine/compose.py`（WP09）登记表里解开 `budget` 一行。理由：这是 WP09 为本包预留的接入点。
- **Parallel?**: 依赖 T092 至 T094。
- **Notes**: 「从这里继续」的接口（`POST /runs/{id}/resume`）在 WP16，本包不需要改它：对未知预算的运行，继续本身就是承认；对用满的运行，门在继续时拒绝并给出路。若 WP16 的接口需要对拒绔回传 `code` 与 `message`，核对它是否已把 `ResumeRejected` 映射成带错误码的 409。
- **验证**: `pytest tests/workbench/run_engine/test_budget_pause.py -q` 通过；把 `before_model_call` 改成直接继续后「一步内多次模型调用不能绕过预算」用例必须变红；把 `ctx.approved` 的判断去掉后「已批准的单步执行完」用例必须变红；把状态判定里的 `unknown` 分支去掉后「用量缺失即暂停」用例必须变红。

### Subtask T096 – 成本条接口、与后续包的衔接及既有测试

- **Purpose**: 成本条的数据只有一个出口；它必须与用量记录逐值一致，并且把 WP28、WP30 要调用的形状定下来。
- **Steps**:
  1. `semantica/workbench/routes/usage.py`：`router` 暴露 `GET /api/runs/{run_id}/usage`，经 `current_identity`，L0；运行不存在返回 404；响应与 `contracts/openapi.yaml` 的 `Usage` 一致，数据取 `UsageService.run_summary`。路径参数名用 `run_id`。
  2. `tests/workbench/routes/test_usage.py`：200 的字段齐全；用量缺失时 `prompt_tokens`、`completion_tokens`、`cost` 为 `null` 而 `missing_usage` 为 `true`（不是 0）；未带密钥 401；不存在 404；响应与 `run_summary` 逐值相同（成本条与用量记录一致，I-17）。
  3. 写给 WP28 的衔接说明（放在 `routes/usage.py` 的模块文档串里）：`routes/governance.py` 的 `GET`/`PUT` `/projects/{project_id}/budget` 只调用 `BudgetService.view` 与 `set_limit`，响应字段 `period`、`limit_amount`、`used_amount`、`currency`、`missing_usage` 照 `contracts/openapi.yaml`，`BudgetExceedsCap` 映射为 400。
  4. 既有测试不受影响：`pytest tests/workbench/run_engine -q`（WP09、WP16 与本包的用例一并跑）；`pytest tests/workbench/services/test_run_events.py tests/workbench/routes/test_runs.py -q`（WP11）；`pytest tests/workbench/guard -q`。
- **Files**: `semantica/workbench/routes/usage.py`、`tests/workbench/routes/test_usage.py`
- **Parallel?**: 依赖 T093。
- **Notes**: `quickstart.md` M3 第 4、5b 步（预算调小后暂停、用量缺失显示缺失）的界面部分在 WP28、WP30；本包阶段以 `test_budget_pause.py` 与 `test_usage.py` 代替，并在活动日志写明。
- **验证**: `pytest tests/workbench/routes/test_usage.py -q` 通过；把接口改成现场另算后「与 `run_summary` 逐值相同」用例必须变红；把缺失时的 `null` 改成 0 后「缺失不是 0」用例必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/services/test_usage_service.py tests/workbench/services/test_budget_service.py tests/workbench/run_engine/test_budget_pause.py tests/workbench/routes/test_usage.py -q
pytest tests/workbench/run_engine -q
pytest tests/workbench/services/test_run_events.py tests/workbench/routes/test_runs.py -q
pytest tests/workbench/guard -q
```

夹具与数据：全部是 `tmp_path` 下的临时工作区与三个预置身份；单价用虚构的数字与虚构的提供商、模型名；模型调用是假实现，不访问网络；时间经 WP09 的 `FakeClock` 推进，不 `sleep`。不含真实企业名、真实单号。

既有测试不受影响：WP09 与 WP16 的运行引擎用例、WP11 的运行事件用例与两道守卫必须仍然通过——`usage.py`、`services/`、`repositories/`、`routes/usage.py` 与 `budget_gate.py` 不导入任何 `semantica.*` 内部模块。

## Risks & Mitigations

- **提供商不返回用量，或缺失被求和成零**（H-10）→ 记缺失、三值状态、暂停交给人；汇总里缺失时 token 与费用为空而不是 0；不估算；每一条都有用例。
- **WP19 的 `LlmClient` 可能不把提供商返回的用量带出来**（它的提示文件没有规定）→ 开工先读 `kernel/llm.py`：不暴露用量时每次调用都按缺失记录（每次模型调用后都会暂停）；需要的最小改动是让 `kernel/llm.py` 把用量带出来，属 WP19 的文件，按「允许清单外的小改动」处理并记录理由。判定标准：假提供商返回用量时费用可复算。
- **一步内多次模型调用绕过预算**（H-10）→ 每次调用之前都经 `ctx.before_model_call()`；`meter` 把「检查 → 调用 → 记账」三步绑在一起。
- **中途截断正在执行的已批准步骤** → 引擎对已批准与不可重入的步骤不再询问，门自己也守这一条；两道防线各有用例。
- **对「未知」的承认只存在于进程内** → 重启后同一运行会再次暂停，人再点一次继续；若评审要求跨重启保留，需要新增一列（以本包编号的迁移），不回头改 `001`。
- **`usage.updated` 出现两个来源** → WP11 的那一段在本包接线时移除或改为调用 `run_summary`，只留一个来源。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/services/test_usage_service.py tests/workbench/services/test_budget_service.py tests/workbench/run_engine/test_budget_pause.py tests/workbench/routes/test_usage.py -q` 全绿。
- [ ] `pytest tests/workbench/run_engine -q` 与 `pytest tests/workbench/guard -q` 通过；归属清单之外没有被改动的文件（或已按「允许清单外的小改动」记录）。
- [ ] 预算门登记在审批门之前；运行的状态只由引擎改变，门只返回裁决。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号。
- [ ] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 先自己跑一遍变异验证：把缺失当 0、去掉 `before_model_call`、去掉 `budget_cap` 的守卫、把 `usage.updated` 改成另算——每一个都必须让对应用例变红。
2. 金额是否全程是 `Decimal`；有没有任何估算路径（缺用量或缺单价时返回了数字）。
3. 「已批准的单步执行完」在引擎与门两侧是否各有一道防线，用例是否真的覆盖了「步骤内第二次模型调用」。
4. 对 WP09、WP16、WP11 文件的改动是否都只有记录过的那一处。
5. `git diff 5795ba505800a65343704a1c8daeb8a7125a7f03 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench' ':!workbench'` 没有输出。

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
