---
work_package_id: WP13
title: 草稿编辑服务与术语映射（后端）
dependencies:
- WP07
- WP08
requirement_refs:
- FR-010
- FR-011
- FR-013
- FR-014
- FR-040
- FR-094
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T068
- T069
- T070
- T071
- T072
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/kernel/draft_ops.py
create_intent:
- semantica/workbench/kernel/draft_ops.py
- semantica/workbench/repositories/terms.py
- semantica/workbench/services/draft.py
- semantica/workbench/routes/draft.py
- semantica/workbench/routes/terms.py
- tests/workbench/kernel/test_draft_ops.py
- tests/workbench/services/test_draft_service.py
- tests/workbench/routes/test_draft.py
- tests/workbench/routes/test_terms.py
execution_mode: code_change
owned_files:
- semantica/workbench/kernel/draft_ops.py
- semantica/workbench/repositories/terms.py
- semantica/workbench/services/draft.py
- semantica/workbench/routes/draft.py
- semantica/workbench/routes/terms.py
- tests/workbench/kernel/test_draft_ops.py
- tests/workbench/services/test_draft_service.py
- tests/workbench/routes/test_draft.py
- tests/workbench/routes/test_terms.py
priority: P1
role: implementer
tags:
- M1
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP13 – 草稿编辑服务与术语映射（后端）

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

本工作包提供不经内核生成就能改写本体的**唯一写路径**：对当前草稿做可逆修改——改标签、改注释、指定父类、重命名、排除一次性字段、合并重复概念——每次修改都重新经过规范化与质量断言并产生新快照，撤销即把草稿指针指回旧快照；同时交付术语映射的仓储、读取与人工命名接口（人工条目为权威）。纯后端、没有界面（不需要演示）。完成即满足：

- 自指父类、值域指向不存在的类、与既有标识符重名均被拒绝，响应说明违反了哪条断言；父类成环、父类不存在同样被拒。
- 合法修改保存后出现新快照（`origin = "edited"`，父快照是修改前的草稿），当前草稿指针指向它，差异恰好列出本次修改；修改后内容与之前相同时返回既有快照、不新增行。
- 编辑产生的草稿与生成产生的草稿走同一套规范化与质量断言；修改后质量门不通过的编辑被拒绝并列出未通过的断言。
- 「合并重复概念」`merge_classes(sources[], target)` 把源类的父类、属性与引用迁到目标并移除源，同样经规范化与质量断言并产生新快照；合并之后重新生成，被合并的类型得到目标的标识符（FR-123 的合并走这里，不另开写路径）。
- 撤销把当前草稿指针指回旧快照，不删除任何快照；撤销后 `GET /api/projects/{id}/draft` 的内容哈希回到之前的值。
- 人工术语条目覆盖自动条目；自动流程（重新生成）不覆盖人工条目；人工命名之后重新生成，标识符跟着人工命名走。
- `GET …/draft/classes` 与 `…/draft/properties` 分页可用（`q`、`offset`、`limit`），同一查询两次结果顺序相同；`pytest tests/workbench/kernel/test_draft_ops.py tests/workbench/services/test_draft_service.py tests/workbench/routes/test_draft.py tests/workbench/routes/test_terms.py -q` 通过。

对应需求：FR-094、FR-010、FR-011、FR-013、FR-014、FR-040。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-16、不变量 I-1 与 I-2，Test Strategy 的「编辑同断言」一行，风险 R-2、R-11；`contracts/kernel-adapter.md` 的「公开函数」（`apply_draft_ops`、`canonicalize`、`run_quality`、`diff`）、「规范形态」规则 2、4、5、6（编辑必须遵守同样的规则）、「保证」G-14、「失败形态」；`contracts/rest-api.md` 的「项目、来源、术语、快照与草稿、质量」一节——**草稿编辑的操作表是本包操作集与字段名的依据**；`contracts/openapi.yaml` 的 `/projects/{project_id}/draft`、`/draft/classes`、`/draft/properties`、`/projects/{project_id}/terms`、`/projects/{project_id}/terms/{kind}/{source_name}`、`/projects/{project_id}/term-suggestions` 及 `CanonicalOntology`、`TermMap` 模式；`data-model.md` 的 Entity 3（TermMap 及其不变量）、Entity 4、6、7 与「事务边界」表；`research.md` 的 R1 C2（层级推断的回退分支造成自指父类）、决策 D-T1（标识符策略：人工权威 → 占位符）与 D-T4（消歧结果写回术语映射表）、对抗性证据的 F-05 与 R-19；`spec.md` 的 FR-123（概念重复判断：可撤销的合并）；`quickstart.md` 的 M1 第 4、5 步。

**接上什么**：

- WP07：`canonical.canonicalize` / `content_hash`、`quality.run_quality` / `Thresholds`、`diff.diff`。
- WP08：`services/snapshot.py` 的 `write_snapshot_artifact` 与 `commit_snapshot(conn, …, extra_writes=…)`（两段式落盘，并在调用方的「立即」事务里推进 `draft_head`）、`services/quality.py` 的 `create_quality_report` 与 `create_diff`、`services/__init__.py::to_http_error`、`services/generation.py` 里临时的 `load_term_map` / `record_auto_terms` / `term_map_hash`（本包用仓储取代）。
- WP06：`kernel/__init__.py`（`InputRejected`、`TermMap`、`TermEntry`）、`identify.mint_iri` / `resolve_identifier`。
- WP02：`repositories/base.py` 的仓储接口形态（连接注入、不自行提交）、`db/connection.py` 的「开始立即事务」助手。
- WP03：`auth.current_identity` 与角色校验依赖（建模者）。
- 本包之后谁接：WP14 的类表、属性表、草稿编辑、术语映射与快照页面调用本包路由（分页端点供大词表懒加载）；WP23 把术语映射的**建议**接进 `GET /api/projects/{id}/term-suggestions`，采纳与撤销的写入走本包的仓储；WP27 的重复判断对概率不低于阈值的候选调用本包的合并操作；WP08 的生成服务改用本包的 `repositories/terms.py`。

硬性约束：

- **唯一入口**：`kernel/draft_ops.py` 是草稿可逆编辑的唯一入口（它在 `kernel/` 里，因为要调用内核的规范化）；编辑服务只能产出「待规范化草稿」，落盘前必经 `canonicalize` 与 `run_quality`（G-14）——不得出现绕过它们的保存路径，合并也一样。
- **操作集以契约为准**：`PATCH /api/projects/{id}/draft` 一次一个操作（请求体 `{op, …}`），六种操作的名称与字段见 rest-api.md 的操作表。注意 `contracts/openapi.yaml` 的 `PATCH /draft` 还停留在旧稿（`ops` 数组、五种操作、`exclude_property`）——以 rest-api.md 的操作表为准，并把这一处不一致记入活动日志（见 Risks）。
- **人工条目为权威**：`origin = "human"` 的条目不会被自动流程覆盖。`origin` 的取值以 data-model Entity 3 与 openapi 的 `TermMap` 模式为准（`human` / `auto`）；rest-api 端点表与 openapi 的摘要里写的 `manual` 与它们不一致，同样记入活动日志。
- **开闭原则与工程规范**：只新增文件；不碰 `pyproject.toml`、`uv.lock`、`MANIFEST.in`；核心依赖不增加；测试按模块运行；提交信息用 Conventional Commits。
- **事务纪律**：带守卫的写入走「开始立即事务」，守卫在事务内读取。
- **身份**：只认每请求的 `X-API-Key`；写接口是 L1（建模者角色），读取接口是 L0；审计带 `assurance: "local"`。
- **C-004**：夹具全部虚构。

**本工作包不做什么**：草稿编辑与术语映射的界面（WP14）；术语映射的**建议**与自动采用（WP23）；重复候选的筛选、决策模型判断与「合并进入提案」（WP27——本包只提供合并操作本身）；重新生成（WP08）；发布与提案（WP15）；导入（WP25）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP07（规范形态、质量断言、差异）与 WP08（快照、质量与差异的服务、`to_http_error`），待它们合并回 `feature/ontology-workbench` 后开始：

```bash
spec-kitty agent action implement WP13 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T068 – `repositories/terms.py`：术语映射仓储

- **Purpose**: 「一个概念一个标识」靠术语映射表维持；它是人工命名与自动命名之间唯一的裁判（D-T1、D-T4）。
- **Steps**:
  1. 按 WP02 `repositories/base.py` 的约定写：连接注入、不自行提交；联合主键 `(project_id, kind, source_name)`；字段取 data-model Entity 3：`identifier`、`label`、`suggested_by`、`confidence`、`judgment_id`、`origin`、`updated_at`。
  2. 接口：`get_term_map(conn, project_id) -> TermMap`（WP06 的只读映射）、`upsert_human(conn, project_id, kind, source_name, identifier, label)`、`record_auto(conn, project_id, entries)`（已存在的 `human` 条目一律跳过）、`entries_by_identifier(conn, project_id, kind, identifier)`（合并与重命名时要改写的条目靠它找）、`list_terms(conn, project_id, kind=None)`（人工条目在前，组内按 `(kind, source_name)` 排序）、`term_map_hash(conn, project_id) -> str`（条目按 `(kind, source_name)` 排序后做规范 JSON 再取 SHA-256——算法从 WP08 的 `services/generation.py` 搬来，同一份数据搬迁前后结果必须相同）。
  3. 不变量在写路径上强制：`identifier` 匹配 `^[A-Za-z_][A-Za-z0-9_]*$`；同一项目内同一 `kind` 下唯一；`relation` 与 `field` 之间也不得重名；违反 → `InputRejected`（`IDENTIFIER_TAKEN` / `INVALID_IDENTIFIER`）。多个来源原文映射到同一个标识是允许的（同义合并、概念合并都靠它）。
  4. 把 `services/generation.py` 里的 `load_term_map`、`record_auto_terms`、`term_map_hash` 改为委托本仓储。**允许清单外的小改动**：`semantica/workbench/services/generation.py`，理由：那三个函数是 WP08 在本包交付前的临时实现，WP08 的提示文件已约定由本包的仓储取代；只改这三个函数体，行为不变，WP08 的测试必须原样通过。
  5. 测试放在 `tests/workbench/routes/test_terms.py` 与 `tests/workbench/services/test_draft_service.py`（仓储没有独立的测试文件——归属文件里没有它）：人工条目覆盖同名自动条目（`origin` 变为 `human`、`identifier` 更新）；`record_auto` 不碰 `human` 条目；`relation` 与 `field` 重名被拒；`list_terms` 人工条目在前且顺序稳定；`term_map_hash` 只随条目内容变化、与读取顺序无关。
- **Files**: `semantica/workbench/repositories/terms.py`、`tests/workbench/services/test_draft_service.py`、`tests/workbench/routes/test_terms.py`。允许清单外的小改动：`semantica/workbench/services/generation.py`（见第 4 步）。
- **Parallel?**: 否——其余子任务依赖它。
- **Notes**: `kind` 取 `class`、`relation`、`field`；`source_name` 是来源里的原文（可以是中文，经路径参数传入时要做百分号编码）。表由 WP02 的 `001_init.sql` 建好，本包只写仓储，不加表。
- **验证**: `pytest tests/workbench/services tests/workbench/routes -q` 通过（WP08 的用例在委托之后原样通过）；把 `record_auto` 里「跳过 `human` 条目」那一句去掉后，「人工条目不被覆盖」的用例必须变红（改完撤回）。

### Subtask T069 – `kernel/draft_ops.py`：可逆编辑的唯一入口

- **Purpose**: 把「允许怎样改草稿」集中成一个纯函数，非法编辑在这里就被拒绝，而不是等到保存时才出错（G-14）。
- **Steps**:
  1. `DraftOp`（不可变数据类，`op` 取 rest-api 操作表的六种：`set_label`、`set_comment`、`set_parent`、`rename`、`exclude_field`、`merge_classes`；字段名逐字取自该表）与 `apply_draft_ops(current: CanonicalOntology, ops: Sequence[DraftOp], terms: TermMap) -> ApplyResult`：按顺序在副本上应用，返回**待规范化草稿**与需要写回的术语条目——调用方必须再经 `canonicalize` 与 `run_quality`。接口一次只提交一个操作（见 T071），序列参数是为契约签名保留的。
  2. 各操作的语义：`set_label(identifier, label)` / `set_comment(identifier, comment)` 改一个类或属性的标签/注释（标签改成空串时规范化会回退为名字——规则 6）；`set_parent(identifier, parent)` 指定父类；`rename(identifier, new_name)` 改标识符并同步改所有引用它的地方（定义域、值域、父类、类内属性列表），IRI 经 `mint_iri` 重铸；`exclude_field(identifier)` 把一个数据属性从草稿里排除。
  3. `merge_classes(sources, target)`：把源类的父类、属性与引用迁到目标并移除源。规则固定——(a) 定义域或值域里含源类的属性，把源类换成目标（去重）；(b) 父类是源类的类，父类改为目标；(c) 避免目标成为自己的父类（目标的父类是源类时，目标接过源类的父类；会造成环则拒绝）；(d) 目标的 `source_names` 并入各源类的 `source_names`（溯源不丢）；(e) 移除源类；(f) 术语映射里标识等于源类的条目改写为目标标识的人工条目——这样重新生成时被合并的类型得到目标的标识符。合并只是编辑，不直接动已发布版本；「合并进入提案」是 WP27 的事。
  4. 拒绝规则（都抛 `InputRejected`，`details` 写明违反的断言代码）：`set_parent` 的父类是自己（`SELF_PARENT`）、不存在（`PARENT_NOT_FOUND`）或会造成环（`PARENT_CYCLE`，含 A→B→A）；`rename` 的新标识符不合法（`INVALID_IDENTIFIER`）或已被别的类或属性占用（`IDENTIFIER_TAKEN`）；`merge_classes` 的目标不存在（`TARGET_NOT_FOUND`）、某个源不存在或不是类（`TARGET_NOT_FOUND`）、目标在源列表里（`MERGE_INTO_SELF`）；操作的对象不存在（`TARGET_NOT_FOUND`）；`ops` 为空（`EMPTY_OPS`）。
  5. 结构断言兜底 `assert_structure(pending)`: 无论经过哪种操作，都在结果上再跑一遍「值域与定义域指向存在的类（`RANGE_NOT_FOUND` / `DOMAIN_NOT_FOUND`）、标识符合法且唯一、父类不成环」；任何一条不成立都拒绝——六种操作里没有直接改值域的入口，「值域指向不存在的类」由它兜住：某个操作的实现若漏改引用（比如合并时忘了改写值域），结果在这里被拒绝，而不是放行非法草稿。
  6. `apply_draft_ops` 本身是纯函数；它之后的 `canonicalize` 会用到内核的命名规则，那一步在 `kernel_call()` 里。
  7. `tests/workbench/kernel/test_draft_ops.py`（表驱动）：每种操作一个正例（结果里恰好只有预期的字段变了）；每条拒绝规则一个反例，并断言 `details` 里的断言代码；`rename` 之后所有引用同步更新且 IRI 重铸；`merge_classes`：两个类合并后源的属性与引用都指向目标、源被移除、目标的 `source_names` 含两者的原文、术语条目改写为目标；`assert_structure` 对一份值域指向不存在类的手写草稿抛 `RANGE_NOT_FOUND`；变异——把 `merge_classes` 里改写值域的那一段换成恒等函数后，合并必须被 `RANGE_NOT_FOUND` 拒绝；一批操作里只要有一个非法，整批不生效（不留下半改的草稿）。
- **Files**: `semantica/workbench/kernel/draft_ops.py`、`tests/workbench/kernel/test_draft_ops.py`。
- **Parallel?**: 是（与 T068 并行；T070 依赖两者）。
- **Notes**: 契约的六种操作没有「直接改值域/定义域」的入口；若评审认为需要（例如人工修正指向文件外类的值域），那是契约变更，不在本包自行增加。`exclude_field` 只作用于当前草稿；「已排除字段」没有持久化位置（规格没有定义），重新生成后该字段会回来——如实标注，不自行加表。
- **验证**: `pytest tests/workbench/kernel/test_draft_ops.py -q` 通过；把第 4 步里 `SELF_PARENT` 的检查去掉后，断言错误代码为 `SELF_PARENT` 的那条用例必须变红（此时只剩第 5 步的结构断言在拦，代码已不同——改完撤回）。

### Subtask T070 – `services/draft.py`：编辑服务（规范化 → 质量断言 → 新快照 → 差异）与撤销

- **Purpose**: 保证编辑与生成走同一套规范化与断言（IC-16 的风险：编辑绕过规范化），把每次编辑的差异留痕，并让「可逆」是真的可逆。
- **Steps**:
  1. `get_draft(project_id) -> CanonicalOntology`：读 `draft_head_snapshot_id` 指向的快照工件；指针为空时抛 `InputRejected`（`NO_DRAFT`）。
  2. `apply_edit(project_id, op, actor, thresholds=None) -> EditResult`，顺序固定：(a) 事务外读当前草稿、术语映射与项目设置；(b) `apply_draft_ops([op])`（纯计算）；(c) 在 `kernel_call()` 里 `canonicalize`（`origin = "edited"`，`meta` 用项目的基址、名称、版本）→ `run_quality`（阈值缺省取项目的 `default_thresholds`）；(d) 质量门不通过 → 抛 `InputRejected`（`QUALITY_GATE_FAILED`，`details` 列出未通过的断言）——草稿的每一次保存都必须停在一个能过质量门的状态上；(e) 事务外 `write_snapshot_artifact`；(f) 「立即」事务里 `commit_snapshot`（`origin = "edited"`，`parent_snapshot_id` = 修改前的草稿，`source_fingerprints` 沿用父快照，`term_map_hash` 取写入术语条目之后的值），并经 `extra_writes` 在同一事务里写质量报告、差异（`diff(旧草稿, 新草稿)`）、`rename` 与 `merge_classes` 产生的人工术语条目与审计事件。
  3. 内容没有变化（新哈希等于旧哈希）→ 返回既有快照，不新增快照行与差异行，指针不动。
  4. `restore_draft(project_id, snapshot_id=None, actor) -> Snapshot`——撤销：在「立即」事务里把 `draft_head` 指回指定的、属于本项目的快照（省略时取当前草稿的 `parent_snapshot_id`），写审计事件；**不产生新快照、不删除任何快照**。快照不属于本项目或指针为空 → `InputRejected`。合并与任何编辑的撤销都走这里：撤销后 `get_draft` 的内容哈希回到之前的值。
  5. `list_draft_entries(project_id, kind, q=None, offset=0, limit=100) -> {items, total, offset, limit}`：对当前草稿的类（`kind = "class"`）或属性（`kind = "property"`）分页；`q` 对标识与标签做子串匹配（不区分大小写）；排序恒为规范形态的顺序（按 `name`），所以同一查询两次结果顺序相同；`limit` 上限 500。
  6. `suggest_terms(project_id) -> list`：返回空列表——`GET /api/projects/{id}/term-suggestions` 的位置留给 WP23，接入时只改这一个函数。
  7. 测试 `tests/workbench/services/test_draft_service.py`：改一个标签 → 新快照、`origin = "edited"`、`parent_snapshot_id` 正确、差异恰好是 1 个修改的类、0 增、0 删；指定父类 → 差异恰好是 1 个修改（`parent`），且导出里有对应的 `rdfs:subClassOf`；重命名一个被两个属性引用的类 → 差异恰好列出这个类与那两个属性；排除一个数据属性 → 恰好 1 个删除；合并两个类 → 差异恰好列出 1 个删除的类与定义域/值域受影响的属性，重新生成后两个类型得到同一个标识符；自指父类、与既有标识符重名 → 抛 `InputRejected` 且 `details` 含断言代码，快照表与指针都没有变化；一次会降低覆盖率的修改 → `QUALITY_GATE_FAILED`；空操作 → 返回既有快照；连续两次编辑后依次撤销 → 草稿哈希先回到第一次编辑后的值、再回到最初的值，快照行数不变；分页：`total` 等于条目数、各页拼接起来等于整体且无重复、`q` 只命中标识或标签含该子串的条目；两个基于同一个旧草稿的并发编辑各自产生新快照，后提交者成为当前草稿（行为如实记录，见 Risks）。
- **Files**: `semantica/workbench/services/draft.py`、`tests/workbench/services/test_draft_service.py`。
- **Parallel?**: 依赖 T068、T069。
- **Notes**: 重命名与术语映射的同步：`rename` 对这个元素的每个来源原文写下人工条目，保证下一次重新生成得到同一个标识符——否则重新生成会把占位符带回来，人工命名等于白做；`merge_classes` 同理。来源指纹沿用父快照：编辑不重新读来源。撤销只动指针，所以它对「依据是否变化」的判定是可见的（I-2）。
- **验证**: `pytest tests/workbench/services/test_draft_service.py -q` 通过；把 (d) 那一步去掉后，「会降低覆盖率的修改被拒」那条用例必须变红（改完撤回）；把 `restore_draft` 改成「新建一个内容相同的快照」后，「撤销后快照行数不变」那条用例必须变红（改完撤回）。

### Subtask T071 – `routes/draft.py`：草稿读取、分页、编辑与撤销接口

- **Purpose**: 让页面（WP14）能在不重新生成的前提下改草稿、能撤销、能对大词表懒加载，并原样拿到「违反了哪条断言」。
- **Steps**:
  1. `router` 暴露（路径与参数以 openapi.yaml 为准）：`GET /api/projects/{project_id}/draft`（200 返回规范形态；项目不存在或没有草稿 → 404 `NO_DRAFT`）、`GET /api/projects/{project_id}/draft/classes` 与 `/draft/properties`（查询参数 `q`、`offset`、`limit`，默认 100、上限 500；200 返回 `{items, total, offset, limit}`）、`PATCH /api/projects/{project_id}/draft`（请求体是**一个操作** `{op, …}`，字段按 rest-api.md 的操作表；200 返回新的规范形态，并在响应头 `X-Snapshot-Id` 带新快照的编号）、`POST /api/projects/{project_id}/draft/restore`（请求 `{snapshot_id?}`；200 返回 `{draft_head_snapshot_id, snapshot}`——撤销端点契约没有登记，见 Risks）。
  2. 操作的请求模型在路由模块顶部用 pydantic 写清（一个带判别字段的模型，六种操作各一种）；对象用 `identifier` 指定，不接路径。
  3. 错误形态：`InputRejected` → 400（`details` 原样带断言代码）；`KernelFailure` → 500；都用 `to_http_error`（WP08）。请求体不符合 schema → 422。
  4. 级别：读取与分页是 L0（任何预置身份）；编辑与撤销是 L1（建模者角色）；评审者或发布者密钥写 → 403（`FORBIDDEN_ROLE`），并按 I-6 留痕。
  5. 测试 `tests/workbench/routes/test_draft.py`：先经 WP08 的生成端点得到一份草稿；把 T070 的每条断言从接口层复现一遍（quickstart M1 第 5 步：把一个类的父类指成它自己 → 400 并说明违反的断言；改成合法修改 → 200，出现新快照，`diff` 恰好列出本次修改）；请求体缺 `op` 或字段不全 → 422；项目没有草稿 → 404；分页的默认值、上限与越界（`offset` 超过 `total` 返回空列表）；角色不符 → 403；不带密钥 → 401；合并后调用撤销 → `GET /draft` 的哈希回到合并前。
- **Files**: `semantica/workbench/routes/draft.py`、`tests/workbench/routes/test_draft.py`。
- **Parallel?**: 依赖 T070。
- **Notes**: 编辑立即落成快照（FR-094：每次修改都产生新快照）——服务端没有「未保存的工作副本」，页面上未提交的改动由前端持有。openapi.yaml 的 `PATCH /draft` 仍是旧稿（`ops` 数组）；若评审要求以 openapi 为准，改路由的请求模型即可，服务与 `apply_draft_ops` 不变。
- **验证**: `pytest tests/workbench/routes/test_draft.py -q` 通过；把角色校验依赖去掉后，「评审者密钥被拒」那条用例必须变红（改完撤回）。

### Subtask T072 – `routes/terms.py`：术语映射的读取与人工命名

- **Purpose**: 人工命名是术语归一的第 3 步里「人」的那一半；没有维护接口，待命名的占位符永远只能靠重新生成。
- **Steps**:
  1. `router` 暴露：`GET /api/projects/{project_id}/terms`（可选 `kind` 过滤；人工条目在前，每条带 `origin`——`human` 或 `auto`；L0）、`PUT /api/projects/{project_id}/terms/{kind}/{source_name}`（请求 `{identifier, label?}`；人工命名，`origin = "human"`，200 返回条目；L1）、`GET /api/projects/{project_id}/term-suggestions`（WP23 接入前返回 `[]`；L0）。
  2. 人工命名的约束在接口层同样成立：`identifier` 不合法 → 422；与同项目其它条目重名 → 400 `IDENTIFIER_TAKEN`；`kind` 不在枚举内 → 422。中文 `source_name` 经路径参数传入，测试用百分号编码。人工条目可以被下一次 `PUT` 改写（同一来源原文换一个标识），这样写错的命名有出路。
  3. 测试 `tests/workbench/routes/test_terms.py`：生成之后 `GET` 能看到自动条目（`origin = "auto"`，含 `Term_…` 占位符），人工条目排在前面；对一个占位条目 `PUT` 人工命名 → `origin = "human"`、`identifier` 更新；再次生成 → 新快照里这个类的标识符是人工命名的那个；对同一条目再 `PUT` 成另一个标识 → 以最后一次为准；`term-suggestions` 返回 `[]` 且状态 200；`kind` 不合法 → 422。
- **Files**: `semantica/workbench/routes/terms.py`、`tests/workbench/routes/test_terms.py`。
- **Parallel?**: 依赖 T068（T070 的 `suggest_terms`）。
- **Notes**: 「人工条目覆盖自动条目」的完整链路：`PUT` → `origin = "human"` → `get_term_map` 返回人工标识 → `resolve_identifier` 优先用它（WP06）→ 生成结果用它。`term-suggestions` 的响应形态（建议列表、概率、是否自动采用）由 WP23 定义；采纳与撤销的路由也由 WP23 在本文件追加（它已按「允许清单外的小改动」登记）；本包只保证路由存在、不报错、返回空列表。
- **验证**: `pytest tests/workbench/routes/test_terms.py -q` 通过；把 `record_auto` 改成无条件覆盖后，「再次生成仍是人工命名」那条用例必须变红（改完撤回）。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/kernel/test_draft_ops.py tests/workbench/services/test_draft_service.py tests/workbench/routes/test_draft.py tests/workbench/routes/test_terms.py -q
pytest tests/workbench/services tests/workbench/routes -q          # WP08 的用例在仓储取代临时函数之后原样通过
pytest tests/workbench/kernel -q                                   # G-14 与 WP07 的保证
pytest tests/workbench/guard -q                                    # 上游零改动 + 分层导入门（`services/generation.py` 的改动在允许清单内）
```

夹具与数据：复用 `tests/workbench/fixtures/sample_entities.json`（WP08，虚构）生成草稿，再在其上编辑；非法编辑与合并的用例在 `test_draft_ops.py` 里用手写的规范形态（虚构类名）；分页用例用手写的一份上千个类的虚构草稿（只用于分页，不经过内核）。服务与路由测试用 WP08 的 `tests/workbench/services/conftest.py` 与 `tests/workbench/routes/conftest.py`。`canonicalize` 与 `run_quality` 里的内核调用真实执行，不模拟。

既有测试不受影响：`pytest tests/test_issue_1513_slim_core.py tests/test_python_support_policy.py -q`（核心依赖仍为 22 个）。

## Risks & Mitigations

- **编辑或合并绕过规范化** → 唯一入口 + 结构断言兜底；评审时 grep `commit_snapshot` 的调用点，确认每个调用点之前都有 `canonicalize` 与 `run_quality`。
- **两份契约对 `PATCH /draft` 的写法不一致**（openapi.yaml 是 `ops` 数组与五种操作，rest-api.md 是一次一个操作与六种） → 卡片指明字段名见 rest-api.md 的操作表，按它实现并记入活动日志；评审时若裁定以 openapi 为准，只改路由的请求模型。
- **契约没有撤销端点** → 「撤销即把草稿指针指回旧快照」按卡片实现为 `POST /draft/restore` 并上报；WP27 的重复判断另有自己的撤销端点，二者都只是移动指针。
- **并行工作包对合并的写法不一致**（WP27 的提示文件按旧卡片写成「在 `kernel/grow.py` 里自行变换、不得修改 `draft_ops.py`」） → 以新卡片为准：合并走本包的 `merge_classes` 与编辑服务，不另开写路径；评审时若 WP27 仍另写一份合并，要求它改为调用本包。
- **并发编辑同一草稿（两个标签页）后写覆盖先写** → 契约的请求体只有操作本身，没有依据版本；若实现中发现需要乐观并发控制，可加可选的 `base_snapshot_id` 并在不匹配时返回 409，但默认不做并记入活动日志（不自行扩大契约）。
- **排除的字段在重新生成后回来；合并掉的类在重新生成时复活** → 前者规格没有「已排除字段」的持久化位置，如实标注、不自行加表；后者靠合并时写回的人工术语条目避免（有测试）。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/kernel/test_draft_ops.py tests/workbench/services/test_draft_service.py tests/workbench/routes/test_draft.py tests/workbench/routes/test_terms.py -q` 全绿。
- [ ] 自指父类、值域指向不存在的类、与既有标识符重名各自被拒并说明断言；合法修改产生新快照且差异恰好列出本次修改。
- [ ] 合并迁移了父类、属性与引用并移除源，重新生成后标识符一致；撤销后草稿哈希回到之前的值且快照行数不变。
- [ ] 六种操作的名称与字段逐字等于 rest-api.md 的操作表；类与属性的分页端点顺序稳定；两处契约不一致已记入活动日志。
- [ ] 人工条目覆盖自动条目、重新生成不覆盖人工条目、人工命名后重新生成标识符一致——三条都有会失败的测试；WP08 的用例在委托之后原样通过。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `commit_snapshot` 的每个调用点之前是否都有 `canonicalize` 与 `run_quality`；有没有第二条写路径（包括合并）。
2. 评审者自己走一遍 quickstart M1 第 5 步：自指父类被拒 → 合法修改 → 新快照 → 差异恰好；再走一遍「合并 → 撤销」。
3. 结构断言的变异是否真的会红（把合并里改写值域的那一段换成恒等函数）。
4. 人工条目是否在仓储写路径上受保护；重新生成后标识符是否跟着人工命名与合并。
5. 操作集与字段名是否逐字等于契约；`PATCH /draft` 两份契约的不一致是否已记入活动日志；`services/generation.py` 的改动是否只限于三个委托函数。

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
