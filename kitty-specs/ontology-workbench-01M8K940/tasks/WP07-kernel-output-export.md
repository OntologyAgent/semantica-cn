---
work_package_id: WP07
title: 内核适配层：输出侧、导出与序列化
dependencies:
- WP06
requirement_refs:
- C-003
- FR-012
- FR-013
- FR-014
- FR-030
- FR-041
- FR-062
- NFR-001
- NFR-009
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T034
- T035
- T036
- T037
- T038
- T039
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/kernel/
create_intent:
- semantica/workbench/kernel/canonical.py
- semantica/workbench/kernel/quality.py
- semantica/workbench/kernel/diff.py
- semantica/workbench/kernel/export.py
- tests/workbench/kernel/test_canonical.py
- tests/workbench/kernel/test_quality.py
- tests/workbench/kernel/test_diff.py
- tests/workbench/kernel/test_export_roundtrip.py
execution_mode: code_change
owned_files:
- semantica/workbench/kernel/canonical.py
- semantica/workbench/kernel/quality.py
- semantica/workbench/kernel/diff.py
- semantica/workbench/kernel/export.py
- tests/workbench/kernel/fixtures/export/**
- tests/workbench/kernel/test_canonical.py
- tests/workbench/kernel/test_quality.py
- tests/workbench/kernel/test_diff.py
- tests/workbench/kernel/test_export_roundtrip.py
priority: P1
role: implementer
tags:
- M1
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP07 – 内核适配层：输出侧、导出与序列化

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

本工作包是适配层的输出侧：内核返回结果之后、离开适配层之前，把它变成稳定、可比较的规范形态与内容哈希；用工作台自己的断言取代不可信的内置「通过」标志；导出先过导出视图，再做两道核对；差异是确定性的。纯后端、没有界面（不需要演示）。完成即满足：

- 内容哈希确定：同一输入得到同一 `content_hash`；规范形态的所有列表必然已排序去重（直接断言，与哈希种子无关）；不少于 16 个哈希种子、100 次重复下哈希一致；去掉排序步骤的变异使测试变红（G-6）。
- 质量门不读内置的 `validation.valid`：把它改成假后报告不变（G-11）；类数为 0 的本体必判不通过（G-9）；兜底名残留、数值字段被判成字符串、标识符重复或不合法、值域指向不存在的类、覆盖率不足各有断言，阈值显式给定并随报告保存。
- 导出的**最终文本**通过两道核对：标识符级（按 `rdf:type` 分组，类、属性、定义域、值域、父类的 IRI 集合与期望逐项相等，空 ⇔ 空）与内容级（重新导入后内容哈希相等）。夹具覆盖三级类层级、待命名术语 `Term_xxxxxxxx`、多值域、非 `"1.0"` 的项目版本、带属性注释与导入声明的快照。
- 两个变异各自成立：基址路径改错而本地名不变 → 标识符级红、内容级不变；删去 `rdfs:label` → 标识符级不变、内容级红（G-12）。
- SHACL 导出钉死 `include_inherited`，解析后的（目标类、路径、类或数据类型）集合与期望逐项相等，多值域不只剩第一个（G-7）。
- 差异只列类与属性真实的新增/删除/修改，不含顺序或时间戳造成的伪差异（FR-041）。
- `pytest tests/workbench/kernel/test_canonical.py tests/workbench/kernel/test_quality.py tests/workbench/kernel/test_diff.py tests/workbench/kernel/test_export_roundtrip.py -q` 通过。

对应需求：FR-012、FR-013、FR-014、FR-030、FR-041、FR-062、NFR-001、NFR-009、C-003。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-05、不变量 I-1 与 I-12，Test Strategy 的「确定性哈希」「空本体、无大模型客户端、质量门不读内置标志」「导出核对」「SHACL 完整性」四行，风险 R-2、R-11、R-15；`contracts/kernel-adapter.md` **全文**（规范形态的七条规则、导出视图的键表、引擎版本参数、`verify_export` 与 `export_shacl` 的签名、G-6、G-7、G-9、G-11、G-12、失败形态、夹具表）；`research.md` 的 R1（C1、C2、C3、C8、C9、C11、C21）、R2（内核签名与本体字典形态）、R11 的 X-1…X-4、X-14、X-15、X-19…X-22，决策 D-T5、D-T6、D-T17、D-T19、D-T29、D-T30，对抗性证据第三轮的「A 导出视图与两道核对」与 R-25、R-26、R-31；`data-model.md` 的 Entity 4、6、7 与文末「值对象：规范形态」；`quickstart.md` 的 M1 第 4 步与命令块。

**已核实的内核缺陷与本包的兜底**：

| 缺陷 | 内核行为（已核实） | 本包的兜底 | 测试 |
|------|--------------------|------------|------|
| R1 C1 / G-11 | `validation.valid` 恒为真，校验器是占位 | 自有断言；不读内置标志 | `test_builtin_flag_ignored` |
| R1 C2 | 层级推断的回退分支把所有类（含它自己）挂到名为 Entity/Thing/Resource 的类下 | 自指父类置空并告警；编辑时直接拒绝（WP13） | `test_canonical.py` |
| R1 C3 | 频次门槛不管数据属性 | 数据属性的频次过滤由适配层做 | `test_canonical.py` |
| R1 C8 / G-6 | 对象属性的定义域/值域顺序跨进程不稳定 | 规范化时排序去重 | `test_canonical.py`（≥16 种子 + 变异） |
| R1 C11 | `compare_versions` 易碎；`diff_ontologies` 对字典处理正确 | 自实现差异并与 `diff_ontologies` 交叉校验 | `test_diff.py` |
| R1 C21 | `owl`、`rdf` 虽被列为支持却抛 `PluginException` | 入口处拒绝非支持格式 | `test_export_roundtrip.py` |
| R11 X-1、X-14、X-15、X-21 / G-12 | 导出器以顶层 `uri` 为锚按 Pascal 规则重铸名字、只读 `subClassOf`、不写属性注释与导入声明 | 导出视图 + 导出后补写 + 两道核对 | `test_export_roundtrip.py` |
| R11 X-3、X-19 / G-7 | SHACL 对多值域只取第一个；`include_inherited` 默认开启 | 钉死选项 + 集合逐项相等 | `test_shacl_set_equality` |
| 空本体 / G-9 | 空本体通过质量门（R3 探针对全部问题报「通过，0 个问题」） | 非空断言为 error 级 | `test_empty_ontology_fails` |

**接上什么**：WP06 交付了 `kernel/__init__.py`（三个异常、`kernel_version()`、`ADAPTER_VERSION`、`NormalizedInput`）、`_gate.py`（**每个内核调用都必须在 `kernel_call()` 内**）、`identify.py`（`mint_iri`、`validate_base_uri`）。`NormalizedInput.identifier_by_kernel_name` 用来把内核输出里的名字映射回适配层的标识（内核把 `Term_1a2b3c4d` 写成 `Term1a2b3c4d` 或 `term1a2b3c4d`）。本包交付的函数由谁消费：WP08 的生成、质量、导出服务；WP13 的草稿编辑（`canonicalize`、`run_quality`、`diff`）；WP15 的提案（`diff`）；WP25 的导入（`canonicalize` 的 `imported` 分支、`verify_export`、`export_shacl`）；WP29 的交付包（`export_owl`）。

硬性约束：

- **开闭原则（C-001）与工程规范（C-006）**：全部是新增文件；不碰 `pyproject.toml`、`uv.lock`、`MANIFEST.in`；不改 `semantica/ontology/` 下任何文件。核心依赖不增加；测试按模块运行；提交信息用 Conventional Commits；过 pre-commit。
- **导入门（I-8）**：`kernel/` 是唯一允许导入 `semantica.*` 内部模块的目录。
- **失败形态只有三类**（WP06 已定义）：本包用 `InputRejected`（不支持的格式、不合规的基址）与 `KernelFailure`（内核调用失败，或输出未通过任一保证——含 G-7、G-12；带内核版本与复现参数）。
- **C-004**：夹具全部虚构；**C-003**：能力矩阵之外的东西不冒充支持——导出器不写的三元组由适配层补写并核对，而不是宣称内核会写。
- **不改期望值去迁就内核**（R-2）。

**本工作包不做什么**：序列化下载的接口与界面（WP08、WP14）；导入现成本体与对账（WP25；本包只做 `canonicalize` 的 `imported` 分支与导出后的轻量往返）；把 `run_quality` 接到项目与快照上（WP08）；草稿编辑（WP13）；受治理的交付包（WP29）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP06（`kernel/` 包骨架、`_gate.py`、`identify.py`、`normalize_in.py` 与 `NormalizedInput`），待它合并回 `feature/ontology-workbench` 后开始：

```bash
spec-kitty agent action implement WP07 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T034 – `canonical.py`：规范形态与内容哈希

- **Purpose**: 一切可比性的地基——快照按它寻址、差异按它计算、导出核对按它判定（I-1）。排序步骤必须是真的起作用，而不是看起来在排序。
- **Steps**:
  1. `canonicalize(raw, meta) -> CanonicalOntology`：按契约的七条规则把内核字典（R2 的形态：顶层 `uri, name, version, classes, properties, imports, metadata`）变成规范形态。
     - 规则 1（排序）：`classes`、`properties` 按 `name`；类内 `properties`、`domain`、对象属性的 `range`、`source_names`、`imports` 排序并去重——排序放在**单独命名的步骤** `sort_and_dedupe()` 里，测试要能替换它。
     - 规则 2（标识符）：`origin` 为 `generated`/`edited` 时 `uri = mint_iri(base_uri, identifier)`（WP06）并覆盖内核给的 `uri`；内核输出里的名字经 `meta` 里「内核名 → 标识」的对照（来自 `NormalizedInput.identifier_by_kernel_name`）映射回适配层标识；`origin` 为 `imported` 时保留原 IRI（本包只做分支与单元测试，完整导入在 WP25）。
     - 规则 3（剔除）：时间戳、`validation`、内核诊断计数不进形态；`entity_count` 与 `source_names` 留在形态里但不进哈希投影。
     - 规则 4（取值类型）：数据属性的 `range` 必须是非空的 `xsd:` 标量（缺前缀的补上；内核给出非 `xsd:` 的东西 → `KernelFailure`，因为导出器会把它重铸成本地类）；对象属性的 `range` 与 `domain` 只保留指向存在类的规范类名。
     - 规则 5（父类）：成环或指向自身 → 置 `null` 并产生告警。签名保持 `-> CanonicalOntology`；告警怎么交给调用方由实现者定，判定标准：告警能进入质量报告，且不改变哈希。
     - 规则 6（标签）：空 `label` 规范化为 `name`（导出器对空标签回退为名字）。
     - 规则 7（派生字段）：类条目的 `properties` 恒等于「定义域包含该类的属性集合」，由 `domain` 重建，不信任内核给的列表。
     - 来源原文：`NormalizedInput.labels` 与 `source_names` 写进 `label` 与 `source_names`（G-3）。
     - 来源依据 `evidence[]`（可选，`[{source_id, locator}]`）：排序去重、**参与哈希**；缺失与空列表在规范化时视为相同（统一成空列表）。M1 的数据驱动生成与导入的条目没有它，字段留给 WP31 的文本驱动生成（data-model.md「值对象」）。
  2. 数据属性的频次过滤（R1 C3）：`apply_data_property_frequency_gate(raw, min_occurrences) -> (raw, skipped)`——出现次数低于门槛的数据属性不进入形态，`skipped` 带字段名与次数，由调用方带进质量报告。
  3. `content_hash(ontology) -> str`：对**哈希投影**做规范 JSON（键排序、无空白、UTF-8）后取 SHA-256。投影 = 规范形态去掉 `source_names`、`entity_count` 等不出现在任何文件里的字段；成员由实现者按规则 3 确定，判定标准：同一份内容经导出再重新导入后的哈希与原形态相等（D-T29），而改一个标签哈希必变。
  4. `tests/workbench/kernel/test_canonical.py`：(a) 直接断言所有列表已排序去重；(b) 子进程扫不少于 16 个 `PYTHONHASHSEED`（它只在解释器启动时生效）与 100 次重复，哈希完全一致；(c) 变异：把 `sort_and_dedupe` 换成恒等函数后种子扫描必须变红；(d) 改一个标签、换一个父类、加一条注释，哈希各必变；只改 `source_names`，哈希不变；`evidence` 缺失与空列表哈希相同，加一条 `evidence` 哈希必变；(e) `Term1a2b3c4d` 与 `term1a2b3c4d` 映射回 `Term_1a2b3c4d`；(f) 自指父类置空并产生告警；(g) 数据属性频次过滤生效且 `skipped` 列出被过滤的字段；(h) `origin = "imported"` 时保留原 IRI。
- **Files**: `semantica/workbench/kernel/canonical.py`、`tests/workbench/kernel/test_canonical.py`。
- **Parallel?**: 否——T035、T036、T037 都依赖它。
- **Notes**: 夹具是一份**手写的、未排序的内核字典**，其中对象属性的定义域/值域顺序故意与规范顺序相反——这样不依赖种子也能直接断言排序结果。SC-002 的「两个独立进程」在服务层（WP08）验证，本包用子进程扫种子。
- **验证**: `pytest tests/workbench/kernel/test_canonical.py -q` 通过（quickstart M1 的命令）；把 `sort_and_dedupe` 换成恒等函数后必须变红（改完撤回）。

### Subtask T035 – `quality.py`：质量门 = 内核质量检查 + 自有断言

- **Purpose**: 内核的质量门对探针里的每个问题都报「通过，0 个问题」，所以质量结论必须来自工作台自己的、显式的确定性断言（FR-014）。
- **Steps**:
  1. `Thresholds`：内核认识的三个键 `min_coverage`、`max_errors`、`max_warnings`（R2）加自有断言的开关。`run_quality(ontology, source: NormalizedInput | None, thresholds) -> QualityOutcome`（`passed`、`checks`、`kernel_report`、`thresholds`）。
  2. 内核部分：在 `kernel_call()` 里调用 `ontology_quality_check(本体字典, thresholds=…)`，把 `.to_dict()` 原样存进 `kernel_report`。
  3. 自有断言，每条 `{code, severity, message, count, details}`：`non_empty`（类数为 0 → error，消息写明「输入未达到频次门槛」）、`no_fallback_names`（出现 `Entity`、`hasProperty` 这类兜底名，且在术语映射或 `NormalizedInput` 里找不到对应原文 → error）、`numeric_not_string`（来源里某字段的非空值全是数值，属性却是 `xsd:string` → error；需要 `source`）、`dropped_values`（`None` 与 `""` 的两类计数，G-4）、`identifiers_valid_unique`（合法、唯一、绝对；G-1）、`range_resolves` 与 `domain_resolves`（值域与定义域指向存在的类）、`parent_self_reference`（规则 5 的告警）、`unnamed_term`（`Term_` 形态的标识 → warning「待命名」）、`rare_fields_skipped`（被频次过滤的字段）、覆盖率（内核报告的覆盖率对比 `min_coverage`）。
  4. `passed` 当且仅当全部 error 级断言通过且内核质量门通过。**不读** `validation.valid` 与 `validator_valid`，后者也不出现在任何对外字段里。
  5. `tests/workbench/kernel/test_quality.py`：`test_empty_ontology_fails`、`test_builtin_flag_ignored`（把输入字典里的 `validation.valid` 与 `validator_valid` 改成假/0，`passed` 与 `checks` 逐项不变）、每条断言一个正例一个反例、阈值被原样保存、`source = None` 时依赖来源的断言标为「未评估」而不是「通过」（C-003）。
- **Files**: `semantica/workbench/kernel/quality.py`、`tests/workbench/kernel/test_quality.py`。
- **Parallel?**: 是（依赖 T034 的 `CanonicalOntology` 定义）。
- **Notes**: 内核那部分只能作为必要条件，不能作为结论。断言的 `code` 是稳定标识——WP11 的产物卡片与回放夹具会按它引用。项目的默认阈值在 WP08 的项目设置里，本包的测试一律显式传入。
- **验证**: `pytest tests/workbench/kernel/test_quality.py -q` 通过；在 `run_quality` 里加一句「`validation.valid` 为真则 `passed = True`」后 `test_builtin_flag_ignored` 必须变红（改完撤回）。

### Subtask T036 – `diff.py`：确定性差异

- **Purpose**: 两个快照之间「到底变了什么」必须可判定，且不随列表顺序或时间戳起伪变化（FR-041）。
- **Steps**:
  1. `diff(base: CanonicalOntology | None, target) -> DiffResult`：`base` 为 `None` 表示首次发布（空本体）。按 `name` 配对类与属性，比较 `label`、`comment`、`parent`、`type`、`domain`、`range`；输出 `added`、`removed`、`changed`（带变化的字段）与 `summary`（各计数）。不比较 `source_names`、`entity_count` 与任何时间戳。
  2. 交叉校验（D-T6）：把两个形态转回内核字典，在 `kernel_call()` 里调用 `VersionManager().diff_ontologies(base, target)`（C11：它对字典处理正确），只比「新增/删除的类名与属性名集合」；两边不一致 → `KernelFailure`（上游行为变了，R-2）。
  3. `tests/workbench/kernel/test_diff.py`：US2 的例子——快照 A 上新增一个类、删除一个属性得到 B，差异恰好是 1 个新增、1 个删除、0 个修改；只打乱列表顺序或改时间戳 → 空差异；`base = None` → 全部是新增；改一个类名会连带引用它的属性一起列为修改；交叉校验一致。
- **Files**: `semantica/workbench/kernel/diff.py`、`tests/workbench/kernel/test_diff.py`。
- **Parallel?**: 是。
- **Notes**: 不用 `compare_versions`（缺 `metadata["structure"]` 时差异静默为空，传字典列表时抛 `TypeError`——C11）。`VersionManager` 与 `NamingConventions` 的构造器都会把全局进度追踪器强制设为启用：调用前记下旧值、调用后还原；是否需要在进程级统一关闭进度条由实现者实测后决定，判定标准是服务端输出里不出现进度条。
- **验证**: `pytest tests/workbench/kernel/test_diff.py -q` 通过；把第 1 步改成「按列表位置配对」后，打乱顺序那条例子必须变红（改完撤回）。

### Subtask T037 – `export.py`（一）：导出视图与导出后补写

- **Purpose**: 内核导出器不按类条目的 `uri` 解析引用：它以顶层 `uri` 为锚、把名字按 Pascal 规则重铸、只读 `subClassOf`。只「钉死版本 1.0」不足以消除悬空与丢失，必须在调用它之前造一份它实际会读的输入。
- **Steps**:
  1. `build_export_view(ontology, version_label) -> ExportView`：严格按契约的键表构造——顶层 `uri` = 规范形态的 `base_uri`、`name` = 规范形态的 `name`（名称只经本体头的标签往返，不设即丢）、`version` = `"1.0"`（非 `"1.0"` 时基址会被追加 `v{版本}/`，引用全部悬空——X-2）；引擎以 `use_speaking_iris=True` 构造；每个类与属性带绝对 `uri`；`domain` 与对象属性的 `range` 换成对应类的绝对 IRI（导出器只对 `http(s)` 开头的值直通）；每个类的 `subClassOf` 由 `parent` 映射为父类的绝对 IRI；数据属性的 `range` 保持 `xsd:` 前缀形式。
  2. `export_owl(view, fmt) -> str`：`fmt` 只接受 `turtle`、`xml`、`pretty-xml`、`json-ld`、`n3`，其余在入口处 `InputRejected`（C21）。流程固定：在 `kernel_call()` 里调用导出器得到 Turtle → 解析成图 → **补写**导出器从不写出的三元组（每个属性的 `rdfs:comment`、`owl:imports`）与版本信息 → 按请求的格式重新序列化 → **最终文本**。最终文本里 `owl:versionInfo` 只有一条，取项目的 `version_label`；它不进内核参数（D-T17）。
  3. 引擎固定以 `version="1.0"` 构造。它**不是**任何保证的依据——聚焦复核的探针表明导出视图完整时引擎版本不影响结果（X-22、R-31）；保留只是为了少一个变量。保证来自导出视图与 T038 的两道核对。
- **Files**: `semantica/workbench/kernel/export.py`。
- **Parallel?**: 否——T038、T039 依赖它。
- **Notes**: 导出器只对 `http(s)` 开头的引用直通（X-15）；`urn:` 等其它方案的 IRI 会被重铸——标识符级核对会变红，这是预期的失败，不要为了通过而放宽核对。数据值域只放行 `xsd:` 与绝对地址，`rdf:langString` 会被铸成 `<base>RdfLangstring`、空串铸成 `<base>Entity`（X-20，挑战者探针、规划者未重读）——所以 T034 的规则 4 要求值域是非空 `xsd:` 标量。
- **验证**: `pytest tests/workbench/kernel/test_export_roundtrip.py -q -k "formats or version"` 通过；把视图里的 `subClassOf` 去掉后，层级夹具的标识符级核对必须变红（改完撤回）。

### Subtask T038 – `export.py`（二）：两道核对与两个变异

- **Purpose**: 无论导出视图多么小心，最终保证来自对**最终文本**的两道核对；每道各有一个只有它能发现的缺陷（I-12、G-12）。
- **Steps**:
  1. 标识符级 `verify_identifiers(text, expected)`：解析最终文本，按 `rdf:type` 分成 `owl:Class`、`owl:ObjectProperty`、`owl:DatatypeProperty` 三组（分开比，否则把数据属性改成对象属性后集合不变）；对每个 IRI 比定义域集合、值域集合、父类集合（`rdfs:subClassOf`）。期望集合**按规范形态独立构造**（`mint_iri(base_uri, identifier)`），不从文件里读；逐项相等，空 ⇔ 空。
  2. 内容级 `verify_content(text, expected)`：以**期望形态**的 `base_uri`、`name`、`version` 为来源重新导入（不从文件里读这三样）→ `canonicalize` → `content_hash` 等于 `content_hash(expected)`。M1 阶段没有导入工作包：这里的「重新导入」是 `export.py` 内部的轻量往返导入，只重建类、属性、层级、标签、注释、导入声明；完整的现成本体导入在 WP25。
  3. `verify_export(text, expected) -> RoundTripReport`：两道都做；任一不满足抛 `KernelFailure`。`export_owl` 返回前必经它。
  4. `tests/workbench/kernel/fixtures/export/`（每个用例一份规范形态 JSON 加元数据，全部虚构）：`hierarchy`（三级类层级）、`unnamed_term`（一个 `Term_1a2b3c4d`，标签是中文）、`multi_range`（对象属性的值域是 {Organization, Company}）、`project_version_2_3_0`（`version_label` 为 `2.3.0`）、`comments_imports`（属性带注释、快照带导入声明）、`hash_base`（基址以 `#` 结尾，必须被拒）。
  5. `tests/workbench/kernel/test_export_roundtrip.py`：每个用例 × 五种格式，最终文本都能被 rdflib 重新解析并通过两道核对；`hierarchy` 里有对应的 `rdfs:subClassOf`；`comments_imports` 里属性注释与 `owl:imports` 都在；`project_version_2_3_0` 的 IRI 不悬空在 `…/v2.3.0/` 下；`hash_base` 抛 `InputRejected`。
  6. 两个变异，各让一道核对变红、另一道不变：(a) 把最终文本里每个 IRI 的基址路径改错而本地名不变 → `verify_identifiers` 抛 `KernelFailure`，而 `verify_content` 单独运行时哈希仍相等；(b) 删去全部 `rdfs:label` → `verify_identifiers` 通过，`verify_content` 抛 `KernelFailure`。
  7. 类型分组不是装饰：加一条用例，把某个数据属性的类型三元组改成 `owl:ObjectProperty`、其余不动，必须被判红。
- **Files**: `semantica/workbench/kernel/export.py`、`tests/workbench/kernel/fixtures/export/**`、`tests/workbench/kernel/test_export_roundtrip.py`。
- **Parallel?**: 否。
- **Notes**: 两道缺一不可的原因：规范形态的哈希基于本地名，一个悬空的 IRI（路径错了、本地名没错）重新导入后哈希相同；反过来只比标识符发现不了被丢掉的标签与注释。变异 (a) 上「内容级不变」必须被明确断言，否则证明不了它看不见悬空。
- **验证**: `pytest tests/workbench/kernel/test_export_roundtrip.py -q` 通过（quickstart M1 的命令）；把第 2 步的内容级核对从 `verify_export` 里去掉后，变异 (b)「删去 `rdfs:label`」那条用例必须变红（改完撤回）。另：把第 1 步里「按 `rdf:type` 分组」去掉后，第 7 步那条用例必须变绿——证明分组不是装饰（改完撤回）。

### Subtask T039 – SHACL 导出：钉死选项、逐项集合相等

- **Purpose**: SHACL 生成走另一条路径，缺陷也不同：多值域只取第一个、`include_inherited` 默认开启；「数量相等」拦不住截断，只认集合相等（R-15）。
- **Steps**:
  1. `export_shacl(view, options) -> ShaclOutput`：返回文本、期望集合、实际集合。
  2. 两条路径不同：OWL 导出器只读 `subClassOf`，SHACL 生成读的是类条目的 `parent` 且按类名精确匹配形状（X-14）。所以不复用 T037 的视图，另造一份输入：类与属性用**规范类名**，`parent` 原样带入。
  3. 钉死 `include_inherited=False`：它是 `SHACLGenerator` 的**构造器参数**，经 `generate(**options)` 传入会被静默丢弃——必须以构造器参数或 `to_shacl` 的关键字参数传入，并从输出反证（子类形状里不出现从父类继承来的属性形状）。
  4. 多值域：对象属性的值域是列表时内核只取第一个（X-3）。适配层把它拆成多个属性条目（或生成 `sh:or`），使每个取值都出现在输出里。
  5. 期望集合 = 对每个（类，以该类为定义域的属性）取（目标类、`sh:path`、类或数据类型），多值域每个取值一条；实际集合从解析后的输出里读，`sh:or` 展开。逐项相等才通过，否则 `KernelFailure`。
  6. `test_export_roundtrip.py::test_shacl_set_equality`（测试名逐字取自契约的保证表）：多值域夹具的集合相等；把 `include_inherited` 改回 `True` 后必须变红；把第 4 步的拆分去掉后必须变红（只剩第一个值域）。
- **Files**: `semantica/workbench/kernel/export.py`、`tests/workbench/kernel/test_export_roundtrip.py`。
- **Parallel?**: 否（依赖 T037 的导出器调用方式）。
- **Notes**: 「10 个属性本就产出 12 个形状」——属性形状数不等于属性数，数量断言不成立（X-4），所以只认集合相等。没有定义域的属性不会挂到任何形状上（内核只记一条日志）——期望集合里也没有它，两边相等；这类属性是否在质量报告里另给告警由实现者核定。
- **验证**: `pytest tests/workbench/kernel/test_export_roundtrip.py -q -k shacl` 通过；把 `include_inherited=False` 改成 `True` 后必须变红（改完撤回）。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/kernel/test_canonical.py tests/workbench/kernel/test_quality.py tests/workbench/kernel/test_diff.py tests/workbench/kernel/test_export_roundtrip.py -q
pytest tests/workbench/kernel/test_canonical.py -q          # quickstart M1：直接断言排序去重，扫不少于 16 个哈希种子
pytest tests/workbench/kernel/test_export_roundtrip.py -q   # quickstart M1：两道核对
PYTHONHASHSEED=3 pytest tests/workbench/kernel -q           # X-7：只有种子 3 让值域顺序翻转
pytest tests/workbench/guard -q                             # 上游零改动（路径白名单）+ 分层导入门
```

夹具与数据：`tests/workbench/kernel/fixtures/export/**` 全部虚构（`https://example.org/…` 基址、虚构的类名与中文标签）；内核字典形态的夹具按 R2 的形态**手写**，不调用内核生成——这样测试只考察适配层。`kernel_call()` 里的真实内核调用（导出器、质量门、SHACL 生成、`diff_ontologies`）在测试里真实执行，不模拟：这些保证本身就是针对内核行为的。种子扫描用子进程，每次只跑一个用例。

既有测试不受影响：`pytest tests/test_fibo_lei_example.py tests/test_epcis_example.py -q`（仓库自带的内核样例：导入、形状生成、校验）与 `pytest tests/test_issue_1513_slim_core.py tests/test_python_support_policy.py -q`（核心依赖仍为 22 个）必须仍然通过。

## Risks & Mitigations

- **上游合并后内核行为变化使金标变红** → 修适配层而不是改期望值（R-2）；评审时先看排序变异与两个导出变异是否真的会红。
- **「钉死引擎版本 1.0」被当成保证** → 它不是；评审时若发现有人删掉核对只留版本钉死，直接打回（R-31）。
- **内容级核对从文件里读基址/名称/版本** → 变异 (a) 就证明不了「内容级看不见悬空」；评审者自己跑两个变异。
- **哈希投影里混进 `source_names`、时间戳或 `origin`** → 往返核对必然失败（D-T29）；用「改标签哈希必变、只改 `source_names` 哈希不变、导出再导入哈希不变」三条钉住。
- **导出器对 `urn:` 等非 `http(s)` IRI 重铸** → 标识符级核对变红是预期行为；导入的现成本体若含这类 IRI，导出失败并说明原因，不放宽核对。
- **内核构造器把进度追踪器强制设为启用** → 调用后还原旧值；服务端输出不得出现进度条。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/kernel/test_canonical.py tests/workbench/kernel/test_quality.py tests/workbench/kernel/test_diff.py tests/workbench/kernel/test_export_roundtrip.py -q` 全绿；`PYTHONHASHSEED=0` 与 `PYTHONHASHSEED=3` 各跑一遍结果相同。
- [ ] 排序变异、两个导出变异、`include_inherited` 变异、内置标志变异各自真的会红。
- [ ] 两道核对针对的是补写之后的**最终文本**；期望集合独立构造；内容级的基址/名称/版本取自期望形态。
- [ ] `pytest tests/workbench/guard -q`、`pytest tests/test_issue_1513_slim_core.py tests/test_python_support_policy.py -q` 通过；允许清单之外的改动数为 0。
- [ ] 提交信息符合 Conventional Commits；夹具与文档没有真实企业名、真实单号。
- [ ] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 评审者自己跑排序变异与两个导出变异，确认各自只让对应的那道核对变红。
2. `verify_content` 的基址、名称、版本是否取自期望形态而不是文件；`verify_export` 是否在 `export_owl` 的每条返回路径上。
3. 标识符级核对是否按 `rdf:type` 分组、期望集合是否独立构造、是否逐项相等而不是计数相等。
4. `include_inherited` 是否以构造器参数钉死；多值域夹具是否每个取值都在集合里。
5. `run_quality` 是否在任何路径上读了 `validation.valid`；空本体是否必判不通过。
6. 哈希投影的成员；`entity_count` 与 `source_names` 是否被排除。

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
