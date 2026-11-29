---
work_package_id: WP14
title: 类表、属性表、草稿编辑、术语映射、质量与快照页面
dependencies:
- WP11
- WP12
- WP13
requirement_refs:
- FR-030
- FR-040
- FR-041
- FR-094
- FR-010
- FR-080
- NFR-002
- NFR-006
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T073
- T074
- T075
- T076
- T077
- T078
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: workbench/src/features/ontology/
create_intent:
- workbench/e2e/ontology.spec.ts
- workbench/e2e/draft-edit.spec.ts
- workbench/e2e/quality.spec.ts
execution_mode: code_change
owned_files:
- workbench/src/features/ontology/**
- workbench/src/features/quality/report/**
- workbench/src/features/versions/timeline/**
- workbench/tests/ontology/**
- workbench/tests/quality/report/**
- workbench/tests/versions/timeline/**
- workbench/e2e/ontology.spec.ts
- workbench/e2e/draft-edit.spec.ts
- workbench/e2e/quality.spec.ts
priority: P1
role: implementer
tags:
- M1
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP14 – 类表、属性表、草稿编辑、术语映射、质量与快照页面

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

本工作包交付本体工作页面（US2 的主战场）：类表与属性表（管理台表格，支持大词表分页与懒加载）、草稿编辑（改标签、注释、父类、重命名、排除字段）、术语映射表、质量报告页、快照时间线与草稿差异、序列化下载（Turtle 与 SHACL）。接口来自 WP08、WP13、WP07；本包只做前端。完成即满足：

- 给一个类指定父类后下载 Turtle 与 SHACL：两者都能被 rdflib 重新解析，Turtle 里有对应的 `rdfs:subClassOf`；下载后界面提示依据的快照哈希。
- 把父类指成它自己被拒，并在表单里说明违反的断言；草稿不变、没有新快照、输入保留。
- 保存合法修改后出现新快照（`origin` 为 `edited`，父快照是上一版），差异恰好列出本次修改——没有顺序或时间戳造成的伪差异。
- 类表、属性表分页正确：每页行数、总数与后端一致；中文名的关系各成独立的对象属性；待命名的标识（`Term_` 加 8 位十六进制）被标出。
- 质量报告页显示结论、阈值与断言明细；内核自带的通过标志不展示。
- `npx playwright test e2e/ontology.spec.ts e2e/draft-edit.spec.ts e2e/quality.spec.ts` 通过；a11y 扫描无严重问题。

对应需求：FR-030、FR-040、FR-041、FR-094、FR-010、FR-080、NFR-006、FR-124。

## Context & Constraints

**先读**（设计文档都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-08、IC-16、IC-05（确定性差异与自有质量断言）、Test Strategy 的「编辑同断言」「端到端」「可访问性」三行、Risks 的 R-8、R-10、R-15；`data-model.md` 的 Entity 3（TermMap）、4（Snapshot）、6（QualityReport）、7（Diff）与「值对象：规范形态（CanonicalOntology）」；`contracts/rest-api.md` 的「项目、来源、术语、快照与草稿、质量」；`contracts/openapi.yaml` 的 `CanonicalOntology`、`Snapshot`、`QualityReport`、`Diff`、`TermMap`、`/projects/{id}/draft`、`/projects/{id}/snapshots`、`/snapshots/{id}/serialization`、`/projects/{id}/quality-reports`、`/projects/{id}/diffs`、`/projects/{id}/terms/{kind}/{source_name}`；`spec.md` 的 FR-010、FR-014、FR-030、FR-040、FR-041、FR-094、FR-080、NFR-006、C-003、FR-124、US2 的验收场景 2 与 4、Edge Cases 的「空本体」与「大本体」；`quickstart.md` 的「M1」第 4、5 步；WP04 交付的 `workbench/DESIGN.md`。只读参考：`/Users/luofisher/ToolsChain/UI Design/skill/ai-admin-ui/SKILL.md`（表格与详情页的细则在 `references/admin-ui-spec.md` §3.3、§3.5）。

**依赖与接线**：

- WP04 已交付应用壳、状态原语、`workbench/src/api/client.ts`、`workbench/src/router.tsx`（含「本体、质量、版本」占位目的地）、语言资源、测试基座。
- WP08 已交付 `semantica/workbench/routes/snapshots.py`（`GET` / `POST /api/projects/{id}/snapshots`）、`semantica/workbench/routes/quality.py`（`POST /api/projects/{id}/quality-reports`）、序列化下载端点 `GET /api/snapshots/{id}/serialization?format=…`（响应头 `X-Snapshot-Hash` 带来源快照哈希）与 `GET /api/projects/{id}`（其中的 `draft_head_snapshot_id`）。
- WP13 已交付 `semantica/workbench/routes/draft.py`（`GET` / `PATCH /api/projects/{id}/draft`，六个 op：`set_label`、`set_comment`、`set_parent`、`rename`、`exclude_field`、`merge_classes`，字段见 `contracts/rest-api.md`「草稿编辑的操作」）、类与属性的分页列表 `GET …/draft/classes`、`…/draft/properties`（`q`、`offset`、`limit`）、`semantica/workbench/routes/terms.py`（术语映射的读取与维护）与 `semantica/workbench/services/draft.py`（每次编辑经规范化与质量断言并产生新快照；不合法时返回违反的断言）。
- WP07 的 `kernel/diff.py` 保证差异是确定性的；前端只呈现、不重算。
- WP11 的运行视图（`/runs/<run_id>`）与本包互相链接：时间线里链到产生快照的运行，产物卡片上的「完整列表」链到本包的分页页面。WP12 的项目详情是进入本包页面的入口。

硬性约束：

- **开闭原则（C-001）**：本包新增的文件落在 `workbench/src/features/ontology/**`、`workbench/src/features/quality/report/**`、`workbench/src/features/versions/timeline/**`、对应测试目录与三个端到端文件；对 WP04 文件的改动只能是「允许清单外的小改动」并写明理由：`workbench/src/router.tsx`（登记路由）、`workbench/src/i18n/en.json` 与 `workbench/src/i18n/zh.json`（文案）、`workbench/scripts/a11y-scan.mjs`（追加扫描矩阵条目）。
- **大型词表不能整体载入浏览器——按模块懒加载（R-8）**：路由级代码分割（动态 `import()`）；数据取回后只渲染当前页的行；筛选索引建一次后复用，不在每次按键时对整份词表重算。FIBO 全量约 146 MB，它的按模块懒加载不在本包（见 Risks）。
- **编辑被拒时说明违反的断言，不只置灰**（FR-094、US2 验收场景 4）：把服务端返回的原因完整显示在表单里，保留输入。
- **差异恰好列出本次修改**（FR-041）：由后端保证，前端原样呈现——不合并、不排序去重、不自己计算差异。
- **序列化下载走 WP08 的序列化端点**；下载后界面提示依据的快照哈希。下载用带 `X-API-Key` 的请求取文本，密钥不进地址。
- **前端不写一份推导**：不计算质量结论、不计算差异、不判断生命周期。「待命名」是对标识的纯语法判断（`Term_` 加 8 位十六进制，data-model Entity 3 的同一条规则），只用于标注。
- **诚实（C-003）**：内核自带的通过标志不展示；空本体的报告必然未通过，页面明确写「输入未达到频次门槛」。
- **风险级别**：草稿编辑是 L1（可逆写，自动执行，无需审批），需要建模者密钥；运行质量门与序列化下载是 L0。其它身份下编辑入口说明「需要建模者角色」，而不是藏起来。
- **界面规则（C-008）与工程规范（C-006）**：遵循 `DESIGN.md`（表格数字右对齐、等宽；五态七态；筛选与分页写进地址；每屏一个实心主按钮）；单元测试用 Node 内置 test runner；端到端只针对「构建产物 + 真实应用 + 临时工作区」；数据一律虚构（C-004）。

本工作包**不做**：导入对账页、SHACL 校验页、能力题（M3）；版本比较的完整页面、生长建议、重复判断（WP27）；发布与版本登记（WP15 及后续）；页内 AI 的「选中即委托」「问这份数据」（WP24）；运行轨迹与产物卡片本身、发起生成（WP11）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP11、WP12、WP13，须在三者合入 `feature/ontology-workbench` 之后开始：

```bash
spec-kitty agent action implement WP14 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T073 – 路由登记、接口模块与类表

- **Purpose**: 类表回答「有哪些类、各自的属性与规模」。它是管理台里第一张大数据表，分页、懒加载与数字排版在这里立起来。
- **Steps**:
  1. 开工先读已交付代码：WP13 的 `semantica/workbench/routes/draft.py`、`semantica/workbench/routes/terms.py`、`semantica/workbench/services/draft.py`，WP08 的 `semantica/workbench/routes/snapshots.py`、`semantica/workbench/routes/quality.py` 与序列化下载端点；对照 `contracts/openapi.yaml`。把 `PATCH /api/projects/{id}/draft` 各 op 的字段名（契约只钉了 `op` 的五个取值）、术语映射的读取端点、序列化端点的实际注册位置记入活动日志——以已交付代码为准。
  2. 路由：在 `workbench/src/router.tsx` 登记 `/projects/:projectId/ontology/classes`、`/projects/:projectId/ontology/properties`、`/projects/:projectId/ontology/terms`、`/projects/:projectId/quality`、`/projects/:projectId/versions`，替换 WP04 留下的「本体、质量、版本」占位项。
  3. `workbench/src/features/ontology/api.ts`：`getDraft`、`patchDraft`、`listTerms`、`putTerm`、`listSnapshots`、`runQuality`、`createDiff`、`downloadSerialization(snapshotId, format)`；只经 WP04 的 `api/client.ts`。
  4. `workbench/src/features/ontology/ClassTable.tsx`：列——显示名（标签，首列）、标识（等宽截短 + 复制，完整 IRI 可查）、父类、属性数、实体数（后端在草稿里给了才显示这一列，没给就不显示而不是显示 0）；每页 50 行；页码、筛选（按名称、只看待命名）、排序（按显示名）写进地址；行内操作「编辑」「查看属性」不只在悬停时出现；待命名的标识带「待命名」标注。
  5. 五态：草稿为空（说明先运行生成）、加载骨架、错误三问、正常、边界（超长标签、缺失的可选字段）；七态配齐行、分页按钮与筛选输入框；窄于 640px 表格转两行列表。
  6. 懒加载：`GET /api/projects/{id}/draft` 取回后在前端分页，只渲染当前页的行；页面模块动态 `import()`；筛选索引建一次后复用。
  7. `workbench/tests/ontology/class-table.test.tsx`：分页边界（0、1、50、51、2 500 行）、筛选与页码写进地址、待命名标注、数字列带右对齐的类名、后端没给实体数时该列不出现。
- **Files**: `workbench/src/features/ontology/**`、`workbench/tests/ontology/**`。允许清单外的小改动：`workbench/src/router.tsx`（理由：登记本体、质量、版本的路由）；`workbench/src/i18n/en.json` 与 `workbench/src/i18n/zh.json`（理由：界面文字一律经语言资源）；`workbench/src/features/projects/**`（理由：仅当 WP12 的项目详情缺进入本体页面的导航链接时补上，它是 WP12 的文件）。
- **Parallel?**: 否——T074–T078 依赖它。
- **Notes**: 「实体数」是否在 `CanonicalOntology` 里由 WP08 决定（它不参与内容哈希，另存在快照的旁路信息里）。项目详情（WP12）需要能进入这些页面：缺入口时在 WP12 的项目详情加几个链接（允许清单外的小改动，记录理由）。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/ontology/class-table.test.tsx && node scripts/check-i18n.mjs`。变红条件：51 行的数据没有出现第 2 页、翻页后地址没有变化、待命名的标识没有被标出、一次渲染了全部行。

### Subtask T074 – 属性表

- **Purpose**: 属性表回答「有哪些属性、定义域与值域是什么」；它也是「中文名的关系各成一个独立的对象属性」这条验收场景在管理台上的落点。
- **Steps**:
  1. `workbench/src/features/ontology/PropertyTable.tsx`：列——显示名、类型（对象 / 数据）、定义域（`domain[]`，多个逐一列出）、值域（对象属性为排序列表，数据属性为标量）、来源原文（`source_names[]`，映射到它的原文）；按类型筛选；分页与排序同类表；筛选写进地址。
  2. 中文名的关系：每个关系是独立的一行（类型「对象」），标识符为 ASCII、标签为中文原文；前端不合并、不改写（FR-010、FR-011）。
  3. 联动：类表的「查看属性」跳到属性表并带上「定义域含该类」的筛选（写在地址里）；属性表的行内操作「在类表中查看定义域」跳到类表并带上按类名的筛选。
  4. `workbench/tests/ontology/property-table.test.tsx`：类型筛选、定义域多值逐列、值域的两种呈现、来源原文列、联动后的地址。
- **Files**: `workbench/src/features/ontology/**`、`workbench/tests/ontology/**`。
- **Parallel?**: 与 T076、T077 并行。
- **Notes**: 被排除的一次性字段不出现在草稿里（它已被 `exclude_field` 排除）；不要在属性表里自己判断「哪些是一次性字段」。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/ontology/property-table.test.tsx`。变红条件：两个同名关系被合并成一行、定义域有多个类时只显示了第一个、值域列表被截成一个值。

### Subtask T075 – 草稿编辑与被拒原因

- **Purpose**: FR-094：不重新生成就改写草稿的唯一写路径。每次修改都重新经过规范化与质量断言并产生新快照；不合法的修改被拒绝并说明原因。
- **Steps**:
  1. `workbench/src/features/ontology/DraftEditPanel.tsx`：从类表或属性表选中一行，在右侧非模态侧板打开（宽度与退让按 `DESIGN.md` 的侧板裁决）；六种编辑对应六个 op：改标签 `set_label`、改注释 `set_comment`、指定父类 `set_parent`、重命名 `rename`、排除一次性字段 `exclude_field`、合并重复概念 `merge_classes`（在类表多选两个以上类后可用；字段 `sources[]`、`target`；合并后可撤销）。
  2. 指定父类：父类选择器只列现有类、可搜索；允许选到自身——是否成环由服务端判定，前端不拦截（否则用户看不到断言说明）。前端预检只做语法类检查（重命名的标识符合 `[A-Za-z_][A-Za-z0-9_]*`）。
  3. 保存：`PATCH /api/projects/{id}/draft`，一次提交一组 op；提交期间按钮显示进度且不重复提交。
  4. 被拒：400 → 在侧板内以 `role="alert"` 完整显示 `error.message` 与 `details` 里违反的断言（如父类不能是自身、会形成环、标识符重名）；输入保留；表格与时间线不变（没有新快照）。
  5. 成功：响应是新的规范形态；再取 `GET /api/projects/{id}` 的 `draft_head_snapshot_id` 与 `GET /api/projects/{id}/snapshots` 得到它的内容哈希，提示「已保存，新快照 <哈希前 12 位>」（可复制）；表格与时间线同步刷新。若 WP13 的响应直接带了快照标识，以其为准。
  6. 「可逆」如实呈现：每次保存产生新快照，旧快照仍在时间线里；本包不做「回滚到旧快照」，除非 WP13 提供了该接口。
  7. 角色：草稿编辑是 L1，需要建模者密钥；其它身份下侧板显示「需要建模者角色」并说明怎么换密钥。
  8. `workbench/tests/ontology/draft-edit.test.tsx`：自指父类被拒的展示（断言名出现在错误里）、输入保留、没有新快照、成功后的快照提示、重命名的语法预检、403 的文案。
- **Files**: `workbench/src/features/ontology/**`、`workbench/tests/ontology/**`。
- **Parallel?**: 与 T074、T076、T077 并行（不同文件）。
- **Notes**: 确认对话框只留给不可逆的操作；这些编辑都产生新快照、旧快照仍在，保存即时生效，不弹确认。保存失败不清空输入。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/ontology/draft-edit.test.tsx`。变红条件：服务端拒绝后只把按钮置灰而没有显示断言说明、被拒后输入被清空、被拒后时间线多了一行、前端把「选到自身」直接拦掉而没有发出请求。

### Subtask T076 – 术语映射表

- **Purpose**: 来源里的叫法对应哪个标识、哪些还待命名——人工条目是权威，这是「一个概念一个标识」在人这一侧的维护面（FR-010、IC-16）。
- **Steps**:
  1. `workbench/src/features/ontology/TermMapTable.tsx`：读取端点以 WP13 的 `semantica/workbench/routes/terms.py` 为准（`contracts/openapi.yaml` 只列了单条的 `PUT`）；列——种类（`class` / `relation` / `field`）、来源原文、标识、标签、来源（`human` 人工权威 / `auto` 自动）；按种类与来源筛选；分页。
  2. 待命名：标识形如 `Term_` 加 8 位十六进制的条目标「待命名」，并提供人工命名入口。
  3. 人工命名：`PUT /api/projects/{id}/terms/{kind}/{source_name}`，请求体 `{ identifier, label }`；标识须满足 `[A-Za-z_][A-Za-z0-9_]*`；同一项目内同一种类下唯一、`relation` 与 `field` 不得重名——前端只做语法预检，唯一性以服务端为准，被拒时显示原因并保留输入。
  4. 权威规则用文字说明：「来源」为人工的条目不会被自动流程覆盖，自动条目可以被人工覆盖。
  5. 建议接口 `GET /api/projects/{id}/term-suggestions` 由 WP23 接入（未接入时返回空列表）——本包不显示建议区。
  6. `workbench/tests/ontology/term-map.test.tsx`：待命名标注、人工命名的请求体、重名被拒的展示与输入保留、筛选。
- **Files**: `workbench/src/features/ontology/**`、`workbench/tests/ontology/**`。
- **Parallel?**: 与 T074、T075、T077 并行。
- **Notes**: 术语映射的导入导出格式（开放问题 Q-06）未定，本包不做导入导出。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/ontology/term-map.test.tsx`。变红条件：`Term_` 形式的标识没有被标出、人工命名发出的请求体缺 `identifier`、重名被拒后输入被清空。

### Subtask T077 – 质量报告页与快照时间线、草稿差异

- **Purpose**: 质量报告回答「质量过没过、问题在哪」；时间线回答「这个项目有过哪些版本」；差异回答「两版之间改了什么」（FR-030、FR-040、FR-041）。
- **Steps**:
  1. `workbench/src/features/quality/report/QualityReportPage.tsx`：打开页面即对当前草稿快照运行质量门（`POST /api/projects/{id}/quality-reports`，请求体 `{ snapshot_id, thresholds }`，L0），显示返回的报告——结论（`passed`：通过 / 未通过，文字加中性状态签，不只靠颜色）、本次阈值（`thresholds` 表格）、断言明细（`checks[]` 的 `code`、`severity`、`message`、`count`，错误在前，计数右对齐，`details` 展开）、绑定的快照（`snapshot_id`）。若 WP08 提供了按快照读取已保存报告的端点，优先显示它；没有就按「打开即重算」。
  2. 诚实：内核自带的通过标志不展示（FR-014、C-003）；空本体（类数为 0）的报告必然未通过，页面明确写「输入未达到频次门槛」。
  3. `workbench/src/features/versions/timeline/SnapshotTimeline.tsx`：`GET /api/projects/{id}/snapshots`，时间倒序——时间、来源（`generated` / `edited` / `imported`）、内容哈希（截短 + 复制）、父快照、产生它的运行（有则链接到 `/runs/<run_id>`）。
  4. 草稿差异：选两个快照（默认「上一版 → 当前」）→ `POST /api/projects/{id}/diffs`，请求体 `{ base_snapshot_id, target_snapshot_id }` → 显示摘要计数（新增 / 删除 / 修改的类与属性）与逐条变更（`detail[]` 的种类、元素类型、名称、字段、前后值）。前端原样呈现：不合并、不排序去重、不自己计算差异。
  5. 时间线的每一行留出下载入口的位置（下载本身在 T078）。
  6. `workbench/tests/quality/report/**` 与 `workbench/tests/versions/timeline/**`：错误在前、阈值表、空本体文案、时间倒序、差异区显示的条目数等于后端 `detail[]` 的长度且逐条字段一致。
- **Files**: `workbench/src/features/quality/report/**`、`workbench/src/features/versions/timeline/**`、`workbench/tests/quality/report/**`、`workbench/tests/versions/timeline/**`。
- **Parallel?**: 与 T074–T076 并行。
- **Notes**: 阈值可以由用户在页面上调整后重跑（L0）；重跑产生新的报告，仍绑定同一个快照。`contracts/openapi.yaml` 没有列质量报告的读取端点——以 WP08 的实际交付为准。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/quality/report/ tests/versions/timeline/`。变红条件：错误级的断言排在警告之后、页面出现了内核自带的通过标志、差异区的条目数与后端返回的不一致、前端代码里出现了自己计算差异的逻辑。

### Subtask T078 – 序列化下载、端到端与演示

- **Purpose**: 把 US1 与 US2 的验收落到真实浏览器：指定父类 → 下载两种序列化 → 现场重新解析；编辑被拒看得到断言；保存后差异恰好是本次修改。
- **Steps**:
  1. 序列化下载：在类表、属性表的页头与快照时间线的每一行提供「下载 Turtle」「下载 SHACL」→ `GET /api/snapshots/{id}/serialization`，`format` 为 `turtle` 或 `shacl-turtle`；用带 `X-API-Key` 的请求取文本后触发浏览器保存（不经页面跳转——密钥不能进地址）；保存后提示「依据快照 <哈希前 12 位>」，哈希取响应头 `X-Snapshot-Hash`。
  2. `workbench/e2e/ontology.spec.ts`：类表、属性表翻页（为分页在临时工作区的上传根下另造一份含 60 个类型的虚构数据集并登记为来源，格式与 WP08 样本一致，运行生成后得到超过一页的类表）；中文名的关系各成独立对象属性；带筛选与页码的地址刷新后回到同一页。
  3. `workbench/e2e/draft-edit.spec.ts`：把一个类的父类指定成它自己 → 被拒并显示断言名、时间线没有新行；改标签保存 → 时间线多一行（`edited`）、差异恰好 1 条；指定合法父类 → 下载 Turtle 与 SHACL → 测试用子进程调用仓库环境的 `python -c`（rdflib 是核心依赖）重新解析两个文件：解析成功、Turtle 含对应的 `rdfs:subClassOf`；记录下载提示里的快照哈希。
  4. `workbench/e2e/quality.spec.ts`：质量报告页显示结论、阈值与断言明细；空项目的报告显示「输入未达到频次门槛」。
  5. 可访问性与留痕：把类表、属性表、术语映射、质量、时间线与编辑侧板的可达状态加进 `workbench/scripts/a11y-scan.mjs` 的矩阵，`npm run test:a11y`；按 WP12 的口径顺手量一次类表首屏（NFR-002 的另一半：p95 ≤ 500 毫秒），结果写进活动日志。
  6. 演示留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP14/README.md` 与证据。
- **Files**: `workbench/src/features/ontology/**`、`workbench/src/features/versions/timeline/**`、`workbench/e2e/ontology.spec.ts`、`workbench/e2e/draft-edit.spec.ts`、`workbench/e2e/quality.spec.ts`、`kitty-specs/ontology-workbench-01M8K940/demos/WP14/**`。允许清单外的小改动：`workbench/scripts/a11y-scan.mjs`（理由：把本包页面的状态加进扫描矩阵）；`workbench/tests/setup/**`（理由：端到端辅助缺「造大数据集」「解析 Turtle」时补上）。
- **Parallel?**: 依赖 T073–T077。
- **Notes**: 端到端的草稿数据来自虚构样本的一次生成（经 WP11 的发起入口或接口）；60 个类型的数据集只存在于临时工作区，不进仓库。
- **验证**: `cd workbench && npx playwright test e2e/ontology.spec.ts e2e/draft-edit.spec.ts e2e/quality.spec.ts && npm run test:a11y`。变红条件：下载的 Turtle 或 SHACL 不能被 rdflib 解析、Turtle 里没有对应的 `rdfs:subClassOf`、自指父类被接受、差异条目数不是 1、axe 报出 serious 或 critical。

## Test Strategy

按模块运行：

```bash
cd /Users/luofisher/ToolsChain/semantica-cn
pytest tests/workbench/routes/test_draft.py tests/workbench/routes/test_terms.py tests/workbench/routes/test_quality.py tests/workbench/routes/test_exports.py -q    # 先确认依赖的接口是绿的
cd workbench && npm ci && npm run build
node scripts/check-i18n.mjs && npx tsc -b
node --import tsx --import ./tests/setup/dom.mjs --test tests/ontology/ tests/quality/report/ tests/versions/timeline/
npx playwright test e2e/ontology.spec.ts e2e/draft-edit.spec.ts e2e/quality.spec.ts    # 构建产物 + 真实应用 + 临时工作区
npm run test:a11y
python3 scripts/shoot.py ontology --widths 1440,768,390 && python3 scripts/shoot.py versions --widths 1440,768,390
```

夹具与数据：草稿来自 WP08 虚构样本的一次生成；分页用例另造 60 个类型的虚构数据集（只在临时工作区）；重新解析 Turtle 与 SHACL 用仓库环境里的 rdflib（端到端以子进程调用 `python -c`）。不需要对话模型或决策服务。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行；不用开发服务器加伪造接口，不复用已运行的服务。

既有测试不受影响：`npx playwright test e2e/projects.spec.ts e2e/sources.spec.ts` 与 `npm run test:a11y` 里既有矩阵条目仍然通过；本包不新增后端文件。

## Risks & Mitigations

- **大词表的懒加载**：类表与属性表用 WP13 的分页端点 `GET …/draft/classes`、`…/draft/properties`（`q`、`offset`、`limit`）按页取数，只渲染当前页；整份 `GET …/draft` 只在导出与差异时用。FIBO 全量（约 146 MB）的按模块懒加载记入活动日志并上报，不在本包加端点。若实现中发现单页取数仍让首屏超时，同样上报而不是硬扛。
- **`PATCH` 各 op 的字段名契约没有钉死** → 以 WP13 已交付代码为准，开工第一步就把字段名记入活动日志；前端不猜字段。
- **契约缺口：没有术语映射的读取端点与质量报告的读取端点** → 以 WP08、WP13 的实际交付为准；质量页没有可读的已存报告时按「打开即重算」。
- **序列化端点的归属写得不一致**：卡片写 `routes/exports.py`，`contracts/openapi.yaml` 把它标在快照标签下 → 路径相同即可，以实际注册为准，界面只依赖路径与 `X-Snapshot-Hash`。
- **前端自己算差异或合并条目** → 只呈现后端 `detail[]`；单测断言条目数与字段逐一相等；被拒原因全文显示，单测与端到端断言断言名可见。
- **把「可逆」做成前端回滚** → 回滚需要后端接口，本包不做；页面上如实说明「旧快照仍在时间线里」。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `node scripts/check-i18n.mjs`、`npx tsc -b`、单元测试、`npx playwright test e2e/ontology.spec.ts e2e/draft-edit.spec.ts e2e/quality.spec.ts`、`npm run test:a11y` 全部通过。
- [ ] 下载的 Turtle 与 SHACL 能被 rdflib 重新解析、Turtle 含对应的 `rdfs:subClassOf`；自指父类被拒并显示断言；保存后的差异恰好是本次修改。
- [ ] 相对基线，本包只新增归属清单内的文件；对 WP04、WP12 文件的改动逐条标了「允许清单外的小改动」与理由。
- [ ] 前端没有任何质量结论、差异或生命周期的推导代码；内核自带的通过标志没有出现在页面上。
- [ ] 已按演示清单向用户演示并留档：`kitty-specs/ontology-workbench-01M8K940/demos/WP14/README.md` 写有每行实际结果、证据文件名、演示日期与用户结论「通过 / 需返工」。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：`cd workbench && npm ci && npm run build` 之后用 `semantica-workbench` 启动（不用开发服务器、不用伪造接口、不用静态截图），以 `quickstart.md`「M1」第 4、5 步为底。

**演示前准备**：

- 启动命令：`cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && cd workbench && npm ci && npm run build && cd .. && semantica-workbench --port 8765 --no-browser`。
- 密钥：「建模者」密钥（草稿编辑是 L1）。
- 数据：一个已对 WP08 虚构样本跑过一次生成的项目（草稿里已有类与属性）；另备一个空项目用于演示「输入未达到频次门槛」。分页演示用一份含 60 个类型的虚构数据集（放在临时工作区的上传根下，不进仓库）。
- 本地决策服务与对话模型：都不需要；不在时对本包没有任何影响。
- 第 6 行要在终端现场重新解析：确认仓库环境里 `python -c "import rdflib"` 可用。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|----------|
| 1 | 进入「类表」（用 60 个类型的数据集生成的项目） | 表格首列是显示名，其后等宽截短的标识、父类、属性数；数字右对齐；每页 50 行，底部有总数与翻页；「待命名」的类带文字标注 | FR-080、FR-010 |
| 2 | 翻到第 2 页，再按 F5 | 第 2 页的内容原样回来（页码在地址里）；窗口缩窄时表格转成两行列表，没有横向滚动条 | FR-080、NFR-006 |
| 3 | 进入「属性表」，按类型筛「对象」 | 每个中文名的关系各占一行，标识符是 ASCII、标签是中文原文；定义域、值域、来源原文逐列可见 | FR-010、FR-080 |
| 4 | 在类表选一个类，点「编辑」，把父类选成它自己，保存 | 侧板内出现被拒说明，写着违反的断言（如父类不能是自身）；输入还在；快照时间线没有新行 | FR-094 |
| 5 | 把父类改成另一个合法的类，保存 | 提示「已保存，新快照 <哈希前 12 位>」；类表里该类的父类已更新；时间线多一行，来源为「编辑」 | FR-094、FR-040 |
| 6 | 点「下载 Turtle」与「下载 SHACL」 | 浏览器保存两个文本文件；界面提示「依据快照 <哈希前 12 位>」。终端用 rdflib 解析：两个文件都解析成功并打印三元组数，Turtle 里能查到对应的 `rdfs:subClassOf` 三元组 | FR-040、FR-030 |
| 7 | 改一个类的标签并保存，再进「版本」看差异 | 时间线再多一行；差异区恰好 1 条修改——元素是那个类、字段是标签、旧值与新值各一字不差；没有别的条目 | FR-041、FR-094 |
| 8 | 进入「质量报告」 | 结论（通过 / 未通过）是文字加状态签；阈值表列出本次阈值；断言明细错误在前，每条有代码、严重度、说明与计数；页面上没有内核自带的通过标志 | FR-030、FR-014 |
| 9 | 切到空项目的「质量报告」 | 结论「未通过」，并明确写「输入未达到频次门槛」 | FR-030、C-003 |
| 10 | 进入「术语映射」 | 按种类列出原文 → 标识 → 标签；来源一列写明「人工」或「自动」；待命名的条目带标注，点人工命名后来源变为「人工」 | FR-010、FR-094 |
| 11 | 看「版本」时间线 | 时间倒序的快照列表：时间、来源（生成 / 编辑）、截短的内容哈希（可复制）、父快照；产生它的运行可点进运行视图 | FR-040 |
| 12 | 终端运行 `npm run test:a11y` | 扫描输出 0 serious、0 critical | NFR-006 |

**演示留档**：演示后写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP14/README.md`（清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」）；截图或录屏放 `demos/WP14/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：生成运行的轨迹与产物卡片、发起生成（WP11）；项目与来源管理（WP12）；导入对账、SHACL 校验、能力题（M3）；版本比较的完整页面、生长建议、重复判断（WP27）；发布与版本登记（M2 及之后）；「问这份数据」「交给 AI」（WP24）；回滚到旧快照（没有后端接口）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `cd workbench && grep -rnE "subClassOf|passed *=|lifecycle" src/features`：前端没有自己算质量结论、差异或生命周期；只有对「待命名」标识的纯语法判断。
2. 被拒原因是否全文显示：读 `DraftEditPanel` 的错误分支与单测；评审者自己把父类选成自身走一遍。
3. 差异区只呈现后端 `detail[]`（没有排序去重与合并）；`e2e/draft-edit.spec.ts` 里「差异恰好 1 条」是怎么数出来的。
4. 下载走的是 `GET /api/snapshots/{id}/serialization`，密钥在请求头而不是地址；提示里的哈希来自 `X-Snapshot-Hash`。
5. 懒加载：页面模块是动态 `import()`，表格只渲染当前页；若有人在本包加了后端分页端点，要求撤回并说明（路由文件不归本包）。
6. 对 WP04、WP12 文件的改动都标了「允许清单外的小改动」与理由。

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
