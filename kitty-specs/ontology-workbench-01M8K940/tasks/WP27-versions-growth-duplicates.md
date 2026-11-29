---
work_package_id: WP27
title: 版本、差异、生长建议与重复判断
dependencies:
- WP14
- WP23
requirement_refs:
- FR-041
- FR-042
- FR-043
- FR-123
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T150
- T151
- T152
- T153
- T154
phase: Phase 3 - 现成本体与演化（M3）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: semantica/workbench/kernel/grow.py
create_intent:
- semantica/workbench/kernel/grow.py
- semantica/workbench/services/growth.py
- semantica/workbench/services/versioning.py
- semantica/workbench/routes/versions.py
- semantica/workbench/routes/growth.py
- workbench/e2e/versions.spec.ts
- tests/workbench/kernel/test_grow.py
- tests/workbench/services/test_growth_service.py
- tests/workbench/services/test_versioning_service.py
- tests/workbench/routes/test_versions.py
- tests/workbench/routes/test_growth.py
execution_mode: code_change
owned_files:
- semantica/workbench/kernel/grow.py
- semantica/workbench/services/growth.py
- semantica/workbench/services/versioning.py
- semantica/workbench/routes/versions.py
- semantica/workbench/routes/growth.py
- workbench/src/features/versions/compare/**
- workbench/src/features/versions/growth/**
- workbench/src/features/versions/migrate/**
- workbench/tests/versions/compare/**
- workbench/tests/versions/growth/**
- workbench/tests/versions/migrate/**
- workbench/e2e/versions.spec.ts
- tests/workbench/kernel/test_grow.py
- tests/workbench/services/test_growth_service.py
- tests/workbench/services/test_versioning_service.py
- tests/workbench/routes/test_versions.py
- tests/workbench/routes/test_growth.py
priority: P2
role: implementer
tags:
- M3
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP27 – 版本、差异、生长建议与重复判断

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

本工作包让本体能够持续演化而不让人淹没在草稿里：任意两个快照的**确定性**版本比较、已发布版本的登记表与旧版本迁移、生长建议（新数据出现既有本体未覆盖的类型或字段时，给出建议新增的类与属性及依据，可转为提案；在现有类的候选短名单上由决策模型选择并给出「都不是」的概率）、概念重复判断（确定性规则筛候选，决策模型给概率，可撤销的合并进入提案）。完成即满足：

- 同一对快照连续比较两次，差异清单逐项相同；差异里没有由列表顺序或时间戳造成的伪变化。
- 生长建议的候选短名单来自确定性检索（`kernel/grow.py`）；决策模型只在短名单上作选择，测试里调用的是固定概率的假服务；送给决策模型的状态不超过 300 个 token。
- 概率不低于阈值的重复候选合并产出新快照并成为一张提案草稿的目标；撤销后 `GET /api/projects/{id}/draft` 的内容哈希回到合并前的值；已发布版本始终未被改动。
- 决策服务不可用时，生长建议与重复判断退回「待你确认」（交给人），其余功能不受影响，运行不失败。
- 迁移不改写任何已发布版本与既有快照；迁移结果经规范化与质量断言，成为一个新的草稿快照。
- `pytest tests/workbench/kernel/test_grow.py tests/workbench/services/test_growth_service.py tests/workbench/services/test_versioning_service.py tests/workbench/routes/test_versions.py tests/workbench/routes/test_growth.py -q` 与 `cd workbench && npx playwright test e2e/versions.spec.ts` 通过。

对应需求：FR-041、FR-042、FR-043、FR-123、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`contracts/kernel-adapter.md` 的 `diff` 与 `suggest_growth` 两个函数签名、「规范形态」「导出与导入各自闭环」；`data-model.md` 的 Entity 4（Snapshot）、Entity 7（Diff、Proposal）、Entity 10（PublishedVersion）、Entity 24（Judgment，`purpose` 取 `growth` 与 `duplicate`）；`contracts/sse-events.md` 的 `judgment.made`；`contracts/openapi.yaml` 的 `/projects/{project_id}/diffs`、`/projects/{project_id}/proposals`、`Plan.source`；`plan.md` 的 IC-12、IC-10（决策模型部分）、I-24 与风险 R-24、R-25；`spec.md` 的 US6、FR-041、FR-042、FR-043、FR-122、FR-123、D-17、Q-08；`research.md` 的 R1（C8、C11）、D-T6、「本地决策模型（StartLux-Decision）实测」；`quickstart.md` 的「陷阱速查」。

**依赖与本包的接法**：

- WP14 交付快照时间线与草稿差异页（`workbench/src/features/versions/timeline/**`）；WP08 交付 `GET /api/projects/{id}/snapshots`、`GET /api/projects/{id}/draft` 与 `POST /api/projects/{id}/diffs`（差异来自 WP07 的 `kernel/diff.py`）。本包的比较页复用同一条差异接口，不另写差异算法。
- WP23 交付 `kernel/decision.py`（客户端，`POST http://127.0.0.1:8090/v1/systemone`，默认 `think_mode: "never"`）与 `agent/judgment.py`（使用纪律：候选短名单、阈值与自动生效的可撤销、判断留痕、不可用时交给人）。本包的判断调用只经过 `agent/judgment.py`，以其公开接口为准。
- WP15 交付 `repositories/published_versions.py`（已发布版本）与提案的创建、提交、批准接口；WP13 交付 `kernel/draft_ops.py`（草稿可逆编辑的唯一入口）与 `services/draft.py`；WP06 交付 `kernel/normalize_in.py`（`normalize_entities_relationships` → `NormalizedInput`）。

硬性约束：

- **开闭原则（C-001）**：只新增文件；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包预计不需要动）。路径白名单（计划 I-7）：`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`。
- 仓库工程规范：惰性导入；可选依赖守护；测试按模块运行、不全量 `pytest`；提交信息用 Conventional Commits；环境用 `uv`。
- **决策模型的使用纪律**（FR-122、I-24）：只回答有选项的判断题并给出概率；默认关闭长思考；只有概率不低于阈值、且可撤销的判断才自动生效，其余交给人；每次判断的概率、阈值与耗时留痕；它不生成文本，也不判定风险级别与动作类。权重许可是非商业（CC BY-NC 4.0），工作台不随包分发或下载任何权重（C-009）。
- **合并不直接改本体**：合并的结果只以提案草稿的形式存在，提交与审批走 WP15 的既有接口；已发布版本不动。提案的风险级别与所需角色只来自策略文件 `policy/risk_policy.yaml`。
- 领域规则只在 `domain/`（WP03）；本包的服务层只编排事务，不重写提案状态机的任何守卫；**前端不得再写一份推导**。
- 所有夹具、截图与文档不使用真实企业名、真实单号（C-004）。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；表格数字右对齐、等宽；概率用等宽字体显示固定小数位；缺失或未经模型核对的概率用文字「待你确认」，不留空白；每屏一个实心主按钮；文案两种语言同时加。

**本包不做**：确定性差异算法本身（WP07）与草稿差异页（WP14）；决策模型客户端与判断纪律（WP23）；提案状态机、审批与发布（WP15、WP21、WP22）；决策阈值的评测集校准（WP23 与 `spec.md` Q-08，本包只消费阈值并把所用阈值随判断留痕）；实例数据的迁移（规格把实例建图标为「部分」）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP14 与 WP23，待二者合并回 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP27 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T150 – `kernel/grow.py`：确定性的生长候选与重复候选

- **Purpose**: 给决策模型和界面提供「确定性的那一半」：候选由代码算出，模型只在候选上做选择，人只在候选上拍板。
- **Steps**:
  1. `suggest_growth(ontology: CanonicalOntology, normalized: NormalizedInput) -> GrowthSuggestions`（签名见 `contracts/kernel-adapter.md`）：对归一化输入里出现、而规范形态未覆盖的类型与字段，产出建议新增的类与属性，每条带**依据**——出现次数、来源里的类型名或字段名、样例数。
  2. 每个未覆盖的类型附带一份**现有类的候选短名单**：按名称相似与结构相似（属性集合、关系的两端类型）排序后截断到一个固定上限（上限由实现者实测后定并写成常量）；短名单序列化后不超过 300 个 token（NFR-012、R-24）。
  3. `find_duplicate_candidates(ontology) -> list[DuplicateCandidate]`：确定性规则——规范化后相同的标签或名字、相同的属性定义域与值域签名、名称仅差单复数或大小写；每条候选带命中的规则与共有的属性清单。规则写成数据表，不散落在代码里。
  4. `merge_duplicates(ontology, keeper, merged, terms) -> CanonicalOntology`：合并两个重复概念的确定性变换；产出必须再经 `canonicalize` 与 `run_quality`（与 `apply_draft_ops` 同样的纪律）。
  5. 全部输出排序去重；同一输入两次调用结果逐字节相同。
  6. `tests/workbench/kernel/test_grow.py`：虚构夹具（一个两三个类的小本体 + 一份含新类型与新字段的来源；一对同名类、一对仅差单复数的类）；不调用任何模型。
- **Files**: `semantica/workbench/kernel/grow.py`、`tests/workbench/kernel/test_grow.py`。
- **Parallel?**: 是——本子任务只依赖 WP06、WP07 已交付的适配层；T151 依赖它。
- **Notes**: 内核有进程级单例，本文件若调用内核须经 `_gate.py` 串行化。不调用内核的 `VersionManager`（`compare_versions` 易碎、`migrate_ontology` 只改版本标签，见 `research.md` R1 的 C11）。`merge_duplicates` 的落点见 T151 的 Notes。
- **验证**: `pytest tests/workbench/kernel/test_grow.py -q`；把 `find_duplicate_candidates` 结果的排序去掉后，「同一输入两次调用逐字节相同」用例必须变红；把短名单上限改成不截断后，「短名单不超过 300 个 token」用例必须变红。

### Subtask T151 – `services/growth.py` + `routes/growth.py`：生长建议、重复判断与「转为提案」

- **Purpose**: 把确定性的候选接到决策模型与提案流程上：模型给概率，阈值决定是否自动生效，人始终有撤销与确认的入口。
- **Steps**:
  1. 生长建议作为一次 `kind: "grow"` 的运行（`RunKind` 已含 `grow`），经既有的 `POST /api/projects/{id}/runs` 发起（`params: {source_id, snapshot_id?}`，只含标识符）；步骤定义与执行函数放本文件：读取并归一化来源 → 确定性候选（T150）→ 决策模型在短名单上选择（可见、可停止的步骤）→ 汇总为建议清单。在运行引擎登记这些步骤的方式按 WP09 `services/run_engine/` 的实际结构确定，不改 WP09 的文件；确需一行注册时在活动日志记录理由。
  2. 决策调用走 `agent/judgment.py`：每道题是「这个新类型是不是某个现有类」的选择题，选项即短名单；读取返回的 `probabilities` 与 `none_probability`（「都不是」的概率）；`purpose` 为 `growth`；`think_mode` 默认 `never`；不问「你有多大把握」这类元问题。
  3. 阈值纪律：概率不低于阈值的判断才自动生效，自动生效的只是「把建议标注为匹配到某个现有类」这一可撤销的标注；其余交给人确认；服务不可用时全部交给人、运行不失败；每次判断写一条判断记录并发 `judgment.made`。
  4. 「转为提案」`POST /api/projects/{id}/growth/suggestions/{run_id}/propose`（L1）：把用户勾选的建议（新增类、新增属性、把某类型归到某个现有类）作为一批草稿操作应用到当前草稿 → 新快照（经规范化与质量断言）→ 创建一张变更集类提案**草稿**（`kind: change_set`，`target_snapshot_id` 为新快照；标题与 `what` 由模板生成，数量不写在文字里）。提交与审批走 WP15 的既有接口。
  5. 重复判断 `POST /api/projects/{id}/growth/duplicates`（L1）：对指定快照运行 T150 的候选规则，再逐条交给决策模型（`purpose: duplicate`，是否题「是否同一概念」）。概率不低于阈值的，调用 T150 的 `merge_duplicates` 产出合并后的快照——它成为当前草稿（更新 `draft_head_snapshot_id`）并作为一张变更集提案草稿的目标；低于阈值或服务不可用的列为「待你确认」，由人点「合并」或「不是重复」。
  6. 撤销 `POST /api/projects/{id}/growth/duplicates/{proposal_id}/undo`（L1）：在一个「开始立即事务」里把 `draft_head_snapshot_id` 指回合并前的快照并作废这张草稿提案（草稿尚未进入审批，没有需要保留的决定）；合并产生的快照行不删除（快照不可变），只是不再是当前草稿。
  7. `routes/growth.py` 的读接口：`GET /api/projects/{id}/growth/suggestions?run_id=…`、`GET /api/projects/{id}/growth/duplicates?snapshot_id=…`。级别以策略文件为准，本文件不写级别。
  8. 测试 `tests/workbench/services/test_growth_service.py`、`tests/workbench/routes/test_growth.py`：决策调用用固定概率的假服务，覆盖高于阈值、低于阈值、服务不可用三种。
- **Files**: `semantica/workbench/services/growth.py`、`semantica/workbench/routes/growth.py`、`tests/workbench/services/test_growth_service.py`、`tests/workbench/routes/test_growth.py`。允许清单外的小改动：`semantica/workbench/services/run_engine/**` 里登记 `grow` 步骤的一行（仅当 WP09 的结构没有别的登记途径时），理由：`grow` 是契约里已有的运行种类，需要一条把步骤接进引擎的路径。
- **Parallel?**: 与 T152 并行；依赖 T150。
- **Notes**: 「合并」走 WP13 交付的草稿编辑操作 `merge_classes`（`PATCH /api/projects/{id}/draft`，`{op: "merge_classes", sources: [...], target: ...}`——把源的父类、属性与引用迁到目标并移除源，经同一套规范化与质量断言并产生新快照）；`kernel/grow.py` 只负责找出候选与建议，**不自行改写本体，也不得修改 WP13 的 `draft_ops.py`**。合并后的快照成为当前草稿并作为一张变更集提案草稿的目标；撤销把草稿指针指回合并前的快照。
- **验证**: `pytest tests/workbench/services/test_growth_service.py tests/workbench/routes/test_growth.py -q`；把「服务不可用时交给人」改成抛错后，「决策服务不可用」用例必须变红；把撤销端点改成空操作后，「撤销后恢复原快照」用例必须变红。

### Subtask T152 – `services/versioning.py` + `routes/versions.py`：版本比较、登记表与迁移

- **Purpose**: 让「演化」可以被看清和跟上：任意两个快照的差异、已发布版本的登记表、以及把旧版本的本体带到新版本的结构上。
- **Steps**:
  1. 版本登记表只读 WP15 的 `repositories/published_versions.py`：`GET /api/projects/{id}/versions` 返回 `version_label`、`snapshot_id`、`published_by`、`created_at`、`manifest_ref`，按发布时间倒序。发布时登记版本的动作在 WP15（`services/publish.py`），本包**不另写一份登记**。
  2. 比较 `POST /api/projects/{id}/versions/compare` `{base_snapshot_id|null, target_snapshot_id}`：复用 WP07 `kernel/diff.py`（经 WP08 的差异服务），返回 `summary`（新增、删除、修改的类与属性各多少）与 `detail`（逐条 `kind, elementType, name, field, before, after`）；同一对输入两次调用结果逐字节相同；首次发布（基线为空）照常支持。
  3. 迁移 `POST /api/projects/{id}/versions/migrate` `{source_snapshot_id, target_version_id}`：先算差异，再产出 (a) 迁移清单——旧版本每个类与属性在新结构里的去向（保留 / 改名 / 删除 / 类型或定义域值域变化）；(b) 迁移后的草稿——把旧快照按差异改写为新结构，经 `canonicalize` 与 `run_quality` 后成为一个 `origin: "edited"` 的新快照并更新当前草稿指针（L1，可撤销：指回原快照）。
  4. 不调用内核的 `compare_versions` 与 `migrate_ontology`；不改写任何已发布版本或既有快照。
  5. 测试 `tests/workbench/services/test_versioning_service.py`、`tests/workbench/routes/test_versions.py`：虚构夹具覆盖改名、删除、新增与类型变化；断言已发布版本的行与工件在迁移前后逐字节相同。
- **Files**: `semantica/workbench/services/versioning.py`、`semantica/workbench/routes/versions.py`、`tests/workbench/services/test_versioning_service.py`、`tests/workbench/routes/test_versions.py`。
- **Parallel?**: 是——与 T150、T151 并行。
- **Notes**: 「迁移」的精确语义（是否产出新快照、实例数据是否跟着迁移）规划文档没有进一步定义——按上面的最低口径实现，并把实际取舍写进活动日志。若实现中发现发布动作没有写入 `version_label` 或登记表缺字段，停止并在活动日志记录，交调度者裁决（那是 WP15 的文件）。
- **验证**: `pytest tests/workbench/services/test_versioning_service.py tests/workbench/routes/test_versions.py -q`；把迁移服务改成直接更新已发布版本对应的快照内容后，「已发布版本迁移前后逐字节相同」用例必须变红。

### Subtask T153 – 前端：版本比较页与迁移页

- **Purpose**: 把确定性差异与迁移结果以管理台表格呈现，用户能亲眼核对「没有伪变化」「已发布版本没被动过」。
- **Steps**:
  1. `workbench/src/features/versions/compare/ComparePage.tsx`，路由 `/projects/{id}/versions/compare?base=…&target=…`（两个快照标识写进地址，刷新后仍在）：两个选择器（来自快照时间线，带已发布版本标签）、摘要数字（新增 / 删除 / 修改，右对齐等宽）、逐条变更表（默认 6 行加「另外 N 条」）。同一对快照刷新两次，清单逐项相同。
  2. 与 WP14 的草稿差异页互相链接：草稿差异看「当前草稿相对什么改了」，本页看「任意两个快照」；两处用同一套变更行的展示规则，不各写一套。
  3. `workbench/src/features/versions/migrate/MigratePage.tsx`，路由 `/projects/{id}/versions/migrate`：选旧快照（通常是某个已发布版本对应的快照）与目标版本 → 预览迁移清单 → 「生成迁移后的草稿」。页面写明：已发布版本不会被改写；结果是新的草稿快照，可撤销。
  4. 迁移结果区显示新快照哈希（等宽、可复制）、质量门结论与「撤销」（指回原快照）。
  5. 页面路由在 WP04 的 `router.tsx` 登记；文案两种语言同时加。组件测试放 `workbench/tests/versions/compare/`、`workbench/tests/versions/migrate/`。
- **Files**: `workbench/src/features/versions/compare/**`、`workbench/src/features/versions/migrate/**`、`workbench/tests/versions/compare/**`、`workbench/tests/versions/migrate/**`。允许清单外的小改动：`workbench/src/router.tsx`、`workbench/src/i18n/{en,zh}.json`、`workbench/src/features/versions/timeline/**`（时间线上加「比较」「迁移」两个入口链接），理由：路由、文案键与既有页面的入口链接只能在这几处登记。
- **Parallel?**: 是——与 T154 并行；依赖 T152 的接口形态（可先按本文件写的端点契约搭界面，用注入的假数据）。
- **Notes**: 摘要数字直接取接口的 `summary`，不由前端对 `detail` 重新计数——否则一处漏数就会与后端不一致。
- **验证**: `cd workbench && npm run test:shell`；把比较页的摘要改成前端对 `detail` 重新计数并漏掉「删除」后，「摘要与接口同值」用例必须变红。

### Subtask T154 – 前端：生长建议与重复判断页 + 端到端用例

- **Purpose**: 把「模型给了多大概率、哪些已经自动生效、怎么撤销」摆在用户眼前。
- **Steps**:
  1. `workbench/src/features/versions/growth/GrowthPage.tsx`，路由 `/projects/{id}/growth`：选来源 → 发起 `grow` 运行 → 运行结束后出现建议清单：每条显示类型（新增类 / 新增属性 / 归到现有类）、依据（出现次数、来源名称）、决策模型给出的选择与概率（等宽）；没有概率的写「待你确认」而不是留空。
  2. 建议可勾选，点「转为提案」→ 快照时间线多出一个新快照，提案列表多一张草稿；页面链接到那张提案。
  3. 重复判断区：候选对列表（两个名字、命中的规则、共有属性数）与「是同一概念」的概率；已自动合并的带「可撤销」，其余带「合并」「不是重复」两个按钮。点「撤销」后当前草稿哈希回到原值。
  4. 步骤展开里能看到判断留痕（概率、阈值、耗时、是否生效）——复用 WP23 的 `workbench/src/features/console/judgment/**` 组件，不重写。
  5. 组件测试放 `workbench/tests/versions/growth/`：高于阈值、低于阈值、服务不可用三种情形的渲染；撤销后哈希回退。
  6. `workbench/e2e/versions.spec.ts`：比较两个版本看差异 → 生长建议转提案 → 重复判断的概率、合并后撤销 → 旧版本迁移到新版本。端到端里的决策调用用固定概率的假服务（通过测试专用的注入点，不依赖 8090）。
- **Files**: `workbench/src/features/versions/growth/**`、`workbench/tests/versions/growth/**`、`workbench/e2e/versions.spec.ts`。允许清单外的小改动：`workbench/src/router.tsx` 与 `workbench/src/i18n/{en,zh}.json`（理由同 T153）。
- **Parallel?**: 是——与 T153 并行；依赖 T151 的接口形态。
- **Notes**: 页面上不出现任何由模型生成的数字：出现次数来自 T150 的确定性统计，概率来自判断记录。
- **验证**: `cd workbench && npx playwright test e2e/versions.spec.ts`；把撤销端点从路由里去掉后，「合并后撤销、草稿哈希回到原值」那一步必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/kernel/test_grow.py -q
pytest tests/workbench/services/test_growth_service.py tests/workbench/services/test_versioning_service.py -q
pytest tests/workbench/routes/test_versions.py tests/workbench/routes/test_growth.py -q
pytest tests/workbench/kernel/test_diff.py tests/workbench/agent/test_judgment.py -q   # WP07、WP23 的保证，本包复用
cd workbench && npm ci && npm run build && npm run test:shell
cd workbench && npx playwright test e2e/versions.spec.ts
```

夹具与数据：虚构的小本体（两到三个类）与一份含新类型、新字段的来源（放 `tests/workbench/fixtures/`，与 WP08 的虚构样本同一风格）；差异夹具覆盖改名、删除、新增与类型变化。决策模型在测试里全部是固定概率的假服务；真实的 8090 服务只用于演示与可选冒烟，不进常规回归。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行：不用开发服务器、不用伪造接口；决策调用经测试专用的注入点替换为固定概率的假服务。若 `package.json` 已有的测试脚本 glob 不覆盖新目录，按「允许清单外的小改动」加一个脚本并在活动日志记录。

既有测试不受影响：`pytest tests/workbench/kernel/test_diff.py -q`（WP07 的确定性差异）与 `pytest tests/workbench/guard -q` 仍然通过。

## Risks & Mitigations

- **决策模型时延随状态长度与题数增长（R-24）** → 状态只放短名单与摘要（不超过 300 个 token）；默认 `think_mode: never`；批量判断作为可见、可停止的步骤；用「短名单不超过 300 个 token」的用例钉住。
- **权重为非商业许可且有量化精度损失（R-25）** → 不随包分发权重；阈值与评测集版本随判断留痕；阈值由 WP23 的评测集校准，本包不自行调低。
- **「合并」与草稿编辑操作集不匹配** → 按 T151 的 Notes 二选一并记录；合并不绕过 `canonicalize` 与 `run_quality`；「撤销后恢复原快照」的用例必须成立。
- **迁移语义未定义、内核的版本工具不可靠** → 不调用 `compare_versions` 与 `migrate_ontology`；迁移只产出新草稿，用「已发布版本迁移前后逐字节相同」兜住。
- **模型给出的概率被当成结论直接落盘** → 低于阈值或服务不可用一律交给人；测试覆盖三种情形，评审时确认「不可用」那一例没有任何东西被自动改掉。
- **并行工作包改动同一处（运行引擎的步骤登记、`router.tsx`）** → 只做登记性的一行改动并在活动日志写明；合并冲突时后合并者让先合并者。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 卡片「独立测试」列出的五组 `pytest` 路径、`npm run test:shell` 与 `npx playwright test e2e/versions.spec.ts` 全绿；`pytest tests/workbench/guard -q` 仍然通过。
- [ ] 同一对快照两次比较的差异清单逐项相同；生长建议的候选来自 `kernel/grow.py` 的确定性检索。
- [ ] 重复候选的合并在撤销后恢复原快照；合并不直接改本体，只以提案草稿存在；决策服务不可用时判断交给人。
- [ ] 迁移不改写任何已发布版本或既有快照；提交信息符合 Conventional Commits；没有真实企业名、真实单号；没有渐变、模糊、表情符号图标。
- [ ] 已按演示清单向用户演示并留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP27/README.md`（含用户结论「通过 / 需返工」）；没有这份留档不得标记完成。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `spec.md` US6 的验收场景为底（`quickstart.md` 的 M3 没有为版本与生长单列步骤）。

**演示前准备**：

- 构建与启动同上；`--workspace` 指向一个空的临时目录，演示结束后整目录删除。
- 身份：首次启动时终端打印的**建模者**密钥（生长、合并与迁移都是 L1 的可逆写）。
- 数据：演示前用虚构样本走两次「生成 → 编辑 → 提交 → 发布」，得到 v1、v2 两个已发布版本（v2 相对 v1 有一个改名、一个新增类、一个删除的属性）；再准备一份含新类型的虚构来源。
- **需要本地决策服务**（8090）才能看到真实概率。不在时如实演示降级行为：候选照常列出，判断标「待你确认」，合并与归类都由人点，其余功能不受影响——这本身就是一条要求，演示时说明。
- 对话模型不需要。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|---------|
| 1 | 打开比较页，选 v1 与 v2 | 摘要显示「新增 N · 删除 N · 修改 N」，与逐条变更表的条数对得上（改名、新增类、删除的属性都在表里）；刷新两次清单逐项相同；地址里带着两个快照标识 | FR-041 |
| 2 | 在生长页选那份含新类型的来源，点「生成生长建议」 | 轨迹出现步骤（读取来源、确定性候选、决策模型选择）；建议清单里每条有类型、出现次数与来源名称；有决策服务时显示选中的现有类、它的概率和「都不是」的概率，没有时写「待你确认」 | FR-042、FR-122 |
| 3 | 勾选两条建议，点「转为提案」 | 快照时间线多出一个新快照；提案列表多一张**草稿**，目标快照是新快照；已发布版本不变 | FR-042 |
| 4 | 在重复判断区查看候选（演示数据里放一对仅差单复数的类） | 列出这一对，写明命中的规则与「是同一概念」的概率；有决策服务时是真实数值，没有时显示「待你确认」 | FR-123 |
| 5 | 点「合并」，再点「撤销」 | 合并后当前草稿哈希变为新值并出现一张提案草稿；撤销后草稿哈希回到合并前的值（页面上两个哈希可对照），提案草稿消失；已发布版本不变 | FR-123 |
| 6 | 在迁移页选 v1 对应的快照与目标版本 v2，点「生成迁移后的草稿」 | 先看到迁移清单（保留 / 改名 / 删除 / 变化各多少）；生成后出现新快照哈希与质量门结论；页面写明已发布版本未被改写；点「撤销」后草稿指回原快照 | FR-043 |
| 7 | 展开「决策模型选择」那一步 | 判断留痕可见：每道题的概率、所用阈值、耗时、是否生效 | FR-122 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP27/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」，并写明演示时决策服务是否在运行；截图或录屏放 `demos/WP27/`。**没有这份留档，工作包不得标记完成。**

**本包不演示的内容**：提案的审批与发布（WP15、WP21、WP22）；决策模型的阈值校准与 `/api/decisions/probe` 调试（WP23）；让模型自由提出本体修改（本包的候选只来自确定性检索）；MCP 出口与 Explorer 深链（WP32）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 差异是否真的确定性：评审者自己把一份夹具的列表顺序打乱再比较一次。
2. 送给决策模型的状态里有没有短名单以外的东西（把序列化后的状态打印出来数 token）；有没有问元问题。
3. 撤销是否真的恢复原快照：查 `draft_head_snapshot_id` 与 `content_hash`；已发布版本的行与工件有没有被动过。
4. 概率低于阈值或服务不可用时，有没有任何东西被自动改掉。
5. 代码里有没有调用内核的 `compare_versions` 或 `migrate_ontology`；合并是否绕过了 `canonicalize` 与 `run_quality`。
6. 「合并」的落点与「迁移」的取舍是否写进了活动日志（这两处文档没有定死）。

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
