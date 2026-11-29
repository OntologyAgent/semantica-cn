---
work_package_id: WP25
title: 内核适配层：导入、对账与 SHACL（后端）
dependencies:
- WP07
- WP08
requirement_refs:
- C-003
- FR-021
- FR-031
- FR-032
- NFR-009
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T140
- T141
- T142
- T143
- T144
phase: Phase 3 - 现成本体与演化（M3）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/kernel/ingest.py
create_intent:
- semantica/workbench/db/migrations/025_audit.sql
- semantica/workbench/kernel/ingest.py
- semantica/workbench/kernel/shacl.py
- semantica/workbench/services/ingest.py
- semantica/workbench/services/shacl.py
- semantica/workbench/services/capability.py
- semantica/workbench/repositories/census.py
- semantica/workbench/repositories/capabilities.py
- semantica/workbench/routes/ingest.py
- semantica/workbench/routes/shacl.py
- semantica/workbench/routes/capabilities.py
- tests/workbench/kernel/test_import_census.py
- tests/workbench/kernel/test_shacl.py
- tests/workbench/services/test_ingest_service.py
- tests/workbench/services/test_shacl_service.py
- tests/workbench/services/test_capability_service.py
- tests/workbench/routes/test_ingest.py
- tests/workbench/routes/test_shacl.py
- tests/workbench/routes/test_capabilities.py
execution_mode: code_change
owned_files:
- semantica/workbench/db/migrations/025_audit.sql
- semantica/workbench/kernel/ingest.py
- semantica/workbench/kernel/shacl.py
- semantica/workbench/services/ingest.py
- semantica/workbench/services/shacl.py
- semantica/workbench/services/capability.py
- semantica/workbench/repositories/census.py
- semantica/workbench/repositories/capabilities.py
- semantica/workbench/routes/ingest.py
- semantica/workbench/routes/shacl.py
- semantica/workbench/routes/capabilities.py
- tests/workbench/kernel/fixtures/import/**
- tests/workbench/kernel/test_import_census.py
- tests/workbench/kernel/test_shacl.py
- tests/workbench/services/test_ingest_service.py
- tests/workbench/services/test_shacl_service.py
- tests/workbench/services/test_capability_service.py
- tests/workbench/routes/test_ingest.py
- tests/workbench/routes/test_shacl.py
- tests/workbench/routes/test_capabilities.py
priority: P2
role: implementer
tags:
- M3
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP25 – 内核适配层：导入、对账与 SHACL（后端）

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

本工作包让手里已有本体的团队能把现成本体接进工作台并「看清现状」：导入 Turtle/OWL/XML/JSON-LD 本体文件，保留原标识符、导入声明与注释，原件随快照保留；导入可对账——每个三元组按有序判定树恰好归入一类（已建模，或五个封闭的未建模类别之一），两者之和等于源文件总数；用形状文件校验实例数据；登记业务问题并核对本体能回答哪些；并交付对应的 REST 接口（导入与校验按契约是一次运行，返回 202）。纯后端、没有界面（不需要演示）。完成即满足：

- 导入仓库内 `examples/fibo-lei/fibo-slice.ttl`：注释与导入声明被保留（切片里没有 `owl:imports` 与 `rdfs:comment`，用自造夹具证明）、公共 IRI 不被改写、由规范形态反推的已建模数加上各类别计数等于源文件总数（不钉具体数字）。
- 每个三元组落进判定树恰好一类；按树数出的已建模数与由规范形态反推的一致；落不进判定树即导入失败；去掉判定树的任意一条规则后，导入必须失败而不是静默少算。
- 对 `examples/epcis/` 的两份数据分别校验：`events.json` 通过；`events_missing_parent.json` 报出具体的违反路径——焦点节点是指向缺失父级的那条事件，路径是承载 `parentEventID` 的谓词。
- 卸掉校验引擎时明确提示而不是静默跳过：`validate_shacl` 抛 `CapabilityUnavailable`，`POST …/shacl/validate` 返回 503 与安装指引，`/api/health` 的 SHACL 能力位为 false。
- 能力题可登记、可对当前草稿核对，结论只来自工具且针对具体快照；同一草稿两次核对结果相同；草稿指针离开被核对的快照之后，结论回到「未核对」。
- `pytest tests/workbench/kernel/test_import_census.py tests/workbench/kernel/test_shacl.py tests/workbench/services tests/workbench/routes -q` 中本包用例通过。

对应需求：FR-021、FR-031、FR-032、NFR-009、C-003。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-05（导入部分）与 IC-12、不变量 I-13，「Project Structure」里「工作区布局与配置」与「迁移命名」两段，Test Strategy 的「导入对账」「安全基线」两行，风险 R-2、R-11、R-15、R-16；`contracts/kernel-adapter.md` 的「导入对账的判定树」、`import_ontology_file` / `build_data_graph` / `validate_shacl` 的签名、G-13、「失败形态」、「测试夹具」表；`data-model.md` 的 Entity 4（快照的 `source_artifact_hash`）、Entity 5（ImportCensus 与封闭类别清单）、Entity 11–12（Run 的 `kind`）与 Entity 25（能力题及其不变量）；`contracts/openapi.yaml` 里本包的路径——`/projects/{project_id}/ingest`、`/snapshots/{snapshot_id}/import-census`、`/projects/{project_id}/shacl/validate`、`/projects/{project_id}/shacl/results/{result_id}`、`/projects/{project_id}/capabilities`、`/capabilities/{capability_id}/check`——以及 `RunAccepted`、`ImportCensus` 模式；`research.md` 的 R1 C10、R2（导入器与扩展名映射）、R8（种子资产）、R11 的 X-5、X-16、X-23，决策 D-T16、D-T20，对抗性证据第三轮的「B 导入对账判定树」与 R-10、R-27，未解决问题 Q-12、Q-13；`quickstart.md` 的 M3 第 1、2 步。

**已核实的内核缺陷与本包的兜底**：

| 缺陷 | 内核行为（已核实） | 本包的兜底 | 测试 |
|------|--------------------|------------|------|
| R11 X-5 | 内核导入不提取 `owl:imports`；注释写进 `description` 而导出读 `comment`（直接往返注释 4 → 0） | 适配层自己从解析图提取导入声明与注释 | `test_import_census.py` |
| R11 X-16、X-23 | FIBO 切片直接往返 167 → 53 个三元组；初版无序判定树有 25 条或 8 条落不进任何类别；按树「已建模」57 条而能进规范形态的只有 41 条 | 有序、命中即止的判定树；已建模由规范形态反推；其余如实计入封闭类别 | `test_import_census.py` |
| R1 C10 | 缺 `pyshacl` 时抛 `ImportError` | 转 `CapabilityUnavailable`，路由层转 503 | `test_shacl.py` |

**接上什么**：

- WP07：`canonical.canonicalize`（`origin = "imported"` 的分支保留原 IRI）、`content_hash`、`export.export_owl` / `verify_export` / `export_shacl`（导入的快照同样要能导出并通过两道核对）、`quality.run_quality`。
- WP08：`services/source.py` 的 `resolve_source` 与 `ResolvedSource`（每次打开重新校验路径）、`services/snapshot.py` 的 `write_snapshot_artifact` 与 `commit_snapshot(conn, …, extra_writes=…)`、`services/quality.py::create_quality_report`、`services/generation.py` 的 `GENERATION_STEPS`（本包的导入与校验步骤定义照它写）、`services/__init__.py::to_http_error`、`tests/workbench/routes/conftest.py`。
- 运行引擎（WP09 的 `services/run_engine/compose.py`，M1 交付）与生成接线的做法（WP11 的 `build_generation_plan` / `start_generation_run`）：契约规定导入与校验是「一次运行」（202），本包照它们把步骤交给引擎。
- WP02：`db/connection.py`、`artifacts.py`、`repositories/snapshots.py`、`repositories/base.py`；`001_init.sql` 一次建齐了 data-model 的全部实体——导入对账表与能力题表都在里面。
- WP03：`auth.current_identity`、`domain/pipeline.py`。
- WP13：`repositories/terms.py`（导入不产生自动术语条目，`term_map_hash` 取项目当前值；草稿指针的改写方式）。
- 本包之后谁接：WP26 的导入对账页、SHACL 校验页、能力题页与审计报告只调用本包的路由与 `repositories/census.py`——端点路径与响应形态以 openapi.yaml 与本包的实际交付为准。

硬性约束：

- **判定树是契约，不是实现细节**：按序、命中即止；五个封闭类别 `restriction`、`external_reference`、`annotation_other`、`axiom_other`、`individual`，没有「其他」；落不进即失败。
- **诚实（C-003）**：导入只覆盖类与属性这一层；指向文件外类或数据类型的子类关系与值域不进规范形态，如实计入 `external_reference` 并告警（是否纳入建模是开放问题 Q-13，本包不替它做决定）。
- **安全（NFR-004）**：解析本体文件与实例数据不得触网——JSON-LD 的远程 `@context`、XML 的外部实体一律不抓取。
- **SHACL 引擎是可选依赖**（C-005 允许的「SHACL 校验引擎」）：`pyshacl`，下限沿用仓库 `shacl` 组（`>=0.25.0`）。把它追加进 `workbench` 可选依赖组是**允许清单外的小改动**：`pyproject.toml` 与 `uv.lock`，理由：当前 `.venv` 里没有 `pyshacl`，WP01 的 `workbench` 组只加了当时用到的东西，并约定后续工作包按需追加并把理由写进活动日志；`uv lock` 的差异必须是纯新增。
- **迁移命名**：`001_init.sql` 不改；本包编号下的迁移文件 `db/migrations/025_audit.sql` 只放 `001` 里没有的表（迁移器按文件名顺序执行）。
- **开闭原则其余同前**：不改上游代码与 `semantica/ontology/`；核心依赖不增加（22 个）；`kernel/` 是唯一允许导入 `semantica.*` 内部模块的目录，内核调用一律经 `kernel_call()`；不改运行引擎的文件，只通过它的组装根接线；测试按模块运行；提交信息用 Conventional Commits。
- **事务纪律与身份**：带守卫的写入走「开始立即事务」；只认每请求的 `X-API-Key`；审计带 `assurance: "local"`。
- **C-004**：夹具全部虚构。

**本工作包不做什么**：导入对账、SHACL 校验、能力题的界面与把它们汇总成审计报告（WP26——本包只替它建审计报告的表）；版本比较与生长建议（WP27）；违反项的决策模型分诊（WP26）；把未建模元素纳入建模或完整保真导出（Q-12）；对齐与词表（WP29）；创建运行的总入口 `POST /projects/{id}/runs`（WP19）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP07（规范形态、导出与两道核对）与 WP08（来源解析、快照、质量服务、`to_http_error`），待它们合并回 `feature/ontology-workbench` 后开始：

```bash
spec-kitty agent action implement WP25 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T140 – `kernel/ingest.py`：导入本体文件，保留原 IRI、导入声明与注释

- **Purpose**: 内核的导入会丢导入声明与注释，重铸还会覆盖公共标识符（X-5、F-21）；适配层自己解析、自己提取，只把类与属性这一层纳入规范形态。
- **Steps**:
  1. `import_ontology_file(resolved: ResolvedSource) -> ImportResult`（`resolved` 由 WP08 的 `services/source.py` 交付；`kernel/` 不在模块顶层导入 `services.*`，类型标注放在 `TYPE_CHECKING` 块里）。在 `kernel_call()` 里读取字节并解析。
  2. 格式按扩展名（与内核导入器的映射一致——R2）：`.ttl` → `turtle`、`.owl` / `.rdf` → `xml`、`.jsonld` → `json-ld`、`.n3`、`.nt`；解析失败 → `InputRejected`（格式不符）。用 `rdflib.Dataset(default_union=True)` 解析：带顶层 `@id` 与 `@graph` 的 JSON-LD 会把词条放进**命名图**，`Graph.parse()` 只装载默认图并静默丢掉其余部分（内核导入器的注释记录了这一点）。
  3. 不触网：解析前检查，`@context` 指向远程地址的 JSON-LD → `InputRejected`（消息写明「不抓取远程上下文，请内联」）；其它格式在外部实体不可达的条件下解析（T142 的断网测试证明）。
  4. 文件必须恰有一个 `rdf:type owl:Ontology` 声明（主语即本体 IRI）；0 个或多个 → `InputRejected`。
  5. 适配层自己从解析图提取：`owl:Class`、`owl:ObjectProperty`、`owl:DatatypeProperty` 的声明；类与属性的 `rdfs:label`、`rdfs:comment`；本体本身的 `rdfs:label` 与 `owl:imports`；类之间（文件内声明）的 `rdfs:subClassOf`；以文件内声明的类为定义域、以文件内声明的类或 `xsd:` 数据类型为值域的 `rdfs:domain` / `rdfs:range`。其余三元组不进规范形态，交给 T141 计数。
  6. 构造内核字典形态后交给 `canonicalize`（`origin = "imported"`：`uri` 与 `identifier` 都是原 IRI，`name` 是本地名；`base_uri` 取本体声明的主语 IRI，`name` 取本体的 `rdfs:label`、没有则取本地名，`version` 为 `"1.0"`——源文件的 `owl:versionInfo` 计入 `annotation_other`，不进规范形态）。`ImportResult` 带 `ontology`、`source_bytes`（原件字节）、`census`（T141）、`warnings`（`external_reference` 大于 0 时逐项列出引用了哪些文件外的类或数据类型）、`ontology_iri`。
  7. 测试 `tests/workbench/kernel/test_import_census.py`（夹具在 `tests/workbench/kernel/fixtures/import/`，全部虚构、基址 `https://example.org/…`）：`with_imports_comments.ttl`（含 `owl:imports`、`rdfs:comment`、个体、限制、外部类引用、`skos:*` 与 `dcterms:*` 注解）及其等价的 `.rdf`（XML）与内联上下文的 `.jsonld`——三种格式导入后得到**同一个** `content_hash`；注释与导入声明逐条等于源文件；所有类与属性的 IRI 等于源文件里的 IRI；仓库内 `cookbook/introduction/corporate_ontology.ttl` 可导入；远程 `@context` 被拒；没有本体声明或有两个 → 拒；解析失败 → 拒。
- **Files**: `semantica/workbench/kernel/ingest.py`、`tests/workbench/kernel/fixtures/import/**`、`tests/workbench/kernel/test_import_census.py`。
- **Parallel?**: 否——T141、T143 依赖它。
- **Notes**: 语言标签（FIBO 切片里有 `"jurisdiction"@en`）不进规范形态——`label` 是纯字符串。本地名在同一文件内必须唯一；不唯一时的处理由实现者实测后决定，判定标准：每个类与属性都能唯一对应回它的原 IRI，不静默合并（拒绝并指明冲突的 IRI 亦可）。`examples/fibo-lei/records/` 下的 LEI 记录**不要**当测试输入：它们来自真实的登记数据，含真实企业名与真实编码（C-004）；需要「由切片派生形状 → 校验」的记录时自造虚构数据。
- **验证**: `pytest tests/workbench/kernel/test_import_census.py -q -k "imports or comments or formats"` 通过；把第 5 步里提取 `owl:imports` 的那一段去掉后，「导入声明被保留」那条用例必须变红（改完撤回）。

### Subtask T141 – 对账：有序判定树与「已建模 + 未建模 = 总数」

- **Purpose**: 「往返不丢三元组」对现成本体不可达，可证伪的承诺是：每个三元组都有去处，而且去处数得出来（I-13、G-13）。
- **Steps**:
  1. `classify_triple(triple, graph, declared) -> str | None`：严格按契约的判定树，**按序、命中即止**——(1) 主语或客体是空白节点 → `restriction`；(2) 谓词是注解属性（文件内声明为 `owl:AnnotationProperty`，或固定清单 `rdfs:label`、`rdfs:comment`、`skos:*`、`dcterms:*`、`owl:versionInfo`）：`rdfs:label` / `rdfs:comment` 且主语是文件内声明的类或属性、或 `rdfs:label` 且主语是本体本身 → 已建模，其余 → `annotation_other`；(3) `rdf:type` 且客体是 `owl:Class`、`owl:ObjectProperty`、`owl:DatatypeProperty` → 已建模；(4) `rdfs:subClassOf`、`rdfs:domain`、`rdfs:range` 且主语是文件内声明的类或属性：客体是文件内声明的类或非空的 `xsd:` 数据类型 → 已建模，否则 → `external_reference`；(5) `owl:imports` 且主语是本体本身 → 已建模；(6) 主语是文件内声明的类、属性或本体本身 → `axiom_other`；(7) 其余 → `individual`；都不命中 → `None`。规则表是**数据**（有序列表），不是散落的 `if`——这样测试才能「去掉一条规则」。
  2. `census(graph, ontology) -> ImportCensus`：`source_triples` = 解析出的三元组总数（空白节点标识规范化后）；每个三元组恰好调用一次 `classify_triple`；任何一个返回 `None` → `KernelFailure`（导入失败）。`unmodeled` 是五个类别各自的计数（五个类别都出现，计数可以为 0）。
  3. `modeled_triples` **不按树数**：由规范形态反推一个三元组集合（类声明、属性声明、定义域、值域、父类、标签、注释、导入声明），取其中存在于源文件的那些，计数即它的大小。测试断言「按树数出的已建模」与它一致。
  4. `repositories/census.py`（按 WP02 `repositories/base.py` 的约定）：`save(conn, row)`、`get_by_snapshot(conn, snapshot_id) -> ImportCensus | None`（WP26 的审计报告从这里取数）。字段取 data-model Entity 5 与 openapi 的 `ImportCensus` 模式：`snapshot_id`、`source_triples`、`modeled_triples`、`unmodeled`（`[{category, count}]`，`category` 取自封闭清单）。
  5. 测试（`test_import_census.py`）：对 FIBO 切片、自造夹具与 `corporate_ontology.ttl` 各断言——(a) 每个三元组恰好归入一类（各类计数之和 = 总数）；(b) 按树的已建模 = 反推的已建模；(c) `modeled + Σ unmodeled == total`；(d) **不钉具体数字**——把总数与各类计数打印进测试输出供评审核对，断言只写等式与一致性；(e) 变异验证：从规则表里去掉任意一条规则（至少试第 4 条与第 7 条）后，导入必须失败（`KernelFailure`）而不是少算；(f) 具体归类各一例：`owl:equivalentClass [ a owl:Restriction … ]` → `restriction`；切片里 `cmns-org:LegalEntity` 的两个父类中，文件外的 `FormalOrganization` → `external_reference`、文件内的 `LegalPerson` → 已建模；`skos:definition`、`dcterms:source`、`owl:versionInfo` → `annotation_other`；`rdfs:subPropertyOf`、`owl:inverseOf`、`rdf:type owl:FunctionalProperty` → `axiom_other`；`owl:NamedIndividual` 的类型、标签与取值 → `individual`；`hasTag` 的 `xsd:string` 值域 → 已建模。
  6. 导入的快照也能导出：`export_owl` + `verify_export` 对 FIBO 切片的规范形态通过两道核对（原 IRI 不被改写的最终证据）；`export_shacl` 的集合相等也通过。
- **Files**: `semantica/workbench/kernel/ingest.py`、`semantica/workbench/repositories/census.py`、`tests/workbench/kernel/test_import_census.py`。
- **Parallel?**: 否。
- **Notes**: 契约没有写死、实现时会在 FIBO 切片上遇到的两处：(i) `fibo-fnd-rel-rel:hasLegalName` 是**没有 `rdfs:range`** 的数据属性，而规范形态要求数据属性的值域是非空 `xsd:` 标量——若适配层补了默认值域，补出来的三元组不是源文件里的三元组，不得计入「已建模」，并要在结果里如实说明；(ii) 一个类带多个**本地**父类时，判定树会把两条 `rdfs:subClassOf` 都算作已建模，而规范形态的 `parent` 是单值、只能反推出一条——对账因此不成立，按契约判导入失败并说明原因，不要静默丢一个父类（切片里没有这种类；自造夹具要有一例把行为钉住）。两处的具体形态由实现者实测后决定，判定标准：等式成立、没有任何三元组被静默吞掉、报告能解释每一个数字；把做法记入活动日志并作为契约缺口上报。
- **验证**: `pytest tests/workbench/kernel/test_import_census.py -q` 通过；把规则表的第 7 条去掉后，FIBO 切片的导入必须变红（改完撤回）。

### Subtask T142 – `kernel/shacl.py`：形状校验与可选引擎

- **Purpose**: 用形状文件校验实例数据，报出违反的形状、焦点节点与路径（FR-031）；引擎缺失时明确提示，绝不静默跳过。
- **Steps**:
  1. 依赖：在 `pyproject.toml` 的 `workbench` 组追加 `pyshacl`（下限沿用 `shacl` 组），`uv lock`（差异纯新增），`uv pip install -e ".[workbench]"`；理由写进活动日志。
  2. `engine_available() -> bool`：惰性探测 `pyshacl` 能否导入（不触发任何网络请求）。`/api/health` 的 SHACL 能力位必须与它一致——WP01 的 `routes/meta.py` 自己做探测；若两者不一致，以本函数为准并在活动日志记录，必要时改 `routes/meta.py` 让它调用本函数（**允许清单外的小改动**）。
  3. `validate_shacl(data_graph, shapes_text) -> ShaclResult`：在 `kernel_call()` 里把数据图序列化成 Turtle 后调用内核的 `run_shacl_validation`（`semantica/ontology/ontology_validator.py`，`inference="none"`）；整理成 `{conforms, violation_count, violations: [{shape, focus_node, path, severity, message, value}]}`。引擎缺失时内核抛 `ImportError`——在这里转成 `CapabilityUnavailable`，消息带安装指引 `uv pip install -e ".[workbench]"`。
  4. `build_data_graph(resolved: ResolvedSource) -> rdflib.Graph`：把实例数据来源解析成数据图。RDF 文件按扩展名解析（与导入相同的格式表）；**EPCIS 2.0 JSON 文档**（`type == "EPCISDocument"`）由适配层用内置前缀表手工展开（`epcis`、`cbv`、`gs1` 三个前缀，与仓库样例 `examples/epcis/walk_chain.py` 一致）——它的 `@context` 指向远程地址，**绝不抓取**。事件节点带类型（`ObjectEvent`、`AggregationEvent`）、`eventTime`、`bizStep`、`bizLocation`；`parentEventID` 变成从子事件指向被引用父事件的一条显式链接——父事件不在文档里时，被引用的节点没有类型，这正是违反的来源。
  5. 形状：`tests/workbench/kernel/fixtures/import/epcis_event_shapes.ttl`——自造（虚构），必填约束以属性形状表达（`eventTime` 等 `sh:minCount 1`）；父级链接的属性形状要求被引用节点是 EPCIS 事件类之一；谓词与形状资源的 IRI 用工作台自己的命名空间，不冒充 GS1 词汇（样例的 README 自己也是这么区分的）。WP26 的演示会把这个文件复制到 `<工作区根>/sources/` 后登记为形状来源。
  6. 测试 `tests/workbench/kernel/test_shacl.py`：(a) `examples/epcis/events.json` 对形状文件 → `conforms = True`、违反数 0；(b) `events_missing_parent.json` → `conforms = False`，至少一条违反的 `focus_node` 是 `urn:uuid:5f0f4a3e-0003-4a3e-9b1a-0000000000a3`、`path` 是承载 `parentEventID` 的谓词；(c) 引擎缺失：把 `pyshacl` 的导入伪装成失败（`monkeypatch.setitem(sys.modules, "pyshacl", None)`），`validate_shacl` 抛 `CapabilityUnavailable`、`engine_available()` 为假；(d) 断网：把 `socket.socket.connect` 换成一调用就记数的假函数，(a)(b) 照常通过且记数为 0；(e) 由 FIBO 切片派生形状（`export_shacl`，WP07）校验一份**虚构**的记录通过，去掉必填的法定名称后不通过且路径是 `hasLegalName`。
- **Files**: `semantica/workbench/kernel/shacl.py`、`tests/workbench/kernel/test_shacl.py`、`tests/workbench/kernel/fixtures/import/epcis_event_shapes.ttl`。允许清单外的小改动：`pyproject.toml`、`uv.lock`（见 Context），必要时 `semantica/workbench/routes/meta.py`。
- **Parallel?**: 是（与 T140、T141 并行）。
- **Notes**: 文档没有定义 EPCIS 的 JSON→RDF 映射与形状文件（契约里 `build_data_graph` 的参数是省略号），只有结论要求（quickstart M3 第 2 步）。判定标准：离线完成；通过/不通过的结论由 pyshacl 给出，而不是由 Python 代码模仿样例里的 `check_parents`；反例报出的焦点节点与路径能指向缺失的父级链接；必填约束以属性形状表达。
- **验证**: `pytest tests/workbench/kernel/test_shacl.py -q` 通过；把形状文件里父级链接那条属性形状删掉后，(b) 必须变红（改完撤回）。

### Subtask T143 – 服务层：导入运行、校验运行、结果行与能力题

- **Purpose**: 把内核能力编成运行里的步骤：原件随快照保留、对账落库、校验结果有编号可引用、能力题结论可复现且针对具体快照。
- **Steps**:
  1. `services/ingest.py`：`run_import(project_id, source_id, actor) -> ImportResult`（同步用例，作为导入运行的步骤处理函数；每个内核调用内部经 `kernel_call()`）：`resolve_source`（每次打开重新校验）→ `import_ontology_file` → 原件字节写入工件库（`source_artifact_hash`）→ 快照（`origin = "imported"`，`source_fingerprints`、`term_map_hash` 取项目当前值）→ 对账行 → 质量报告（`create_quality_report`，不带来源上下文）→ 推进当前草稿指针；快照行、对账行、报告行、指针与审计事件经 `commit_snapshot` 的 `extra_writes` 在同一个「立即」事务里提交。`IMPORT_STEPS` 步骤定义照 WP08 的 `GENERATION_STEPS` 写（每步带 `seq`、`title`、`tool`、`reentrant`、`safe_point`；第 2、6、8 步同样标「部分/跳过」并写明原因）。
  2. `services/shacl.py`：`run_validation(project_id, data_source_id, shapes, actor) -> ShaclValidation`（校验运行的步骤处理函数）——`shapes` 默认是项目当前草稿导出的 SHACL（WP07 的 `export_shacl`），也可指定 `{shapes_source_id}`（已登记的形状文件来源）；实例数据取已登记的数据集来源；两者都经 `resolve_source` 并记录内容指纹。每次校验写一行 `shacl_validations`（编号 ULID、项目、数据来源、形状来源、`conforms`、`violation_count`、`inputs`（两份内容指纹）、结果工件的哈希、引擎名称与版本）；`result_id` 即行编号，WP26 的审计报告按它引用；`get_validation(project_id, result_id)` 取回。
  3. 运行的创建：`start_import_run(project_id, source_id, trigger, initiated_by)` 与 `start_validation_run(project_id, data_source_id, shapes, trigger, initiated_by)`——做法照 WP11 的 `start_generation_run`：把本包的步骤定义拼成 `Plan.source = scripted` 的计划（每步带 `reentrant` 与 `safe_point`），建 Run（`kind` 为 `import` / `shacl_validate`）并交给 WP09 `compose.py` 组装的引擎；步骤的工具名解析到第 1、2 步的用例函数。不改运行引擎的任何文件。
  4. 迁移文件 `semantica/workbench/db/migrations/025_audit.sql`：只放 `001_init.sql` 里没有的两张表——`shacl_validations`（上一条）与 `audit_reports`（审计报告的索引行：编号、项目、快照、`report_hash`、输入指纹、生成人、生成时刻；本包只建表不写行，列以 WP26 提示文件里的报告形态为准）。能力题表已在 `001` 里，不再建。
  5. `services/capability.py` 与 `repositories/capabilities.py`（按 Entity 25）：登记业务问题只有一句话 `question`，新登记的 `answerable = "unchecked"`；`check_capability(project_id, capability_id)` 对**当前草稿**核对该问题并写回 `answerable`、`basis` 与 `checked_snapshot_id`——做法是**确定性的标签匹配**：问题文本里出现某个类或属性的 `label`（或它的 `source_names` 原文；ASCII 标识按整词、不区分大小写）即视为提到了它；提到了一条对象属性且它的定义域与值域两头都有被提到的类 → `yes`；提到了一些元素但没凑成一条完整的关系（只有类没有属性，或属性的一端没有被提到）→ `partial`，`basis.missing` 写明缺哪一头；一个元素都没提到 → `no`；`basis.present` 列出支撑的类与属性标识。**不使用**内核 `CompetencyQuestionsManager` 的关键词启发式做结论——它拿问题里长度大于 3 的词去匹配类与属性的 `name`，对中文问题与占位标识符失效（已核对代码）。
  6. 「结论针对具体快照」（Entity 25 的不变量）：读取能力题列表时，若项目的 `draft_head_snapshot_id` 已不等于某道题的 `checked_snapshot_id`，该题按 `unchecked` 返回——旧结论不再被当作当前结论。
  7. 测试 `tests/workbench/services/test_ingest_service.py`、`test_shacl_service.py`、`test_capability_service.py`：导入 FIBO 切片 → 快照 `origin = "imported"`、`source_artifact_hash` 指向的字节与源文件逐字节相同、对账行等式成立、当前草稿指针指向它；同一文件导入两次 → 同一 `content_hash`、同一对账行；来源被换成符号链接后导入被拒；两次校验同一输入 → 两行、结论与 `inputs` 相同；引擎缺失 → `CapabilityUnavailable`；来源在两次校验之间被改动 → `inputs` 的指纹不同；用同步执行的引擎各跑一次导入运行与校验运行（复用 WP09 的测试辅助 `tests/workbench/run_engine/`，不修改）→ 结果行齐全；能力题（用手写的虚构规范形态）：三种结论各一例、同一草稿两次核对逐字节相同、删掉被引用的属性后核对结论由 `yes` 变 `partial`、草稿指针移走后读取得到 `unchecked`。
- **Files**: `semantica/workbench/services/ingest.py`、`semantica/workbench/services/shacl.py`、`semantica/workbench/services/capability.py`、`semantica/workbench/repositories/capabilities.py`、`semantica/workbench/db/migrations/025_audit.sql`、`tests/workbench/services/test_ingest_service.py`、`tests/workbench/services/test_shacl_service.py`、`tests/workbench/services/test_capability_service.py`。
- **Parallel?**: 依赖 T140、T141、T142。
- **Notes**: 导入产生的快照质量门很可能不通过（值域指向文件外的类等）——这是如实的结果，不是缺陷；对账与质量报告都要能让用户看懂每一个数字（C-003）。能力题的判定方式在规格与数据模型里都没有定义（只有字段与不变量）；标签匹配是本包采用的默认做法，必须如实标注为「字面匹配，不是语义理解」——问题换个说法可能匹配不上，`basis` 原样交给界面（WP26）让人自己判断。
- **验证**: `pytest tests/workbench/services/test_ingest_service.py tests/workbench/services/test_shacl_service.py tests/workbench/services/test_capability_service.py -q` 通过；把「原件写入工件库」那一步去掉后，`source_artifact_hash` 的断言必须变红（改完撤回）；把第 6 步的「指针已移走则回到 `unchecked`」去掉后，对应的用例必须变红（改完撤回）。

### Subtask T144 – 路由：导入、对账读取、校验、能力题

- **Purpose**: 让页面（WP26）只传标识符就能发起导入与校验、读取结果与对账，并原样拿到「引擎缺失」。
- **Steps**:
  1. `routes/ingest.py`：`POST /api/projects/{project_id}/ingest`（请求 `{source_id}`，只接受标识符；调用 `start_import_run`；202 返回 `{run_id, status, plan_id, thread_id}`；400 为路径不合法、来源缺失、格式不符、远程上下文等 `InputRejected`）、`GET /api/snapshots/{snapshot_id}/import-census`（返回 `ImportCensus`，另附 `warnings`；不是导入产生的快照 → 404）。
  2. `routes/shacl.py`：`POST /api/projects/{project_id}/shacl/validate`（请求 `{data_source_id, shapes_source_id?}`；调用 `start_validation_run`；202 返回同上；引擎缺失 → 503，`details` 带安装指引）、`GET /api/projects/{project_id}/shacl/results/{result_id}`（200 返回 `ShaclValidation`；404）。契约规定校验引擎缺失时该端点返回 503：创建运行之前先查 `engine_available()`，缺失就不创建运行。
  3. `routes/capabilities.py`：`GET /api/projects/{project_id}/capabilities`（含针对哪个快照的结论）、`POST /api/projects/{project_id}/capabilities`（请求 `{question}`；201；L1）、`POST /api/capabilities/{capability_id}/check`（对当前草稿核对；200 返回 `{capability_id, answerable, basis, checked_snapshot_id}`）。
  4. 错误形态统一经 `to_http_error`（WP08）：`InputRejected` → 400；`KernelFailure` → 500（对账不成立、三元组落不进判定树；`details` 带内核版本与复现参数）；`CapabilityUnavailable` → 503。级别：导入与登记是 L1（建模者），校验与核对是 L0（任何预置身份）。
  5. 测试 `tests/workbench/routes/test_ingest.py`、`test_shacl.py`、`test_capabilities.py`（复用 WP08 的 `tests/workbench/routes/conftest.py` 与同步执行的引擎）：从接口层走 quickstart M3 第 1、2 步——登记并导入 `examples/fibo-lei/fibo-slice.ttl` → 202，运行结束后 `import-census` 的三个数字满足等式（不钉具体数字）；两份 EPCIS 数据分别得到通过与带 `focus_node`、`path` 的不通过结果；引擎缺失时 503 且响应 `message` 含安装指引、没有创建运行、`/api/health` 的 SHACL 能力位为假；对非导入快照取对账 404；`source_id` 指向别的项目 → 404；登记一道能力题后核对返回三种结论之一且带 `basis`；不带密钥 401、换 `Host` 头 403。
- **Files**: `semantica/workbench/routes/ingest.py`、`semantica/workbench/routes/shacl.py`、`semantica/workbench/routes/capabilities.py`、`tests/workbench/routes/test_ingest.py`、`tests/workbench/routes/test_shacl.py`、`tests/workbench/routes/test_capabilities.py`。
- **Parallel?**: 依赖 T143。
- **Notes**: 校验结果与能力题的响应形态 openapi 只写了摘要（没有模式），以本包的实际交付为准并记入活动日志，WP26 据此接线。
- **验证**: `pytest tests/workbench/routes/test_ingest.py tests/workbench/routes/test_shacl.py tests/workbench/routes/test_capabilities.py -q` 通过；把 `CapabilityUnavailable` 的映射从 503 改成 500 后，「引擎缺失 503」那条用例必须变红（改完撤回）。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"                      # 追加 pyshacl 之后
uv lock --check
pytest tests/workbench/kernel/test_import_census.py tests/workbench/kernel/test_shacl.py -q
pytest tests/workbench/services/test_ingest_service.py tests/workbench/services/test_shacl_service.py tests/workbench/services/test_capability_service.py tests/workbench/routes/test_ingest.py tests/workbench/routes/test_shacl.py tests/workbench/routes/test_capabilities.py -q
pytest tests/workbench/services tests/workbench/routes -q     # 卡片的命令：本包用例在其中通过，其余工作包的用例不受影响
pytest tests/workbench/kernel -q                                # 导出两道核对、SHACL 集合相等在导入的快照上仍成立
pytest tests/workbench/guard -q                                 # 上游零改动 + 分层导入门
pytest tests/test_issue_1513_slim_core.py tests/test_python_support_policy.py -q   # 核心依赖仍为 22 个
```

夹具与数据：仓库内 `examples/fibo-lei/fibo-slice.ttl`（9 个类的 FIBO 切片，MIT 再分发）、`examples/epcis/events.json` 与 `events_missing_parent.json`（README 写明不含真实企业数据）、`cookbook/introduction/corporate_ontology.ttl`，都可直接作为测试输入；自造夹具在 `tests/workbench/kernel/fixtures/import/`（全部虚构）。对账不钉具体数字。引擎缺失的检查在测试里用伪装的导入失败完成；评审者可另在未安装 `pyshacl` 的环境里跑一遍 `pytest tests/workbench/routes/test_shacl.py -q`。SHACL 测试在未追加依赖的环境里会整体失败——这是预期的。

既有测试不受影响：`pytest tests/test_fibo_lei_example.py tests/test_epcis_example.py -q`（仓库自带的导入、形状生成、校验样例）与 `pytest tests/workbench/test_migrations.py -q`（迁移器按文件名顺序执行，`025_audit.sql` 可被全新工作区与已有工作区同时应用）。

## Risks & Mitigations

- **判定树「已建模」与规范形态的反推不一致**（无值域的数据属性、多个本地父类、带语言标签的标签）→ 等式必须成立且不静默丢三元组；不成立就判导入失败并说明；把做法与例子记入活动日志并作为契约缺口上报。按 research.md 的提醒，在本包完成时对导入对账再做一次独立复核。
- **依赖清单没列运行引擎，而契约要求导入与校验是运行（202）** → 引擎（WP09）、事件（WP10）与接线做法（WP11）都属于 M1；开工先确认它们已合入。未合入时不改成同步执行：端点以 503 明确拒绝并在活动日志上报。
- **契约缺口：EPCIS 的 JSON→RDF 映射与形状文件没有文档；FR-032 与 Entity 25 都没有定义「能回答」的判定方式；校验结果与能力题的响应没有模式** → 本包按本文件落地并在活动日志记录，不改契约文件；标签匹配必须如实标注为字面匹配。
- **校验引擎缺失被当成「0 条违反」** → `CapabilityUnavailable` → 503，且不创建运行；`/api/health` 能力位一致；测试在接口层断言状态码与安装指引。
- **解析本体文件时触网（远程 `@context`、外部实体）** → 解析前拒绝远程上下文；断网测试包住导入与校验。
- **真实企业数据混入夹具**（`examples/fibo-lei/records/` 是真实 LEI 记录）→ 不用它们当测试输入；需要记录时自造虚构数据；评审清单固定一项。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/kernel/test_import_census.py tests/workbench/kernel/test_shacl.py -q` 与本包的服务、路由用例全绿；`pytest tests/workbench/kernel -q`、`pytest tests/workbench/guard -q` 仍然通过。
- [ ] FIBO 切片的导入对账等式成立且测试没有钉具体数字；去掉判定树任意一条规则后导入失败。
- [ ] 两份 EPCIS 数据分别通过与报出具体的违反路径；引擎缺失时是 503 加安装指引，不是通过也不是静默跳过。
- [ ] 导入与校验经运行引擎执行并返回 202；能力题的三种结论可复现、针对具体快照，指针移走后回到未核对；`025_audit.sql` 可在全新与已有工作区上应用。
- [ ] `uv lock --check` 与核心依赖数守卫通过；允许清单外的改动只有 `pyproject.toml`、`uv.lock`（及必要时的 `routes/meta.py`）。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 评审者自己去掉判定树的一条规则，确认导入失败而不是少算；FIBO 切片上等式成立，且测试没有把具体数字写死。
2. 规范形态反推的「已建模」是否真的不按树数；无值域数据属性与多本地父类两处的处理是否如实说明。
3. 卸掉 `pyshacl`（或看测试里伪装的缺失）确认是 503 而不是通过、且没有创建运行；`/api/health` 的位是否一致。
4. `events_missing_parent.json` 的违反路径是否由 pyshacl 给出、是否指向父级链接；有没有用 Python 代码替 pyshacl 下结论。
5. 能力题的结论是否完全来自确定性的标签匹配并带 `basis`；有没有用内核的关键词启发式；文案是否把它标成字面匹配。
6. `git diff --stat` 里允许清单之外的改动是否只有列出的那几处；夹具里没有真实企业名、真实编码。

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
