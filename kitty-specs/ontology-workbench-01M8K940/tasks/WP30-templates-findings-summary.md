---
work_package_id: WP30
title: 任务模板、AI 发现与运行结束小结
dependencies:
- WP14
- WP19
- WP22
requirement_refs:
- FR-111
- FR-113
- FR-116
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T167
- T168
- T169
- T170
- T171
phase: Phase 3 - 现成本体与演化（M3）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: semantica/workbench/services/templates.py
create_intent:
- semantica/workbench/db/migrations/030_templates_summary.sql
- semantica/workbench/services/templates.py
- semantica/workbench/services/findings.py
- semantica/workbench/services/summary.py
- semantica/workbench/routes/templates.py
- semantica/workbench/routes/findings.py
- semantica/workbench/routes/summary.py
- workbench/e2e/summary.spec.ts
- tests/workbench/services/test_templates_service.py
- tests/workbench/services/test_findings_service.py
- tests/workbench/services/test_summary_service.py
- tests/workbench/routes/test_templates.py
- tests/workbench/routes/test_findings.py
- tests/workbench/routes/test_summary.py
execution_mode: code_change
owned_files:
- semantica/workbench/db/migrations/030_templates_summary.sql
- semantica/workbench/services/templates.py
- semantica/workbench/services/findings.py
- semantica/workbench/services/summary.py
- semantica/workbench/routes/templates.py
- semantica/workbench/routes/findings.py
- semantica/workbench/routes/summary.py
- workbench/src/features/console/templates/**
- workbench/src/features/console/summary/**
- workbench/src/features/inpage/finding/**
- workbench/tests/console/templates/**
- workbench/tests/console/summary/**
- workbench/tests/inpage/finding/**
- workbench/e2e/summary.spec.ts
- tests/workbench/services/test_templates_service.py
- tests/workbench/services/test_findings_service.py
- tests/workbench/services/test_summary_service.py
- tests/workbench/routes/test_templates.py
- tests/workbench/routes/test_findings.py
- tests/workbench/routes/test_summary.py
priority: P2
role: implementer
tags:
- M3
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP30 – 任务模板、AI 发现与运行结束小结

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

本工作包补齐任务台的「常用」与「收尾」两块：常用任务模板（侧栏或命令面板，发起时给出预填好的计划）、「AI 发现」（有发现时一句话加计数与依据链接）、运行结束小结（做了多少、跳过多少、耗时、费用；影响的对象最多 5 条并可查看全部；建议的后续最多 3 条且每条可以直接交给 agent；可留下反馈）。完成即满足：

- 结束小结的数字与运行记录同值：做了多少与跳过多少等于步骤记录里对应状态的条数，耗时与费用与 `GET /api/runs/{id}/usage` 一致；用量缺失时费用显示「缺失」而不是 0。
- 小结数据来自 `run.finished` 的 `summary`，前端只渲染、不另算；`GET /api/runs/{id}/summary` 返回的是同一份数据。
- 「影响的对象」不超过 5 条并有「查看全部」；「建议的后续」不超过 3 条，每条点下去直接发起一个任务（按风险分级进入计划预览或直接开始）。
- 「AI 发现」只在有发现时出现：一句话 + 计数 + 依据链接，计数与链接指向的工件字段同值。
- 从模板发起任务时出现预填好的计划，`Plan.source` 为 `template`。
- `pytest tests/workbench/services/test_templates_service.py tests/workbench/services/test_findings_service.py tests/workbench/services/test_summary_service.py tests/workbench/routes/test_templates.py tests/workbench/routes/test_findings.py tests/workbench/routes/test_summary.py -q` 与 `cd workbench && npx playwright test e2e/summary.spec.ts` 通过。

对应需求：FR-111、FR-113、FR-116、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`contracts/sse-events.md` 的「只靠事件就能算出运行级事实」、`run.finished`、`usage.updated`、`step.finished`；`contracts/openapi.yaml` 的 `RunCreate`、`Plan.source`、`Run.summary`、`/runs/{run_id}/summary`、`/runs/{run_id}/usage`；`data-model.md` 的 Entity 11–12（Plan、Run 与 RunStep 的 `result`）与 Entity 19（Usage）；`plan.md` 的 IC-18、IC-19 的收尾部分、I-4、I-17、I-21 与风险 R-23；`spec.md` 的 US12 场景 5、FR-107、FR-109、FR-111、FR-113、FR-116、FR-117；`quickstart.md` 的 M3 第 5 步。界面细节对照只读参考 `/Users/luofisher/ToolsChain/UI Design/skill/ai-admin-ui/references/agent-interaction-design.md` 的 §3.6「运行结束」、§4.1「常用任务模板」、§5 的「AI 发现」、§8.4「不说的话」（只读，不复制进仓库）。

**依赖与本包的接法**：

- WP19 交付 `routes/plans.py` 的 `POST /api/projects/{id}/runs`（请求 `{kind, params, trigger, preview_plan?, instruction?}` → `202 {run_id, status, plan_id, thread_id}`）、`agent/planner.py`（计划预览）、`agent/scripted.py`（无模型时所有动作可由页面控件或脚本化助手触发）与 `tests/workbench/agent/fakes/**`。
- WP22 交付任务台的运行视图（`workbench/src/features/console/runview/**`）、计划预览（`console/plan/**`）、队列与运行条；WP18 交付唯一的折叠函数 `workbench/src/features/console/fold.ts` 与回放夹具 `tests/workbench/replays/**`（任务台组件测试与走查全部由回放夹具驱动）；WP11 交付视图模型 `console/model.ts` 与成本条 `CostStrip`。
- 间接依赖：WP17 的 `routes/usage.py`（`GET /api/runs/{id}/usage`）与用量记录；WP24 的页内 AI 入口与「交给 AI…」（`POST /api/projects/{id}/delegate`）；WP08、WP25、WP26 产出的质量报告、导入对账、SHACL 结果与审计报告（「发现」的来源）。

硬性约束：

- **开闭原则（C-001）**：只新增文件；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包不需要动它们）。路径白名单（计划 I-7）：`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`。
- 仓库工程规范：惰性导入；测试按模块运行、不全量 `pytest`；提交信息用 Conventional Commits；环境用 `uv`。
- **数字纪律（I-4、I-17）**：界面上的任何数字都等于某份已存工件的字段值；小结与发现的数字由确定性代码算出；模型文本里的数字只能以占位符 `{{…}}` 出现、由服务端填充；成本只取提供商返回的用量，缺失显示缺失、不估算。
- **小结不在前端另算**：小结由后端在运行结束时写进 `Run.summary` 并随 `run.finished` 下发；前端只从折叠函数产出的视图模型里读 `summary`。
- **任务台没有聊天记录流**；模板入口挂在侧栏或命令面板，发现条挂在页面标题行下方——都不新增顶栏或浮动按钮。
- 所有夹具、截图与文档不使用真实企业名、真实单号（C-004）。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；数字行是一个容器加 1px 分隔，不做成卡片；表格数字右对齐、等宽；列表默认 6 行加「另外 N 条」；部分完成不说「成功」；每屏一个实心主按钮（审批卡在场时让给「批准并继续」）；文案两种语言同时加。

**本包不做**：运行引擎、轨迹、队列、计划预览、审批卡与凭据面板本身（WP09、WP16、WP21、WP22）；折叠函数与回放夹具的格式（WP18，本包只重录夹具）；用量与成本的计算（WP17）；「问这份数据」「交给 AI…」「AI 应用的筛选」与来源标记（WP24）；预算条（WP28）；决策模型判断留痕（WP23）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP19 与 WP22，待二者合并回 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP30 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T167 – 任务模板：服务与路由

- **Purpose**: 把常用任务变成「一点就有预填计划」的入口，并且走和手工发起完全相同的计划、轨迹与审批。
- **Steps**:
  1. `semantica/workbench/services/templates.py`：内置模板清单是数据而不是代码分支——每条含 `id`、标题（两种语言）、`kind`（取 `RunKind` 枚举）、默认 `params`（只含标识符的占位，如 `{source_id}`，发起时替换）、一句话说明、需要的角色。首批模板对应规格里点名的常用任务：数据驱动生成、运行质量门、导入并审计现成本体、生成本体的 SHACL 并校验、发布当前草稿（含 L2 步骤，会出审批卡）。只收录已经交付的运行种类。
  2. `instantiate(project_id, template_id, params, identity)`：校验模板存在、`params` 里的标识符属于本项目且不含路径；WP19 的脚本化驱动已经把固定命令映射成计划并把 `source` 记为 `scripted`——任务模板复用那套映射，区别只有两点：`preview_plan: true`（先给预填好的计划预览），`source` 记为 `template`。若 WP19 创建运行的内部函数的签名无法表达计划来源，按「允许清单外的小改动」给它加一个关键字参数（见 Files）。
  3. 模板发起的任务与手工发起的没有差别（FR-076）：含 L2、L3 步骤的模板照常在步骤前停下出审批卡；L0、L1 没有任何确认。
  4. `semantica/workbench/routes/templates.py`：`GET /api/task-templates?project_id=…`（只返回当前身份的角色用得了的模板）、`POST /api/task-templates/{template_id}/instantiate` → `202`（形态同 `RunAccepted`）。
  5. 测试 `tests/workbench/services/test_templates_service.py`、`tests/workbench/routes/test_templates.py`：模板的 `kind` 都在枚举内；`params` 含路径被拒；发起后 `Plan.source == "template"`；含 L2 步骤的模板发起后运行先停在 `planning`（计划预览），点「开始执行」后在 L2 步骤之前进入 `waiting_approval`。
- **Files**: `semantica/workbench/services/templates.py`、`semantica/workbench/routes/templates.py`、`tests/workbench/services/test_templates_service.py`、`tests/workbench/routes/test_templates.py`。允许清单外的小改动：`semantica/workbench/routes/plans.py` 或 `semantica/workbench/agent/planner.py`（给创建运行加一个表示计划来源的关键字参数，一行），理由：`Plan.source` 枚举已含 `template`，但 WP19 没有一条把它写进去的路径。
- **Parallel?**: 是——与 T168、T169 并行。
- **Notes**: 模板的 `params` 只放标识符占位，不放任何路径；不提供「自定义模板」的编辑功能（规格只要求常用任务以模板形式出现）。
- **验证**: `pytest tests/workbench/services/test_templates_service.py tests/workbench/routes/test_templates.py -q`；把 `source` 写成 `"scripted"` 后，「模板发起的计划来源为 template」用例必须变红。

### Subtask T168 – 运行结束小结：唯一计算处与接口

- **Purpose**: 让「做了多少、跳过多少、花了多少、动了什么、接下来做什么」只有一处计算、处处同值。
- **Steps**:
  1. `semantica/workbench/services/summary.py` 的 `build_summary(run) -> Summary`：输入是运行的步骤、工具调用与用量记录；输出 `{steps_done, steps_skipped, steps_partial, duration_ms, cost, currency, missing_usage, affected_objects{items[≤5], total}, skipped_note, suggested_next[≤3]}`。
  2. 数字口径：`steps_done` 是状态为 `completed` 的步骤数；`steps_skipped` 是状态为 `skipped` 的步骤数；`steps_partial` 是状态为 `partial` 的步骤数；`duration_ms` 取运行记录的起止；费用与 token 只取用量记录，任何一次调用用量缺失则 `missing_usage: true`。
  3. 「影响的对象」从各步的 `result` 与 `artifacts` 收集（类型、标识、所属快照、链接到的工作台页面），最多 5 条并带 `total`；被跳过或失败的对象要在小结里交代（`skipped_note`，如「跳过的 4 个字段没有进入草稿」），不能只报成功数。
  4. 「建议的后续」由确定性规则从运行结果生成，规则写成数据表：质量报告有错误级断言 → 建议运行质量修复；导入有 `external_reference` → 建议登记外部引用；有步骤失败 → 建议重试失败的那一步；已到可发布状态 → 建议发起发布（含 L2 步骤）。最多 3 条，每条含可直接发起任务的 `kind` 与 `params`（只含标识符）以及一句说明；说明里的数字只能以占位符出现，由服务端填充。无模型时照常生成；模型至多润色说明文字，不生成条目。
  5. 接线：运行结束时把 `build_summary` 的结果写进 `Run.summary`，并随 `run.finished` 的 `summary` 下发。`run.finished` 由 `EventSink` 的实现 `RunEventSink`（WP11 的 `semantica/workbench/services/run_events.py`）发出——最自然的挂接点是让它接受一个可注入的小结构建函数，在发 `run.finished` 之前调用并把结果写进 `Run.summary`；若那里没有注入点，其次看 WP09 的组装根 `compose.py`（以关键字注入可选组件）。两处都只需加一个关键字参数（一行），不改 `engine.py` 的执行逻辑，按「允许清单外的小改动」记录。
  6. `semantica/workbench/routes/summary.py`：`GET /api/runs/{id}/summary`（返回 `Run.summary` 与已提交的反馈；运行未结束时 `summary` 为空）、`POST /api/runs/{id}/summary/feedback`（请求 `{verdict: helpful|not_helpful, reason_code?, note?}`）→ 存入新表 `run_feedback`，供评测集使用。
  7. 测试 `tests/workbench/services/test_summary_service.py`、`tests/workbench/routes/test_summary.py`：对六类回放夹具各算一次，断言与夹具里的步骤、用量一致；影响的对象不超过 5 条、建议不超过 3 条；用量缺失时 `missing_usage` 为真；接口返回与 `run.finished.summary` 逐项相同。
- **Files**: `semantica/workbench/services/summary.py`、`semantica/workbench/routes/summary.py`、`tests/workbench/services/test_summary_service.py`、`tests/workbench/routes/test_summary.py`。允许清单外的小改动：`semantica/workbench/services/run_events.py`（给 `RunEventSink` 加一个可注入的小结构建函数，一行）或 `semantica/workbench/services/run_engine/compose.py`（同理，仅当组装根才是合适的位置）、`semantica/workbench/db/migrations/030_templates_summary.sql`（已在本包归属清单里；运行反馈表已由 `001_init.sql` 按 Entity 29 建好，仅在确有缺列时新增），理由：这两个文件分属 WP11 与 WP09——前者是 `run.finished` 的唯一发出处，后者是为「后续工作包不改 `engine.py` 就能接入」设的组装根；迁移文件同上，仅在确有缺列时新增。
- **Parallel?**: 是——与 T167、T169 并行；T170 依赖本子任务。
- **Notes**: 反馈进入评测集（界面技能参考 §3.6）；本包只负责记录，评测集的使用在 WP23 的评测与 WP33 的固化里。
- **验证**: `pytest tests/workbench/services/test_summary_service.py tests/workbench/routes/test_summary.py -q`；把 `steps_skipped` 改成只数失败步骤后，「部分失败夹具的跳过数」用例必须变红。

### Subtask T169 – AI 发现：服务与路由

- **Purpose**: 在用户已经在看的页面上，用一句话告诉他「这里有什么值得注意的」，并给出可点开核对的依据。
- **Steps**:
  1. `semantica/workbench/services/findings.py` 的 `collect_findings(project_id, page_key, context) -> list[Finding]`：发现由确定性规则从项目已有工件得出，规则写成数据表；每条 `{id, code, severity, sentence, count, evidence[{artifact_hash, path, value, href}]}`。首批规则对应已有产物：质量报告的错误级与警告级断言、导入对账的 `external_reference` 与待命名术语、SHACL 违反、审计报告里未能执行的小节。
  2. 一句话由模板生成（两种语言），其中的数字以占位符出现并由服务端用 `count` 填充；不调用模型。没有发现时返回空列表，界面不出现发现条。
  3. `semantica/workbench/routes/findings.py`：`GET /api/projects/{id}/findings?page_key=…&snapshot_id=…` → `{findings[…], total}`；只读，L0。
  4. 「交给 AI 处理」不另造入口：前端把发现的依据对象作为选中集合调用 WP24 的 `POST /api/projects/{id}/delegate`（页内 AI 默认只读，要写就生成任务）。
  5. 测试 `tests/workbench/services/test_findings_service.py`、`tests/workbench/routes/test_findings.py`：有错误级断言时出现一条发现且 `count` 等于报告里的数；没有问题时列表为空；`evidence` 里的工件哈希能在工件库取到。
- **Files**: `semantica/workbench/services/findings.py`、`semantica/workbench/routes/findings.py`、`tests/workbench/services/test_findings_service.py`、`tests/workbench/routes/test_findings.py`。
- **Parallel?**: 是——与 T167、T168 并行。
- **Notes**: 「发现」必须是工具产物里已有的事实，不做预测、不打分；发现条不是横幅，不在页面上常驻。
- **验证**: `pytest tests/workbench/services/test_findings_service.py tests/workbench/routes/test_findings.py -q`；把规则表清空后，「有错误级断言时出现发现」用例必须变红。

### Subtask T170 – 前端：模板入口与结束小结

- **Purpose**: 让模板与小结出现在任务台里它们该在的位置，并且只渲染后端给出的数据。
- **Steps**:
  1. `workbench/src/features/console/templates/TemplateLauncher.tsx`：任务台侧栏底部（或命令面板）列出模板；选中后出现参数表单（来源、快照等选择器，只传标识符）→ 发起 → 出现**预填好的计划预览**（目标、预计步骤、要批准的工具、影响范围、标注为估计的耗时），动作是「开始执行」「先改计划」「取消」。
  2. `workbench/src/features/console/summary/RunSummary.tsx`：运行结束后出现在轨迹底部、替代输入旁路上方的空间：一个容器加 1px 分隔的数字行（做了多少、跳过多少、耗时、费用）；耗时格式与步骤行一致（10 秒内两位小数、1 分钟内取整秒、超过 1 分钟写成 `1m03s`）；费用缺失显示灰短横加「缺失」；部分完成不说「成功」。
  3. 「影响的对象」最多 5 条链接到管理台页面，加「查看全部」（打开完整列表）；「建议的后续」最多 3 条，每条一个按钮，点了直接发起任务；反馈是两个文字按钮（有用 / 没用）加原因选择。
  4. 数据只从折叠函数产出的视图模型里读 `summary`；组件不做任何计数。
  5. 组件测试放 `workbench/tests/console/templates/`、`workbench/tests/console/summary/`：由回放夹具驱动（顺利、部分失败、预算用完三类各一次）；断言小结数字与夹具里的 `run.finished.summary` 逐项相同。
  6. 夹具需要含小结数据：WP18 录制时小结还不存在——用 `semantica/workbench/tools/export_replay.py` 重录六类夹具（允许清单外的小改动，见 Files）。
- **Files**: `workbench/src/features/console/templates/**`、`workbench/src/features/console/summary/**`、`workbench/tests/console/templates/**`、`workbench/tests/console/summary/**`。允许清单外的小改动：`tests/workbench/replays/**`（重录六类夹具）、`workbench/src/features/console/runview/**`（在轨迹底部挂载小结的一行）、`workbench/src/features/console/queue/**` 或侧栏（挂载模板入口的一行）、`workbench/src/i18n/{en,zh}.json`，理由：夹具、轨迹与侧栏由 WP18、WP22 拥有，本包只能在它们的挂载点上加一行。
- **Parallel?**: 与 T171 并行；依赖 T167、T168 的接口形态。
- **Notes**: 重录夹具后 `pytest tests/workbench/test_replays.py -q` 必须仍然通过；夹具的事件结构哈希随之更新，这是预期行为（事件结构变了就要重录）。
- **验证**: `cd workbench && npm run test:console`；把小结组件改成自己数步骤行后，「小结数字与夹具 summary 逐项相同」用例在部分失败夹具上必须变红。

### Subtask T171 – 前端：AI 发现条与端到端用例

- **Purpose**: 把发现条挂到质量页，并用一条端到端用例把模板、小结、发现串起来。
- **Steps**:
  1. `workbench/src/features/inpage/finding/FindingStrip.tsx`：页面标题行下方，只在有发现时出现；一句话 + 计数 +「查看依据」（打开凭据预览，经 `GET /api/artifacts/{hash}`）+「交给 AI 处理」+ 关闭。带统一的「AI」来源标记（不靠颜色区分）；关闭后本次会话不再出现。
  2. 挂载在质量页（WP14 的 `workbench/src/features/quality/report/**`；本包已声明依赖 WP14，一行挂载）；入口不新增顶栏或浮动按钮。
  3. 点「查看依据」后看到的工件字段值与发现条上的计数相同。
  4. 组件测试放 `workbench/tests/inpage/finding/`：有发现、无发现、加载失败三态。
  5. `workbench/e2e/summary.spec.ts`：从模板发起任务看预填计划 → 让一次运行结束看小结 → 点一条「建议的后续」直接发起新任务 → 质量页的 AI 发现（计数与依据链接）。
- **Files**: `workbench/src/features/inpage/finding/**`、`workbench/tests/inpage/finding/**`、`workbench/e2e/summary.spec.ts`。允许清单外的小改动：`workbench/src/features/quality/report/**`（挂载发现条的一行）、`workbench/src/i18n/{en,zh}.json`，理由：质量页由 WP14 拥有，发现条只能挂在它的标题行下方。
- **Parallel?**: 与 T170 并行；依赖 T169 的接口形态。
- **Notes**: 「关闭」是否跨会话记住由实现者决定（默认只在当前会话生效），写进活动日志。
- **验证**: `cd workbench && npx playwright test e2e/summary.spec.ts`；把发现条改成无条件渲染后，「无发现时不出现发现条」那一步必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/services/test_templates_service.py tests/workbench/services/test_findings_service.py tests/workbench/services/test_summary_service.py -q
pytest tests/workbench/routes/test_templates.py tests/workbench/routes/test_findings.py tests/workbench/routes/test_summary.py -q
pytest tests/workbench/test_replays.py -q                                  # 重录夹具后仍须通过
cd workbench && npm ci && npm run build && npm run test:console
cd workbench && npx playwright test e2e/summary.spec.ts
```

夹具与数据：六类回放夹具（重录后含 `run.finished.summary`）；WP08 的虚构样本数据集；一个会让某一步被跳过的来源。全部是虚构数据，大模型在测试里不出现（小结与发现都是确定性生成）。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行：不用开发服务器、不用伪造接口。若 `package.json` 已有的测试脚本 glob 不覆盖新目录，按「允许清单外的小改动」加一个脚本并在活动日志记录。

既有测试不受影响：`pytest tests/workbench/test_replays.py -q`、`pytest tests/workbench/guard -q`、`pytest tests/test_python_support_policy.py -q` 仍然通过。

## Risks & Mitigations

- **小结在前端另算一份** → 组件只读视图模型里的 `summary`；用「小结数字与夹具 summary 逐项相同」的用例钉住，评审时看组件里有没有计数逻辑。
- **夹具与真实事件漂移（R-23）** → 重录六类夹具并更新事件结构哈希；`test_replays.py` 保持绿色。
- **模板的 `params` 混进路径或让某类任务绕过审批** → `params` 只含标识符且校验属于本项目；模板走与手工发起相同的创建入口，含 L2 步骤的模板有用例。
- **发现条变成常驻横幅或由模型编造** → 只在有发现时渲染；发现只来自规则表与已存工件，不调用模型。
- **并行工作包同时重录夹具或改动挂载点** → 重录只在最后合并时做一次并记录；挂载点只加一行。
- **反馈与计划来源没有实体或入口定义** → 新增迁移文件与一个关键字参数，均按「允许清单外的小改动」记录理由。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 卡片「独立测试」列出的六组 `pytest` 路径、`npm run test:console` 与 `npx playwright test e2e/summary.spec.ts` 全绿；`pytest tests/workbench/test_replays.py -q` 与 `pytest tests/workbench/guard -q` 仍然通过。
- [ ] 结束小结的数字与运行记录同值；「影响的对象」不超过 5 条、「建议的后续」不超过 3 条且每条可以直接发起任务；前端没有第二份计算。
- [ ] AI 发现带计数与依据链接，且计数与工件字段同值；从模板发起时出现预填计划且 `Plan.source` 为 `template`。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；没有渐变、模糊、表情符号图标。
- [ ] 已按演示清单向用户演示并留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP30/README.md`（含用户结论「通过 / 需返工」）；没有这份留档不得标记完成。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M3 第 5 步与 `spec.md` US12 场景 5、US11 场景 3 为底。

**演示前准备**：

- 构建与启动同上；`--workspace` 指向一个空的临时目录，演示结束后整目录删除。
- 身份：首次启动时终端打印的**建模者**密钥。
- 数据：WP08 的虚构样本数据集（放在仓库的 `tests/workbench/fixtures/`）；演示前先跑一次质量门，让项目里有一份带错误级断言的质量报告（第 8 行要用）；再准备一个会让某一步被跳过的来源（第 4 行要用）。
- 本地决策服务与对话模型都**不需要**：小结与发现是确定性生成的，无模型的脚本化模式即可走完全部步骤。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|---------|
| 1 | 在任务台侧栏点模板「对当前草稿运行质量门」 | 出现计划预览：目标、预计步骤、会用到的工具、影响范围、标注「估计」的耗时；来源标注为模板 | FR-116 |
| 2 | 点「开始执行」 | L0 步骤没有任何确认，直接开始；轨迹逐行出现（状态、标题、一行结论、耗时） | FR-107、FR-116 |
| 3 | 等运行结束 | 轨迹底部出现结果小结：数字行「做了 N · 跳过 N · 耗时 … · 费用 …」；数字与 `curl -H "X-API-Key: …" localhost:8765/api/runs/{id}/usage` 的返回相同（现场对照）；无模型运行的费用显示 0 或「缺失」，按实显示 | FR-111 |
| 4 | 用那个会让一步被跳过的来源再从模板发起一次 | 小结显示「跳过 N」，并用一句话交代跳过了什么（如「跳过的 4 个字段没有进入草稿」）；部分完成的运行不显示「成功」 | FR-111、C-003 |
| 5 | 看小结里的「影响的对象」 | 最多 5 条，每条可点进对应的工作台页面；旁边有「查看全部」，点开是完整列表 | FR-111 |
| 6 | 看小结里的「建议的后续」，点其中一条 | 最多 3 条；点了一条后直接连到一个新任务的计划预览或直接开始（按该任务的风险分级），不需要回到首页重新发起 | FR-111 |
| 7 | 点反馈「有用」或「没用」并选一个原因 | 提交成功；刷新页面后该运行的小结仍显示已提交的反馈 | FR-111 |
| 8 | 打开质量页（项目里有一份带错误级断言的质量报告） | 标题行下方出现发现条：一句话 + 计数 +「查看依据」+「交给 AI 处理」+ 关闭，带「AI」来源标记；点「查看依据」打开的工件里对应数值与计数相同；换一个没有问题的项目时不出现发现条 | FR-113 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP30/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」；截图或录屏放 `demos/WP30/`。**没有这份留档，工作包不得标记完成。**

**本包不演示的内容**：审批卡、队列、凭据面板、成本条的预算部分（WP21、WP22、WP28）；「问这份数据」「交给 AI…」「AI 应用的筛选」（WP24，第 8 行只点到「交给 AI 处理」的入口）；决策模型判断留痕（WP23）；回放查看器（WP18）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 小结组件里有没有任何计数或求和逻辑；接口返回与 `run.finished.summary` 是否同值。
2. 「建议的后续」的 `params` 是否只含标识符；点一条后续是否真的走了与手工发起相同的创建入口。
3. 发现条的计数能否在点开的工件里找到同一个值。
4. 重录后的六类夹具是否仍由真实运行导出（看 `manifest.json`），`test_replays.py` 是否绿色。
5. 部分完成的运行有没有被写成「成功」；用量缺失有没有被显示成 0。
6. `git diff --stat` 里允许清单之外的改动是否只有正文列出的挂载点与重录的夹具。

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
