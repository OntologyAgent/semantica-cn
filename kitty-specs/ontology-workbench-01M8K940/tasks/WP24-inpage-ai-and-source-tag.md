---
work_package_id: WP24
title: 页内 AI 入口与来源标记
dependencies:
- WP14
- WP19
- WP22
requirement_refs:
- FR-113
- FR-114
- FR-079
- NFR-006
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T134
- T135
- T136
- T137
- T138
- T139
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: workbench/src/features/inpage/entry/
create_intent:
- semantica/workbench/services/inpage.py
- semantica/workbench/services/view_state.py
- semantica/workbench/repositories/view_states.py
- semantica/workbench/routes/inpage.py
- workbench/src/features/inpage/inpage.css
- workbench/e2e/inpage.spec.ts
- tests/workbench/services/test_inpage_service.py
- tests/workbench/services/test_view_state_service.py
- tests/workbench/routes/test_inpage.py
execution_mode: code_change
owned_files:
- semantica/workbench/services/inpage.py
- semantica/workbench/services/view_state.py
- semantica/workbench/repositories/view_states.py
- semantica/workbench/routes/inpage.py
- workbench/src/features/inpage/entry/**
- workbench/src/features/inpage/ask/**
- workbench/src/features/inpage/source/**
- workbench/src/features/inpage/filter/**
- workbench/src/features/inpage/inpage.css
- workbench/tests/inpage/entry/**
- workbench/tests/inpage/ask/**
- workbench/tests/inpage/source/**
- workbench/tests/inpage/filter/**
- workbench/e2e/inpage.spec.ts
- tests/workbench/services/test_inpage_service.py
- tests/workbench/services/test_view_state_service.py
- tests/workbench/routes/test_inpage.py
priority: P2
role: implementer
tags:
- M2
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP24 – 页内 AI 入口与来源标记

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

本工作包让 AI 出现在用户已经在工作的地方：选中后「交给 AI…」（选中对象作为第 0 步凭据生成计划预览）、「问这份数据」（带当前视图上下文的一句结论加依据链接）、AI 应用的筛选（可见、可撤销、写进地址）、统一的「AI」来源标记。页内 AI 默认只读，要写就生成任务；没有常驻聊天侧栏，入口挂在已有的位置。完成即满足：

- 类表选中 3 个类点「交给 AI…」：右侧板的计划预览把这 3 个类（类型、标识、所属快照）列为第 0 步凭据并纳入依据校验，agent 不需要自己去找对象。
- 「问这份数据」给一句结论加依据链接，并标明基于哪个视图；回答不了就直说。
- AI 应用的筛选可一键撤销并恢复原状；筛选与标记写在地址里，刷新或换会话后仍在。
- 页内写操作被转成任务而不是直接执行：任何页内入口都不直接改业务对象。
- 统一的「AI」来源标记是文字标签，不靠颜色区分，带可访问名。
- `pytest tests/workbench/services/test_inpage_service.py tests/workbench/services/test_view_state_service.py tests/workbench/routes/test_inpage.py -q` 与 `npx playwright test e2e/inpage.spec.ts` 通过；可访问性扫描无严重问题。

对应需求：FR-113、FR-114、FR-079、NFR-006、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 I-18、IC-19，以及 Test Strategy 的「页内 AI」「端到端」「可访问性」三行；`spec.md` 的 US11 与 FR-113、FR-114、FR-079、FR-082；`contracts/rest-api.md` 的「页内 AI」「线程（输入旁路）」，以及 `GET /threads/{id}/messages` 样例里 `sources` 的形态；`contracts/openapi.yaml` 的 `/projects/{project_id}/ask`、`/delegate`、`MessagesResponse`、`Message`；`contracts/sse-events.md` 的 `thread.message` 与线程流；`data-model.md` 的 Entity 13、14（线程挂在页面上：`scope` 为 `page`，`(project_id, page_key)` 唯一）；`research.md` 的 R6 与「人在环上返工」的 H-14；`quickstart.md` 的 M2 第 8 步。`agent-interaction-design.md` 的 §5 与 §11 的 P0 清单是只读参考，不复制进仓库。

依赖的工作包已经交付了什么、本包如何接上：

- **任务台与侧板（WP22）**：`workbench/src/features/console/runview/` 里的 `RunSidePanel` 是右侧非模态侧板，`console/plan/` 里的 `PlanPreview` 是计划预览。「交给 AI…」打开的就是它们，本包不另做一份。
- **计划与编排（WP19）**：`POST /api/projects/{id}/runs` 创建运行，计划在 `agent/planner.py` 里产生。页内委托只负责把选区显式传进去。
- **线程（WP20）**：`repositories/threads.py` 与 `services/thread.py` 已支持挂在页面上的线程；回答由线程服务生成，带 `sources`，整段下发。
- **页面（WP14）**：类表、属性表、质量报告页在 `workbench/src/features/ontology/**` 与 `workbench/src/features/quality/report/**`；本包的入口要挂到这些页面的标题行、批量操作栏与筛选行。WP14 不在本包的声明依赖里：开工时若这些页面尚未合并，入口组件先用组件测试驱动（传入选区、视图上下文与回调），挂载与端到端等 WP14 合并后再做，并记入活动日志；补齐之前不得标记完成。
- **产物预览（WP11）**：依据链接打开的脱敏预览是 `GET /api/artifacts/{hash}`。

硬性约束：

- **没有常驻聊天侧栏（FR-082）**：不加顶栏、不加浮动按钮；入口只在标题行、批量操作栏、筛选行。
- **页内 AI 默认只读（I-18）**：对业务对象的改动一律生成任务，进入风险分级流程；只有视图状态（筛选、排序、选中）允许就地改动，且必须可见、可撤销、带来源标记。
- **撤销的原状由服务端记录**（H-14）：不靠前端缓存；只对视图状态提供撤销，批量的业务改动不算页面状态。
- **来源标记不靠颜色区分**；标记与筛选条件一起写进地址。
- **选中对象是显式传入的**：带类型、标识与所属快照，只含标识符不含路径，并纳入依据校验。
- **数字与依据（I-4）**：回答里的数字只能以占位符出现、由服务端填充；渲染时每个数字带 `data-source` 并与 `sources` 里的 `value` 同值（沿用 WP11 的做法）；Markdown 渲染禁用原始 HTML、图片与可导航链接（NFR-004）。
- **开闭原则（C-001）**：后端只新增 `services/inpage.py`、`services/view_state.py`、`repositories/view_states.py`、`routes/inpage.py`（暴露 `router`，不改 `app.py`）；前端只新增 `workbench/src/features/inpage/{entry,ask,source,filter}/**` 与 `inpage.css`。把入口挂进既有页面、补契约文档，都属于「允许清单外的小改动」，在 Files 行写明。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；AI 不用特殊配色（没有「AI 紫」）；组件内只写语义 token；入口是带可访问名的按钮，触控目标不小于 24×24。
- 夹具与演示数据一律虚构（C-004）；端到端只针对「构建产物 + 真实应用 + 临时工作区」。

本工作包**不做**：运行条（WP22）；「AI 发现」与任务模板（WP30）；计划器怎样用选区拟定计划（WP19）；回答怎样生成（WP19、WP20）；类表、属性表、质量报告页自身的规则（WP14）；侧板与计划预览组件（WP22）；治理页（WP28）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP19、WP22，须等它们合并进 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP24 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T134 – 「交给 AI…」：委托服务与入口

- **Purpose**: 选中的对象作为第 0 步凭据显式交给 agent，计划预览就在用户正在工作的页面旁边打开。
- **Steps**:
  1. `semantica/workbench/services/inpage.py`：`delegate(conn, identity, project_id, selection, instruction, page_key)` 返回 `RunAccepted`。校验每个选中对象带类型、标识与所属快照（`snapshot_id`），只含标识符不含路径；调用 WP19 的创建运行入口（`kind` 为 `page_task`、`trigger` 为 `inpage`、`preview_plan` 为真，`params` 里带选区）；返回 `202 {run_id, status: planning}`。
  2. 选区作为第 0 步凭据进计划：计划预览里第 0 步写明「你选的 3 个类」，并列出类型、标识、所属快照；选区记为这次运行的依据之一——选区所属快照不再等于项目当前草稿指针时，按「数据已变化」处理（落点见 Notes）。
  3. `semantica/workbench/routes/inpage.py` 暴露 `router`：`POST /projects/{project_id}/delegate`，请求体 `{selection, instruction?, page_key?}`（`selection` 必填）；选区不合法返回 422，对象不存在返回 404。
  4. `workbench/src/features/inpage/entry/**`：类表选中若干行后，批量操作栏里出现「交给 AI…」按钮（没有选中就不出现，不做成浮动按钮）；可以附一句话说明；提交后打开 WP22 的 `RunSidePanel`，里面是 `PlanPreview`。
  5. 页内 AI 默认只读：委托不直接改任何业务对象，只创建一个进入风险分级流程的运行；要改业务对象的步骤按级别自动执行或出卡，全部在任务台可见。
- **Files**: `semantica/workbench/services/inpage.py`、`semantica/workbench/routes/inpage.py`、`workbench/src/features/inpage/entry/**`、`workbench/tests/inpage/entry/**`、`tests/workbench/services/test_inpage_service.py`、`tests/workbench/routes/test_inpage.py`。允许清单外的小改动：`workbench/src/features/ontology/**`（在类表的批量操作栏挂入口），理由：入口必须挂在已有位置；`workbench/src/i18n/**`，理由：文案必须走国际化；`semantica/workbench/agent/planner.py` 与 `contracts/openapi.yaml`（`Plan` 上承载第 0 步凭据的字段），理由：选区要进计划，实现与契约必须一致。
- **Parallel?**: 是——与 T136、T137、T138 并行。
- **Notes**: `Plan` 的结构里没有放选区的字段，计划器是 WP19 的文件——在 `Plan` 上增加承载第 0 步凭据的字段（由实现者命名）并在计划器里写入，属于允许清单外的小改动（记录理由），同步补进 `contracts/openapi.yaml`。「纳入依据校验」的落点二选一由实现者定：把选区快照写进运行的依据并在批准守卫里一并判定（动 WP15 的守卫，小改动），或把它作为计划的第 1 步「校验选区」（只读，选区过期即失败并说明）。判定标准：选区所属快照过期之后，这次运行不可能悄悄按旧选区执行或批准。运行的 `title` 在计划之前就要有（队列与运行头显示它）：页内发起的运行用什么做标题由实现者定（例如由说明文字截短，没有说明时用固定文案），判定标准是队列入口不依赖计划预览。
- **验证**: `pytest tests/workbench/services/test_inpage_service.py tests/workbench/routes/test_inpage.py -q`；选区里有一个对象缺 `snapshot_id` 必须 422，对象里带路径字符串必须被拒；把选区校验去掉，这两个用例必须变红。

### Subtask T135 – 「问这份数据」

- **Purpose**: 带着当前视图的上下文问一句，得到一句结论加依据链接；回答不了就直说。
- **Steps**:
  1. `services/inpage.py`：`ask(conn, identity, project_id, page_key, view_context, text)` 返回 `MessagesResponse`。按 `(project_id, page_key)` 找到或创建页面线程（`scope` 为 `page`），把问题作为一条 `question` 消息投递；同一线程同时只处理一条输入，否则 409。`view_context` 只允许标识符、枚举与数值（筛选条件、排序、页码），不接受路径。
  2. `routes/inpage.py`：`POST /projects/{project_id}/ask`，请求体 `{page_key, view_context?, text}`（`page_key` 与 `text` 必填，`text` 不超过 4000 字符）；按 `contracts/openapi.yaml` 返回 `202` 与 `MessagesResponse`（`thread_id`、`last_event_seq`、`messages`）；回答随后经线程流 `GET /api/threads/{id}/events` 的 `thread.message` 事件整段下发。
  3. 依据链接：前端把回答 `sources` 里的工件渲染成可点的链接（打开产物预览），数字与 `value` 同值并带 `data-source`；`sources` 为空的回答不显示成结论，按「无法回答」处理。
  4. `workbench/src/features/inpage/ask/**`：标题行的「问这份数据」打开一个非模态面板（不是常驻侧栏）：顶部一行「基于：<当前视图>」（由地址里的筛选、排序与页面拼出），下面是一句结论加依据链接，可以就地追问。水合顺序与 WP20 的线程水合一致；回答里的 `a2ui_messages` 经该线程唯一的界面消息处理器渲染（每线程一个，显式协议版本 1.0）。
  5. 诚实边界（C-003）：没有配置对话模型、或模型回答不了时，面板直说「无法回答」及原因，不编造结论；加载中显示轻量指示，失败显示三问并保留输入。
- **Files**: `semantica/workbench/services/inpage.py`、`semantica/workbench/routes/inpage.py`、`workbench/src/features/inpage/ask/**`、`workbench/tests/inpage/ask/**`、`tests/workbench/services/test_inpage_service.py`、`tests/workbench/routes/test_inpage.py`。允许清单外的小改动：`workbench/src/features/quality/report/**` 与 `workbench/src/features/ontology/**`（在标题行挂入口），理由：入口必须挂在已有位置；`workbench/src/i18n/**`，理由：文案必须走国际化。
- **Parallel?**: 是——与 T134 共用两个后端文件，同一个人做时 T134 先。
- **Notes**: 回答要「标明基于哪个视图」，而 `Message` 结构里没有视图上下文——落点由实现者定，判定标准：刷新或换会话后，仍能看到每条回答当时基于的视图（做法之一是服务端把视图摘要写进问题消息的首行）。面板不是聊天记录流：一问一答就地展开，面板可关闭；关闭后焦点回到「问这份数据」按钮。
- **验证**: `pytest tests/workbench/routes/test_inpage.py -q`：`view_context` 里带路径必须被拒；服务层用例断言 `sources` 为空的回答不会被标成有依据的结论，去掉这道判断必须变红。

### Subtask T136 – AI 应用的筛选与地址

- **Purpose**: agent 改了页面状态，用户一眼看得出是 AI 改的、改成了什么，并且一键能撤回。
- **Steps**:
  1. `workbench/src/features/inpage/filter/**`：筛选行组件。agent 应用了一个筛选后，筛选行显示条件与命中数，带「AI」来源标记（T138）和「撤销」；应用之前先预览命中数（显示「将命中 N 条」）。
  2. 筛选条件与标记一起写进地址（查询参数的命名由实现者定，并与 WP04 的地址状态约定一致）；刷新或换会话后仍在；撤销后地址里移除这组条件与标记。
  3. 「撤销」调 T137 的撤销接口，成功后按服务端记下的原状恢复页面（筛选、排序、选中）。
  4. 触发方式由实现者按现有能力定（页内问答的一个动作，或运行里的一步）。判定标准：没有人工确认就不改业务对象；每次 agent 发起的视图状态变化都有一条原状记录；刷新后筛选与标记仍在。
  5. 组件测试：应用后地址变化；撤销后恢复原状且地址干净；刷新后仍在；没有原状记录时不显示「撤销」。
- **Files**: `workbench/src/features/inpage/filter/**`、`workbench/tests/inpage/filter/**`。允许清单外的小改动：`workbench/src/features/ontology/**`（把筛选行挂进类表与属性表），理由：筛选行是既有页面的一部分；`workbench/src/i18n/**`，理由：文案必须走国际化；`contracts/rest-api.md`（触发点定下后补进「页内 AI」一节），理由：契约没有写 agent 怎样应用筛选。
- **Parallel?**: 否——依赖 T137 的接口与 T138 的标记。
- **Notes**: 筛选条件的解析与表格联动沿用 WP14 的类表与属性表。文档没有写 agent 用什么动作「应用一个筛选」——触发点定下来之后补进 `contracts/rest-api.md` 的「页内 AI」一节。
- **验证**: `cd workbench && npm run test`（用例在 `tests/inpage/filter/**`）：把「写地址」去掉，刷新后仍在的用例必须变红。

### Subtask T137 – 视图状态的原状记录与撤销（后端）

- **Purpose**: 「可撤销」不能靠前端缓存：原状由服务端记下，刷新或换会话后仍能撤回；业务对象不走这条路。
- **Steps**:
  1. `semantica/workbench/repositories/view_states.py`：视图状态的仓储（表由 WP02 的 `001_init.sql` 建好）。每次改动记 `before`、`after`、`page_key`、来源（人或 agent）、关联的运行与步骤（若有）、时间与是否已撤销；遵循 `repositories/base.py` 的约定。
  2. `semantica/workbench/services/view_state.py`：`record_change(conn, identity, project_id, page_key, before, after, *, run_id=None, step_seq=None)` 返回 `ViewStateChange`；`undo(conn, identity, change_id)` 返回原状供前端恢复。撤销在一个「开始立即事务」里复核「尚未撤销」，并写审计。
  3. 只对视图状态（筛选、排序、选中）生效：`after` 按这三类做结构校验，出现业务对象字段即拒绝——对业务对象的改动一律生成任务（I-18）。
  4. `routes/inpage.py` 增加记录与撤销两个端点（命名由实现者定，级别 L0 与 L1）；把契约补进 `contracts/rest-api.md` 的「页内 AI」一节与 `contracts/openapi.yaml`。
  5. `tests/workbench/services/test_view_state_service.py`：撤销后状态恢复；二次撤销 409；业务对象字段被拒；已认证身份的撤销写审计。
- **Files**: `semantica/workbench/services/view_state.py`、`semantica/workbench/repositories/view_states.py`、`semantica/workbench/routes/inpage.py`、`tests/workbench/services/test_view_state_service.py`。允许清单外的小改动：`contracts/rest-api.md` 与 `contracts/openapi.yaml`，理由：记录与撤销的端点不在契约里，实现与契约必须一致。
- **Parallel?**: 是——与 T134、T135、T138 并行。
- **Notes**: 视图状态的表由 WP02 一次建齐，本包不新增迁移。记录的写入方是应用视图状态的那一步（agent 的一步或用户的一次动作），不是前端自己上报「我改了」——前端只负责把服务端给的 `after` 用到页面上。
- **验证**: `pytest tests/workbench/services/test_view_state_service.py -q`；把「复核尚未撤销」去掉，二次撤销的用例必须变红。

### Subtask T138 – 统一的「AI」来源标记

- **Purpose**: agent 做过的改动用同一个标记认出来，不靠颜色。
- **Steps**:
  1. `workbench/src/features/inpage/source/SourceTag.tsx`：文字标签「AI」，带可访问名（说明它是 agent 应用的改动）；形状或文字本身就是标识，禁用颜色后仍能认出；只用语义 token。
  2. `workbench/src/features/inpage/inpage.css`：页内 AI 全部组件的样式；不写裸色值；不用渐变、模糊、表情符号图标。
  3. 用在 AI 应用的筛选行（T136）；之后 WP30 的「AI 发现」与 WP23 的建议面板也复用它（它们的接线属于各自的工作包）。
  4. 组件测试：标记有可访问名；去掉颜色后仍能从文字认出。
- **Files**: `workbench/src/features/inpage/source/**`、`workbench/src/features/inpage/inpage.css`、`workbench/tests/inpage/source/**`。
- **Parallel?**: 是。
- **Notes**: 标记是「小标签」，不是彩色圆点；AI 不用特殊配色。
- **验证**: `cd workbench && npm run test`（用例在 `tests/inpage/source/**`）：把可访问名去掉，用例必须变红。

### Subtask T139 – 端到端、可访问性与演示

- **Purpose**: 四个入口与来源标记在真实应用里连成一条链，并且用户亲眼看过。
- **Steps**:
  1. `workbench/e2e/inpage.spec.ts`（构建产物、真实应用、临时工作区；建模者密钥从首次启动的终端输出捕获）：类表选中 3 个类 →「交给 AI…」→ 右侧板的计划预览第 0 步列出「你选的 3 个类」及类型、标识、所属快照；AI 应用的筛选 → 地址里有条件与标记 →「撤销」恢复原状；不撤销直接刷新 → 筛选与标记仍在。
  2. 页内写操作转成任务：在委托的说明里写一句要改业务对象的话并开始执行，断言面板从未直接改草稿——项目的当前草稿指针只在运行里的某一步结束时变化，且能对应到该步的事件。
  3. 「问这份数据」的断言（一句结论、依据链接、顶部的「基于：…」）需要对话模型：在配置了模型的临时环境里跑并打标记；没有模型时只验证「如实说明无法回答」。
  4. 可访问性：入口是带可访问名的按钮；面板打开与关闭后焦点回到触发它的控件；吸底的运行条不遮挡面板里的焦点；四档宽度扫描无严重问题。
  5. 按「演示清单」向用户演示，写 `kitty-specs/ontology-workbench-01M8K940/demos/WP24/README.md`。
- **Files**: `workbench/e2e/inpage.spec.ts`、`kitty-specs/ontology-workbench-01M8K940/demos/WP24/**`。
- **Parallel?**: 否——最后做。
- **Notes**: 不在生产代码里为测试开「假回答」的后门；需要模型的断言要么用真实配置的模型，要么不打标记就不跑。
- **验证**: `cd workbench && npx playwright test e2e/inpage.spec.ts`；把「选区显式传入」改成让计划器自己找对象，第 0 步凭据的断言必须变红。

## Test Strategy

按模块运行；大模型调用在服务层测试里全部模拟（用 WP19 的假实现）；端到端只针对「构建产物 + 真实应用 + 临时工作区」，不用开发服务器、不用伪造接口：

```bash
pytest tests/workbench/services/test_inpage_service.py tests/workbench/services/test_view_state_service.py tests/workbench/routes/test_inpage.py -q
pytest tests/workbench/guard -q                      # 上游零改动与分层导入门仍通过
cd workbench && npm ci && npm run build
cd workbench && npm run test                         # tests/inpage/**；脚本名以 package.json 为准
cd workbench && npx playwright test e2e/inpage.spec.ts
cd workbench && npm run test:a11y
```

夹具与数据：用虚构的小样本数据集生成的草稿（至少 3 个类、1 份质量报告）；「问这份数据」有结论的断言需要对话模型，服务层用假实现驱动，端到端里在配置了模型的临时环境里跑并打标记。

既有测试不受影响：`pytest tests/workbench/services/test_thread_service.py tests/workbench/routes/test_threads.py -q` 与 `cd workbench && npx playwright test e2e/ontology.spec.ts e2e/quality.spec.ts e2e/console.spec.ts` 仍然通过。

## Risks & Mitigations

- **做成常驻聊天侧栏** → 入口只挂在标题行、批量操作栏、筛选行三处；评审时确认没有新增侧栏容器或浮动按钮。
- **agent 改动没有撤销入口，或筛选条件没写进地址** → 原状由服务端记录；地址与撤销后恢复都有会失败的用例。
- **选中对象没有显式传入，让 agent 自己找** → 第 0 步凭据等于选中对象的断言；改成自己找之后必须变红。
- **问答没有依据链接，或回答不了却硬答** → `sources` 为空的回答按「无法回答」显示（C-003）。
- **触发点与接口契约未定义**（agent 怎样「应用一个筛选」、视图状态的记录与撤销端点、回答基于的视图存在哪里）→ 由本包定并补契约；见 T135、T136、T137 的 Notes。
- **类表与质量报告页（WP14）不在声明依赖里** → 未合并时入口先用组件测试驱动，挂载与端到端等 WP14 合并后做（见上文「页面」一条）。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 独立测试里的 `pytest` 命令、`npx playwright test e2e/inpage.spec.ts`、`npm run test:a11y` 全绿；`pytest tests/workbench/guard -q` 仍通过。
- [ ] 页面里没有常驻聊天侧栏、没有浮动按钮；每一次 agent 发起的视图状态变化都带「AI」标记并可撤销。
- [ ] 契约文档（`contracts/rest-api.md` 与 `contracts/openapi.yaml`）已补上本包新增的端点与字段。
- [ ] 已按演示清单向用户演示，`demos/WP24/README.md` 留档并有用户结论（C-010）；没有留档不得标记完成。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；允许清单外的改动都有理由记录。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物加真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再以 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M2 第 8 步为底。

**演示前准备**

```bash
cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && uv pip install -e ".[workbench]"
cd workbench && npm ci && npm run build && cd ..
SEMANTICA_WORKBENCH_ROOT="$(mktemp -d)/demo" semantica-workbench --port 8765 --no-browser
```

- 密钥：首次启动在终端打印建模者、评审者、发布者三个预置身份的密钥（只打印一次）。本包只用**建模者**那把。
- 数据：按 `quickstart.md` 的 M1 建一个虚构项目（基础 IRI `https://example.org/demo/`），登记虚构小样本数据集并运行一次生成，使类表里至少有 3 个类、项目里有一份质量报告。
- 对话模型：第 4、5 行（「问这份数据」）**需要**配置对话模型（默认提供商见 D-17，密钥由用户在本地配置）。不在时的降级演示：面板如实显示「未配置对话模型，无法回答」，其余各入口不受影响。
- 本地决策服务：**不需要**（页内问答不是判断题）。
- 触发「AI 应用的筛选」的具体操作按 T136 定下的触发点来，演示前写进本节。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|----------------------------|----------|
| 1 | 打开类表，勾选 3 个类 | 批量操作栏出现「交给 AI…」按钮；没勾选时它不出现；页面上没有任何聊天侧栏 | FR-113、FR-082 |
| 2 | 点「交给 AI…」 | 右侧非模态侧板打开计划预览；最上面一步写着「你选的 3 个类」，逐个列出类型、标识与所属快照 | FR-113、FR-114 |
| 3 | 点「开始执行」 | 运行进入侧板里的紧凑轨迹；面板里没有发生任何直接改动 | FR-113、FR-114 |
| 4 | 质量页点「问这份数据」，问一句（如「哪一类问题最多」） | 面板顶部「基于：质量报告」；一句结论加依据链接；点链接打开对应的产物预览，数字一致 | FR-113、FR-079 |
| 5 | 在同一面板里追问一句 | 就地追加一问一答，依据链接照常带；关闭面板后页面上没有留下聊天记录流 | FR-113、FR-082 |
| 6 | 让 agent 应用一个筛选 | 筛选行显示条件与命中数，带文字标签「AI」和「撤销」；地址栏里出现这组筛选条件与标记 | FR-114 |
| 7 | 不点撤销，直接刷新页面 | 筛选仍在、标签仍在、命中数相同 | FR-114 |
| 8 | 点「撤销」 | 筛选行恢复原状；地址里这组条件与标记消失 | FR-114 |
| 9 | 在「交给 AI…」的说明里要求改一个类的父类，点「开始执行」 | 改动以运行里的一个步骤出现（按级别自动执行或出卡）并产生新快照；面板与页面从未直接改草稿 | FR-114 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP24/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论（「通过」或「需返工」）；截图或录屏放 `demos/WP24/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：运行条与管理台侧板本身（WP22）；「AI 发现」与任务模板（WP30）；计划怎样拟定与审批卡（WP19、WP21）；治理页（WP28）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 入口位置：只有标题行、批量操作栏、筛选行；没有新的侧栏容器或浮动按钮。
2. 选区显式传入：第 0 步凭据的断言成立；计划器里没有「自己找对象」的路径。
3. 页内写操作：`services/inpage.py` 与 `services/view_state.py` 有没有任何路径直接改业务对象（看它们对草稿服务的调用）。
4. 撤销：原状在服务端；撤销后恢复；地址干净。
5. 依据：回答里的数字都带 `data-source`；`sources` 为空时不显示结论。
6. 契约文档与实现一致；`demos/WP24/README.md` 齐全，用户结论是否为「通过」。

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
