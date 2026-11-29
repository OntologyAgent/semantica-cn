---
work_package_id: WP22
title: 任务台：队列、运行视图、凭据面板、运行条、计划预览与失败处理
dependencies:
- WP11
- WP18
- WP19
- WP20
- WP21
requirement_refs:
- FR-100
- FR-101
- FR-102
- FR-107
- FR-108
- FR-110
- FR-116
- FR-081
- FR-082
- NFR-006
- NFR-010
- NFR-011
- C-008
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T121
- T122
- T123
- T124
- T125
- T126
- T127
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: workbench/src/features/console/queue/
create_intent:
- semantica/workbench/services/queue.py
- semantica/workbench/routes/queue.py
- workbench/e2e/console.spec.ts
- tests/workbench/services/test_queue_service.py
- tests/workbench/routes/test_queue.py
execution_mode: code_change
owned_files:
- semantica/workbench/services/queue.py
- semantica/workbench/routes/queue.py
- workbench/src/features/console/queue/**
- workbench/src/features/console/runview/**
- workbench/src/features/console/plan/**
- workbench/src/features/console/failure/**
- workbench/src/features/console/evidence/**
- workbench/src/features/inpage/runstrip/**
- workbench/tests/console/queue/**
- workbench/tests/console/runview/**
- workbench/tests/console/plan/**
- workbench/tests/console/failure/**
- workbench/tests/console/evidence/**
- workbench/tests/inpage/runstrip/**
- workbench/e2e/console.spec.ts
- tests/workbench/services/test_queue_service.py
- tests/workbench/routes/test_queue.py
priority: P1
role: implementer
tags:
- M2
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP22 – 任务台：队列、运行视图、凭据面板、运行条、计划预览与失败处理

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

本工作包按界面技能做人在环上的主界面：四区并列（图标栏、任务队列、运行视图、凭据栏）；任务队列按状态分组；运行视图把轨迹、审批卡与输入框组合在一起；凭据面板跟随焦点步骤；计划预览；失败步骤的三问与转人工；管理台里的运行条与「需要你」徽标；在管理台以右侧非模态侧板出现时复用同一组组件。全部是**手写的 React 组件，由运行记录与事件渲染**，不由模型生成；组件测试与走查全部由回放夹具驱动。完成即满足：

- 六类夹具（顺利、部分失败、等待审批、超时停止、失败、预算用完）驱动：队列、轨迹、审批卡、凭据、预算五处同步变化，焦点落在正确位置；`npm run test:console` 通过。
- 「需要你」计数等于侧栏入口徽标数，也等于运行条徽标数——三处读的是同一个事实（`needs_you`）。
- 输入「生成并发布」出现计划预览（目标、预计步骤、要批准的工具、影响范围、标注为估计的耗时），点「开始执行」后 L0/L1 步骤没有任何确认。
- 失败步骤显示三问并可转人工；持所需角色者接手后，运行从下一步继续。
- 1280 以下按退让顺序：凭据栏变抽屉、队列进抽屉、审批卡吸顶；可访问性扫描无严重问题；`npx playwright test e2e/console.spec.ts` 通过。
- `GET /api/projects/{id}/queue` 与 `GET /api/projects/{id}/run-strip` 可用：`pytest tests/workbench/services/test_queue_service.py tests/workbench/routes/test_queue.py -q` 通过。

对应需求：FR-100、FR-101、FR-102、FR-107、FR-108、FR-110、FR-116、FR-081、FR-082、NFR-006、NFR-010、NFR-011、C-008、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 I-17、I-21、IC-18、IC-21、R-21、R-23，「运行状态机」「输入旁路按运行状态的处理」，以及 Test Strategy 里「回放」「计划预览」「失败、无进展与预算」「端到端」「可访问性」五行；`spec.md` 的 FR-100 至 FR-102、FR-107、FR-108、FR-110、FR-116、FR-081、FR-082、NFR-006、NFR-010、NFR-011，US4 与 US12 的验收场景；`contracts/rest-api.md` 的「运行（任务）」「线程（输入旁路）」，以及「页内 AI」里 `/queue` 与 `/run-strip` 两条；`contracts/sse-events.md` 的「快照与折叠函数」「水位、重连与重同步」「流的归属」「「需要你」的取值」；`contracts/openapi.yaml` 的 `QueueItem`、`Plan`、`Run`、`RunStep`；`research.md` 的 R6 与「人在环上返工」（H-06 事件自足、H-18 队列接口的字段与分组）；`quickstart.md` 的 M2 第 1、2、6、10 步。`agent-interaction-design.md` 的 §3、§4.4、§6.2 的队列项七态与凭据面板八种情况、§8.1 是只读参考，不复制进仓库。界面规则以 `workbench/DESIGN.md`（WP04）为准。

依赖的工作包已经交付了什么、本包如何接上：

- **视图模型与回放（WP18、WP11）**：`workbench/src/features/console/fold.ts` 是线上与回放共用的唯一折叠函数，产出 `console/model.ts` 的视图模型；夹具在 `tests/workbench/replays/**`，回放查看器在 `console/replays/**`。本包的组件只消费折叠结果，不自己从事件里拼状态。
- **已交付的组件**：运行头与步骤轨迹、成本条（WP11 的 `console/trace/**`），输入框与线程水合（WP20 的 `console/composer/**`、`console/thread/**`）。本包把它们组合起来，不改它们的内部行为。
- **审批卡（WP21）不在本包的声明依赖里**：合并了就直接用 `console/approval/**` 的 `ApprovalCard`；开工时若 WP21 尚未合并，`RunView` 先用一个最小占位接入——只显示折叠结果里的卡面状态与三问文字、不提供动作，属性形状与 `ApprovalCard` 一致——并在活动日志记录，WP21 合并后换成真实组件。
- **后端接口**：运行控制在 `routes/run_control.py`（WP16：`stop`、`resume`、`retry`、`handoff`、`takeover`、`abandon`），计划控制在 `routes/plans.py`（WP19：创建运行、`start`、`edit-plan`、`cancel`），工件预览是 `GET /api/artifacts/{hash}`（WP11），事件流用 WP10 的 `workbench/src/api/sse.ts`（带鉴权头的流式读取，按水位续传）。
- **身份（WP03、WP04）**：当前身份取自 `GET /api/identity`；预置的发布者同时具备评审者角色。

硬性约束：

- **开闭原则（C-001）**：后端只新增 `services/queue.py` 与 `routes/queue.py`（暴露 `router`，由 WP01 的自动发现注册，不改 `app.py`）；前端只新增归属目录。任务台路由在 `workbench/src/router.tsx` 的登记、文案键、把侧板挂进壳，都属于「允许清单外的小改动」，在 Files 行写明。
- **任务台组件手写，数字不经模型（I-17）**：步骤结论里的数字取自该步的结构化 `result`；计划预览里的耗时与费用恒标「估计」；队列摘要、计数与徽标都来自运行记录与事件。任何组件里都不调用模型。
- **需要人是运行级事实**：`needs_you` 的取值、队列分组与排序由服务端一处求值（T121）；前端只用折叠结果或接口给出的事实，不从运行状态自己推断「需不需要我」。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；组件内只写语义 token。深色只出现在任务队列栏（`--machine-*`），理由要在 `DESIGN.md` 里（WP04 已留位）。队列项高 56、间距 4；状态摘要 12px、最多三段；点串只出现在队列的状态摘要与运行头的元信息两处。
- **状态点只给需要行动或异常的状态上色**（需要你、失败、部分完成）；选中态只提亮度，没有彩色左侧条；完成的状态图标用中性灰，不上绿色。
- **每屏一个实心主按钮**：审批卡在场时是「批准并继续」，计划预览在场时是「开始执行」，否则是输入框的「跟进」。
- **凭据栏的顺序**：凭据面板在上，两张权限清单与预算条在下——后两者由 WP28 交付，本包留位不实现（FR-110）。队列栏给任务模板入口留位（FR-116，WP30）。
- 夹具、截图与演示数据一律虚构（C-004）；端到端只针对「构建产物 + 真实应用 + 临时工作区」。

本工作包**不做**：审批卡内部（WP21）、输入框与线程（WP20）、步骤行与成本条的内部规则（WP11）、折叠函数与夹具（WP18）、权限清单与预算条（WP28）、运行结束小结与任务模板（WP30）、「AI 发现」与页内入口（WP24、WP30）、计划与运行控制的后端语义（WP16、WP19）、「导出 CSV」与「在管理台打开完整产物」（契约只有最多 6 行的预览接口，见 Risks）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP11、WP18、WP19、WP20，须等它们合并进 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP22 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T121 – 队列与运行条的数据：`services/queue.py`、`routes/queue.py`

- **Purpose**: 队列分组、排序、状态摘要与「需要你」计数是运行级事实，由服务端一处从运行记录与事件求值，供任务台、侧栏入口与运行条共用。
- **Steps**:
  1. `semantica/workbench/services/queue.py`：纯函数 `group_of(run)`、`order_key(item)`、`summary_of(run)`，以及入口 `queue_view(conn, project_id, viewer)`，返回带 `as_of_seq`、`needs_you_count` 与五个分组的结构。分组优先级：`needs_you` 为真且 `status` 不是 `paused` → `needs_you`；`paused` → `paused`；`running`、`replanning` → `running`；`queued` → `queued`；其余今天结束的 → `finished_today`。`needs_you` 的取值逐行照 `contracts/sse-events.md`「「需要你」的取值」一表，不另写一份。
  2. `QueueItem` 按 `contracts/openapi.yaml` 的字段：`run_id`、`title`、`status`、`group`、`summary`、`waiting_since`、`can_handle`。`summary` 是「状态 · 进度 · 原因」最多三段，三段都取自服务端事实（状态词查固定词表；进度由游标与计划步数；原因取 `pause_reason`、`stop_reason` 或等待的原因）。`title` 取 `Run.title`（它在计划预览之前就有，不依赖计划）。`waiting_since` 在需要你与已暂停时是开始等待的时刻，其余是开始时刻——尚未开始的排队运行还没有开始时刻，带的是受理时刻 `Run.created_at`。
  3. 排序：「需要你」按等待时间从早到晚，其余按开始或结束时间倒序。`can_handle` 按查看者算：是合格批准者、是持所需角色的接手人，或是可以放弃的作者。
  4. `run_strip_view(conn, project_id, viewer)`：正在跑的任务摘要（标题、第几步共几步）与 `needs_you_count`（含计划预览、等待审批、已暂停、已转人工、可继续的已停止与失败）。
  5. `semantica/workbench/routes/queue.py` 暴露 `router`：`GET /projects/{project_id}/queue` 与 `GET /projects/{project_id}/run-strip`，都是 L0，经 `current_identity`；响应带 `as_of_seq`。
  6. `tests/workbench/services/test_queue_service.py`：表驱动覆盖运行状态的全部取值到分组与计数；对六类夹具回放到的关键事件编号，断言 `queue_view` 给出的 `needs_you` 等于该运行最近一条 `run.updated` 事件里的 `needs_you`。`tests/workbench/routes/test_queue.py`：未带密钥 401、跨项目 404、响应带 `as_of_seq`。
- **Files**: `semantica/workbench/services/queue.py`、`semantica/workbench/routes/queue.py`、`tests/workbench/services/test_queue_service.py`、`tests/workbench/routes/test_queue.py`。
- **Parallel?**: 是——与前端各子任务并行（前端先用夹具折出同样的数据）。
- **Notes**: 响应信封（`as_of_seq`、`needs_you_count`、五个分组恒存在且空组为空数组）在契约里只写了对象类型，字段名由实现者定并补进 `contracts/openapi.yaml`。已暂停的运行 `needs_you` 为真却落在独立的「已暂停」组，所以徽标数等于「需要你」与「已暂停」两组之和——`run-strip` 的说明明确把已暂停计入；若评审要求严格按 FR-101 的字面（「需要你」组的数量等于徽标数），把 `paused` 并入「需要你」组即可，判定函数只有一处。界面语言如何传给队列接口文档未写，由实现者实测后定，判定标准：中英切换后队列摘要与运行头元信息同步切换，做不到就在活动日志如实标注。
- **验证**: `pytest tests/workbench/services/test_queue_service.py tests/workbench/routes/test_queue.py -q`；把 `group_of` 里 `paused` 的分支删掉，「预算用完」夹具的分组用例必须变红。

### Subtask T122 – 任务队列组件

- **Purpose**: 左栏是签名元素（深色），回答「有哪些任务、到哪一步了、哪个在等我」。
- **Steps**:
  1. `workbench/src/features/console/queue/` 下建 `TaskQueue.tsx` 与 `TaskListItem.tsx`：五组固定顺序（需要你、正在跑、排队、已暂停、今天跑完的）；空组显示一句空态（首次使用、无结果、已清空三种分得清，错误不折叠成空态）；分组标签 12px。
  2. 每项高 56、间距 4、两行：标题 14px/500；状态摘要 12px，直接显示服务端的 `summary`（最多三段），旁边带等待或开始的时刻。「需要你」置顶。
  3. 状态点：只有需要你、失败、部分完成上色（用 `--machine-*` 的三个状态色）；进行中、排队、已停止、完成不用色。选中态只提亮度，没有彩色左侧条。
  4. 深色区只用 `--machine-*` 语义 token（底、浮起、线、三级文字、三个状态色）；正文对比度不低于 4.5:1，状态点不低于 3:1。
  5. 数据：初次取 `GET /api/projects/{id}/queue`；订阅项目流，收到 `run.updated`、`proposal.updated` 或其他进项目流的 `run.*` 事件后重取，按 `as_of_seq` 丢弃旧响应；回放时直接用折叠函数的输出。点选一项即切换运行视图。
  6. 五态与七态齐全；队列项的七种状态（需要你、进行中、排队、失败、部分完成、已停止、完成）各一个用例，输入取自夹具。
- **Files**: `workbench/src/features/console/queue/**`、`workbench/tests/console/queue/**`。允许清单外的小改动：`workbench/src/i18n/**`（组名与空态文案）；若 WP04 的 `styles/tokens.css` 没有 `--machine-*` 这组变量，补上它，理由：深色队列是设计规范预先留下的签名元素。
- **Parallel?**: 是——与 T121 并行（夹具先行）。
- **Notes**: 深色队列的理由必须能在 `DESIGN.md` 里找到；WP04 没写的话补一行豁免理由，属于 WP04 文件的小改动（记录理由）。
- **验证**: `cd workbench && npm run test:console`：「等待审批」夹具折到 `run.suspended` 之后，「需要你」组出现 1 项且摘要不超过三段；把状态点改成全部上色，「完成」项的用例必须变红。

### Subtask T123 – 运行视图与凭据面板

- **Purpose**: 中栏回答「这个任务在做什么、需要我做什么」，右栏回答「它凭什么」；两栏靠焦点步骤连起来。
- **Steps**:
  1. `workbench/src/features/console/runview/` 下建 `RunView.tsx`：组合 WP11 的运行头与轨迹、成本条，审批卡（WP21 的组件，未合并时用最小占位），WP20 的输入框，以及本包的计划预览与失败面板。水合顺序固定：一次 `GET /api/runs/{id}` 取运行快照（`RunSnapshot`：运行、步骤、工具调用、线程消息与水位 `last_event_seq`，全部带同一个 `as_of_seq`，并含按查看者计算的当前提案）→ 交给折叠函数 → 以水位订阅 → 丢弃编号不大于水位的事件。
  2. `ConsoleLayout.tsx`：图标栏 56、队列 240（深色）、运行视图不小于 640、凭据栏 320（1280 至 1439 时 280）。响应式：1440 及以上四区并列；1280 至 1439 凭据栏收到 280；980 至 1279 凭据栏变成运行视图里的抽屉或页签、队列收到 200；窄于 980 单列，顶部页签切换队列、运行、凭据，队列进抽屉，审批卡吸顶，输入旁路固定在底部；窄于 640 步骤行两行化，审批卡的三个动作纵向堆叠、批准按钮高 44。容器查询挂在画布上，不按视口。
  3. `workbench/src/features/console/evidence/` 下建 `EvidencePanel.tsx`：维护焦点步骤（点击步骤或审批卡时切换；审批卡出现时自动切到它的依据工件）。「凭什么」里的工件链接与步骤的产物链接都调 `GET /api/artifacts/{hash}`，渲染表头加最多 6 行；`truncated` 为真时注明「另外 N 条结构相同」（N 是 `total_rows` 减去已显示的行数）；`redacted` 为真时标注已脱敏；带新鲜度戳「截至 HH:MM」。
  4. 八种情况：正常；0 条（「这一步没有产生名单」加原因，不画空表）；1 条（直接展开字段，不用表头）；超长文本（截到 3 行，展开看全文）；超过 1,000 行（只给预览并说明完整列表另开）；字段缺失（灰短横，不留空白）；加载失败（三问加「重试」，保留已加载的部分）；产物有新版本（标「已更新到第 N 版」，可对比）。
  5. 双向可回溯（NFR-010）：每个结论行里的产物链接把焦点步骤设为该步并在凭据栏打开工件；凭据面板的「回到第 N 步」把焦点与滚动位置带回产生它的步骤。焦点步骤写进地址（沿用 WP11「运行编号与步骤号写进地址」的做法）。
  6. 任务台路由：在 `workbench/src/router.tsx` 登记四区页面；地址里带运行编号时直接打开该运行。
- **Files**: `workbench/src/features/console/runview/**`、`workbench/src/features/console/evidence/**`、`workbench/tests/console/runview/**`、`workbench/tests/console/evidence/**`。允许清单外的小改动：`workbench/src/router.tsx`（任务台路由），理由：新页面必须在路由里登记；`workbench/src/i18n/**`，理由：文案必须走国际化。
- **Parallel?**: 否——依赖 T122（选中项驱动运行视图）；可与 T124、T125 交错进行。
- **Notes**: 凭据栏里权限清单与预算条的位置留给 WP28。渲染器由产物类型决定：默认表格，另有列表、键值、图表三种，按 `GET /api/artifacts/{hash}` 返回的 `kind` 选；没有对应渲染器的类型退回表格并说明。
- **验证**: `cd workbench && npm run test:console`：「部分失败」夹具里点某一步的结论行，凭据面板显示该步的工件且「回到第 N 步」可用；八种情况各一个用例；把「审批卡出现时切到它的依据工件」去掉，「等待审批」夹具的用例必须变红。

### Subtask T124 – 计划预览

- **Purpose**: 代价高的任务先让人看清要做什么、要批准什么、大概多久，再决定开不开始。
- **Steps**:
  1. `workbench/src/features/console/plan/` 下建 `PlanPreview.tsx`：数据取 `GET /api/runs/{id}/plan`（回放时取 `plan.proposed` 事件折出的同一结构）。显示目标（一句）、预计步骤（每步标题，`requires_approval` 为真的步骤标「需要你批准」）、会用到的工具、影响范围（`impact` 里的对象数）、耗时与费用（`estimates`，恒带「估计」字样，不与实测混排；`cost` 为空显示灰短横）。
  2. 三个动作：「开始执行」调 `POST /api/runs/{id}/start`；「先改计划」是卡内表单，调 `POST /api/runs/{id}/edit-plan`（带 `text` 或 `params`），重新计划后回到预览；「取消」调 `POST /api/runs/{id}/cancel`。实心按钮是「开始执行」。
  3. 含 L3 步骤时：「开始执行」后创建计划类提案并进入 `waiting_approval`，卡片由 WP21 的审批卡渲染（`kind` 为 `plan`；WP21 未合并时是最小占位，只显示状态），两名互不相同的评审者批准后才开始；计划指纹变化后旧批准失效、需重批。界面只如实显示服务端下发的卡片状态。
  4. L0/L1 任务不出现计划预览：计划折叠成轨迹第一行（`source` 为 `scripted`、`template`、`model` 都一样）。发起入口：任务台输入框在没有在看的运行时发起一个新运行（`POST /api/projects/{id}/runs`，`trigger` 为 `console`，带 `instruction`）；怎么从一句话得到计划由 WP19 决定，本包不解析自然语言，解析不了时把接口的错误原样显示。
  5. 同一组件在管理台侧板里复用（T126）：加 `compact` 属性，只改尺寸不改结构。
- **Files**: `workbench/src/features/console/plan/**`、`workbench/tests/console/plan/**`。允许清单外的小改动：`workbench/src/i18n/**`，理由：文案必须走国际化。
- **Parallel?**: 是——与 T125 并行。
- **Notes**: `estimates.is_estimate` 恒为真；若服务端漏标，前端照样标「估计」并把它记为缺陷，不得静默。运行处于 `planning` 时归入「需要你」。计划阶段在输入旁路里追加的要求会并入计划并重新出预览（WP20 的后端行为），本包只负责收到新的 `plan.proposed` 后刷新预览。
- **验证**: `cd workbench && npm run test:console`：计划预览的用例断言「估计」字样与需要批准的步骤标记，把「估计」去掉必须变红；端到端里发起一个 L0/L1 任务，断言全程没有出现计划预览面板。

### Subtask T125 – 失败步骤的三问与转人工

- **Purpose**: 一步失败时默认不动作、保留现场，并让人知道接下来能做什么。
- **Steps**:
  1. `workbench/src/features/console/failure/` 下建 `FailurePanel.tsx`：在失败的步骤行展开处显示三问——发生了什么（`Run.error` 的 `code`、`message` 与该步的 `result`）、为什么（尝试了几次 `attempts`——它是尝试总次数，首次计 1，最多 4；以及最后一次的错误）、能做什么（动作）。
  2. 三个动作：「重试」调 `POST /api/runs/{id}/steps/{seq}/retry`；「改参数」是卡内表单，调同一端点并带 `params`；「转人工」调 `POST /api/runs/{id}/steps/{seq}/handoff`。`error.retryable` 为假时「重试」不可用并写明原因。
  3. 转人工之后：收到 `run.handed_off` 后运行进入「已转人工」并出现在「需要你」，轨迹写明所需的角色（事件里的 `required_role`）。持所需角色的人看到「接手完成」（调 `POST /api/runs/{id}/takeover`），成功后运行从下一步继续；作者看到「放弃」（调 `POST /api/runs/{id}/abandon`）。没有所需角色的人两个按钮都不可用并写明原因；接口返回 403 时把错误信息原样显示在面板内。
  4. 权限不足导致的失败：步骤标「权限不足」并写明缺少的角色；只读的其余步骤照常继续（按服务端的事件显示，前端不自行决定跳过哪一步）。
  5. 部分完成的步骤：结论行写明成功多少、跳过多少（数字来自 `result`），被跳过的对象在后面的步骤或审批卡里有交代。
- **Files**: `workbench/src/features/console/failure/**`、`workbench/tests/console/failure/**`。允许清单外的小改动：`workbench/src/i18n/**`；在 WP11 的步骤行展开处挂一个插槽（`console/trace/**` 的一两行），理由：失败面板是步骤的展开内容。
- **Parallel?**: 是——与 T124 并行。
- **Notes**: 指向治理页的「权限不足」链接在 WP28 交付治理页后再接上；本包先以文字说明缺少的角色，不放假链接。重试策略是运行引擎的行为（WP09）：重试计划 `(0, 2, 4, 8)` 秒，`max_retries = 3` 不含首次执行，即最多 4 次尝试；面板只显示 `attempts`，不在前端另算重试次数。
- **验证**: `cd workbench && npm run test:console`：「失败」夹具里失败步骤显示三问与三个动作；以非所需角色渲染，「接手完成」不可用且有原因；端到端的转人工用例里，接手后 `GET /api/runs/{id}/steps` 显示游标已越过该步；把失败面板的三问去掉一个，用例必须变红。

### Subtask T126 – 运行条与管理台侧板

- **Purpose**: 人不必守在任务台：在管理台的任何页面都能看到有任务在跑、需要人时有徽标，点开就是同一组组件。
- **Steps**:
  1. `workbench/src/features/inpage/runstrip/` 下建 `RunStrip.tsx`：有任务在跑时出现在画布底部，内容是正在跑任务的摘要、「停止」（调 `POST /api/runs/{id}/stop`，始终可达）与「查看」（打开侧板）；`needs_you_count` 大于 0 时显示徽标。数据取 `GET /api/projects/{id}/run-strip`，订阅项目流后重取。没有任务在跑且不需要人时不渲染。
  2. 吸底不遮挡：页面根容器加等于运行条高度的滚动内边距与 `scroll-padding-bottom`；端到端断言任意可聚焦元素滚进视口时不被运行条盖住。
  3. `workbench/src/features/console/runview/` 下建 `RunSidePanel.tsx`：右侧非模态侧板，宽 400（320 至 480），内容是紧凑版的运行头、步骤轨迹、审批卡、成本条，不放任务队列和凭据栏。它直接复用 T123 的组件（传 `compact`），不复制一份实现。
  4. 打开侧板的三个入口：「交给 AI…」（WP24 接入）、运行条的「查看」、侧栏「AI 任务」的计数入口（入口本身在 WP04 的壳里，本包只提供打开函数）。侧板可用 `Esc` 关闭，关闭后焦点回到打开它的控件。
  5. 退让：侧板打开时画布等于视口减导航减侧板；画布放不下页面的最小宽度时，按 `DESIGN.md` 的顺序退让（导航折成图标栏 → 侧板收成从「需要你」入口打开的 Sheet、审批卡置顶 → 表格转两行列表）。本包负责侧板自身的打开、收起与置顶审批卡；导航与表格的退让沿用 WP04。
- **Files**: `workbench/src/features/inpage/runstrip/**`、`workbench/tests/inpage/runstrip/**`、`workbench/src/features/console/runview/**`、`workbench/tests/console/runview/**`。允许清单外的小改动：把 `RunSidePanel` 挂进管理台壳（WP04 的 `workbench/src/shell/**` 或 `App.tsx`），理由：侧板的宿主是壳；`workbench/src/i18n/**`，理由：文案必须走国际化。
- **Parallel?**: 否——依赖 T123。
- **Notes**: 侧栏入口上的徽标数字由壳读取运行条数据（同一个 `GET /api/projects/{id}/run-strip`），不要在壳里另算。
- **验证**: `cd workbench && npm run test:console`：「等待审批」夹具下队列计数、侧栏徽标、运行条徽标三处数字相等；端到端里把焦点移到页面最后一个可聚焦控件，断言它的底边在运行条顶边之上；把滚动内边距去掉，这条断言必须变红。

### Subtask T127 – 回放走查、窄屏退让与端到端

- **Purpose**: 五处同步、焦点、徽标相等、窄屏退让是任务台的硬指标，钉成会失败的检查。
- **Steps**:
  1. 走查六类夹具：逐事件步进，断言队列、轨迹、审批卡、凭据、预算五处在每个关键事件后同步变化；审批卡出现时焦点落在标题，步骤更新不抢焦点；用户往上翻时不自动滚动，并在底部提示「有新步骤」。
  2. 把走查用到的数据与断言固化进 `workbench/tests/console/**` 的各组件目录，纳入 `npm run test:console`。
  3. `workbench/e2e/console.spec.ts`（构建产物、真实应用、临时工作区；三个预置身份的密钥从首次启动的终端输出捕获）：输入「生成并发布」→ 计划预览 →「开始执行」→ L0/L1 步骤无确认 → 停在发布前 → 点开一步看凭据面板 → 让一步失败并「转人工」→ 换持所需角色的密钥「接手完成」→ 运行从下一步继续；窄屏下凭据栏变抽屉、队列进抽屉、审批卡吸顶；在管理台里打开侧板，断言侧板里的审批卡与任务台里是同一个组件（DOM 结构相同）。
  4. 可访问性：任务台页面乘可达状态乘四档宽度（375、768、1024、1440）无严重问题；脚本断言无横向滚动、侧板打开时焦点不被遮挡。
  5. 按「演示清单」向用户演示，写 `kitty-specs/ontology-workbench-01M8K940/demos/WP22/README.md`。
  6. 「需要你」计数时延（NFR-010）：端到端里断言从 `approval.required`（或 `run.updated`）事件到队列计数、侧栏徽标与运行条徽标更新的时间差各 ≤ 1 秒，且三处数字相等。
- **Files**: `workbench/e2e/console.spec.ts`、`kitty-specs/ontology-workbench-01M8K940/demos/WP22/**`。允许清单外的小改动：可访问性扫描的状态清单（WP04 的脚本或其配置），理由：任务台的状态是本包新增的可达状态。
- **Parallel?**: 否——最后做。
- **Notes**: 预算一处在本包验证到视图模型与轨迹、队列的呈现（`run.paused` 原因为 `budget_exhausted` 时进入「已暂停」、轨迹写「已暂停 · 预算用完」、计数加一）；预算条组件在 WP28 交付，届时把第五处的断言补到预算条上。让一步失败的办法由实现者实测后定，判定标准：不改代码、不改上游、在临时工作区里可复现（例如登记一个随后被移走的来源文件）。
- **验证**: `cd workbench && npm run test:console && npx playwright test e2e/console.spec.ts && npm run test:a11y`；把徽标的取数改成各算各的，三处徽标相等的用例必须变红。

## Test Strategy

先跑回放，再碰真实运行。按模块运行；任务台组件测试与走查全部由回放夹具驱动，不手写假状态；端到端只针对「构建产物 + 真实应用 + 临时工作区」，不用开发服务器、不用伪造接口：

```bash
pytest tests/workbench/test_replays.py -q                                                   # 六类夹具仍有效
pytest tests/workbench/services/test_queue_service.py tests/workbench/routes/test_queue.py -q
cd workbench && npm ci && npm run build
cd workbench && npm run test:console                                                        # 五处同步、焦点、徽标相等
cd workbench && npx playwright test e2e/console.spec.ts
cd workbench && npm run test:a11y                                                           # 任务台页面乘可达状态乘四档宽度
```

夹具与数据：`tests/workbench/replays/**` 的六类夹具（前后端共用同一份文件，不复制）；真实运行用虚构的小样本数据集与三个预置身份的密钥（从首次启动的终端输出捕获）。

既有测试不受影响：`pytest tests/workbench/routes/test_run_control.py tests/workbench/routes/test_plans.py -q` 与 `cd workbench && npx playwright test e2e/trace.spec.ts e2e/approvals.spec.ts e2e/composer.spec.ts e2e/replays.spec.ts` 仍然通过。

## Risks & Mitigations

- **六类夹具的「预算」一处需要预算条，而预算条在 WP28** → 本包把预算验证到视图模型与轨迹、队列的呈现；WP28 交付后补第五处的断言。
- **「需要你」组与「已暂停」组的关系有两种读法** → 判定函数只有服务端一处，取舍只改一行；见 T121 的 Notes。
- **审批卡（WP21）尚未合并** → 用最小占位接入并记入活动日志；占位不得提供任何动作，WP21 合并后必须换成真实组件（评审时确认）。
- **手写假状态混进来** → 所有组件测试的输入必须是夹具文件；评审时搜测试目录里内联的事件对象。
- **可访问性的两处硬指标：深色队列的对比度、运行条不遮挡焦点** → 队列只用 `--machine-*` 的三级文字色并在扫描里加对比度检查；页面加滚动内边距并用端到端断言兜住（T126）。
- **完整产物没有接口（契约只有 6 行预览）** → 本包不做「导出 CSV」与「在管理台打开」，在交付报告里如实写出；若实现中发现已有完整工件接口，再按「允许清单外的小改动」接上。

## Definition of Done

- [ ] 七个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/services/test_queue_service.py tests/workbench/routes/test_queue.py -q`、`npm run test:console`、`npx playwright test e2e/console.spec.ts`、`npm run test:a11y` 全绿；`pytest tests/workbench/test_replays.py -q` 仍通过。
- [ ] 六类夹具的走查结论（五处同步、焦点位置、三处徽标相等）记入活动日志。
- [ ] 深色队列作为签名元素的理由与 1280 以下的响应式特例，在 `DESIGN.md` 里能找到。
- [ ] 已按演示清单向用户演示，`demos/WP22/README.md` 留档并有用户结论（C-010）；没有留档不得标记完成。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；允许清单外的改动都有理由记录。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物加真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再以 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M2 第 1、2、6、10 步为底。

**演示前准备**

```bash
cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && uv pip install -e ".[workbench]"
cd workbench && npm ci && npm run build && cd ..
SEMANTICA_WORKBENCH_ROOT="$(mktemp -d)/demo" semantica-workbench --port 8765 --no-browser
```

- 密钥：首次启动在终端打印建模者、评审者、发布者三个预置身份的密钥（只打印一次）。发起任务与转人工用**建模者**；接手完成要用**持有所需角色的那把**（发布那一步是发布者）。
- 数据：按 `quickstart.md` 的 M1 建一个虚构项目（基础 IRI `https://example.org/demo/`），登记虚构小样本数据集并运行一次生成。为了让队列五组都有内容，演示前先发起几个任务：一个跑完（今天跑完的）、一个停在发布前（需要你）、一个发起后还没轮到（排队）、一个正在跑（正在跑）。
- 模型与服务：全程是无模型的脚本化模式，**不需要对话模型，也不需要本地决策服务**。
- 「已暂停」一组：无模型模式下费用恒为 0，真实预算不会用满——用回放查看器打开「预算用完」夹具来演示（预算条本身在 WP28）。
- 让一步失败：按 T127 的 Notes 在临时工作区里准备一个可复现的失败来源（例如登记后移走的来源文件）。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|----------------------------|----------|
| 1 | 以建模者密钥打开任务台（窗口 1440 宽） | 四区并列：图标栏、深色的任务队列、运行视图、右侧凭据栏；没有聊天记录流 | FR-100、FR-082 |
| 2 | 看任务队列 | 五组依次是「需要你」「正在跑」「排队」「已暂停」「今天跑完的」；「需要你」置顶；每项两行，状态摘要不超过三段并带时刻；只有需要你、失败、部分完成的项有状态点颜色 | FR-101 |
| 3 | 在输入框输入「生成并发布」 | 出现计划预览：目标、预计步骤、「发布」一步标着「需要你批准」、影响范围、带「估计」字样的耗时 | FR-107 |
| 4 | 点「开始执行」 | 生成与质量检查这些步骤直接执行，没有任何确认；运行停到「发布」之前才出审批卡，且键盘焦点落在卡片标题上 | FR-107、FR-104 |
| 5 | 点开运行里的某一步，再点它结论里的产物链接 | 运行头显示标题、运行编号、触发方式、开始时间，右上角「停止」始终可见；右侧凭据面板切到该步的工件：表头加最多 6 行、「另外 N 条结构相同」、「截至 HH:MM」；点「回到第 N 步」回到那一步 | FR-102、NFR-010 |
| 6 | 运行停在发布前时，看队列顶部、侧栏「AI 任务」入口、页面底部的运行条 | 三处的「需要你」数字完全相同；运行条出现在管理台每个页面的底部，带「停止」「查看」 | FR-101、FR-113 |
| 7 | 让一步失败，再点「转人工」 | 该步显示三问（发生了什么、为什么、能做什么）与「重试」「改参数」「转人工」；转人工后运行标「已转人工」并进入「需要你」；换发布者密钥点「接手完成」，运行从下一步继续 | FR-108 |
| 8 | 在管理台的类表页点运行条的「查看」 | 右侧非模态侧板里是紧凑的运行头、轨迹、审批卡、成本条，没有队列和凭据栏；画布变窄时导航折成图标栏 | FR-100 |
| 9 | 把窗口依次调到 1280、980 以下、640 以下 | 顺序是凭据栏先变抽屉，再队列进抽屉，审批卡吸顶，输入框固定在底部；全程没有横向滚动条；运行条不盖住正在操作的控件 | FR-082、NFR-006 |
| 10 | 打开回放查看器，步进「预算用完」夹具 | 运行在安全点暂停；队列把它放进「已暂停」；轨迹写「已暂停 · 预算用完」；「需要你」计数加一 | FR-109、NFR-011 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP22/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论（「通过」或「需返工」）；截图或录屏放 `demos/WP22/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：审批卡九态的逐态细节（WP21）；输入旁路里追加要求与追问的处置（WP20）；凭据栏里的两张权限清单、预算条与提额（WP28）；运行结束小结与任务模板（WP30）；「交给 AI…」「问这份数据」（WP24）；预算用满后的提额出路（WP28）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 组件测试的输入是否全部来自夹具文件；有没有内联的手写事件对象。
2. 队列分组与「需要你」计数是否只有服务端一处求值；三处徽标读的是不是同一个数。
3. 计划预览的估计值是否恒带「估计」；L0/L1 任务是否真的没有计划预览与确认。
4. 转人工到接手完成的链路：角色不符时按钮不可用并有原因；接手后游标越过该步。
5. 窄屏退让的顺序与运行条是否遮挡焦点（看端到端断言与截图）；侧板是否复用同一组组件（没有第二份实现）。
6. `demos/WP22/README.md` 是否齐全，用户结论是否为「通过」。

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
