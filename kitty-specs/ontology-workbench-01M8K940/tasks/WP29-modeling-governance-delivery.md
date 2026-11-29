---
work_package_id: WP29
title: 建模治理与交付：命名、模块、需求、对齐词表、交付包与文档
dependencies:
- WP04
- WP08
- WP15
- WP21
- WP22
requirement_refs:
- FR-060
- FR-061
- FR-062
- FR-063
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T161
- T162
- T163
- T164
- T165
- T166
phase: Phase 3 - 现成本体与演化（M3）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/services/modeling_governance.py
create_intent:
- semantica/workbench/db/migrations/029_governance_delivery.sql
- semantica/workbench/kernel/align.py
- semantica/workbench/services/modeling_governance.py
- semantica/workbench/services/requirements.py
- semantica/workbench/services/alignment.py
- semantica/workbench/services/delivery.py
- semantica/workbench/repositories/requirements.py
- semantica/workbench/repositories/alignments.py
- semantica/workbench/repositories/export_bundles.py
- semantica/workbench/routes/modeling_governance.py
- semantica/workbench/routes/delivery.py
- workbench/e2e/delivery.spec.ts
- tests/workbench/services/test_modeling_governance_service.py
- tests/workbench/services/test_requirements_service.py
- tests/workbench/services/test_alignment_service.py
- tests/workbench/services/test_delivery_service.py
- tests/workbench/routes/test_modeling_governance.py
- tests/workbench/routes/test_delivery.py
execution_mode: code_change
owned_files:
- semantica/workbench/db/migrations/029_governance_delivery.sql
- semantica/workbench/kernel/align.py
- semantica/workbench/services/modeling_governance.py
- semantica/workbench/services/requirements.py
- semantica/workbench/services/alignment.py
- semantica/workbench/services/delivery.py
- semantica/workbench/repositories/requirements.py
- semantica/workbench/repositories/alignments.py
- semantica/workbench/repositories/export_bundles.py
- semantica/workbench/routes/modeling_governance.py
- semantica/workbench/routes/delivery.py
- workbench/src/features/modeling/**
- workbench/src/features/delivery/**
- workbench/tests/modeling/**
- workbench/tests/delivery/**
- workbench/e2e/delivery.spec.ts
- tests/workbench/services/test_modeling_governance_service.py
- tests/workbench/services/test_requirements_service.py
- tests/workbench/services/test_alignment_service.py
- tests/workbench/services/test_delivery_service.py
- tests/workbench/routes/test_modeling_governance.py
- tests/workbench/routes/test_delivery.py
priority: P2
role: implementer
tags:
- M3
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP29 – 建模治理与交付：命名、模块、需求、对齐词表、交付包与文档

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

本工作包交付本体「能被别人用」的最后一段：建模治理（命名空间、命名规范、模块划分与导入关系的维护）、需求登记并关联到能力题、「我的类等于外部词汇的哪个概念」的对齐与按标签检索受控词表、带清单的交付包（文件哈希、来源快照、质量报告、审批记录、工具版本）与 Markdown 文档。导出核心在 WP07，本包只做编排、清单与审批门（走 WP15 的执行入口）。完成即满足：

- 受治理的交付包没有「已批准且依据未变」的提案时被拒（L2）：返回 403 并写审计；有已批准提案时执行成功并产出一张 `ExportBundle`。
- 交付包清单里的每个文件哈希与实际文件一致（解包后用 `shasum -a 256` 逐一核对）；清单记录来源快照与来源指纹、质量报告、审批记录、审计链头与工具版本。
- 对齐关系持久化并可检索：登记后强制终止进程再启动，仍能按本方类或按标签查到。
- 需求可登记并关联到能力题，关联在重启后仍在；关联不存在的能力题被拒。
- 受控词表按标签检索时只把摘要送进浏览器，按模块懒加载（FIBO 全量约 146 MB 不整体载入）。
- `pytest tests/workbench/services/test_modeling_governance_service.py tests/workbench/services/test_requirements_service.py tests/workbench/services/test_alignment_service.py tests/workbench/services/test_delivery_service.py tests/workbench/routes/test_modeling_governance.py tests/workbench/routes/test_delivery.py -q` 与 `cd workbench && npx playwright test e2e/delivery.spec.ts` 通过。

对应需求：FR-060、FR-061、FR-062、FR-063、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`contracts/kernel-adapter.md` 的 `build_export_view`、`export_owl`、`verify_export`、`export_shacl` 与「导出视图」；`contracts/rest-api.md` 的「约定」「提案与审批（不经模型）」「导出与交付」；`contracts/openapi.yaml` 的 `/projects/{project_id}/exports`、`/projects/{project_id}/proposals` 与 `ExportBundle` 模式；`data-model.md` 的 Entity 8（Proposal，三类提案里的「单个动作」如导出交付）、Entity 10（PublishedVersion）、Entity 16（ExportBundle、AuditEvent）、Entity 22（ExecutionGrant）；`plan.md` 的 IC-12、IC-14、I-4、I-16 与风险 R-8、R-10；`spec.md` 的 US8、FR-060 至 FR-063、C-005；`research.md` 的 R8（FIBO、OMG Commons、Schema.org 在仓库里的位置与规模）与 R1 的 C12；`quickstart.md` 的「陷阱速查」。

**依赖与本包的接法**：

- WP08 交付导出服务与路由：`services/export.py`、`routes/exports.py`（`POST /api/projects/{id}/exports`，L2，需已批准且依据未变的提案；`GET /api/snapshots/{id}/serialization` 是不落交付目录的序列化下载）、`services/quality.py`、`services/project.py`（项目的两个指针）。本包的交付编排调用它的导出函数，**不直接调用内核**。
- WP15 交付提案的创建、提交、批准（`services/proposal.py`、`services/approval.py`）、`repositories/{published_versions,proposals,decisions}.py`，以及**唯一的执行函数** `services/execution.py` 与 AST 守卫 `tests/workbench/guard/test_execution_gate.py`。它定义了被批准动作的协议：`ApprovedAction`（`prepare(context)` 在事务外落盘并校验全部工件、可重入；`commit(tx, context)` 在事务内写自己的行）、`register_action(name, ApprovedAction)`、`execute_approved(proposal_id, *, action_name, triggered_by, trigger)`——守卫（授权未用、依据未变、执行身份仍持有所需角色）都在 `execute_approved` 里复核。本包的交付动作按这个协议注册，名字以 WP15 交付的代码为准。
- 间接依赖：WP25 的能力题（`repositories/capabilities.py`，经其服务读取，本包只读）；WP26 的能力题页（需求页的选择器链接过去）。

硬性约束：

- **开闭原则（C-001）**：只新增文件；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包不需要动它们）。路径白名单（计划 I-7）：`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`。
- **依赖最小化（C-005）**：不引入对象关系映射、迁移框架或消息队列；本包不新增任何第三方依赖（解析词表只用核心已有的 rdflib 与标准库）。
- 仓库工程规范：惰性导入；测试按模块运行、不全量 `pytest`；提交信息用 Conventional Commits；环境用 `uv`。
- **审批类端点不经模型**：交付的发起、提案的提交与批准只被手写的页面控件调用，不出现在模型的工具目录里；模型可调用的任何工具都不接受路径参数（词表检索只接受词表标识符）。
- **守卫全部在写事务内求值**（用 WP02 的「开始立即事务」助手）；依据是否变化由 WP15 的同一函数按项目指针判定，本包不重写规则；风险级别与所需角色只来自策略文件。
- 领域规则只在 `domain/`（WP03）；**前端不得再写一份推导**。
- 所有夹具、截图与文档不使用真实企业名、真实单号（C-004）；需求与对齐的示例一律虚构。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；表格数字右对齐、等宽；哈希等宽截短可复制；列表默认 6 行加「另外 N 条」；被拒时说明发生了什么、为什么、能做什么；每屏一个实心主按钮；文案两种语言同时加。
- 本包的「治理」是**建模治理**（命名、模块、需求、对齐），不是 WP28 的治理页（权限清单、预算、逐步放权、审计检索）。侧栏与页面标题要区分开。

**本包不做**：导出核心与两道核对（WP07）、序列化下载接口（WP08）；提案状态机、审批与执行函数（WP15）及其界面（WP21、WP22）；能力题的登记与核对（WP25、WP26）；到 Explorer 的深链与 MCP 出口（WP32）；权限、预算、放权与审计检索页（WP28）。

- 界面依赖（本包已声明）：页面挂进 WP04 的应用壳（路由登记在 `router.tsx`、文案在 i18n）；演示第 9 步的「批准」在 WP21 的审批卡上完成，管理台侧板由 WP22 提供。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP08 与 WP15，待二者合并回 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP29 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T161 – 建模治理：命名空间、命名规范、模块与导入关系

- **Purpose**: 让项目的命名空间、命名规范、模块划分与导入关系有唯一一处可维护的地方，并用命名规范对快照做如实核对。
- **Steps**:
  1. `semantica/workbench/services/modeling_governance.py`：每个项目一份治理配置，分四节——`namespaces`（前缀 → IRI）、`naming_conventions`（类、属性、个体各自的命名规则说明与正则）、`modules`（模块名 → 包含的类与属性标识）、`imports`（来自当前草稿规范形态的 `imports[]`，只读展示）。接口 `get_governance(project_id)`、`put_governance(project_id, section, payload, identity)`。
  2. 保存是可逆写（L1）：写审计；`imports` 一节不接受直接写入（返回 400 并说明导入关系经草稿编辑修改）。
  3. 命名规范用于展示与核对，不用于阻断：`check_naming(project_id, snapshot_id)` 对快照里的类与属性名逐一对照正则，返回不合规清单（规格只要求「维护」，没有要求强制）。
  4. 存储：新表 `modeling_governance`（项目、节、内容 JSON、更新人、更新时刻），表已由 WP02 的 `001_init.sql` 按 `data-model.md` Entity 28 建好；确有缺列时才新增迁移文件 `semantica/workbench/db/migrations/029_governance_delivery.sql`（本包归属清单里已有，不改 `001_init.sql`）。
  5. `semantica/workbench/routes/modeling_governance.py`：`GET /api/projects/{id}/governance/modeling`、`PUT /api/projects/{id}/governance/modeling/{section}`、`GET /api/projects/{id}/governance/modeling/naming-check?snapshot_id=…`。
  6. 测试 `tests/workbench/services/test_modeling_governance_service.py`、`tests/workbench/routes/test_modeling_governance.py`（路由测试同时覆盖 T162、T163 的端点）。
- **Files**: `semantica/workbench/services/modeling_governance.py`、`semantica/workbench/routes/modeling_governance.py`、`tests/workbench/services/test_modeling_governance_service.py`、`tests/workbench/routes/test_modeling_governance.py`。迁移文件（同上）：`semantica/workbench/db/migrations/029_governance_delivery.sql`（新增迁移文件），理由：`data-model.md` 没有为治理配置定义实体，WP02 的 `001_init.sql` 因此没有这张表，而 WP02 约定「后续工作包只加表时才新增 `002_*.sql`，不改 `001`」。
- **Parallel?**: 是——与 T162、T163、T164 互不相干。
- **Notes**: 迁移文件名带本包语义的前缀，避免与并行工作包新增的迁移文件同名（迁移器按文件名顺序执行）。合并时若发现文件名撞车，后合并者改名并在活动日志记录。
- **验证**: `pytest tests/workbench/services/test_modeling_governance_service.py tests/workbench/routes/test_modeling_governance.py tests/workbench/test_migrations.py -q`；把迁移文件从目录里移走后，服务测试必须因表不存在而变红。

### Subtask T162 – 需求登记与能力题关联

- **Purpose**: 把「为什么要建这个本体」记下来，并逐条对到可以用本体核对的能力题上。
- **Steps**:
  1. `semantica/workbench/repositories/requirements.py` 与新表 `requirements`（编号、标题、描述、状态、创建人、创建时刻）、关联表 `requirement_competencies`（需求编号 ↔ 能力题编号）；同一张迁移文件 `029_governance_delivery.sql`（表本身已由 `001_init.sql` 按 Entity 26 建好）。
  2. `semantica/workbench/services/requirements.py`：`create_requirement`、`list_requirements`、`link_competency(requirement_id, question_id)`、`unlink_competency`。被关联的能力题编号必须存在于 WP25 的 `repositories/capabilities.py`，否则 400；删除需求时级联删除关联。
  3. 路由（放在 `routes/modeling_governance.py`）：`GET`/`POST /api/projects/{id}/requirements`、`PATCH /api/projects/{id}/requirements/{requirement_id}`、`PUT /api/projects/{id}/requirements/{requirement_id}/competencies`。
  4. 列表接口带每条需求关联的能力题数量与最新的核对结论（只读聚合：结论来自 WP25 的核对结果，本包不重算）。
  5. 测试放在 `tests/workbench/services/test_requirements_service.py` 与 `tests/workbench/routes/test_modeling_governance.py`：登记、关联、关联不存在的题被拒、重启后关联仍在。
- **Files**: `semantica/workbench/services/requirements.py`、`semantica/workbench/repositories/requirements.py`、`tests/workbench/services/test_requirements_service.py`。迁移文件（已在本包归属清单里，仅在 `001_init.sql` 之外确有缺列时新增）：`semantica/workbench/db/migrations/029_governance_delivery.sql`，理由同 T161。
- **Parallel?**: 是——与 T161、T163、T164 并行。
- **Notes**: 标识符用 ULID（契约约定）。需求编号一经产生不再变，供能力题页与交付文档引用。
- **验证**: `pytest tests/workbench/services/test_requirements_service.py -q`；把「能力题必须存在」的校验去掉后，「关联不存在的能力题被拒」用例必须变红。

### Subtask T163 – 对齐与受控词表检索

- **Purpose**: 回答「我的类等于外部词汇的哪个概念」，并把对齐关系持久化；检索时只把摘要送进浏览器。
- **Steps**:
  1. `semantica/workbench/repositories/alignments.py` 与新表 `alignments`（本方类型与标识、外部词表、外部 IRI、关系、依据说明、创建人、创建时刻）；关系取自一份封闭清单（等于 / 约等于 / 上位 / 下位，对应 SKOS 的映射语义）；同一张迁移文件 `029_governance_delivery.sql`（表本身已由 `001_init.sql` 按 Entity 27 建好）。
  2. `semantica/workbench/services/alignment.py`：`create_alignment`、`list_alignments(project_id, local_identifier?)`、`search_vocabulary(vocabulary, label, limit, offset)`。
  3. 词表来源是仓库内 `ontology_models/`（FIBO、OMG Commons、Schema.org；位置与规模见 `research.md` R8）。检索**按模块懒加载**：先读模块摘要，再只解析命中的模块文件；结果分页，每条只返回 IRI、标签（含中文标签）、所属模块与一句话定义；**只把摘要送进浏览器**（R-8）。
  4. 文件访问沿用 WP08 的来源路径纪律：只允许仓库根之下的常规文件，每次打开重新校验；接口不接受用户提供的路径，只接受词表标识符。
  5. 路由（放在 `routes/modeling_governance.py`）：`GET`/`POST /api/projects/{id}/alignments`、`DELETE /api/projects/{id}/alignments/{alignment_id}`、`GET /api/vocabularies`、`GET /api/vocabularies/{vocabulary}/search?label=…&offset=…&limit=…`。
  6. 测试 `tests/workbench/services/test_alignment_service.py`：登记后子进程 `SIGKILL` 再启动（复用 WP02 的重启辅助）仍可检索；分页正确；未命中的模块文件没有被打开（用可计数的打开钩子断言）。
- **Files**: `semantica/workbench/services/alignment.py`、`semantica/workbench/repositories/alignments.py`、`tests/workbench/services/test_alignment_service.py`。迁移文件（已在本包归属清单里，仅在 `001_init.sql` 之外确有缺列时新增）：`semantica/workbench/db/migrations/029_governance_delivery.sql`（理由同 T161）；`semantica/workbench/kernel/align.py`（仅当实现需要导入 `semantica.*` 内部模块时——`plan.md` 的结构里有这个文件，但没有任何工作包认领），理由：分层导入门只允许在 `kernel/` 之下导入内部模块。
- **Parallel?**: 是——与 T161、T162、T164 并行。
- **Notes**: 解析词表的代码放哪里由实现者按一条标准决定：需要导入 `semantica.*` 内部模块就只能放 `kernel/align.py`；只用 rdflib 与标准库可以留在 `services/alignment.py`。不要为此引入新的第三方依赖。
- **验证**: `pytest tests/workbench/services/test_alignment_service.py -q`；把检索改成启动时整体载入 FIBO 全量后，「未命中的模块没有被打开」用例必须变红。

### Subtask T164 – 交付包编排、清单与审批门

- **Purpose**: 把一次导出做成「可交付、可核对、经审批」的整体：文件、清单、文档与对齐记录一起产出，且只能凭已批准的提案执行一次。
- **Steps**:
  1. `semantica/workbench/services/delivery.py` 按 WP15 的执行协议定义一个被批准动作：`ApprovedAction`，名字 `export_delivery`，在本模块导入时 `register_action`。`prepare(context)` 在事务外落盘并校验该动作的全部工件（可重入）；`commit(tx, context)` 在事务内写 `ExportBundle` 行。守卫一个都不在这里重写。
  2. `prepare(context)` 做的事：对提案的目标快照调用 WP08 的导出函数产出 OWL（`turtle`、`xml`、`pretty-xml`、`json-ld`、`n3` 中请求的格式）与 SHACL；生成 Markdown 文档（类与属性的清单：名字、标签、注释、定义域、值域、父类；能力题与核对结论；对齐记录）；汇总对齐记录文件。每个文件写入内容寻址工件库并计算 `sha256`。
  3. 清单（JSON 工件）：`files[{path, sha256, bytes}]`、来源快照的 `content_hash` 与 `source_fingerprints`、质量报告编号与结论、审批记录（提案编号、决定人、依据版本、`assurance: "local"`）、审计链头、工具版本（`kernel_version`、`adapter_version`）、对齐记录数。清单自身的哈希写进 `ExportBundle.manifest_ref`。
  4. `semantica/workbench/repositories/export_bundles.py`：写 `ExportBundle` 行（`kind: "bundle"`、`snapshot_id`、`files`、`manifest_ref`）；表已在 `001_init.sql`，不需要新迁移。
  5. `semantica/workbench/routes/delivery.py`：`POST /api/projects/{id}/deliveries`（请求 `{proposal_id, formats, include_docs, include_alignments}`）。执行前做一次**只读预检**，为的是给出明确原因并写审计：没有已批准且依据未变的提案 → 403，依据已变 → 409（`EVIDENCE_CHANGED`）；预检里「依据是否变化」调用 WP15 的同一判定函数。预检通过后调用 `execute_approved(…, action_name="export_delivery", trigger="page")`——点按钮的人是触发执行者，执行身份取自授权。其余端点：`GET /api/projects/{id}/deliveries`、`GET /api/deliveries/{delivery_id}`（含清单）、`GET /api/deliveries/{delivery_id}/files/{path}`（下载；路径必须在该交付包的清单里，否则 404）。
  6. 把交付动作的处理函数加进 `tests/workbench/guard/test_execution_gate.py` 的受保护清单，并同步加一个变异样例（WP15 的 T083 约定：清单每加一项，变异样例同步加一项）——这是「允许清单外的小改动」（见 Files）。
  7. 测试 `tests/workbench/services/test_delivery_service.py`、`tests/workbench/routes/test_delivery.py`：没有已批准提案 → 403 且有审计行；已批准但依据已变 → 409；成功 → 清单里每个 `sha256` 与工件库里的文件重算一致；同一提案的授权只能用一次（第二次执行返回 409）；清单外的路径下载被拒。
- **Files**: `semantica/workbench/services/delivery.py`、`semantica/workbench/repositories/export_bundles.py`、`semantica/workbench/routes/delivery.py`、`tests/workbench/services/test_delivery_service.py`、`tests/workbench/routes/test_delivery.py`。允许清单外的小改动：`tests/workbench/guard/test_execution_gate.py`（受保护清单加一项、变异样例加一项），理由：WP15 的守卫把被批准动作的处理函数写死在测试的常量里，并约定后续工作包注册新动作时在此登记。
- **Parallel?**: 与 T161 至 T163 并行；T166 依赖本子任务。
- **Notes**: 交付是 L2 动作，级别与所需角色来自策略文件，本文件不写级别。Markdown 文档是包内的文件；若在界面预览，按渲染安全策略（禁原始 HTML、不渲染图片、链接默认不可导航）。`prepare` 必须可重入：进程在 `prepare` 与 `commit` 之间被强制终止后，重跑 `prepare` 得到相同工件。
- **验证**: `pytest tests/workbench/services/test_delivery_service.py tests/workbench/routes/test_delivery.py tests/workbench/guard/test_execution_gate.py -q`；在路由里直接调用交付动作的 `commit`（绕开 `execute_approved`）后 `test_execution_gate.py` 必须变红（改完撤回）；把预检去掉后，「没有已批准提案被拒」用例必须变红。

### Subtask T165 – 前端：建模治理页、需求、对齐与词表检索

- **Purpose**: 让四类治理信息都在管理台里有可维护、可核对的页面。
- **Steps**:
  1. `workbench/src/features/modeling/GovernancePage.tsx`，路由 `/projects/{id}/modeling/governance`：四个分区（命名空间、命名规范、模块、导入关系）；前三节可编辑（保存是即时的可逆操作，带撤销提示），导入关系只读并链接到草稿编辑。
  2. 「按规范核对」按钮：对当前草稿运行命名核对，列出不合规的类与属性（默认 6 行加「另外 N 条」），每条给出违反的规则。
  3. `workbench/src/features/modeling/RequirementsPage.tsx`，路由 `/projects/{id}/modeling/requirements`：需求列表与登记表单；每条需求可关联一道或多道能力题（选择器的数据来自 WP26 的能力题接口），显示关联数与核对结论。
  4. `workbench/src/features/modeling/AlignmentPage.tsx`，路由 `/projects/{id}/modeling/alignments`：左栏是本方类（取自当前快照），右栏是词表检索框与结果（词表、标签、模块、一句话定义）；选中后点「记录对齐」并选关系；已登记的对齐关系列在下方，可删除（可逆写）。
  5. 检索输入有 300 毫秒防抖与加载态；空态分三种情况（还没搜、无结果、词表在仓库里不存在）。
  6. 页面路由在 WP04 的 `router.tsx` 登记；文案两种语言同时加。组件测试放 `workbench/tests/modeling/`：保存后刷新仍在、核对清单与接口同值、对齐登记后刷新仍在。
- **Files**: `workbench/src/features/modeling/**`、`workbench/tests/modeling/**`。允许清单外的小改动：`workbench/src/router.tsx` 与 `workbench/src/i18n/{en,zh}.json`，理由：页面路由与文案键只能在这两处登记。
- **Parallel?**: 是——与 T164 并行；与 T166 并行（先按本文件写的接口契约搭界面）。
- **Notes**: 检索结果区不做无限滚动，用分页；模块名与 IRI 用等宽截短加复制。
- **验证**: `cd workbench && npm run test:shell`；把对齐列表改成只存前端状态后，「登记后刷新仍在」用例必须变红。

### Subtask T166 – 前端：交付页与端到端用例

- **Purpose**: 把「先被拒、批准后成功、清单可核对」这条线做成用户能亲眼走通的一页。
- **Steps**:
  1. `workbench/src/features/delivery/DeliveryPage.tsx`，路由 `/projects/{id}/delivery`：选一个已发布版本（或一张已批准的动作类提案）与格式 → 「生成交付包」。没有已批准且依据未变的提案时服务端拒绝：页面显示「被拒绝：没有已批准且依据未变的提案」与下一步（创建并提交一张「导出交付」提案）。
  2. 提案入口：页面上的「创建交付提案」（L1，建模者）→ 评审者在任务台的审批卡上批准（WP21、WP22）→ 回到本页「执行交付」。点按钮的人是触发执行者，执行身份取自授权；点按钮的人不是任何有效授权的执行身份时只能查看。
  3. 成功后显示清单表：每个文件的路径、字节数、`sha256`（等宽、截短、可复制）；来源快照哈希、质量报告结论、审批记录（谁、何时、依据版本）、工具版本；每个文件可下载。
  4. 组件测试放 `workbench/tests/delivery/`：被拒态的三问（发生了什么、为什么、能做什么）、清单与接口同值、非执行身份只能查看。
  5. `workbench/e2e/delivery.spec.ts`：没有已批准提案时被拒 → 创建提案并用评审者密钥批准 → 执行交付成功 → 清单里每个文件的 `sha256` 与下载内容的哈希相同（在测试里计算）。
- **Files**: `workbench/src/features/delivery/**`、`workbench/tests/delivery/**`、`workbench/e2e/delivery.spec.ts`。允许清单外的小改动：`workbench/src/router.tsx` 与 `workbench/src/i18n/{en,zh}.json`（理由同 T165）。
- **Parallel?**: 与 T165 并行；依赖 T164 的真实接口才能跑端到端用例。
- **Notes**: 交付页不提供任何绕过审批的入口（例如「直接导出交付包」）；需要不经审批的文件时走 WP14 的序列化下载，页面上把两者的区别写清楚。
- **验证**: `cd workbench && npx playwright test e2e/delivery.spec.ts`；把清单里的 `sha256` 改成写文件名后，「清单哈希与下载内容一致」那一步必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/services/test_modeling_governance_service.py tests/workbench/services/test_requirements_service.py tests/workbench/services/test_alignment_service.py tests/workbench/services/test_delivery_service.py -q
pytest tests/workbench/routes/test_modeling_governance.py tests/workbench/routes/test_delivery.py -q
pytest tests/workbench/test_migrations.py tests/workbench/guard -q      # 迁移可重放；上游零改动、分层与执行导入门
pytest tests/workbench/kernel/test_export_roundtrip.py -q               # WP07 的两道核对，交付依赖它
cd workbench && npm ci && npm run build && npm run test:shell
cd workbench && npx playwright test e2e/delivery.spec.ts
```

夹具与数据：虚构的小本体与一次完整的「生成 → 提交 → 批准 → 发布」产生的已发布版本（复用 WP15 的测试辅助与预置身份）；仓库内 `ontology_models/` 的公共词表（标准词汇，可直接用于检索测试，测试里只读一个小模块）。端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行：不用开发服务器、不用伪造接口。若 `package.json` 已有的测试脚本 glob 不覆盖新目录，按「允许清单外的小改动」加一个脚本并在活动日志记录。

既有测试不受影响：`pytest tests/workbench/test_migrations.py -q`（新增迁移可从空库重放）、`pytest tests/workbench/guard -q`、`pytest tests/test_python_support_policy.py -q` 仍然通过。

## Risks & Mitigations

- **大词表拖慢界面（R-8）** → 按模块懒加载、只送摘要；用「未命中的模块没有被打开」的用例兜住。
- **交付绕过审批或被执行两次** → 交付动作只能经 `execute_approved` 调用；AST 守卫加变异验证（评审者在路由里直接调用 `commit` 一次，确认守卫变红）；授权只能用一次的用例。
- **清单哈希与文件不一致** → 文件写入工件库时计算并重算校验；服务测试与端到端用例都逐一核对，演示时现场 `shasum -a 256`。
- **并行工作包各自新增迁移文件** → 文件名带各自的语义前缀；合并撞名时后合并者改名并记录；`test_migrations.py` 保证从空库可重放。
- **示例或夹具混入真实企业与单号（R-10）** → 需求与对齐的示例一律虚构；评审清单固定一项。
- **`data-model.md` 没有需求、对齐、治理配置的实体定义** → 本包的表结构以本文件为准并在评审时说明；若规划文档后续修订，以修订为准并同步迁移。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 卡片「独立测试」列出的六组 `pytest` 路径、`npm run test:shell` 与 `npx playwright test e2e/delivery.spec.ts` 全绿；`pytest tests/workbench/test_migrations.py tests/workbench/guard -q` 仍然通过。
- [ ] 没有已批准且依据未变的提案时交付被拒（403）并写审计；成功时清单里的文件哈希与实际文件逐一一致。
- [ ] 对齐关系与需求关联在强制终止再启动后仍在；词表检索只送摘要、按模块懒加载。
- [ ] 交付的处理函数只从执行函数调用（AST 守卫覆盖）；提交信息符合 Conventional Commits；没有真实企业名、真实单号；没有渐变、模糊、表情符号图标。
- [ ] 已按演示清单向用户演示并留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP29/README.md`（含用户结论「通过 / 需返工」）；没有这份留档不得标记完成。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `spec.md` US8 的两个验收场景为底（`quickstart.md` 的 M3 没有为治理与交付单列步骤）。

**演示前准备**：

- 构建与启动同上；`--workspace` 指向一个空的临时目录，演示结束后整目录删除。
- 身份：首次启动时终端打印的**建模者**密钥（登记、创建提案）与**评审者**或**发布者**密钥（批准）。单人演示时切换密钥即切换身份。
- 数据：演示前用虚构样本走一次「生成 → 提交 → 批准 → 发布」，得到一个已发布版本；登记一道虚构需求与一道虚构能力题（WP26 的页面）。
- 本地决策服务与对话模型都**不需要**。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|---------|
| 1 | 打开建模治理页 | 四个分区可见：命名空间、命名规范、模块、导入关系；前三节可编辑，导入关系只读并链接到草稿编辑 | FR-060 |
| 2 | 改一条命名规范（如「类名用 PascalCase」）并保存，刷新页面 | 修改仍在；审计检索里有一条对应的写入记录 | FR-060 |
| 3 | 点「按规范核对」 | 列出当前草稿里不合规的类与属性，每条给出违反的规则；清单条数与「另外 N 条」的提示对得上 | FR-060、C-003 |
| 4 | 在需求页登记一道虚构需求，关联一道能力题；然后 `kill -9` 工作台再启动，回到该页 | 需求的关联数为 1，核对结论可见；重启后需求与关联仍在 | FR-061 |
| 5 | 在对齐页的检索框输入一个标签（如 Schema.org 中文标签「组织」），选一个结果，点「记录对齐」 | 右栏只出现摘要式的结果（IRI、标签、模块、一句话定义），页面没有卡顿；记录后下方列表出现「我的类 X ＝ 外部概念 Y」；按本方类名能查到。演示前先在 `ontology_models/SchemaOrg/30.1/schemaorg-zh.ttl` 里确认一个能命中的标签 | FR-063 |
| 6 | 在交付页对一个已发布版本点「生成交付包」（此时没有已批准的提案） | 页面显示「被拒绝：没有已批准且依据未变的提案」与下一步说明；在治理页的审计检索里能看到这次被拒的操作者、原因与时间（当前密钥若无权访问审计检索，改用 `curl` 调 `GET /api/audit-events` 展示同一条记录） | FR-062、FR-064 |
| 7 | 点「创建交付提案」，换评审者密钥在任务台批准，回到交付页点「执行交付」 | 提案被批准并以授权里的执行身份执行一次；交付页出现清单 | FR-062、FR-054 |
| 8 | 核对清单：逐个下载文件，用 `shasum -a 256` 对照 | 每个文件的哈希与清单里的 `sha256` 相同；清单里有来源快照哈希、质量报告结论、审批记录（批准人、依据版本、`assurance: local`）与工具版本；Markdown 文档里有类与属性清单、能力题与对齐记录 | FR-062 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP29/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」；截图或录屏放 `demos/WP29/`。第 8 行的哈希对照输出一并留档。**没有这份留档，工作包不得标记完成。**

**本包不演示的内容**：序列化下载（WP14）；发布本身的审批卡细节（WP21、WP22，第 7 行只用到）；权限清单、预算与逐步放权（WP28，第 6 行只点到审计检索作为佐证）；Explorer 深链（WP32）；双模型审计报告（WP31）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 交付动作是否只经 `execute_approved` 调用：评审者在路由里直接调用交付动作的 `commit` 一次，确认 `tests/workbench/guard/test_execution_gate.py` 变红。
2. 守卫是否在写事务内求值，依据是否变化的判定是否复用了 WP15 的函数（没有第二份实现）。
3. 词表检索是否真的懒加载：评审者用一个不存在的词表标识符请求一次，确认只报「词表不存在」而不是整页失败；再打开测试里的打开钩子，确认一次检索只解析了命中的模块。
4. 清单里的哈希与文件是否一致：评审者自己下载一个文件算一次。
5. 新增的迁移文件名是否会与并行工作包撞车；从空库能否重放。
6. 需求与对齐的示例有没有真实企业名、真实单号。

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
