---
work_package_id: WP12
title: 项目与来源页面
dependencies:
- WP04
- WP08
- WP11
requirement_refs:
- FR-001
- FR-002
- FR-003
- FR-004
- FR-080
- NFR-002
- NFR-006
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T063
- T064
- T065
- T066
- T067
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: workbench/src/features/projects/
create_intent:
- workbench/e2e/projects.spec.ts
- workbench/e2e/sources.spec.ts
execution_mode: code_change
owned_files:
- workbench/src/features/projects/**
- workbench/src/features/sources/**
- workbench/tests/projects/**
- workbench/tests/sources/**
- workbench/e2e/projects.spec.ts
- workbench/e2e/sources.spec.ts
priority: P1
role: implementer
tags:
- M1
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP12 – 项目与来源页面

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

本工作包交付管理台的第一组页面（US1 的起点）：项目列表、项目设置（名称、描述、基础 IRI、版本、频次门槛、默认阈值）、流水线阶段与生命周期的独立展示，以及来源登记与探测结果（格式、规模、编码、内容指纹、可用性、脱敏预览）。接口全部来自 WP08；本包只做前端，并且是后续管理台页面遵循后台界面规则的样板。完成即满足：

- 基础 IRI 以 `#` 结尾被拒绝并说明原因（规则：以 `http://` 或 `https://` 开头、以 `/` 结尾、不含 `#`）；绕过前端直接调接口同样被拒，界面把服务端的原因显示出来。
- 登记允许根之外的路径（含 `..` 段或绝对路径）被拒并说明原因，来源数不变。
- 登记样本数据集后，探测结果（格式、记录数、编码、字节数、内容指纹）与文件实际一致；路径每次打开时重新校验——文件不存在显示「来源缺失」，文件改动后指纹随之变化。
- 流水线阶段与生命周期是两个独立栏目，各自只显示服务端给的事实，前端不做推导。
- 项目列表与首屏 p95 ≤ 500 毫秒（本地，全新上下文冷加载 20 次）；`npx playwright test e2e/projects.spec.ts e2e/sources.spec.ts` 通过；a11y 扫描无严重问题。

对应需求：FR-001、FR-002、FR-003、FR-004、FR-080、NFR-002、NFR-006、FR-124。

## Context & Constraints

**先读**（设计文档都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-08、IC-06（来源路径是读任意文件的入口）、Test Strategy 的「安全基线」「端到端」「可访问性」三行、Risks 的 R-8、R-10；`data-model.md` 的 Entity 1（Project）与 Entity 2（Source）；`contracts/rest-api.md` 的「约定」与「项目、来源、术语、快照与草稿、质量」一节；`contracts/openapi.yaml` 的 `Project`、`ProjectCreate`、`ProjectPatch`、`Lifecycle`、`Source`、`SourceCreate`、`SourceKind`；`spec.md` 的 FR-001 至 FR-004、FR-080、NFR-002、NFR-004、NFR-006、C-003、C-004、C-008、FR-124 与 Edge Cases 的「来源缺失或被改动」；`quickstart.md` 的「M1」第 1、2 步；WP04 交付的 `workbench/DESIGN.md`。只读参考：`/Users/luofisher/ToolsChain/UI Design/skill/ai-admin-ui/SKILL.md`（表格、表单与五态的细则在 `references/admin-ui-spec.md` §3.3、§3.4、§5）。

**依赖与接线**：

- WP04 已交付应用壳、`PageFrame`、状态原语、`workbench/src/api/client.ts`（带 `X-API-Key` 与统一错误形态）、`workbench/src/router.tsx`（含「项目」占位目的地）、语言资源、测试基座与 `workbench/tests/setup/**` 的端到端辅助。
- WP08 已交付 `semantica/workbench/routes/projects.py`（`GET` / `POST /api/projects`、`GET` / `PATCH /api/projects/{id}`）、`semantica/workbench/routes/sources.py`（`GET` / `POST /api/projects/{id}/sources`）、`semantica/workbench/services/project.py`（基础 IRI 校验、两个指针）与 `semantica/workbench/services/source.py`（路径校验、探测、内容指纹、脱敏预览）；虚构样本在 `tests/workbench/fixtures/`。
- 契约（草案 5）已覆盖本包的全部读写：`ProjectPatch` 可改 `name`、`description`、`base_uri`、`version_label`、`default_min_occurrences`、`default_thresholds`；归档 `POST /api/projects/{id}/archive`（可逆，恢复用 `POST /api/projects/{id}/unarchive`）、上传 `POST /api/projects/{id}/sources/upload`（multipart）、重新探测 `POST /api/projects/{id}/sources/{source_id}/probe` 都在契约里——接口由 WP08 提供，入口由本包提供。契约与代码不一致时在活动日志报告而不是迁就。
- WP03 的预置身份：新建项目与登记来源是 L1，需要建模者密钥；评审者或发布者密钥下这些操作返回 403，界面要说明而不是把入口藏起来。

硬性约束：

- **开闭原则（C-001）**：本包新增的文件落在 `workbench/src/features/projects/**`、`workbench/src/features/sources/**`、`workbench/tests/projects/**`、`workbench/tests/sources/**` 与两个端到端文件；对 WP04 文件的改动只能是「允许清单外的小改动」并写明理由：`workbench/src/router.tsx`（登记路由）、`workbench/src/i18n/en.json` 与 `workbench/src/i18n/zh.json`（文案）、`workbench/scripts/a11y-scan.mjs`（追加扫描矩阵条目）。
- **后台界面规则（FR-080、C-008）**：表格数字右对齐、等宽；列表默认 6 行加「另外 N 条」，完整列表回分页；五态七态齐全；筛选、排序、分页写进地址；每屏一个实心主按钮、一个名词性 `h1`；不使用渐变、模糊、表情符号图标等禁止手法。
- **来源只被引用不搬迁；路径在每次打开时重新校验**：页面每次打开都重新取探测结果，不缓存上一次的结果；路径是否合法永远由服务端判定，前端只做即时提示。
- **安全（NFR-004）**：前端不读取、不解析、不拼接来源的真实路径，只提交相对允许根的 `location`；不在地址、存储、日志里出现密钥。
- **显示态不在前端推导**：`lifecycle`（`draft` / `review` / `approved` / `published`）由服务端按提案与指针推导后下发，前端只渲染；`pipeline_stage` 只显示数值与名称。
- **诚实与虚构（C-003、C-004）**：M1 阶段生命周期只会是「草稿」，界面不为其它取值造示例；表单占位符注明是示例；端到端造的项目名称全部虚构。
- **工程规范（C-006）**：单元测试用 Node 内置 test runner；端到端只针对「构建产物 + 真实应用 + 临时工作区」；测试按模块运行；提交信息用 Conventional Commits。

本工作包**不做**：生成运行的执行与轨迹（WP11——本包只提供发起入口，见 T066）；类表、属性表、草稿编辑、术语映射、质量报告、快照页面（WP14）；任务台与页内 AI（WP21、WP22、WP24）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP04 与 WP08，须在两者合入 `feature/ontology-workbench` 之后开始：

```bash
spec-kitty agent action implement WP12 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T063 – 路由登记、接口模块与项目列表页

- **Purpose**: 管理台的入口页。它也是后续所有管理台页面遵循后台界面规则的样板：数字排版、五态七态、筛选与分页写进地址都在这里立起来。
- **Steps**:
  1. 开工先读 WP08 已交付的 `semantica/workbench/routes/projects.py`、`semantica/workbench/routes/sources.py`、`semantica/workbench/services/project.py`、`semantica/workbench/services/source.py`，对照 `contracts/openapi.yaml` 的 `Project`、`ProjectCreate`、`ProjectPatch`、`Lifecycle`、`Source`、`SourceCreate`、`SourceKind`；把实际路径、字段与错误码记入活动日志——以已交付代码为准，契约与代码不一致时报告而不是迁就。
  2. 路由：在 `workbench/src/router.tsx` 登记 `/projects`（列表）、`/projects/new`（新建）、`/projects/:projectId`（详情）、`/projects/:projectId/settings`（设置）、`/projects/:projectId/sources`（来源），替换 WP04 留下的「项目」占位项；导航标签与全部界面文字进语言资源。
  3. `workbench/src/features/projects/api.ts`：`listProjects({ offset, limit })` → `GET /api/projects` → `{ items, total }`；`getProject(id)`、`createProject(body)`、`patchProject(id, body)`。只经 WP04 的 `api/client.ts`，页面里不直接 `fetch`。
  4. `workbench/src/features/projects/ProjectList.tsx`：管理台表格——首列是项目名（人能读的标识），其后版本、流水线阶段、生命周期、更新时间；数字右对齐、等宽；默认 6 行加「另外 N 条」与「查看全部」，分页每页不超过 100（接口上限），`offset` 与 `limit` 写进地址；筛选（按名称、按生命周期）写进地址；行内操作 1–2 个（打开、设置）且不只在悬停时出现。
  5. 五态：首次使用（没有项目：标题、一句价值、主按钮「新建项目」）、无结果（筛选为空，回显查询）、已清空；加载用与行同尺寸的灰条骨架；错误三问在出错的块内显示并保留筛选；边界（超长项目名截断，完整名称可查）。
  6. 七态：行、分页按钮、筛选输入框各自配齐 default / hover / focus / active / disabled / loading / error；窄于 640px 表格转两行列表（字段不丢只换行）。
  7. `workbench/tests/projects/project-list.test.tsx`：「另外 N 条」的 N 等于 `total − 6`、分页与筛选写进地址、三种空态、错误态保留筛选、数字列带右对齐的类名。
- **Files**: `workbench/src/features/projects/**`、`workbench/tests/projects/**`。允许清单外的小改动：`workbench/src/router.tsx`（理由：登记项目与来源的路由）；`workbench/src/i18n/en.json` 与 `workbench/src/i18n/zh.json`（理由：界面文字一律经语言资源）。
- **Parallel?**: 否——T064–T067 依赖它。
- **Notes**: 生命周期一列只渲染服务端下发的 `lifecycle`，前端不从提案或指针推导。归档：数据模型有 `archived` 字段，契约（草案 5）有归档与恢复端点——本包提供带确认对话框（点名对象与后果）的归档入口与「恢复归档」。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/projects/ && node scripts/check-i18n.mjs`。变红条件：列表超过 6 行时没有出现「另外 N 条」或 N 算错、筛选或翻页后地址没有变化、空态被画成错误（或反过来）、代码里存在对 `lifecycle` 的推导。

### Subtask T064 – 新建与项目设置表单（基础 IRI 校验）

- **Purpose**: FR-001 的字段与基础 IRI 规则要在表单上一次做对：前端即时提示原因，服务端是最终判定者，被拒时把原因说清楚而不是只置灰按钮。
- **Steps**:
  1. `workbench/src/features/projects/ProjectForm.tsx`：字段——名称（必填）、描述、基础 IRI（必填）、版本（创建时可填，默认 `1.0`）、频次门槛（`default_min_occurrences`，不小于 1 的整数）、默认阈值（`default_thresholds`：`min_coverage`、`max_errors`、`max_warnings` 与自有断言开关，键集以 WP08 为准）。标签、`aria-describedby`、`autocomplete` 与合适的 `inputmode` 齐全；永不禁粘贴。
  2. 基础 IRI 规则（FR-001、`contracts/rest-api.md`）：以 `http://` 或 `https://` 开头、以 `/` 结尾、不含 `#`。前端预检与 `Project.base_uri` 的模式外加「不含 `#`」保持一致，逐条给出原因文案：「必须以 http:// 或 https:// 开头」「必须以 / 结尾」「不能包含 #」。预检用于即时提示：输入非法时字段下显示原因，保存不可用并在按钮旁写明原因（不只置灰）；服务端对同样的值照样拒绝，表单对服务端拒绝的展示见第 3 步。
  3. 服务端拒绝的展示：`422` 或 `400` 的 `error.message` 与 `details` 显示在对应字段下方（`role="alert"`、`aria-invalid`、`aria-describedby` 三件套），保留全部输入。
  4. 设置页（`PATCH /api/projects/{id}`）：可修改 `name`、`description`、`base_uri`（仍须满足基础 IRI 规则，且已有快照时改动要在页内说明后果）、`version_label`、`default_min_occurrences`、`default_thresholds`；只读显示项目编号与两个指针。
  5. 保存：提交期间按钮显示进度且不重复提交；例行可逆修改保存后即时生效并给出 10 秒内可点的「撤销」；成功后回到项目详情，详情与列表用一致的数字与时间格式。
  6. 角色不足：新建与修改是 L1；用评审者或发布者密钥时保存返回 403，表单内显示「需要建模者角色」并说明怎么换密钥，而不是把入口藏起来。
  7. `workbench/tests/projects/project-form.test.tsx`：三种非法基础 IRI 各自的原因文案、合法值通过、服务端 422 的字段级错误展示与输入保留、403 的文案。
  8. 归档入口（FR-001）：项目设置页底部「归档项目」——带确认对话框（点名对象与后果：不再受理新运行，可恢复）；调用 `POST /api/projects/{id}/archive`；有在途运行时接口返回 409，页内显示原因；已归档项目不出现在列表默认视图，筛选「已归档」可见并提供「恢复归档」（`POST /api/projects/{id}/unarchive`）。
  9. 测试补两条：归档确认后列表默认视图不再出现该项目；409 时显示原因且项目状态不变。
- **Files**: `workbench/src/features/projects/**`、`workbench/tests/projects/**`。
- **Parallel?**: 与 T065、T066 并行（不同文件）。
- **Notes**: 不在表单里预填任何看起来像真实项目的值；占位符写「如 `https://example.org/demo/`」并在旁注明是示例。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/projects/project-form.test.tsx`。变红条件：以 `#` 结尾的基础 IRI 能从前端提交出去而不带任何提示、服务端拒绝后输入被清空、设置页允许编辑基础 IRI。

### Subtask T065 – 流水线阶段与生命周期的独立展示

- **Purpose**: FR-004：阶段表示方法论走到哪一步，生命周期表示治理状态；两者语义不同，必须各自独立、互不推导地展示。
- **Steps**:
  1. `workbench/src/features/projects/StageAndLifecycle.tsx`：两个彼此独立的栏目并排（窄屏上下堆叠）——「流水线阶段」显示 `pipeline_stage`（0–9）与阶段名称；「生命周期」显示 `lifecycle`（`draft` / `review` / `approved` / `published`）的文字与中性灰状态签；状态不只靠颜色表达。
  2. 阶段名称的中英文写在语言资源（`pipeline.stage.<n>`）；实现时逐条对照 WP03 的 `semantica/workbench/domain/pipeline.py`（9 步流水线定义）抄录，并在活动日志列出对照表。
  3. 每个栏目下一句说明各自含义（「方法论进度」与「草稿 / 评审 / 批准 / 发布」）；两栏之间不画联动关系，不写推断文案。
  4. 外部方法论的阶段映射（`policy/stage_maps/`）不在本包展示。
  5. `workbench/tests/projects/stage-lifecycle.test.tsx`：同一组夹具下两栏各自只反映自己的字段（改动 `lifecycle` 不影响阶段栏，反之亦然）；四种生命周期各有文字；`pipeline_stage` 超出 0–9 时显示边界态而不是崩溃。
- **Files**: `workbench/src/features/projects/**`、`workbench/tests/projects/**`。
- **Parallel?**: 与 T064、T066 并行。
- **Notes**: M1 阶段生命周期只会是「草稿」——评审中、已批准、已发布要等提案与发布（M2）才有数据；演示时如实说明，界面上不为它们造示例。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/projects/stage-lifecycle.test.tsx`。变红条件：生命周期栏的取值不是来自服务端字段、两栏之间存在任何推导代码、语言资源里的阶段数量与 `domain/pipeline.py` 不一致（测试读该文件的阶段数做对比）。

### Subtask T066 – 来源登记、探测结果与脱敏预览

- **Purpose**: FR-002、FR-003：来源只被引用不搬迁；登记后立刻看到能不能用、是什么格式、有没有被改过。来源路径是读任意文件的入口——页面每次打开都重新取探测结果，校验永远在服务端。
- **Steps**:
  1. `workbench/src/features/sources/api.ts`：`listSources(projectId)` → `GET /api/projects/{id}/sources` → `Source[]`；`registerSource(projectId, { kind, allowed_root, location, declared_format })` → `POST` → 201 或 400。
  2. `SourceRegistrationForm.tsx`：类型（`SourceKind` 的六个取值）、允许根（`repo` = 仓库根，只读引用；`uploads` = 工作区根下的 `sources` 目录）、相对允许根的路径、声明格式（可选）。前端预检「不得含 `..` 段、不得是绝对路径」并说明原因；最终以服务端为准。表单旁写明「文件留在原处，只记录路径与内容指纹」。
  3. 服务端拒绝的展示：400 的 `error.message` 与 `details` 显示在路径字段下方（三件套），输入保留，来源数不变。
  4. `SourceList.tsx` 与 `SourceDetail.tsx`：每次打开页面（挂载）都重新请求，不使用上一次的探测结果，不写本地存储。逐项显示：格式（`detected_format`）、规模与编码（`probe` 里的记录数、编码、字节数——键名以 WP08 为准）、内容指纹（`content_hash`：等宽截短显示、可复制、完整值可见）、可用性（`status`：`available` / `missing` / `invalid` 及原因）。`missing` 显示「来源缺失」与路径；`invalid` 显示后缀与类型不符等原因。
  5. 脱敏预览：`probe.preview` 以表格显示，遵守服务端给的行数上限；预览旁标注「已脱敏」。
  6. 五态：没有来源（首次使用：说明 + 主按钮「登记来源」）、加载骨架、错误三问、正常、边界（超长路径换行不溢出）。
  7. 发起生成的入口（US1 与 M1 退出标准要求不写代码就能发起生成）：项目详情的标题行放主按钮「运行生成」——项目至少有一个 `available` 的来源时可用；点击调用 `POST /api/projects/{id}/runs`（`kind` 为 `generate`、`trigger` 为 `page`、`params` 只含来源标识符），成功后跳到 `/runs/<run_id>`（WP11 的运行视图；本包已声明依赖 WP11，WP19 接管创建接口后端点形态不变）。
  8. 上传控件（上传件来源）：`SourceRegistrationForm` 里的「上传文件」——`POST /api/projects/{id}/sources/upload`（multipart）；前端不拼接保存路径，服务端返回的 `location` 回填到表单；超过大小上限（413）在文件字段下说明。
  9. 重新探测（FR-003）：来源详情的「重新探测」按钮调用 `POST /api/projects/{id}/sources/{source_id}/probe`，结果区显示新的探测结果与 `changed_since_last_run`；来源不可用（410）显示「来源缺失」与缺失路径，运行入口同时不可用。
  10. `workbench/tests/sources/**`：预检规则（`..`、绝对路径）、三种可用性的呈现、指纹的截短与复制、预览行数上限、每次挂载都重新请求（请求计数）、上传成功后 `location` 回填与 413 的说明、重新探测后结果与 `changed_since_last_run` 的呈现；`workbench/tests/projects/`：「运行生成」在无可用来源时不可用并写明原因、点击后跳转到 `/runs/<run_id>`。
- **Files**: `workbench/src/features/sources/**`、`workbench/src/features/projects/**`、`workbench/tests/sources/**`、`workbench/tests/projects/**`。
- **Parallel?**: 与 T064、T065 并行。
- **Notes**: 前端不读取、不解析、不拼接来源的真实路径，只提交相对允许根的 `location`。「来源已变化」的提示发生在运行里（WP11 的来源摘要卡片），本包只如实显示当前指纹。上传控件与「重新探测」按钮都在本包（契约草案 5 已有对应端点）；上传件落在 `<工作区根>/sources/` 下，页面只显示服务端返回的相对位置。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/sources/`。变红条件：含 `..` 的路径不带提示就提交了、页面使用了缓存的上次探测结果（第二次挂载没有发请求）、`missing` 的来源显示成可用、前端代码里出现了读取或拼接来源真实路径的逻辑。

### Subtask T067 – 端到端、首屏性能与可访问性

- **Purpose**: 把独立测试落到真实浏览器与真实文件上，并把「首屏 p95 ≤ 500 毫秒」量出来而不是凭感觉。
- **Steps**:
  1. `workbench/e2e/projects.spec.ts`：(a) 新建项目（基础 IRI `https://example.org/demo/`）→ 列表与详情出现该项目，生命周期「草稿」；(b) 再新建一个，基础 IRI 填 `https://example.org/demo#` → 字段下出现「不能包含 #」，经接口断言项目总数不变；(c) 绕过前端直接调 `POST /api/projects` 提交同样的值 → 422，响应里的原因与界面文案一致（判定在服务端；界面对服务端拒绝的展示由 T064 的单测用 `fetch` 桩覆盖）；(d) 修改名称与频次门槛并保存 → 刷新后仍在；(e) 设置页里基础 IRI 只读；(f) 阶段与生命周期两栏各自显示。
  2. 首屏性能：在临时工作区经接口造 50 个项目（名称虚构），用全新的浏览器上下文冷加载 20 次——每次粘贴密钥、点「进入」，计时从点击到项目列表首行出现（组件在首行提交处打 `performance.mark('projects.first-row')`）；取 p95 写进测试输出，断言不超过 500 毫秒（用例名含 `p95`，便于用 `-g p95` 单独运行）。
  3. `workbench/e2e/sources.spec.ts`：(a) 登记虚构样本（`allowed_root` 为 `repo`，`location` 为 `tests/workbench/fixtures/` 下 WP08 的样本文件）→ 探测结果里的记录数、字节数与内容指纹等于测试在 Node 侧直接读文件算出的值；(b) 登记越界路径（含 `..`、绝对路径）→ 被拒并显示原因，来源数不变；(c) 登记不存在的相对路径 → 「来源缺失」；(d) 在临时工作区的上传根下写一个文件并以 `uploads` 登记 → 改动一个字节后重新打开 → 内容指纹变化。
  4. 可访问性：把项目列表、项目详情、设置、来源页面的可达状态（含三种空态与错误态）加进 `workbench/scripts/a11y-scan.mjs` 的矩阵；`npm run test:a11y`。
  5. 演示留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP12/README.md` 与证据。
- **Files**: `workbench/e2e/projects.spec.ts`、`workbench/e2e/sources.spec.ts`、`kitty-specs/ontology-workbench-01M8K940/demos/WP12/**`。允许清单外的小改动：`workbench/scripts/a11y-scan.mjs`（理由：把本包页面的状态加进扫描矩阵）；`workbench/tests/setup/**`（理由：端到端辅助缺「读文件算哈希」「造 N 个项目」时补上）。
- **Parallel?**: 依赖 T063–T066。
- **Notes**: 端到端只在临时工作区里写文件，不改仓库里的样本。性能数字依赖机器——把本机实测的 20 次原始值与 p95 一起记入活动日志；若超出 500 毫秒，先查是否多取了数据或重复渲染，再如实记录，不调宽阈值。
- **验证**: `cd workbench && npx playwright test e2e/projects.spec.ts e2e/sources.spec.ts && npm run test:a11y`。变红条件：以 `#` 结尾的基础 IRI 被接受、越界路径被接受、探测结果与文件实际不符、改动文件后指纹不变、p95 超过 500 毫秒、axe 报出 serious 或 critical。

## Test Strategy

按模块运行：

```bash
cd /Users/luofisher/ToolsChain/semantica-cn
pytest tests/workbench/routes/test_projects.py tests/workbench/routes/test_sources.py -q    # 先确认依赖的接口是绿的
cd workbench && npm ci && npm run build
node scripts/check-i18n.mjs && npx tsc -b
node --import tsx --import ./tests/setup/dom.mjs --test tests/projects/ tests/sources/
npx playwright test e2e/projects.spec.ts e2e/sources.spec.ts     # 构建产物 + 真实应用 + 临时工作区
npm run test:a11y
python3 scripts/shoot.py projects --widths 1440,768,390 && python3 scripts/shoot.py sources --widths 1440,768,390
```

夹具与数据：虚构样本来自 WP08 的 `tests/workbench/fixtures/`；端到端在临时工作区里造项目（名称虚构）与上传根下的临时文件；不需要对话模型或决策服务。单元测试用 WP04 的 `fetch` 桩。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行；不用开发服务器加伪造接口，不复用已运行的服务。

既有测试不受影响：`npx playwright test e2e/shell.spec.ts` 与 `npm run test:a11y` 里 WP04 的矩阵条目仍然通过；本包不新增后端文件。

## Risks & Mitigations

- **「运行生成」的页面入口在本包**：创建运行的接口与轨迹页来自 WP11（本包已声明依赖 WP11），WP19 接管创建接口后形态不变；M1 的退出标准「不写代码就能发起生成」由这个按钮满足。
- **契约缺口已在分析后补齐**：`ProjectPatch` 可改基础 IRI 与版本号；归档、恢复归档、上传与「重新探测」端点都在契约（草案 5）里 → 以 WP08 的实际交付为准；实现与契约不一致时在活动日志报告，界面上不冒充。
- **前端缓存了探测结果，或自己判定路径合法** → 每次挂载重新请求（单测断言请求计数）；路径规则只做即时提示，最终以服务端响应为准。
- **性能数字依赖机器与测量口径** → 口径写死（全新上下文、50 个项目、20 次、从点击到首行）；原始值与 p95 一并记入活动日志；超限先查实现，不调宽阈值。
- **生命周期与阶段被做成联动或被前端推导** → 单测用夹具分别改动两个字段，断言另一栏不变；M1 只有「草稿」一种取值，演示时如实说明。
- **示例值被误当成真实项目** → 表单占位符注明是示例；端到端造的项目名称全部虚构。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `node scripts/check-i18n.mjs`、`npx tsc -b`、单元测试、`npx playwright test e2e/projects.spec.ts e2e/sources.spec.ts`、`npm run test:a11y` 全部通过；首屏 p95 的原始值已记入活动日志。
- [ ] 相对基线，本包只新增归属清单内的文件；对 WP04 文件的改动逐条标了「允许清单外的小改动」与理由。
- [ ] 界面遵循 `DESIGN.md`：数字右对齐、6 行加「另外 N 条」、五态七态齐全、筛选与分页在地址里；没有渐变、模糊、表情符号图标。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号。
- [ ] 已按演示清单向用户演示并留档：`kitty-specs/ontology-workbench-01M8K940/demos/WP12/README.md` 写有每行实际结果、证据文件名、演示日期与用户结论「通过 / 需返工」。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：`cd workbench && npm ci && npm run build` 之后用 `semantica-workbench` 启动（不用开发服务器、不用伪造接口、不用静态截图），以 `quickstart.md`「M1」第 1、2 步为底。

**演示前准备**：

- 启动命令：`cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && cd workbench && npm ci && npm run build && cd .. && semantica-workbench --port 8765 --no-browser`。
- 密钥：「建模者」密钥（新建项目、登记来源是 L1）；另备「评审者」密钥用于演示角色不足的说明。密钥只贴进浏览器输入框，不进截图。
- 数据：WP08 的虚构样本数据集（`tests/workbench/fixtures/` 下）；演示前在终端算好它的字节数与内容指纹（`wc -c` 与 `shasum -a 256`），用于和页面上的探测结果对照。用一个全新的临时工作区（`--workspace <空目录>`），从空列表开始演示。
- 本地决策服务与对话模型：都不需要；不在时对本包没有任何影响。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|----------|
| 1 | 打开 `http://127.0.0.1:8765`，粘贴「建模者」密钥，进入「项目」 | 空列表页：标题「项目」、一句说明、唯一的实心按钮「新建项目」；没有表格骨架残留 | FR-080、FR-001 |
| 2 | 点「新建项目」，填名称与 `https://example.org/demo/`，保存 | 回到项目详情：项目名、版本 `1.0`；列表里出现这一行，「生命周期」一列是「草稿」 | FR-001 |
| 3 | 再新建一个，基础 IRI 填 `https://example.org/demo#` | 输入框下方出现「不能包含 #」，保存按钮点不动；改填 `example.org/demo/` 出现「必须以 http:// 或 https:// 开头」，改填 `https://example.org/demo` 出现「必须以 / 结尾」；项目数没有增加 | FR-001 |
| 4 | 终端直接调接口提交同样的 `#` 地址 | 返回 422，响应里的原因与界面文案一致——说明判定在服务端，绕过前端也不行 | FR-001 |
| 5 | 看项目详情里的两个栏目 | 「流水线阶段」显示当前阶段序号与名称；「生命周期」显示「草稿」；两栏各自有一句含义说明，互不联动 | FR-004 |
| 6 | 进「设置」，改名称与频次门槛后保存，按 F5 | 修改仍在；基础 IRI 与版本是只读的，旁注「创建后不可修改」 | FR-001 |
| 7 | 进「来源」，登记样本：类型「数据集」、允许根「仓库根」、路径填样本文件 | 列表出现该来源，状态「可用」；格式、记录数、字节数与演示前在终端算出的数字一致；内容指纹的 64 位十六进制与 `shasum -a 256` 的输出一致（截短显示，可复制） | FR-002、FR-003 |
| 8 | 展开该来源的预览 | 表格不超过服务端给的行数上限，旁注「已脱敏」；关掉页面再进来，探测结果是重新取的 | FR-003 |
| 9 | 再登记一个来源，路径填 `../../etc/hosts`（或一个绝对路径） | 路径字段下方出现拒绝原因，来源数不变 | FR-002 |
| 10 | 登记一个不存在的相对路径 | 列表里出现它，状态是「来源缺失」并显示路径；没有红色整页报错 | FR-003 |
| 11 | 换「评审者」密钥后进「设置」改名称并保存 | 表单内显示「需要建模者角色」并说明怎么换密钥；入口没有被藏起来 | FR-080、FR-092 |
| 12 | 终端运行 `npx playwright test e2e/projects.spec.ts -g p95` 与 `npm run test:a11y` | 测试输出里的 p95 不超过 500 毫秒；扫描输出 0 serious、0 critical | NFR-002、NFR-006 |

**演示留档**：演示后写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP12/README.md`（清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」）；截图或录屏放 `demos/WP12/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：生成运行本身与步骤轨迹（WP11——本包的「运行生成」按钮跳到它的轨迹页）；类表、属性表、草稿编辑、术语映射、质量报告、快照时间线（WP14）；生命周期的「评审中 / 已批准 / 已发布」（要等提案与发布，M2）；任务台与页内 AI。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `cd workbench && grep -rnE "lifecycle|pipeline_stage" src/features/projects`：没有任何对生命周期或阶段的推导，只有渲染。
2. 基础 IRI 的前端预检与服务端规则一致（三条原因文案齐全）；`e2e/projects.spec.ts` 里有「绕过前端直接调接口 → 422」的用例。
3. 来源页每次挂载都重新请求（看单测里的请求计数断言）；前端没有读取或拼接真实路径的代码。
4. `ProjectPatch` 之外的字段在设置页只读；归档、上传没有被做出来冒充已有能力。
5. 性能口径是否照 T067 写死的方式测量；原始值是否记入活动日志。
6. 界面符合 `DESIGN.md`：数字右对齐、6 行加「另外 N 条」、五态七态、筛选与分页在地址里；对 WP04 文件的改动都标了理由。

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
