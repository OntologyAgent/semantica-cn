---
work_package_id: WP26
title: 现成本体审计界面：导入对账、SHACL 校验、能力题与可复现审计报告
dependencies:
- WP14
- WP23
- WP25
requirement_refs:
- FR-021
- FR-031
- FR-032
- FR-073
- C-003
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T145
- T146
- T147
- T148
- T149
phase: Phase 3 - 现成本体与演化（M3）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: workbench/src/features/quality/census/
create_intent:
- semantica/workbench/a2ui/cards/ImportCensus.json
- semantica/workbench/services/audit.py
- semantica/workbench/routes/audit.py
- workbench/e2e/existing-ontology.spec.ts
- tests/workbench/services/test_audit_report_service.py
- tests/workbench/routes/test_audit.py
execution_mode: code_change
owned_files:
- semantica/workbench/a2ui/cards/ImportCensus.json
- semantica/workbench/services/audit.py
- semantica/workbench/routes/audit.py
- workbench/src/features/quality/census/**
- workbench/src/features/quality/shacl/**
- workbench/src/features/quality/capability/**
- workbench/src/features/audit/**
- workbench/tests/quality/census/**
- workbench/tests/quality/shacl/**
- workbench/tests/quality/capability/**
- workbench/tests/audit/**
- workbench/e2e/existing-ontology.spec.ts
- tests/workbench/services/test_audit_report_service.py
- tests/workbench/routes/test_audit.py
priority: P2
role: implementer
tags:
- M3
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP26 – 现成本体审计界面：导入对账、SHACL 校验、能力题与可复现审计报告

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

本工作包支撑手里已有本体的团队：交付四个管理台页面——导入对账页（已建模与未建模清单，以及同名的 `ImportCensus` 产物卡片）、SHACL 校验页（违反的形状、焦点节点、路径）、能力题页，以及把它们汇总成**可复现审计报告**的审计总览页。导入、对账、SHACL、能力题的内核与端点由 WP25 交付，本包只做汇总服务、路由与界面。完成即满足：

- 导入仓库内 `examples/fibo-lei/fibo-slice.ttl` 后，对账页上「已建模 + 各类别未建模 = 源文件总数」成立：三个数字都来自 `GET /api/snapshots/{snapshot_id}/import-census`，页面不自行计算总数，也不钉具体数字。
- 对 `examples/epcis/events.json` 与 `events_missing_parent.json` 分别运行 SHACL 校验：前者结论为通过；后者列出违反的形状、焦点节点与**具体的违反路径**。
- 校验引擎缺失时（`/api/health` 的 SHACL 能力位为 false），校验页与审计报告都明确提示「校验引擎未安装」，不显示成通过，也不静默跳过。
- 审计报告可复现：同一组输入连续生成两次，`report_hash` 相同、报告正文逐字节一致；报告记录全部输入指纹（快照哈希、原件哈希、各项结果的标识与阈值）。
- `ImportCensus` 产物卡片进入目录且渲染端有实现：目录一致性检查保持绿色，金标样本把它渲染出来，没有 `data-a2ui-unknown`。
- `pytest tests/workbench/services/test_audit_report_service.py tests/workbench/routes/test_audit.py -q` 与 `cd workbench && npx playwright test e2e/existing-ontology.spec.ts` 通过。

对应需求：FR-021、FR-031、FR-032、FR-073、C-003、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`contracts/kernel-adapter.md` 的「导入对账的判定树」与保证 G-13；`data-model.md` 的 Entity 5（ImportCensus）与 Entity 6（QualityReport）；`contracts/a2ui-catalog.md` 的「组件」「数字纪律」「目录契约的验证」；`contracts/openapi.yaml` 的 `/snapshots/{snapshot_id}/import-census` 与 `ImportCensus` 模式；`plan.md` 的 IC-12、IC-07 与风险 R-8、R-14、R-16；`spec.md` 的 US5、FR-021、FR-031、FR-032、C-003、D-10；`research.md` 的 R7（能力矩阵里哪些环节标「手工/部分」）、R8（种子资产）、R11 的 X-16 与 X-23；`quickstart.md` 的 M3 第 1、2 步。

**依赖与本包的接法**：

- WP25 交付导入、对账、SHACL、能力题的内核与服务：`kernel/ingest.py`、`kernel/shacl.py`（`validate_shacl` 在引擎缺失时抛 `CapabilityUnavailable`，服务层转成 503）、`services/{ingest,shacl,capability}.py`、`repositories/{census,capabilities}.py`、`routes/{ingest,shacl,capabilities}.py`。本包的页面只调用这些路由，**不直接调用内核**；端点路径与响应形态以 WP25 的实际交付为准（`contracts/openapi.yaml` 目前只登记了 `import-census`，见 Risks）。
- WP14 交付管理台的质量报告页与表格写法（`workbench/src/features/quality/report/**`）；本包在同一域下新增三个页面目录，复用 WP04 的壳（`src/shell/**`）、接口客户端（`src/api/client.ts`）与两种语言的文案机制。
- WP05 的 `a2ui/loader.py` 把 `a2ui/cards/*.json` 并入目录；WP11 的宿主在任务台渲染产物卡片。新增一张卡片要做三件事：新增卡片定义文件、在渲染端注册实现、加一份金标样本。

硬性约束：

- **开闭原则（C-001）**：只新增文件；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包预计不需要动它们；若确需新增依赖，先在活动日志写理由并 `uv lock`）。路径白名单（计划 I-7）：`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`。
- 仓库工程规范：路由模块惰性导入重量级依赖；可选依赖（SHACL 引擎）要有守护而不是 `ImportError` 堆栈；测试按模块运行、不全量 `pytest`；提交信息用 Conventional Commits；环境用 `uv`。
- **诚实（C-003）**：导入只覆盖类与属性这一层，其余三元组按五个封闭类别如实列出（`restriction`、`external_reference`、`annotation_other`、`axiom_other`、`individual`），清单里没有「其他」；引用了文件外类或数据类型的关系计入 `external_reference` 并显示告警；落不进判定树即导入失败，不把差额写成「可解释」。
- 所有夹具、截图与文档不使用真实企业名、真实单号（C-004）。FIBO 切片与 EPCIS 样例是仓库内既有资产，可直接引用。
- **返利本体**（返利工作台/同级目录下的本体套件）是 M3 的**审计对象**：它是实验性的半成品，用来检验工作台能否把它的问题找出来并如实列出；验收标准是审计结果可复现，**不是**全部通过，也不作为任何金标或基准。它不在本仓库内——登记来源前要把用到的文件复制到 `<工作区根>/sources/`（来源允许根只有仓库根与该目录）。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；表格数字右对齐、等宽；列表默认 6 行加「另外 N 条」，完整清单在管理台分页；缺失用灰短横而不是空白；每屏一个实心主按钮；状态不只靠颜色表达；文案两种语言同时加。
- 本包的「审计」指对现成本体的审计（对账、结构、SHACL、能力题），**不是**审计日志（`AuditEvent`，WP28 的治理页）。页面标题写「本体审计」，避免与审计事件检索混淆。

**本包不做**：导入、对账、SHACL、能力题的内核实现与端点（WP25）；质量报告页与序列化下载（WP14）；违反项的决策模型分诊「真问题 / 疑似误报」（FR-031 后半句，本包不依赖 WP23，见 Risks）；版本、差异、生长建议（WP27）；交付包（WP29）；双模型协同的审计报告与它的 `AuditReport` 卡片（WP31）；针对审计发现修改草稿并提交提案（走 WP14 的草稿编辑与 WP15 的提案接口）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP14 与 WP25，待二者合并回 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP26 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T145 – `ImportCensus` 产物卡片与导入对账页

- **Purpose**: 让用户导入一份现成本体后，第一眼就能核对「源文件的每个三元组去哪了」，并在任务台里以产物卡片看到同一组数字。
- **Steps**:
  1. `semantica/workbench/a2ui/cards/ImportCensus.json`：按 `contracts/a2ui-catalog.md` 的组件表写卡片定义——组件名 `ImportCensus`，绑定 `/census/{snapshotId}/{sourceTriples, modeledTriples, unmodeled[{category, count}]}`，标签与提示两种语言；字段形状与 `contracts/openapi.yaml` 的 `ImportCensus` 模式一致；协议写法照 WP11 已有卡片定义的写法，不凭记忆。
  2. 渲染端实现 `workbench/src/features/quality/census/ImportCensusCard.tsx`：三个数字（源文件总数、已建模、未建模合计）右对齐、等宽，各带 `data-source`；五个类别逐行给出计数与一句说明；`external_reference` 大于 0 时显示告警文案；顶部一句固定说明「导入只覆盖类与属性这一层，其余内容原样留在原件里」。数值只从 `{"@path": …}` 绑定读取，组件内不做任何加减。
  3. 在产物卡片注册表登记该组件：把 `ImportCensus` 写进 WP05 的注册表清单 `workbench/src/features/a2ui/registry.json`，组件经 `withComponentAnnotation` 包装以输出 `data-a2ui-component`（做法同 WP11 的七张卡片）；并在 `tests/workbench/a2ui/golden/cards/` 加一份金标样本——两处都是「允许清单外的小改动」（见 Files）。
  4. 对账页 `workbench/src/features/quality/census/CensusPage.tsx`，路由 `/projects/{id}/quality/census/{snapshotId}`：数据来自 `GET /api/snapshots/{snapshot_id}/import-census`；404 时说明「这个快照不是导入产生的」。页面把等式写出来给用户核对：`已建模 N + 未建模 M = 源文件总数 T`，三个数都取自接口，不在页面里另算一个总数。
  5. 「导入」入口：选择一个已登记的本体文件来源（只传标识符），调用 WP25 `routes/ingest.py` 的导入端点；成功后跳到该快照的对账结果，若导入是一次运行则给出到它轨迹的链接（卡片在那里出现）。
  6. 组件测试放 `workbench/tests/quality/census/`：数字带 `data-source`、告警文案出现与不出现、404 说明。
- **Files**: `semantica/workbench/a2ui/cards/ImportCensus.json`、`workbench/src/features/quality/census/**`、`workbench/tests/quality/census/**`。允许清单外的小改动：`workbench/src/features/a2ui/registry.json`（注册表清单新增一项）、`tests/workbench/a2ui/golden/cards/**`（新增一份金标样本）、`workbench/src/router.tsx`（登记页面路由）、`workbench/src/i18n/{en,zh}.json`（新增文案键），理由：这四处是新增卡片与新增页面的唯一挂载点，由 WP05、WP04 拥有。
- **Parallel?**: 是——与 T146、T147 互不相干；T148 不依赖本子任务，但 T149 的端到端用例要等四者都完成。
- **Notes**: 判定树与「已建模由规范形态反推」在适配层（WP25），本包不复述规则；类别的中文名只用于展示，类别代码保持英文枚举。FIBO 全量约 146 MB 不能进浏览器——对账页只拿计数，不拿三元组。
- **验证**: `pytest tests/workbench/a2ui -q` 通过且样本渲染了 `ImportCensus`；把 `ImportCensusCard` 的注册行注释掉后 `tests/workbench/a2ui/test_catalog_consistency.py` 必须变红（改完撤回）。

### Subtask T146 – SHACL 校验页

- **Purpose**: 用形状文件校验实例数据，并把「通过」「不通过」「没法校验」三种情况诚实地分开呈现。
- **Steps**:
  1. 页面 `workbench/src/features/quality/shacl/ShaclPage.tsx`，路由 `/projects/{id}/quality/shacl`：选择形状来源（某个快照导出的 SHACL，或已登记的形状文件）与实例数据来源（已登记的数据集来源），只传标识符；点「运行校验」调用 WP25 `routes/shacl.py` 的校验端点。
  2. 三种结果状态各自呈现：通过——显示「通过」与图形、数据的规模；不通过——表格列出**违反的形状、焦点节点、路径**三列与严重级别，数字右对齐，超过一页分页；引擎缺失——接口返回 503，页面显示「SHACL 校验引擎未安装，本次没有运行校验」与安装指引 `uv pip install -e ".[workbench]"`，**不显示通过，也不显示「0 条违反」**。
  3. 进入页面时读 `GET /api/health` 的 SHACL 能力位：为 false 时「运行校验」不可用，并在按钮旁用文字写明原因，不只置灰。
  4. 结果绑定输入指纹：页面显示形状与实例数据各自的内容哈希；来源在两次校验之间被改动时提示「来源已变化」（与 WP08 的来源判定同一口径）。
  5. 组件测试放 `workbench/tests/quality/shacl/`：三种状态各一个用例；不通过用例断言三列都有值。
  6. 分诊（FR-031）：校验结果的每条违反项可带「真问题 / 疑似误报」的概率——由 WP23 的 `agent/judgment.py`（用途 `triage`，是否题「这条违反是不是真问题」）给出，状态只放这一条违反的形状、焦点节点与路径；概率只用于排序与标注（默认按概率降序，疑似误报的排在后面并带文字标注），**不自动忽略任何违反项**；决策服务不可用时没有概率、按原顺序排列，页面写明「未经模型分诊」。组件测试加「有概率时按概率排序」「没有概率时不排序也不报错」两个用例（固定概率的假服务）。
- **Files**: `workbench/src/features/quality/shacl/**`、`workbench/tests/quality/shacl/**`。允许清单外的小改动：`workbench/src/router.tsx` 与 `workbench/src/i18n/{en,zh}.json`（同 T145，理由同上）。
- **Parallel?**: 是——与 T145、T147 并行。
- **Notes**: 两份 EPCIS 数据的结论由 WP25 的内核测试钉住（`tests/workbench/kernel/test_shacl.py`），本包只负责如实呈现，不改期望值。违反项的决策模型分诊（FR-031）在本包：复用 WP23 的 `agent/judgment.py`（本包已声明依赖 WP23），只排序与标注、不自动忽略；判断留痕按 WP23 的规矩写入判断记录。
- **验证**: `cd workbench && npm run test:shell`；把引擎缺失分支改成渲染「通过」后，「引擎缺失时不出现通过」用例必须变红。

### Subtask T147 – 能力题页

- **Purpose**: 让用户登记业务问题，并核对本体能回答哪些、不能回答哪些——这是「能力边界如实标注」在界面上的落点。
- **Steps**:
  1. 页面 `workbench/src/features/quality/capability/CapabilityPage.tsx`，路由 `/projects/{id}/quality/capability`：登记业务问题（一句话问题，可选的期望答案要点）；列表默认 6 行加「另外 N 条」。
  2. 「核对本体」：对指定快照调用 WP25 `services/capability.py` 对应的端点，逐题给出「能回答 / 不能回答 / 部分」与依据（用到了哪些类与属性，或缺少什么）。「部分」要写明缺什么，不折叠成「能」。
  3. 结论只呈现工具结果，不由模型生成；没有模型也照常工作。
  4. 组件测试放 `workbench/tests/quality/capability/`：登记、核对、三种结论的渲染。
- **Files**: `workbench/src/features/quality/capability/**`、`workbench/tests/quality/capability/**`。允许清单外的小改动：`workbench/src/router.tsx` 与 `workbench/src/i18n/{en,zh}.json`（理由同 T145）。
- **Parallel?**: 是——与 T145、T146 并行。
- **Notes**: WP29 会把「需求」关联到能力题——列表项要带稳定的问题标识并可复制，供那边引用。
- **验证**: `cd workbench && npm run test:shell`；把「部分」的渲染改成与「能回答」同一外观后，「三种结论可区分」用例必须变红。

### Subtask T148 – 审计报告服务与路由（后端）

- **Purpose**: 把对账、结构检查、SHACL、能力题四项结果汇总成一份带输入指纹、可复现的审计报告工件。
- **Steps**:
  1. `semantica/workbench/services/audit.py`：`build_audit_report(project_id, snapshot_id, options) -> AuditReport`。输入必须是由导入产生的快照（`origin == "imported"`），否则抛 `InputRejected`（服务层转成 400）。
  2. 四个小节各自记录结论与输入引用：`census`（来自 `repositories/census.py`）、`structure`（结构检查：取该快照最新一份质量报告；没有时调用 WP08 `services/quality.py` 生成一份，L0）、`shacl`（本次纳入的校验结果，每条带实例数据来源哈希；引擎缺失时该小节为 `unavailable` 并写明原因）、`competency`（能力题核对结果）。
  3. 输入指纹 `inputs`：快照 `content_hash`、`source_artifact_hash`、`source_triples`、质量报告的 `id` 与 `thresholds`、每条 SHACL 结果的标识与数据哈希、能力题集合的哈希、`kernel_version` 与 `adapter_version`、报告格式版本。**时间戳不进入指纹。**
  4. 可复现：报告正文序列化为规范 JSON（键排序、无空白、UTF-8），`report_hash` 是它的 SHA-256；正文作为工件写入内容寻址工件库（`artifacts.py`）。同一组输入两次调用得到同一哈希、同一工件。
  5. `semantica/workbench/routes/audit.py`：`POST /api/projects/{id}/audit/reports`（请求 `{snapshot_id, shacl_result_ids?, competency_snapshot_id?}` → `201`）、`GET /api/projects/{id}/audit/reports`、`GET /api/audit/reports/{report_id}`（正文与 `report_hash`）。级别 L0：只读聚合，不产生提案，不经模型。
  6. 报告顶部的总状态不写笼统的「通过」：有任何小节未能执行时写「审计不完整」并列出原因。
  7. 测试 `tests/workbench/services/test_audit_report_service.py`、`tests/workbench/routes/test_audit.py`：两次生成一致；改了阈值或换了数据哈希后报告哈希必变；非导入快照被拒；引擎缺失时小节为 `unavailable` 且总状态为「审计不完整」。
- **Files**: `semantica/workbench/services/audit.py`、`semantica/workbench/routes/audit.py`、`tests/workbench/services/test_audit_report_service.py`、`tests/workbench/routes/test_audit.py`。
- **Parallel?**: 是——与三个页面子任务并行；T149 依赖本子任务。
- **Notes**: 报告里出现的每个数字都必须能指回一份已存工件（I-4）；模型不参与。导入原件等大工件不进报告正文，只放哈希引用。
- **验证**: `pytest tests/workbench/services/test_audit_report_service.py tests/workbench/routes/test_audit.py -q`；把 `inputs` 里的质量报告 `thresholds` 去掉后，「改了阈值报告哈希必变」用例必须变红。

### Subtask T149 – 审计总览页与端到端用例

- **Purpose**: 给用户一个入口把四项结果一次看全，并亲眼核对「可复现」。
- **Steps**:
  1. `workbench/src/features/audit/AuditOverviewPage.tsx`，路由 `/projects/{id}/audit`：选择导入的快照与要纳入的 SHACL 结果 → 生成报告 → 四个小节各一块（对账等式、结构检查结论与断言明细入口、SHACL 结论、能力题核对）；顶部是总状态、`report_hash`（等宽、可复制）与输入指纹清单。
  2. 「再生成一次」：并排显示两次的 `report_hash`，相同则标「可复现」；不同则列出发生变化的输入。
  3. 历史报告列表（默认 6 行加「另外 N 条」），每行带快照哈希缩略与生成时刻。
  4. 页面路由在 WP04 的 `router.tsx` 登记，侧栏加一个「本体审计」入口。
  5. 组件测试放 `workbench/tests/audit/`：可复现标记、「审计不完整」提示。
  6. `workbench/e2e/existing-ontology.spec.ts`（只针对构建产物 + 真实应用 + 临时工作区）：导入 FIBO 切片 → 对账等式成立且页面三数等于接口返回 → 两份 EPCIS 数据分别通过与报出违反路径 → 登记一道能力题并核对 → 连续生成两次审计报告、哈希相同。
- **Files**: `workbench/src/features/audit/**`、`workbench/tests/audit/**`、`workbench/e2e/existing-ontology.spec.ts`。允许清单外的小改动：`workbench/src/router.tsx`、`workbench/src/shell/**`（侧栏入口一行）、`workbench/src/i18n/{en,zh}.json`，理由：页面路由、导航入口与文案键只能在这三处登记。
- **Parallel?**: 否——要等 T145–T148 都完成。
- **Notes**: 端到端用例里的对账数字不要写死：断言「页面三数等于接口返回」与「等式成立」，这样换一份夹具或上游行为变化时不会误红，也不会掩盖真问题。
- **验证**: `cd workbench && npx playwright test e2e/existing-ontology.spec.ts`；把 `report_hash` 改成把当前时间也纳入计算后，「两次生成哈希相同」那一步必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/services/test_audit_report_service.py tests/workbench/routes/test_audit.py -q
pytest tests/workbench/a2ui -q                                              # 目录一致性：ImportCensus 有实现且被渲染过
pytest tests/workbench/kernel/test_import_census.py tests/workbench/kernel/test_shacl.py -q   # WP25 的保证，本包依赖它
cd workbench && npm ci && npm run build
cd workbench && npm run test:shell                                           # 含本包新增的 tests/quality/** 与 tests/audit/**
cd workbench && npx playwright test e2e/existing-ontology.spec.ts
```

夹具与数据：仓库内 `examples/fibo-lei/fibo-slice.ttl`、`examples/epcis/events.json`（合格）、`examples/epcis/events_missing_parent.json`（反例）；含导入声明、注释、个体、限制、外部类引用的夹具在 `tests/workbench/kernel/fixtures/import/**`（WP25）。全部是仓库既有资产或虚构数据；对账不钉具体数字。若 `package.json` 已有的测试脚本 glob 不覆盖新目录，按「允许清单外的小改动」加一个脚本并在活动日志记录。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行：不用开发服务器、不用伪造接口；`playwright.config.ts`（WP04）已据此配置。引擎缺失的检查在未安装 `pyshacl` 的虚拟环境里做，或在测试里把能力探测注入为 false。

既有测试不受影响：`pytest tests/test_python_support_policy.py -q` 与 `pytest tests/workbench/guard -q` 仍然通过（本包不改允许清单之外的路径；允许清单外的小改动只有上文列出的挂载点）。

## Risks & Mitigations

- **WP25 的端点路径与响应形态没有进 `contracts/openapi.yaml`（只登记了 `import-census`）** → 以 WP25 的实际交付为准；若二者与契约不一致，在活动日志记录，不改契约文件。
- **渲染端缺实现被渲染库静默登记为 `unknown-type`（R-14）** → 先注册、再加金标样本、跑目录一致性检查；评审时评审者自己注释掉注册行看它会不会红。
- **「已建模」被前端按类别重新加总，或页面写死数字** → 等式三数都取接口；端到端用例断言「页面等于接口」而不是具体数值。
- **校验引擎缺失被当成「0 条违反」** → 服务层把 `CapabilityUnavailable` 映射为 503；页面按状态码分支；报告小节记为 `unavailable`。
- **报告把时间戳写进正文导致不可复现** → 时间戳只放在响应的旁路字段，不进 `report_hash`；用「改阈值哈希必变、不改输入哈希不变」两个用例钉住。
- **返利本体的内容不宜入库** → 那一行的截图只截计数与类别汇总，不截原文，IRI 里若有企业名则打码。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/services/test_audit_report_service.py tests/workbench/routes/test_audit.py tests/workbench/a2ui -q`、`npm run test:shell`、`npx playwright test e2e/existing-ontology.spec.ts` 全绿；`pytest tests/workbench/guard -q` 仍然通过。
- [ ] 对账等式在页面上成立且三个数都来自接口；校验引擎缺失时页面明确提示而不是通过。
- [ ] 审计报告两次生成哈希相同，输入指纹齐全，时间戳不在指纹里。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；没有渐变、模糊、表情符号图标。
- [ ] 已按演示清单向用户演示并留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP26/README.md`（含用户结论「通过 / 需返工」）；没有这份留档不得标记完成。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M3 第 1、2 步与 `spec.md` US5 的验收场景为底。

**演示前准备**：

- 构建与启动同上；`--workspace` 指向一个空的临时目录，演示结束后整目录删除。
- 身份：首次启动时终端打印的**建模者**密钥（本包全部是只读操作，任何预置身份都可以）。
- 数据：仓库内 `examples/fibo-lei/fibo-slice.ttl`、`examples/epcis/events.json`、`examples/epcis/events_missing_parent.json`（既有资产，离线可跑）。第 9 行需要把返利工作台/同级目录下的一个 Turtle 模块复制到 `<工作区根>/sources/`。 SHACL 校验用的**形状文件**：`examples/epcis/` 自带的两份实例数据没有配套形状，演示前先在项目里登记 WP25 夹具中的虚构 EPCIS 形状（`tests/workbench/kernel/fixtures/import/` 下的 `epcis-shape.ttl`），再把两份实例数据登记为数据集来源；`events.json` 的 `@context` 指向远程地址，校验时由适配层本地展开、**不发任何出站请求**。
- 本地决策服务与对话模型都**不需要**。
- 第 5 行需要一个没有 SHACL 引擎的环境：`uv pip uninstall pyshacl` 后重启工作台，演示完再 `uv pip install -e ".[workbench]"` 装回。卸掉后应用若无法启动，这本身就是可选依赖守护的缺陷，记入活动日志。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|---------|
| 1 | 把 `examples/fibo-lei/fibo-slice.ttl` 登记为本体文件来源并导入 | 跳到对账页；页面写出等式「已建模 N + 未建模 M = 源文件总数 T」，三个数字与 `curl -H "X-API-Key: …" localhost:8765/api/snapshots/{id}/import-census` 返回的 `modeled_triples`、各类别 `count` 之和、`source_triples` 逐一相同；五个类别逐行有计数；顶部写明「导入只覆盖类与属性这一层」 | FR-021、C-003 |
| 2 | 打开这次导入的运行轨迹，展开导入那一步 | 出现 `ImportCensus` 产物卡片：三个数字带来源标注（DOM 上有 `data-source`），与对账页同值；没有空白卡片，浏览器控制台没有 `UNKNOWN_COMPONENT_TYPE` | FR-073 |
| 3 | 把 `examples/epcis/events.json` 登记为数据集来源，在 SHACL 页对它运行校验 | 结论显示「通过」，并列出形状文件与实例数据各自的内容哈希 | FR-031 |
| 4 | 对 `examples/epcis/events_missing_parent.json` 运行校验 | 结论「不通过」；违反表格里每一行的形状、焦点节点、**路径**三列都有值，路径指向缺失的父级关系（与 `examples/epcis/README.md` 描述的反例一致） | FR-031 |
| 5 | 卸掉 SHACL 引擎后重启（`curl localhost:8765/api/health` 里 SHACL 能力位为 false），打开 SHACL 页 | 「运行校验」不可用，旁边文字写明「SHACL 校验引擎未安装」与安装命令；页面任何位置都不出现「通过」或「0 条违反」 | FR-031、C-003 |
| 6 | 在能力题页登记一道虚构的业务问题（如「某供应商给哪些合同供货」），对当前快照点「核对本体」 | 列表里出现这道题，结论是「能回答 / 部分 / 不能回答」三者之一，并写出依据（用到的类与属性，或缺少什么） | FR-032 |
| 7 | 在审计总览页选这次导入的快照，纳入上面两份 EPCIS 的校验结果与这道能力题，生成报告 | 四个小节各有结论；顶部显示 `report_hash`（可复制）与输入指纹清单（快照哈希、原件哈希、质量报告编号与阈值、两份数据的哈希） | FR-021、FR-031、FR-032 |
| 8 | 不改任何输入，点「再生成一次」 | 两次 `report_hash` 并排显示且相同，标「可复现」 | C-003、NFR-009 |
| 9 | （验收对象，D-10）把返利工作台/同级目录下的一个 Turtle 模块复制到 `<工作区根>/sources/`，导入并连续生成两次审计报告 | 两次哈希相同；未建模清单与结构检查的问题被如实列出——预期**不是**全部通过；具体条数以实测为准，不预设 | D-10、C-003 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP26/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」；截图或录屏放 `demos/WP26/`。第 9 行的截图只截计数与类别汇总，不截可能含企业名的原文。**没有这份留档，工作包不得标记完成。**

**本包不演示的内容**：版本比较、生长建议与重复判断（WP27）；交付包与 Markdown 文档（WP29）；双模型协同的审计报告（WP31）；违反项的决策模型分诊（没有归属工作包）；审计日志检索（WP28）；针对审计发现修改草稿并提交提案（WP14、WP15 的既有流程）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 等式三数是否都取自接口；前端有没有另算总数或写死数字（端到端用例断言的是「页面等于接口」还是具体值）。
2. 引擎缺失分支：评审者自己卸掉 `pyshacl` 跑一遍，确认页面不是「通过」、报告写的是「审计不完整」。
3. `report_hash` 的输入里有没有时间戳或其他易变字段；评审者改一次阈值，确认哈希会变。
4. `ImportCensus` 的目录一致性：注释掉注册行，确认测试变红。
5. 截图与留档里有没有真实企业名、真实单号——返利本体那一行尤其要看。
6. `git diff --stat` 里允许清单之外的改动是否只有正文列出的挂载点。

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
