---
work_package_id: WP11
title: 产物卡片 v1 与生成运行的步骤轨迹
dependencies:
- WP05
- WP08
- WP09
- WP10
requirement_refs:
- C-003
- FR-073
- FR-074
- FR-079
- FR-102
- FR-109
- FR-124
- NFR-005
- NFR-010
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T057
- T058
- T059
- T060
- T061
- T062
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: semantica/workbench/a2ui/cards/
create_intent:
- semantica/workbench/a2ui/builder.py
- semantica/workbench/a2ui/compile.py
- semantica/workbench/a2ui/cards/ProjectCard.json
- semantica/workbench/a2ui/cards/SourceSummary.json
- semantica/workbench/a2ui/cards/ClassTable.json
- semantica/workbench/a2ui/cards/PropertyTable.json
- semantica/workbench/a2ui/cards/QualityReport.json
- semantica/workbench/a2ui/cards/DraftDiff.json
- semantica/workbench/a2ui/cards/ExportResult.json
- semantica/workbench/routes/artifacts.py
- semantica/workbench/routes/runs.py
- semantica/workbench/services/run_events.py
- workbench/src/features/console/model.ts
- workbench/src/features/console/console.css
- workbench/e2e/trace.spec.ts
- tests/workbench/a2ui/test_builder.py
- tests/workbench/a2ui/test_compile.py
- tests/workbench/routes/test_runs.py
- tests/workbench/routes/test_artifacts.py
- tests/workbench/services/test_run_events.py
execution_mode: code_change
owned_files:
- semantica/workbench/a2ui/builder.py
- semantica/workbench/a2ui/compile.py
- semantica/workbench/a2ui/cards/ProjectCard.json
- semantica/workbench/a2ui/cards/SourceSummary.json
- semantica/workbench/a2ui/cards/ClassTable.json
- semantica/workbench/a2ui/cards/PropertyTable.json
- semantica/workbench/a2ui/cards/QualityReport.json
- semantica/workbench/a2ui/cards/DraftDiff.json
- semantica/workbench/a2ui/cards/ExportResult.json
- semantica/workbench/routes/artifacts.py
- semantica/workbench/routes/runs.py
- semantica/workbench/services/run_events.py
- workbench/src/features/console/model.ts
- workbench/src/features/console/console.css
- workbench/src/features/console/trace/**
- workbench/src/features/console/artifact-preview/**
- workbench/tests/console/trace/**
- workbench/tests/console/artifact-preview/**
- workbench/e2e/trace.spec.ts
- tests/workbench/a2ui/test_builder.py
- tests/workbench/a2ui/test_compile.py
- tests/workbench/a2ui/golden/cards/**
- tests/workbench/routes/test_runs.py
- tests/workbench/routes/test_artifacts.py
- tests/workbench/services/test_run_events.py
priority: P1
role: implementer
tags:
- M1
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP11 – 产物卡片 v1 与生成运行的步骤轨迹

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `frontend-freddy`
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

本工作包把「对来源运行生成」变成一次看得见的运行：WP08 的生成用例接到 WP09 的运行引擎上，每一步以一行轨迹出现（运行头、状态、标题、一行结论、耗时，展开看工具与产物）；每一步的产物以产物卡片出现——项目卡、来源摘要、类表、属性表、质量报告、草稿差异、导出结果——数字由服务端经 `updateDataModel` 从工件取值写入并带来源标注；协议消息只由服务端构建，本阶段卡片由代码静态构建（无模型兜底）。完成即满足：

- 对虚构样本运行生成：轨迹里逐步出现；运行头（标题、运行编号、触发方式、开始时间、始终可见的「停止」）与每步一行（状态、标题、一行结论、耗时）齐全，展开能看到工具名称、参数、返回摘要与产物链接。
- 类表、属性表、质量报告卡片里的数字与后端产物逐一同值，并且每个数值单元都带 `data-source`；中文名的关系各成一个独立的对象属性（标识符为 ASCII、标签为中文原文）。
- 耗时格式正确：10 秒内保留两位小数、1 分钟内取整秒、超过 1 分钟写成 `1m03s`、进行中的步骤显示已用时间。
- `a2ui` 事件与携带同一批协议消息的线程消息行在同一事务写入（没有助手说明时也写一条空说明的消息）；没有消息行的卡片批次会被拒。
- 运行编号与步骤号写进地址：深链到某一步可用，刷新后回到同一步。
- `pytest tests/workbench/a2ui tests/workbench/routes/test_runs.py tests/workbench/services/test_run_events.py -q` 与 `npx playwright test e2e/trace.spec.ts` 通过；并入七张卡片后 `npm run test:a2ui` 仍然通过。

对应需求：FR-073、FR-074、FR-079、FR-102、FR-109、NFR-005、NFR-010、C-003、FR-124。

## Context & Constraints

**先读**（设计文档都在 `kitty-specs/ontology-workbench-01M8K940/`）：`contracts/a2ui-catalog.md` 全文（组件与绑定路径、数字纪律、目录契约的验证）；`contracts/sse-events.md` 全文（快照与水合、帧格式、水位与去重、事件类型表、典型序列）；`contracts/rest-api.md` 的「运行（任务）」与 `contracts/openapi.yaml` 的 `RunCreate`、`RunAccepted`、`Run`、`RunStep`、`Usage`、`/runs/{id}/steps`、`/artifacts/{hash}`；`plan.md` 的 IC-06（编排接线）、IC-07、IC-09、IC-17、不变量 I-4、I-14、I-17、Test Strategy 的「协议与目录」「数字来源」「断线续传」三行、Risks 的 R-17；`data-model.md` 的 Entity 11–15 与「事务边界」里「一条线程消息」一行；`research.md` 的 X-9、X-17、X-18、X-27（步骤轨迹十条规则）、H-08、H-13、D-T21、D-T38；`spec.md` 的 FR-073、FR-074、FR-079、FR-102、FR-109、NFR-005、NFR-010、C-003、FR-124 与 US1、US4 的验收场景；`quickstart.md` 的「M1」第 1–3 步。只读参考：`/Users/luofisher/ToolsChain/UI Design/skill/ai-admin-ui/references/agent-interaction-design.md` §3.3（运行视图与步骤轨迹）。

**依赖与接线**：

- WP05 已交付处理器工厂（显式协议版本 1.0、先挂错误钩子）、宿主（`A2uiHost`、`withComponentAnnotation`）、注册表清单、错误通道、`a2ui/core.py` 的基础构造函数，以及会把 `a2ui/cards/*.json` 自动并入目录的加载器与 `npm run test:a2ui`。
- WP08 已交付项目、来源、生成、快照、质量服务；`services/generation.py` 提供同步的生成用例函数与步骤定义（每步声明 `reentrant` 与 `safe_point`）；虚构样本在 `tests/workbench/fixtures/`；来源探测里已有脱敏规则。
- WP09 已交付 `services/run_engine/`：`engine.py`（按计划逐步执行、游标持久化）、`steps.py`、`hooks.py`（`EventSink`、`StepGate`、`EffectProbe`、`Clock`）、`recovery.py`、`scanner.py`、`worker.py`、`compose.py`（组装根，关键字注入）。引擎的状态只由它自己改，本包只提供钩子实现与计划。
- WP10 已交付 `eventbus.py`（事件先落库再下发，编号来自每项目持久计数器）、`routes/events.py`（`GET /api/runs/{id}/events`）与 `workbench/src/api/sse.ts`（带鉴权头的流式读取、按水位续传、去重、`resync.required` 回调）。
- WP04 已交付路由表、接口客户端、状态原语与 `workbench/tests/setup/**` 的端到端辅助。
- 本包之后：WP18 的折叠函数产出本包 `console/model.ts` 的类型；WP19 的卡片计划经本包 `a2ui/compile.py` 编译，并接管发起入口；WP20 接管线程；WP21、WP22 在本包的运行视图上组合出任务台。

硬性约束：

- **协议消息只由服务端构建**（`a2ui/builder.py`、`a2ui/compile.py`）：显式协议版本 1.0，绑定一律 `{"@path": …}`；不使用 `beginStreamingUpdate`、`surfaceUpdate`；不发带 `theme` 的消息；字段名以已安装包的类型声明为准。
- **卡片数据只由服务端从工件取值写入，模型不能书写**（I-4）。步骤结论里的数字只能来自同事件的 `result`（I-17）；卡片数值单元带 `data-source="<工件哈希>:<指针路径>"`。
- **每一批产物卡片都挂在一条线程消息上**（I-14）：`a2ui` 事件与携带同一批协议消息的消息行在同一事务写入，没有助手说明时也写一条空说明的消息；不存在只留在事件日志里的卡片。
- **事件先落库再下发**；步骤事件携带结构化 `result` 与 `artifacts`；所有事件带 `at`；编号由 `eventbus.py` 分配，本包不自己编号。
- **轨迹是手写 React 组件**，由运行记录与事件渲染，不由模型生成（D-T38）；前端不写任何显示态推导，只渲染服务端给的事实。
- **开闭原则（C-001）**：本包新增的文件落在归属清单内；对 WP04、WP05 文件的改动只能是「允许清单外的小改动」并逐条写明理由。不改 WP05、WP08、WP09、WP10 的文件。
- **无模型**：M1 全程不调用大模型；测试里若触及模型接口一律用假实现。**诚实**（C-003）：缺失显示灰短横，不显示 0，不估算。**虚构**（C-004）：只用 WP08 的虚构样本。
- **界面规则（C-008）与工程规范（C-006）**：遵循 `workbench/DESIGN.md`；测试按模块运行；提交信息用 Conventional Commits。

本工作包**不做**：任务台的四区布局、任务队列、凭据栏、审批卡、输入旁路、计划预览、运行结束小结（WP20–WP22）；暂停、恢复、停止、重试、转人工的后端（WP16）——本包只渲染「停止」按钮；预算条（WP28）；唯一的折叠函数与回放（WP18）；模型组合的卡片计划（WP19）；ImportCensus 卡片（M3）；管理台里的类表、属性表、质量、快照页面（WP14）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP05、WP08、WP09、WP10，须在四者合入 `feature/ontology-workbench` 之后开始：

```bash
spec-kitty agent action implement WP11 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T057 – 运行事件汇：`services/run_events.py`

- **Purpose**: 运行引擎（WP09）只通过钩子对外说话。本子任务交付 `EventSink` 的实现，把运行事实落到事件日志，并把生成用例接到引擎上——轨迹与卡片的数据全部从这里来。
- **Steps**:
  1. 开工先读已交付代码的实际签名并记入活动日志：WP09 的 `services/run_engine/hooks.py`、`steps.py`、`compose.py`；WP10 的 `eventbus.py` 与 `routes/events.py`；WP08 的 `services/generation.py`。本包不改这些文件。
  2. `RunEventSink`：实现 `EventSink`，把引擎的回调翻译为 `contracts/sse-events.md` 的事件并经 `eventbus.py` 落库——先落库再下发：`run.started`（`run_id, title, kind, trigger, total_steps`）、`run.resumed`（`from_step=1, reason=start`）、`step.started`、`tool.called`（`args` 已脱敏、只含标识符）、`tool.completed`（`status` 为 completed / failed / denied）、`step.finished`（`status, duration_ms, conclusion, result, artifacts, attempts, skip_reason?, at`）、`run.finished`（`status, stop_reason?, summary{}, at`）。所有事件带 `at`。M1 没有审批与预算暂停：不发 `approval.required`、`run.suspended`、`run.paused`、`proposal.updated`。
  3. 结论纪律（I-17）：`conclusion` 由服务端模板从同事件的 `result` 生成；`build_conclusion(template_key, result)` 对模板里任何一个在 `result` 中不存在的占位名直接抛错。
  4. `emit_artifact_batch(...)`：把一步的产物卡片写出去。事务外（可重入）：先落盘并校验工件（WP02 的 `artifacts.py`）。随后在**同一个**「开始立即事务」里：写 `a2ui` 事件（`run_id, step, messages`，超过 32 条协议消息拆成多条事件）→ 写线程消息行（`role=assistant`、`kind` 取 `notice`、`content` 为空说明、`a2ui_messages` 原样保存、`through_event_seq` 等于本批最后一条事件的编号、`sources` 为卡片数字的来源表）。只写事件不写消息行的调用路径必须失败。
  5. 消息行的写入放在 `run_events.py` 的私有函数里：表由 WP02 的 `001_init.sql` 建好；线程与消息的仓储、服务、读取接口（`repositories/threads.py`、`services/thread.py`、`routes/threads.py`）归 WP20（M2），本包不新建仓储文件，WP20 接手时把它迁入仓储并在活动日志写明。运行所属的线程行在创建运行时建立（`Run.thread_id`）。
  6. `usage.updated`：每步结束发一条（`steps_done, steps_skipped, duration_ms, prompt_tokens, completion_tokens, cost, missing_usage`）。步数与耗时取自步骤记录；M1 没有任何模型调用，两个 token 数与费用为 `null`、`missing_usage` 为 `false`（没有调用，不是缺失）；WP17 的用量服务交付后改由它供数。
  7. 生成的脚本化接线：`build_generation_plan(step_defs, params)` 把 WP08 的步骤定义拼成 `Plan.source = scripted` 的计划（每步带 `reentrant` 与 `safe_point`）；`start_generation_run(...)` 建 Run（`kind=generate`、`trigger` 为 `page` 或 `api`、`status=queued`）、线程与计划，交给 WP09 `compose.py` 组装的引擎；每步的工具名解析到 WP08 的生成用例函数。完整版（计划预览、编排器、脚本化助手）由 WP19 交付并接管。
- **Files**: `semantica/workbench/services/run_events.py`、`tests/workbench/services/test_run_events.py`。
- **Parallel?**: 否——T059、T060 依赖它；T058 可与它并行。
- **Notes**: 写事务一律走 WP02 的「开始立即事务」助手。模型文本里的数字占位符（引用名外包两层花括号，如 `generate.class_count`）自 M2 起才会出现，本包的来源表先用指针路径为键。事件单条体积上限 1 MB，超出的数据改走工件引用、事件只带引用（`contracts/sse-events.md` §资源上限）。
- **验证**: `pytest tests/workbench/services/test_run_events.py -q`。变红条件：`conclusion` 里出现 `result` 中没有的数字（敌意样本：模板要求 `found` 而结果里没有）、`a2ui` 事件没有配套的消息行、消息行的 `through_event_seq` 不等于本批最后一条事件的编号、事件缺少 `at`。

### Subtask T058 – 协议消息构建与七张卡片定义

- **Purpose**: 服务端是协议消息、数据与文本的唯一书写者（I-4）。本子任务在 WP05 的基础构造函数之上组合每一步的产物批次，并以「只加文件」的方式把七张卡片并入目录。
- **Steps**:
  1. `semantica/workbench/a2ui/builder.py`：`build_step_surface(run_id, step, cards)` → 协议消息列表（创建界面区域一次 + 添加组件 + 数据更新）。界面区域按「运行 + 步骤」标识，同一步只创建一次，后续批次只追加数据与组件——重复创建会被渲染库判为完整性错误（R-17）。
  2. `semantica/workbench/a2ui/compile.py`：`compile_card(card_def, facts)` → 组件树与数据更新操作。`facts` 只能来自服务端从工件取值的结果（调用方传入工件哈希与取值函数），`compile.py` 不接受任何模型输出；数据路径按 `contracts/a2ui-catalog.md` 的绑定表写入（如 `/snapshot/{hash}/classCount`、`/quality/{reportId}/checks`）；`updateDataModel` 的路径是 RFC 6901 指针。
  3. 七张卡片定义：`semantica/workbench/a2ui/cards/` 下的 `ProjectCard.json`、`SourceSummary.json`、`ClassTable.json`、`PropertyTable.json`、`QualityReport.json`、`DraftDiff.json`、`ExportResult.json`——每个文件只含该卡的组件与文案（`id → {en, zh}`），WP05 的加载器自动并入目录，不改 WP05 的任何代码（这是 FR-079「扩展目录不改协议」的第一例，记入活动日志）。
  4. 来源表：每个写进数据的数值单元同时产出一条「指针路径 → { artifact, path, value }」，随批次交给 T057 写入消息行的 `sources`；渲染端据此输出 `data-source`。
  5. 金标样本 `tests/workbench/a2ui/golden/cards/`：七张卡各一份消息样本（数据取自虚构样本的生成结果），另加一份重连场景。`test_builder.py`：同一步两次调用只出现一次创建消息、超过 32 条消息自动拆批、消息里没有 `theme`、`surfaceUpdate`、`beginStreamingUpdate`。`test_compile.py`：数据只来自传入的工件、路径与契约一致、未提供工件时抛错、来源表覆盖每一个数值。
  6. 跑 `pytest tests/workbench/a2ui -q` 与 `npm run test:a2ui`：并入七张卡之后目录 ↔ 实现的一致性仍然成立（渲染实现由 T061 交付，两侧一起变绿）。
- **Files**: `semantica/workbench/a2ui/builder.py`、`semantica/workbench/a2ui/compile.py`、`semantica/workbench/a2ui/cards/ProjectCard.json`、`semantica/workbench/a2ui/cards/SourceSummary.json`、`semantica/workbench/a2ui/cards/ClassTable.json`、`semantica/workbench/a2ui/cards/PropertyTable.json`、`semantica/workbench/a2ui/cards/QualityReport.json`、`semantica/workbench/a2ui/cards/DraftDiff.json`、`semantica/workbench/a2ui/cards/ExportResult.json`、`tests/workbench/a2ui/test_builder.py`、`tests/workbench/a2ui/test_compile.py`、`tests/workbench/a2ui/golden/cards/**`。
- **Parallel?**: 与 T057 并行；T061 依赖它。
- **Notes**: M1 的生成运行里真实出现的是有数据可填的卡片：项目卡、来源摘要、类表、属性表、质量报告，以及存在上一版草稿时的草稿差异。导出结果卡片在本包只有定义、实现与金标样本（导出交付在后续里程碑才产生数据）；ImportCensus 不在本包。卡片里的列表默认 6 行加「另外 N 条」，完整列表回到管理台分页。
- **验证**: `pytest tests/workbench/a2ui/test_builder.py tests/workbench/a2ui/test_compile.py -q`。变红条件：同一步产生了第二个创建界面区域的消息、数据更新路径与契约的绑定表不一致、`compile.py` 能在不给工件的情况下产出数字、来源表漏掉某个数值。

### Subtask T059 – 运行读取接口与工件预览

- **Purpose**: 运行视图打开时取到的快照必须自洽（运行、步骤、工具调用、线程消息与水位带同一个事件编号）；产物链接要能看到脱敏后的预览（NFR-010）。
- **Steps**:
  1. `semantica/workbench/routes/runs.py`：`GET /api/runs/{id}` 返回运行快照 `{ run, as_of_seq, steps, tool_calls, proposal, thread: { id, last_event_seq, messages } }`，在一个读事务里读取——`contracts/sse-events.md` §快照、折叠与事件自足规定打开运行时的快照包含运行、步骤、当前提案、线程消息与其水位，全部带同一个 `as_of_seq`（M1 没有审批，`proposal` 恒为空）；`GET /api/runs/{id}/steps` 与 `GET /api/runs/{id}/tool-calls` 分别返回步骤数组与工具调用数组（`args` 已脱敏）。均为 L0。
  2. 发起生成的入口（跨包缺口，见 Risks）：在同一文件提供 M1 最小版的 `POST /api/projects/{id}/runs`——只接受 `kind = generate`；`params` 只含标识符（来源标识符列表与频次门槛），出现路径即 400；`trigger` 取 `page` 或 `api`；`preview_plan` 为真时返回 400（M1 没有计划预览）；成功返回 `202 { run_id, status, plan_id, thread_id }`。在活动日志标注「M1 临时入口，待 WP19 接管」。
  3. `semantica/workbench/routes/artifacts.py`：`GET /api/artifacts/{hash}` → `{ artifact_hash, kind, title, columns, rows, truncated, total_rows, redacted }`：最多 6 行；脱敏复用 WP08 来源探测所用的同一套规则（不另写一份）；列由 `kind` 决定（取值以 WP08 写入的为准，未知类型按通用键值渲染并注明类型）；找不到返回 404。
  4. `tests/workbench/routes/test_runs.py`：快照各部分带同一个 `as_of_seq`；不存在的运行 404；创建端点对非 `generate`、带路径的 `params`、`preview_plan` 均拒绝；不带密钥 401。`tests/workbench/routes/test_artifacts.py`：6 行上限、「另外 N 条」的 N 等于 `total_rows` 与返回行数之差、敏感字段被脱敏且 `redacted` 为真、未知 `kind` 不崩。
- **Files**: `semantica/workbench/routes/runs.py`、`semantica/workbench/routes/artifacts.py`、`tests/workbench/routes/test_runs.py`、`tests/workbench/routes/test_artifacts.py`。
- **Parallel?**: 否——依赖 T057；T060 的水合依赖它。
- **Notes**: 快照的响应形态在 `contracts/openapi.yaml` 里只写了 `Run`（没有 `as_of_seq`、步骤与线程消息）——本包按 sse-events 契约落地，并把最终形态记入活动日志；WP18 的折叠函数与 WP20 的线程水合以它为准。工件预览的脱敏若 WP08 没有可复用的函数，由实现者实测后定最小规则（至少覆盖来源记录里标识个人的字段）并记入活动日志。
- **验证**: `pytest tests/workbench/routes/test_runs.py tests/workbench/routes/test_artifacts.py -q`。变红条件：快照里的步骤与运行来自不同的事件编号（测试在两次读取之间注入一个新步骤事件）、预览超过 6 行、`redacted` 为假但行里仍有敏感字段、创建端点接受了带路径的参数。

### Subtask T060 – 视图模型与步骤轨迹组件

- **Purpose**: 轨迹回答「这个任务在做什么、需要我做什么」；它每轮都一样且关系到审批，所以是手写 React，由运行记录与事件渲染，不由模型生成（D-T38）。本子任务交付 FR-102 的全部轨迹规则。
- **Steps**:
  1. `workbench/src/features/console/model.ts`：类型 `RunView`（运行头、`steps: StepRow[]`、折叠数、成本条数据、`asOfSeq`）与 `StepRow`（序号、标题、状态、结论、耗时、工具调用、产物引用）；`buildRunView(run, steps, toolCalls)` 由快照构建；`applyEvent(view, event)` 是纯函数，按事件类型归并。WP18 的折叠函数 `fold.ts` 产出同一类型并取代这里的构建逻辑——类型即契约，这里不放任何显示态推导。
  2. `workbench/src/features/console/trace/format.ts`：`formatDuration(ms)`——小于 10 秒保留两位小数（`2.66s`）、小于 1 分钟取整秒（`27s`）、超过 1 分钟写成 `1m03s`；取整前先把毫秒四舍五入到整秒（59 500 毫秒 → `1m00s`）；进行中的步骤用 `formatElapsed(startedAt, now)` 显示已用时间。
  3. `RunHeader.tsx`：标题（名词短语）、运行编号（等宽截短 + 复制）、触发方式、开始时间、始终可见的「停止」。「状态 · 进度 · 原因」的点串只出现在运行头与队列项，最多三段。
  4. `StepRow.tsx`：状态图标 + 标题 + 一行结论（缩进在标题下，次级文字色，不加符号前缀）+ 右侧耗时 + 展开箭头；展开后是工具名称、参数、返回摘要与产物链接；行高 52（只有标题时 34）；完成态用中性灰图标，不上绿色；步骤更新用 polite 播报。`StepStatus` 的七个持久化状态各有文字与图标；「等待批准」在 M1 不可达。
  5. `StepTrace.tsx`：已完成的步骤超过 12 步折叠成「已折叠 N 步」（失败与等待的步骤始终可见）；用户往上翻时不自动滚动，在底部提示「有新步骤」（点击回到底部）；新步骤淡入 150–200 毫秒，尊重 `prefers-reduced-motion`；深链——运行编号与步骤号写进地址（形态按 WP04 的路由约定，如 `/runs/<run_id>?step=3`），地址里的步骤号对应的行自动展开并获得焦点，刷新回到同一步；运行视图在 `workbench/src/router.tsx` 登记（路由登记是 WP04 文件的小改动）。
  6. `CostStrip.tsx`：一行裸文字（12px，不做成卡片）——步数、耗时、token、费用；数据来自 `usage.updated`；空值显示灰短横，`missing_usage` 为真显示「缺失」，真零值照常显示 `0`。
  7. `workbench/src/features/console/trace/hydrate.ts`：唯一的水合顺序——取快照 → 把历史协议消息（`thread.messages[].a2ui_messages`，从创建消息起）全量重放进本运行的处理器（WP05 的工厂，先挂钩子）→ 以 `Last-Event-ID: as_of_seq` 订阅运行流（WP10 的 `workbench/src/api/sse.ts`）→ 丢弃编号不大于水位的事件与响应；收到 `resync.required` 从头重建。
  8. `workbench/tests/console/trace/**`：耗时格式表驱动（9 999 / 10 000 / 59 499 / 59 500 / 60 000 / 63 000 毫秒）、折叠规则（12 步不折、13 步折 1 步，失败与等待不折）、`applyEvent` 对每种事件、往上翻时出现「有新步骤」、深链聚焦。
- **Files**: `workbench/src/features/console/model.ts`、`workbench/src/features/console/trace/**`、`workbench/src/features/console/console.css`、`workbench/tests/console/trace/**`。允许清单外的小改动：`workbench/src/router.tsx`（理由：登记运行视图）；`workbench/src/i18n/en.json` 与 `workbench/src/i18n/zh.json`（理由：界面文字一律经语言资源）。
- **Parallel?**: 第 1–6 步与第 8 步可与 T058 并行；第 7 步依赖 T059。
- **Notes**: 「停止」调用 `POST /api/runs/{id}/stop`，该端点由 WP16（M2）交付：本包保证按钮始终可见、可聚焦；端点不存在时点击后在运行头内显示一行说明「停止尚未接入」，不静默吞掉点击，也不在本包注册同路径（会与 WP16 的 `routes/run_control.py` 重复）。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/console/trace/`。变红条件：任一耗时边界与第 8 步的表不符、13 个已完成步骤没有折叠、失败步骤被折叠进去、往上翻时视图自动滚到底部、把历史里的创建消息再投喂一次后处理器报完整性错误（说明水合顺序错了）。

### Subtask T061 – 产物卡片展示位与脱敏预览

- **Purpose**: 让每一步的产物在运行视图里看得见：卡片挂在步骤上，数字带来源；点产物链接能看到脱敏预览（I-4、SC-004、NFR-010）。
- **Steps**:
  1. 七张卡片的渲染实现放在 `workbench/src/features/console/artifact-preview/cards/`（本包归属）；WP05 的宿主目录不放具体卡片——若实现中发现必须在那里新增文件，按「允许清单外的小改动」记录一行理由。
  2. 注册：把七个组件名写进 WP05 的注册表清单（`workbench/src/features/a2ui/registry.json`），全部经 `withComponentAnnotation` 包装后输出 `data-a2ui-component`；初始化校验随之覆盖七张卡。
  3. 展示约束（`contracts/a2ui-catalog.md` §组件 与通用展示约束）：表格数字右对齐、等宽；列表默认 6 行加「另外 N 条」，完整列表链接到管理台的分页页面（WP14 的路由，本包先写好链接目标）。类表列：显示名、标识、父类、属性数、实体数；属性表列：显示名、类型（对象 / 数据）、定义域、值域、来源原文；质量报告：通过 / 未通过、阈值、`checks[]`（`code`、`severity`、`message`、`count`），错误在前。
  4. `NumberCell` 与 `SourceMarkedText`：`NumberCell` 从消息行 `sources` 按自己的绑定路径取 `{ artifact, path, value }`，输出 `data-source="<工件哈希>:<指针路径>"`；`SourceMarkedText` 对文本里与 `sources` 某个 `value` 完全一致的数字片段包同样的标记（M1 没有助手文本，本包交付它并以单测覆盖，供 WP20 接入）。找不到来源的数字不得用 `NumberCell` 渲染——测试断言页面上所有数值文本都带 `data-source`。
  5. `ArtifactPreview.tsx`：调 `GET /api/artifacts/{hash}`，表格最多 6 行 + 「另外 N 条」，`redacted` 为真时显示「已脱敏」；标题带「第 N 步 · 工件类型」与「回到该步骤」；从步骤行的产物链接打开，承载 WP05 注册的 `openEvidence`。
  6. 步骤行的展开区挂本步的界面区域（`A2uiHost`）；运行视图在本包只有运行头、轨迹、卡片与成本条——不放任务队列、凭据栏、审批卡（WP21、WP22）。
  7. `workbench/tests/console/artifact-preview/**`：七张卡各一份渲染测试（由金标样本驱动）、`data-source` 断言、6 行截断、脱敏标记。
- **Files**: `workbench/src/features/console/artifact-preview/**`、`workbench/tests/console/artifact-preview/**`。允许清单外的小改动：`workbench/src/features/a2ui/registry.json`（理由：目录新增组件必须登记实现）。
- **Parallel?**: 否——依赖 T058。
- **Notes**: 中文名的关系各成一个独立的对象属性：属性表里逐行呈现，前端不做任何合并或改写（FR-011、US1 验收场景 2）。卡片数据只在服务端写入，渲染端没有写界面数据的路径。成本条只显示实测，计划里的估计值不在这里出现。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/console/artifact-preview/ && npm run test:a2ui`。变红条件：任一数值单元没有 `data-source`、卡片上出现 `data-a2ui-unknown`、`npm run test:a2ui` 报「某个目录组件从未被渲染」、预览超过 6 行。

### Subtask T062 – 端到端、深链回放与演示

- **Purpose**: 把独立测试落到真实浏览器：对虚构样本跑一次生成，逐项核对轨迹、卡片数字与后端产物一致、深链可用。
- **Steps**:
  1. `workbench/e2e/trace.spec.ts`（构建产物 + 真实应用 + 临时工作区 + WP08 的虚构样本）：经 `POST /api/projects/{id}/runs` 发起生成后打开 `/runs/<run_id>` → 轨迹逐步出现（步骤行数等于计划步数、顺序一致）；展开一步看到工具名称与产物链接。
  2. 数字对账：类表、属性表、质量报告卡片上每个带 `data-source` 的文本值，等于用同一把密钥直接请求后端工件读到的字段值；属性表里中文名的关系各成一行，标识符为 ASCII、标签为中文原文。
  3. 产物链接：点开 → 预览不超过 6 行并注明「另外 N 条」；「回到该步骤」把焦点送回该步骤行。
  4. 深链：记下地址 → 刷新 → 回到同一步且已展开；把窗口缩窄不出现横向滚动。
  5. 耗时与停止：进行中的行显示已用时间、结束后显示耗时（格式由单测钉死，端到端只断言不出现 `NaN`、`undefined` 与空串）；「停止」始终可见、可聚焦（不断言停止生效）。
  6. 留痕：从点击到第一行出现的毫秒数（首事件 ≤ 1 秒）写进测试输出与活动日志；把运行视图的可达状态（进行中、已完成、失败）加进可访问性扫描矩阵；`npm run test:a11y`。
  7. 演示留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP11/README.md` 与证据（截图或录屏）。
- **Files**: `workbench/e2e/trace.spec.ts`、`kitty-specs/ontology-workbench-01M8K940/demos/WP11/**`。允许清单外的小改动：`workbench/scripts/a11y-scan.mjs`（理由：把运行视图的状态加进扫描矩阵）；`workbench/package.json`（理由：登记 `test:console` 脚本）。
- **Parallel?**: 否——依赖 T059–T061。
- **Notes**: 端到端用 WP04 的 `workbench/tests/setup/**` 辅助（启动真实应用、取预置密钥、接口调用），缺的辅助由本包以小改动补上。小样本的九步可能在两秒内跑完——测试按「最终状态」断言，不依赖肉眼可见的逐行动画。
- **验证**: `cd workbench && npx playwright test e2e/trace.spec.ts`。变红条件：卡片上的数字与后端产物不等、有数值不带 `data-source`、刷新后没有回到同一步、控制台出现任何错误。

## Test Strategy

按模块运行，不要全量 `pytest`：

```bash
cd /Users/luofisher/ToolsChain/semantica-cn
pytest tests/workbench/a2ui tests/workbench/routes/test_runs.py tests/workbench/routes/test_artifacts.py tests/workbench/services/test_run_events.py -q
pytest tests/workbench/guard -q
cd workbench && npm ci && npm run build
npm run test:a2ui                                   # 并入七张卡后的目录契约（含负样本）
node scripts/check-i18n.mjs && npx tsc -b
node --import tsx --import ./tests/setup/dom.mjs --test tests/console/
npx playwright test e2e/trace.spec.ts               # 构建产物 + 真实应用 + 临时工作区
npm run test:a11y
cd .. && semantica-workbench --port 8765 --no-browser &      # 手动冒烟：发起一次生成后打开运行视图
```

夹具与数据：虚构样本来自 WP08 的 `tests/workbench/fixtures/`（含中文名的关系类型与字段、一个空值、一个空字符串）；卡片金标样本在 `tests/workbench/a2ui/golden/cards/`，由本包导出入库。M1 全程无模型——端到端与演示都不需要对话模型或决策服务。「同一事务」的检查在后端测试里做：在消息行写入之后、事务提交之前注入失败，断言 `a2ui` 事件与消息行都不存在。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行；不用开发服务器加伪造接口，不复用已运行的服务。

既有测试不受影响：WP05 的 `npm run test:a2ui` 与 `pytest tests/workbench/a2ui/test_catalog_consistency.py` 在并入七张卡后仍然通过；`pytest tests/workbench/guard -q`（本包不触碰 `semantica.*` 内部模块）。

## Risks & Mitigations

- **发起生成的入口不在本包的接口清单里**：创建运行 `POST /api/projects/{id}/runs` 归 WP19（M2），而本包的独立测试、演示与整个 M1 闭环都要发起一次生成 → 本包在 `routes/runs.py` 提供 M1 最小版（只接受脚本化的生成）并标注待 WP19 接管；若调度者另有安排，以那条安排为准，本包只依赖「存在一个返回 `202 { run_id, status, plan_id, thread_id }` 的创建端点」。
- **「停止」的后端归 WP16（M2）** → 按钮按 FR-102 始终可见；端点未就绪时点击给出明确说明，不静默、不自行注册同路径；停止生效的验收留给 WP16。
- **线程与消息的仓储、服务、读取接口归 WP20（M2）**，而本包必须写消息行 → 写入放在 `run_events.py` 的私有函数里，不新建仓储文件；WP20 接手时迁入仓储。
- **历史与事件日志重复投喂（R-17）** → 水合顺序唯一（T060 第 7 步）；单测里「重放历史 + 重叠事件」零错误，去掉去重规则必须变红；没有消息行的卡片批次被拒。
- **数字来源漏标** → `compile.py` 的来源表必须覆盖每个数值（否则抛错），端到端断言页面上所有数值文本都带 `data-source`；评审时用敌意样本（模板要求结果里没有的数字）确认会被拒。
- **小样本的运行太快，演示时看不到「逐行出现」** → 不以加延时的方式改产品代码；演示时在开发者工具里把网络限速调慢一档再看一次（只影响事件到达的节奏），或提供录屏逐帧回放。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/a2ui tests/workbench/routes/test_runs.py tests/workbench/routes/test_artifacts.py tests/workbench/services/test_run_events.py -q`、`pytest tests/workbench/guard -q`、`npm run test:a2ui`、`npx playwright test e2e/trace.spec.ts`、`npm run test:a11y` 全部通过。
- [ ] 并入七张卡片没有改 WP05 的任何代码；对 WP04、WP05 文件的改动逐条标了「允许清单外的小改动」与理由。
- [ ] 没有 `a2ui` 事件脱离消息行单独写入；卡片上的每个数值都带 `data-source` 且与后端产物同值。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；界面没有渐变、模糊、表情符号图标。
- [ ] 已按演示清单向用户演示并留档：`kitty-specs/ontology-workbench-01M8K940/demos/WP11/README.md` 写有每行实际结果、证据文件名、演示日期与用户结论「通过 / 需返工」。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：`cd workbench && npm ci && npm run build` 之后用 `semantica-workbench` 启动（不用开发服务器、不用伪造接口、不用静态截图），以 `quickstart.md`「M1」第 1–3 步为底。

**演示前准备**：

- 启动命令：`cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && cd workbench && npm ci && npm run build && cd .. && semantica-workbench --port 8765 --no-browser`。
- 密钥：「建模者」密钥（发起生成是 L1，可逆写）。预置密钥由 WP03 交付，本包的依赖链已包含它。
- 数据：WP08 的虚构样本数据集（`tests/workbench/fixtures/` 下，含中文名的关系类型与字段、一个空值、一个空字符串）。演示前新建项目（基础 IRI `https://example.org/demo/`）并把该样本登记为来源。
- 本地决策服务与对话模型：都不需要（M1 全程无模型）；不在时对本包没有任何影响。
- 发起方式：页面上的「运行生成」入口若已由 WP12 的项目页交付，就从页面点；否则用接口发起（`curl -X POST -H "X-API-Key: <密钥>" -H "Content-Type: application/json" -d '{"kind":"generate","trigger":"api","params":{…}}' localhost:8765/api/projects/<项目编号>/runs`，`params` 的键以 WP08 的定义为准），再用返回的 `run_id` 打开 `/runs/<run_id>`。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|----------|
| 1 | 发起生成，进入运行视图 | 运行头：名词短语标题、等宽的运行编号（可复制）、触发方式、开始时间，右上「停止」按钮始终可见；地址形如 `/runs/<运行编号>`；控制台零错误 | FR-102、NFR-010 |
| 2 | 看轨迹出现 | 每步一行：状态图标、标题、一行结论、右侧耗时；各行依次淡入；进行中的行显示已用时间（如 `2.66s`），结束后是定格的耗时 | FR-102 |
| 3 | 展开其中一步 | 看到工具名称、参数（只有标识符，没有文件路径）、返回摘要与产物链接；再点一次收起 | FR-102、FR-074 |
| 4 | 看类表卡片 | 表格数字右对齐、等宽；列表 6 行加「另外 N 条」，行数与 N 之和等于后端工件里的类数；检查元素时每个数字带 `data-source="<工件哈希>:<指针路径>"` | FR-073、FR-074 |
| 5 | 看属性表卡片 | 每个中文名的关系各占一行、类型为「对象」，标识符是 ASCII、标签是中文原文（没有被合并成一个兜底名） | FR-073、FR-011 |
| 6 | 看质量报告卡片 | 结论（通过 / 未通过）、本次阈值、断言明细（错误在前），每个计数带 `data-source` | FR-073、FR-074 |
| 7 | 点一个产物链接 | 预览表格最多 6 行，下方写「另外 N 条」；标题带「第 N 步」与「回到该步骤」，点后者焦点回到该步骤行 | NFR-010 |
| 8 | 按 F5 刷新 | 回到同一步且已展开；卡片重新渲染；控制台仍零错误（没有完整性错误） | FR-102、NFR-010 |
| 9 | 看运行头下方的成本条 | 一行裸文字：步数、耗时、token、费用；token 与费用显示灰短横（无模型运行），不是 0 | FR-109、C-003 |

**演示留档**：演示后写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP11/README.md`（清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」）；截图或录屏放 `demos/WP11/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：任务队列、凭据栏、审批卡、四区布局、输入旁路、计划预览（WP20–WP22）；停止、从这里继续、重试、转人工（WP16）；预算条（WP28）；模型按上下文组合的卡片（WP19）；回放查看器（WP18）；导入对账卡片与有真实数据的导出结果卡片（M3）；管理台里的类表、属性表、质量与快照页面（WP14）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `a2ui` 事件与消息行是否真的在同一事务：读 `services/run_events.py` 的 `emit_artifact_batch`，并看「注入失败后两者都不存在」的测试。
2. `a2ui/compile.py` 有没有任何接受模型输出或凭空产出数字的路径；`build_conclusion` 对缺字段的 `result` 是否抛错（评审者自己构造一个敌意样本）。
3. 耗时格式的边界用例与「12 步不折、13 步折 1 步」是否真的在跑；把去重规则去掉，水合测试是否变红。
4. 并入七张卡片是否只加了 `a2ui/cards/*.json`，没有改 WP05 的代码；`npm run test:a2ui` 在并入后是否通过。
5. 端到端里「卡片数字 = 后端产物」是怎么读后端的——必须用同一把密钥直接请求工件，而不是读界面再比自己。
6. M1 临时入口（创建运行）是否只接受脚本化的生成、拒绝带路径的参数，并在活动日志标注了待 WP19 接管。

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
