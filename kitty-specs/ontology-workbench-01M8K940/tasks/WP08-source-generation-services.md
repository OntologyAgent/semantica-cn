---
work_package_id: WP08
title: 来源、生成、快照与导出服务及其接口
dependencies:
- WP02
- WP03
- WP06
- WP07
requirement_refs:
- FR-001
- FR-002
- FR-003
- FR-020
- FR-022
- FR-030
- FR-040
- FR-062
- NFR-002
- NFR-004
- C-004
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T040
- T041
- T042
- T043
- T044
- T045
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/services/
create_intent:
- semantica/workbench/kernel/generate.py
- semantica/workbench/services/__init__.py
- semantica/workbench/services/project.py
- semantica/workbench/services/source.py
- semantica/workbench/services/generation.py
- semantica/workbench/services/snapshot.py
- semantica/workbench/services/quality.py
- semantica/workbench/services/export.py
- semantica/workbench/routes/projects.py
- semantica/workbench/routes/sources.py
- semantica/workbench/routes/snapshots.py
- semantica/workbench/routes/quality.py
- semantica/workbench/routes/exports.py
- tests/workbench/services/__init__.py
- tests/workbench/services/conftest.py
- tests/workbench/services/test_project_service.py
- tests/workbench/services/test_source_service.py
- tests/workbench/services/test_generation_service.py
- tests/workbench/services/test_snapshot_service.py
- tests/workbench/services/test_quality_service.py
- tests/workbench/services/test_export_service.py
- tests/workbench/routes/__init__.py
- tests/workbench/routes/conftest.py
- tests/workbench/routes/test_projects.py
- tests/workbench/routes/test_sources.py
- tests/workbench/routes/test_snapshots.py
- tests/workbench/routes/test_quality.py
- tests/workbench/routes/test_exports.py
- tests/workbench/test_security_baseline.py
execution_mode: code_change
owned_files:
- semantica/workbench/kernel/generate.py
- semantica/workbench/services/__init__.py
- semantica/workbench/services/project.py
- semantica/workbench/services/source.py
- semantica/workbench/services/generation.py
- semantica/workbench/services/snapshot.py
- semantica/workbench/services/quality.py
- semantica/workbench/services/export.py
- semantica/workbench/routes/projects.py
- semantica/workbench/routes/sources.py
- semantica/workbench/routes/snapshots.py
- semantica/workbench/routes/quality.py
- semantica/workbench/routes/exports.py
- tests/workbench/fixtures/**
- tests/workbench/services/__init__.py
- tests/workbench/services/conftest.py
- tests/workbench/services/test_project_service.py
- tests/workbench/services/test_source_service.py
- tests/workbench/services/test_generation_service.py
- tests/workbench/services/test_snapshot_service.py
- tests/workbench/services/test_quality_service.py
- tests/workbench/services/test_export_service.py
- tests/workbench/routes/__init__.py
- tests/workbench/routes/conftest.py
- tests/workbench/routes/test_projects.py
- tests/workbench/routes/test_sources.py
- tests/workbench/routes/test_snapshots.py
- tests/workbench/routes/test_quality.py
- tests/workbench/routes/test_exports.py
- tests/workbench/test_security_baseline.py
priority: P1
role: implementer
tags:
- M1
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP08 – 来源、生成、快照与导出服务及其接口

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

本工作包把「一份来源 → 一份可追溯的草稿」的全过程做成可留痕、可复现的服务，并给出 REST 接口：项目与两个指针、来源登记（路径校验、探测、内容指纹、脱敏预览）、数据驱动生成（9 步流水线映射为计划里的步骤）、快照落盘、质量门与差异、序列化下载，外加安全基线测试。纯后端、没有界面（不需要演示）。完成即满足：

- 基础 IRI 填成以 `#` 结尾被拒绝（不以 `http://`/`https://` 开头、不以 `/` 结尾的写法同样被拒）；项目带 `draft_head_snapshot_id` 与 `published_head_version_id` 两个指针；流水线阶段与生命周期各自独立给出。
- 来源路径指向允许根之外、经符号链接逃逸、非常规文件（目录、管道）的都被拒，且**每次打开**都重新校验（登记后把文件换成指向外部的符号链接，下一次使用同样被拒）；后缀与类型不符判为 `invalid`。
- 同一来源与配置重复生成的快照哈希相同——在两个 `PYTHONHASHSEED` 不同的独立进程里各生成一次，不少于 20 组参数；来源文件改动后再运行，结果里能判定「来源已变化」（前后内容指纹不同）。
- 每个快照记录内核版本、适配层版本、参数、来源内容指纹与术语映射版本（NFR-009、G-15）；数据驱动路径不构造大模型客户端（G-10）。
- 5 万条实体的生成端到端 p95 ≤ 60 秒（本机实测，结果记入活动日志）。
- 安全基线成立：密钥不出现在地址、日志、审计正文；非允许的主机头与跨源请求被拒；除模型端点外无出站请求；模型可调用的服务函数都不接受路径参数。
- `pytest tests/workbench/services tests/workbench/routes tests/workbench/test_security_baseline.py -q` 通过。

对应需求：FR-001、FR-002、FR-003、FR-020、FR-022、FR-030、FR-040、FR-062、NFR-002、NFR-004、C-004。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-06、不变量 I-1、I-7、I-9，Technical Context 的「Storage」一段，Test Strategy 的「安全基线」「确定性哈希」两行，风险 R-2、R-11、R-15、R-16 与 R-9；`contracts/kernel-adapter.md` 的「公开函数」（`resolve_source`、`generate_from_data` 及 WP07 交付的函数）、「规范形态」规则 2、3、「失败形态」、G-10、G-15；`contracts/rest-api.md` 的「约定」与「项目、来源、术语、快照与草稿、质量」一节（端点表）；`contracts/openapi.yaml` 里本包的路径与模式——`/projects`、`/projects/{project_id}`、`/archive`、`/sources`、`/sources/upload`、`/sources/{source_id}/probe`、`/snapshots`、`/snapshots/{snapshot_id}/serialization`、`/quality-reports`、`/quality-reports/{report_id}`、`/diffs` 及 `Project`、`ProjectCreate`、`ProjectPatch`、`Source`、`SourceCreate`、`Snapshot`、`QualityReport`、`Diff`（**形态以 openapi.yaml 为准**）；`data-model.md` 的 Entity 1、2、4、6、7 与「事务边界」表的「保存快照」一行；`research.md` 的 R2（引擎构造时即建大模型客户端）、R7（9 步流水线与工作台落点）、R11 的 X-7、X-8、对抗性证据的 F-03、F-12、R-20，D-T7；`quickstart.md` 的 M1 第 1、2、6 步。

**接上什么**：

- WP01：`routes/__init__.py` 自动发现 `routes/*.py` 中暴露 `router` 的模块——本包只新增路由文件，不改 `app.py`；`settings.py`（前缀 `SEMANTICA_WORKBENCH_`）里的来源允许根。
- WP02：`db/connection.py` 的「开始立即事务」助手（所有带守卫的写入在事务内读取守卫——SQLite 默认在第一条写语句才隐式开事务，纯读取之后 `in_transaction` 为假，X-8）；`artifacts.py`（内容寻址工件库：临时文件 + 原子改名，命中时重算校验）；`repositories/{projects,sources,snapshots,quality_reports,diffs,audit_events}.py`。
- WP03：`auth.current_identity` 与角色校验依赖；`domain/display_state.py`（项目生命周期的唯一推导函数）；`domain/pipeline.py`（9 步流水线与外部阶段映射表）。
- WP06：`kernel/__init__.py`（三个异常、`kernel_version()`、`ADAPTER_VERSION`、`TermMap`、`NormalizedInput`）、`_gate.kernel_call()`（**每个内核调用都经它**）、`identify.validate_base_uri` / `mint_iri`、`normalize_in.normalize_entities_relationships`。
- WP07：`canonical.canonicalize` / `content_hash` / `apply_data_property_frequency_gate`、`quality.run_quality` / `Thresholds`、`diff.diff`、`export.*`。
- 本包之后谁接：WP11 把 `services/generation.py` 的步骤定义接到运行引擎并呈现轨迹；WP12 的项目与来源页面、WP14 的类表/属性表/质量/快照页面调用本包的路由；WP13 的草稿编辑调用 `services/snapshot.py` 与 `services/quality.py`；WP15 的提案消费快照与差异；WP19 的工具注册表沿用「只接受标识符、不接受路径」的规矩。

硬性约束：

- **开闭原则（C-001）与工程规范（C-006）**：全部是新增文件；对既有文件只追加一处可选依赖——契约规定上传是 multipart，需要 `python-multipart`（沿用 `explorer` 组的下限），属于**允许清单外的小改动**：`pyproject.toml` 与 `uv.lock`（差异纯新增，理由写进活动日志）。核心依赖不增加；路由模块惰性导入重量级依赖；测试按模块运行；提交信息用 Conventional Commits；过 pre-commit（含大文件检查——5 万条实体的样本不得入库）。
- **事务纪律（I-2、X-8）**：保存快照分两段——事务外写工件；事务内（显式「立即」事务）插入快照行（`project_id + content_hash` 唯一约束去重）、更新 `draft_head`、写质量报告与差异、写审计事件。不得出现「先查后写」。
- **身份**：只认每请求的 `X-API-Key`；本包的写接口都是 L1（可逆写），建模者角色即可；服务端没有代为切换身份的入口；审计带 `assurance: "local"`；已认证身份被拒的请求在业务事务回滚之后以独立事务留痕。
- **路径安全（NFR-004，零容忍）**：来源路径是读任意文件的入口。每次打开按真实路径重新校验（解析符号链接后必须位于允许根之内）、只接受常规文件、后缀与类型相符；上传写侧生成不重复的文件名并限制大小；**模型可调用的任何工具都不接受路径参数**（只接受来源标识符）。
- **大模型**：数据驱动路径显式关闭内核的大模型客户端（内核引擎默认会构造一个）。
- **C-004**：夹具全部虚构；不写真实企业名、真实单号。
- **失败形态**：服务层只把 WP06 的三类异常交给路由层映射（`InputRejected` → 400、`KernelFailure` → 500、`CapabilityUnavailable` → 503）。

**本工作包不做什么**：草稿编辑与术语映射的维护界面（WP13、WP14）；运行引擎与步骤轨迹（WP09、WP11）；提案、审批、发布（WP15）；受治理的导出与交付包（`POST /api/projects/{id}/exports` 与 WP29 的 `/deliveries`，L2，守卫与执行入口在 WP15、编排在 WP29——本包只提供它们调用的导出函数）；导入现成本体、SHACL 校验、能力题（WP25）；文本驱动生成（WP31）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP02、WP03、WP06、WP07，待它们合并回 `feature/ontology-workbench` 后开始：

```bash
spec-kitty agent action implement WP08 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T040 – 项目服务与接口：校验、两个指针、阶段与生命周期分离

- **Purpose**: 项目是全部产物的容器；两个指针是日后「依据是否变化」的唯一判据，生命周期不能另存一份。
- **Steps**:
  1. `services/project.py`：`create_project`、`get_project`、`list_projects(offset, limit)`、`update_project`、`archive_project`。创建时调用 `validate_base_uri`（WP06），不合规抛 `InputRejected`；`version_label` 默认 `"1.0"`，只作展示与交付版本号，**不传给内核引擎的版本参数**；`default_min_occurrences ≥ 1`；`default_thresholds` 的键限定为 `min_coverage`、`max_errors`、`max_warnings` 加自有断言开关（与 WP07 的 `Thresholds` 一致），未知键拒绝。
  2. 两个指针：新建时都为空；`draft_head_snapshot_id` 只由「生成/保存草稿」（本包 T043、WP13）改写，`published_head_version_id` 只由发布（WP15）改写。归档只是置 `archived`（可逆），不删除任何快照、事件与审计记录；归档后不再受理新的生成（400 `PROJECT_ARCHIVED`）；有在途运行时归档返回 409。
  3. 阶段与生命周期分离（FR-004）：`pipeline_stage`（0–9）是存储的方法论进度；`lifecycle`（`draft`/`review`/`approved`/`published`）由 WP03 的 `domain/display_state.py` 推导，**不存储**；外部方法论的阶段映射来自 WP03 的 `domain/pipeline.py`。`GET /api/projects/{id}` 同时给出三者。
  4. `routes/projects.py`（暴露 `router`）：`GET /api/projects`、`POST /api/projects`（201）、`GET /api/projects/{id}`（含两个指针与推导的生命周期；404）、`PATCH /api/projects/{id}`（字段以 openapi 的 `ProjectPatch` 为准：`name`、`description`、`base_uri`、`version`、`default_min_occurrences`、`default_thresholds`——`base_uri` 同样要过 `validate_base_uri`，改基址不改动已落盘的快照，之后的生成与编辑用新基址铸 IRI；`version` 对应项目的 `version_label`）、`POST /api/projects/{id}/archive`（200；409 `RUNS_IN_FLIGHT`）。
  5. `services/__init__.py`：保持惰性（不在顶层聚合导入子模块）；提供 `to_http_error(exc)`，把三类适配层异常转成统一错误形态的 HTTP 异常（`KernelFailure` 的 `details` 带内核版本与复现参数）。它返回的异常类型以 WP01 `app.py` 全局异常处理器实际接受的类型为准——实现前先读 `app.py`。本包与后续工作包的路由都用它。
  6. 测试 `tests/workbench/services/test_project_service.py`、`tests/workbench/routes/test_projects.py`：`https://example.org/demo/` 通过；`https://example.org/demo#`、`https://example.org/demo`、`ftp://example.org/x/` 各被拒且不留下任何行；未知阈值键被拒；两个指针在新建时为空；`lifecycle` 随事实变化而不是被写入；`PATCH` 改成以 `#` 结尾的基址被拒而合法新基址生效且旧快照不变；归档后快照仍在、再发起生成得到 400、恢复后照常；不带密钥 401、换 `Host` 头 403。
  7. 测试基座：`tests/workbench/services/__init__.py` 与 `conftest.py`（临时工作区、连接、三个预置身份）；`tests/workbench/routes/__init__.py` 与 `conftest.py`（带三个预置身份密钥的 TestClient 工厂，密钥的生成方式以 WP03 的 `tests/workbench/test_auth.py` 为准）。WP03 已在 `tests/workbench/routes/` 下放了 `test_identity.py`，但没有包文件与 `conftest.py`——本子任务补上。
- **Files**: `semantica/workbench/services/__init__.py`、`semantica/workbench/services/project.py`、`semantica/workbench/routes/projects.py`、`tests/workbench/services/__init__.py`、`tests/workbench/services/conftest.py`、`tests/workbench/services/test_project_service.py`、`tests/workbench/routes/__init__.py`、`tests/workbench/routes/conftest.py`、`tests/workbench/routes/test_projects.py`。
- **Parallel?**: 否——其余子任务都以项目为容器。
- **Notes**: 写入与对应的审计事件在同一事务（做法同 data-model「事务边界」表），审计写入用 WP02 的 `repositories/audit_events.py`。归档前的「在途运行」检查用 WP09 的 `repositories/runs.py`；WP09 与本包同期，未合入时先在本包内只读查询运行表，合入后改为委托。恢复归档的端点契约没有登记——实现时提供 `POST /api/projects/{id}/archive` 的反向操作并记入活动日志（见 Risks）。
- **验证**: `pytest tests/workbench/services/test_project_service.py tests/workbench/routes/test_projects.py -q` 通过；把 `validate_base_uri` 调用去掉后，`#` 结尾那条用例必须变红（改完撤回）。

### Subtask T041 – 来源服务与接口：路径校验、探测、内容指纹、脱敏预览、上传写侧

- **Purpose**: 来源是读任意文件的入口，也是可复现性的根：每次运行记录内容指纹，快照绑定它们（F-03、I-9）。
- **Steps**:
  1. `services/source.py`：实现契约的 `resolve_source(source: SourceSpec, roots: dict[str, Path]) -> ResolvedSource`——计划的结构里 `kernel/` 没有对应文件，而路径校验与探测不需要任何内核模块，所以它落在这里（纯 `pathlib` 与标准库）。`SourceSpec`（`kind`、`allowed_root`、`location`、`declared_format`）与 `ResolvedSource`（真实路径、字节数、内容指纹 SHA-256、探测结果、脱敏预览）也定义在本文件。**每次打开**都：解析真实路径（符号链接解析后）并校验在允许根之下、是常规文件、不超过大小上限；`location` 不得含 `..` 段、不得是绝对路径。
  2. 允许根只有两个：仓库根（`repo`，只读引用既有资产）与 `<工作区根>/sources/`（`uploads`）；工作区根的其余部分（`workspace.db`、`artifacts/`、策略文件）不可被引用。两个根由 `settings.py` 给出（取值顺序：环境变量 > `workspace.yaml` > 内置默认——plan.md「工作区布局与配置」），本包不另造配置。
  3. `kind` 与后缀的允许表是数据（模块级常量）：本体文件 `.ttl`、`.owl`、`.rdf`、`.jsonld`、`.n3`、`.nt`（与内核导入器的扩展名映射一致——R2）；数据集、实体—关系、图谱导出字典为 `.json`、`.jsonl`；文本为 `.txt`、`.md`；`blank` 不带文件。不符 → `status = "invalid"` 并写明原因。表的内容若需调整，改常量并写活动日志。
  4. `probe_source(spec) -> ResolvedSource`：记录数、编码、字节数、内容指纹；预览经 `redact_preview(text, max_rows)`——键名命中密钥类字段名（如 `api_key`、`token`、`password`、`secret`）的值与形似密钥的值都替换为 `***`，行数有上限。密钥类字段名的清单由实现者定，判定标准见 T045 的安全基线。`status`：`available` / `missing` / `invalid`。
  5. 上传写侧（契约规定 multipart）：服务端生成落盘文件名（ULID + 经清洗的扩展名），**不采用客户端提供的文件名**；分块读取上传流、边读边写，超过大小上限立即中止并返回 413 并删除半截文件；上限由设置给出，默认值由实现者实测后决定，写进活动日志。multipart 解析需要 `python-multipart`：追加进 `workbench` 组（见 Context），`uv lock`，`uv pip install -e ".[workbench]"`。
  6. 「来源已变化」：`detect_changes(project_id, source_ids)`——每次运行前重新 `resolve_source`，当前指纹与来源行上最近一次记录的 `content_hash` 不同即为变化；返回 `{source_id, previous_hash, current_hash}`；运行结束后把来源行更新为当前指纹。`status = "missing"` 的来源：项目可以存在，但以它为输入的运行在启动前被拒绝（400 `SOURCE_MISSING`）。
  7. `routes/sources.py`：`GET /api/projects/{project_id}/sources`（含内容指纹与探测结果）、`POST /api/projects/{project_id}/sources`（登记后立即探测，201；路径不合法 400）、`POST /api/projects/{project_id}/sources/{source_id}/probe`（重新探测；200 返回探测结果与 `changed_since_last_run`——当前指纹与上次记录的不同；来源已不可用（路径越界、非常规文件或已丢失）→ **410**）、`POST /api/projects/{project_id}/sources/upload`（201，返回已登记的来源；超限 413）。
  8. 测试 `tests/workbench/services/test_source_service.py`、`tests/workbench/routes/test_sources.py`：`location` 为 `../../etc/passwd`、`/etc/passwd`、指向工作区数据库文件的相对路径 → 400；`<工作区根>/sources/` 下的符号链接指向外部 → `invalid`；目录与管道（`os.mkfifo`）→ 拒绝；后缀与类型不符 → `invalid`；文件不存在 → `missing`；仓库内 `examples/epcis/events.json`（README 写明不含真实企业数据）可登记且探测出记录数与指纹；改一个字节后指纹不同；预览里 `api_key` 字段的值是 `***`；上传时客户端文件名被忽略、超限 413 且不留半截文件；重新探测在文件改动后返回 `changed_since_last_run = true`，在文件被换成符号链接或删除后返回 410。G-15（每次运行记录全部来源的内容指纹，快照绑定它们）放在 `test_source_service.py`——契约的保证表写的是 `test_source_fingerprint.py`，归属文件里没有这个名字。
- **Files**: `semantica/workbench/services/source.py`、`semantica/workbench/routes/sources.py`、`tests/workbench/services/test_source_service.py`、`tests/workbench/routes/test_sources.py`。允许清单外的小改动：`pyproject.toml`、`uv.lock`（`workbench` 组追加 `python-multipart`，理由见第 5 步与 Context）。
- **Parallel?**: 是（与 T040、T042 的内核部分并行；T043–T045 依赖它）。
- **Notes**: **本包先立规矩**：除 `services/source.py` 与 `routes/sources.py` 外，`services/` 与 `routes/` 里的公开函数不得有名为 `path`、`file_path`、`location`、`filename` 的参数（T045 用 AST 检查钉住）。来源只被引用，不被搬迁或改写。探测只看字节、编码与结构概要，不解析本体文件（导入是 WP25）。WP25 的 `kernel/ingest.py` 以类型标注的方式引用 `ResolvedSource`，不在 `kernel/` 顶层导入 `services.*`。
- **验证**: `pytest tests/workbench/services/test_source_service.py tests/workbench/routes/test_sources.py -q` 通过；登记一个合法文件后把它换成指向 `/etc/passwd` 的符号链接再探测，必须得到 `invalid` 而不是成功——把 `resolve()` 换成不解析符号链接的写法后这条用例必须变红（改完撤回）。

### Subtask T042 – `kernel/generate.py` 与 `services/generation.py`：数据驱动生成与 9 步映射

- **Purpose**: 把内核的确定性生成包成一条可复现的用例，并诚实地写出 9 步流水线里哪几步真的做了、哪几步标「部分」或跳过（C-003）。
- **Steps**:
  1. `kernel/generate.py`：`generate_from_data(normalized: NormalizedInput, options: GenerateOptions) -> KernelResult`。在 `kernel_call()` 里以 `version="1.0"`、`use_speaking_iris=True`、`provider=None` 构造 `OntologyEngine`（内核默认 `provider="openai"`，构造时即尝试建立大模型客户端并告警——R2；传 `None` 则不建——D-T7），`validate=False`，`min_occurrences` 取自选项（小样本可为 1），调用 `from_data`；随后 `apply_data_property_frequency_gate` → `canonicalize`（「内核名 → 标识」的对照取自 `NormalizedInput.identifier_by_kernel_name`）→ 在结果上再断言一次 G-1、G-2、G-3（不存在两个类或属性共用一个 IRI；没有兜底名属性；原文在 `label` 或 `source_names` 里），不满足抛 `KernelFailure`。`KernelResult` 带 `ontology`、`skipped_fields`、`dropped_values`、内核版本与 `ADAPTER_VERSION`。图谱导出的字典（FR-022）与数据集走同一条路：来源 `kind` 为 `graph`、`entities_relationships`、`dataset` 时都交给 `normalize_entities_relationships`。
  2. `services/generation.py`：同步的「生成用例」`run_generation(project_id, *, source_ids, options, actor) -> GenerationResult`——它是 CPU 与内核密集的，**必须在工作线程里调用**（路由层用 Starlette 的 `run_in_threadpool`，大来源不得阻塞事件循环）；返回快照、质量报告、每一步的结果、`source_changes`、`skipped_fields`。
  3. 9 步映射：`GENERATION_STEPS` 是一张步骤定义表，每一步带 `seq`、`title`（序号与标题取自 WP03 的 `domain/pipeline.py`）、`tool`（动作名，供 WP19 的工具注册表与 WP11 的 `tool.called` 事件引用）、`reentrant`（可否重做）与 `safe_point`（之后能否停下）——恢复表要用；WP11 用它拼出 `Plan.source = scripted` 的计划。数据驱动路径在 M1 的实际执行情况：第 1 步「多源萃取」= 解析与探测来源、记录内容指纹；第 2 步「语义标准化」= 跳过并标「部分：数据驱动来源跳过，文本来源在 M4 接入」；第 3 步「术语归一」= 归一化与术语映射（含待命名）；第 4 步「冲突去重」= 同名冲突消歧，标「部分：只做同类冲突，来源间冲突不在范围」；第 5 步「本体建模」= `generate_from_data` 与自有断言；第 6 步「规则推理与审计」= 跳过并标「手工/部分：M4 的双模型审计；规则推理不在范围」；第 7 步「建图与校验」= 导出两道核对（证明快照可被序列化），实例建图标「部分」；第 8 步「场景测试」= 跳过并标「部分：能力题核对在 M3」；第 9 步「资产入库」= 快照落盘、推进当前草稿指针、写质量报告（发布与交付包不在此）。每步结果的状态取 `completed` / `partial` / `skipped`；`partial` 必须附说明（data-model：部分完成必须交代被跳过或失败的数量）；结论里的数字来自同一步的结构化结果。
  4. 可重入与安全点：第 1–8 步是纯计算，可重入，每步之后都是安全点；第 9 步写快照——重做不会产生第二份快照（`project_id + content_hash` 唯一约束），因此也可重入。实现时逐项核定并在表里写明。
  5. 术语映射的读写：`run_generation` 开头读项目的术语映射（人工条目优先），结束时把 `NormalizedInput.auto_terms` 里还没有的条目写回（`origin = "auto"`；**不得覆盖 `origin = "human"` 的条目**）。`repositories/terms.py` 由 WP13 交付（它依赖本包）；本包先在 `services/generation.py` 里用模块级函数 `load_term_map`、`record_auto_terms`、`term_map_hash`（条目按 `(kind, source_name)` 排序后做规范 JSON 再取 SHA-256）直连 WP02 在 `001_init.sql` 建好的术语映射表——WP13 交付仓储后把实现搬过去，本包这三个函数改为委托。
  6. `POST /api/projects/{project_id}/generations`（放在 `routes/snapshots.py`，因为它产生快照；openapi 草案没有登记，见 Risks）：请求 `{source_ids, min_occurrences?, thresholds?}` → 在工作线程里 `run_generation` → 201 `{snapshot, quality_report, steps, source_changes, skipped_fields, dropped_values}`。来源不属于本项目 → 404；`missing` → 400；超过交互式上限（5 万实体）→ 400 并说明「超过交互式运行上限」，而不是让请求挂死。
  7. G-10 的测试放在 `tests/workbench/services/test_generation_service.py`（契约的保证表写的是 `test_generate.py::test_no_llm_client`，归属文件里没有这个名字）：把 `semantica.semantic_extract.providers.create_provider` 换成一调用就记数的假函数，生成全程调用次数为 0；`caplog` 里没有构造大模型客户端的告警。
- **Files**: `semantica/workbench/kernel/generate.py`、`semantica/workbench/services/generation.py`、`semantica/workbench/routes/snapshots.py`（本子任务只加生成端点）、`tests/workbench/services/test_generation_service.py`。
- **Parallel?**: 内核部分可与 T040、T041 并行；步骤定义与端点依赖两者。
- **Notes**: 空本体：来源没有任何可用类型时生成结果类数为 0——快照仍然保存（作为草稿），质量报告必判不通过并写明「输入未达到频次门槛」。内核的多数构造器会把全局进度追踪器强制设为启用；服务进程里是否需要像仓库样例那样设置 `SEMANTICA_DISABLE_PROGRESS=1`，由实现者实测后决定，判定标准是服务端输出与接口响应里不出现进度条。
- **验证**: `pytest tests/workbench/services/test_generation_service.py -q` 通过；把 `provider=None` 从引擎构造里去掉后 `test_no_llm_client` 必须变红（改完撤回）。

### Subtask T043 – 快照落盘与项目指针：可复现、跨进程一致

- **Purpose**: 快照不可变、按内容寻址；「同一来源与配置 → 同一哈希」必须在两个独立进程里成立，否则提案与审批所依赖的「依据」不可判定。
- **Steps**:
  1. `services/snapshot.py`：`save_snapshot(project_id, ontology, *, origin, params, source_fingerprints, term_map_hash, parent_snapshot_id=None, source_artifact_hash=None, created_by_run_id=None, actor, extra_writes=None) -> Snapshot`。两段式，两个步骤都能单独调用：`write_snapshot_artifact(ontology) -> content_hash` 在事务外把规范形态的规范 JSON 写进工件库（`content_hash` 即键；命中时重算校验，不一致视为损坏并报错）；`commit_snapshot(conn, …)` 在调用方已开启的显式「立即」事务里插入快照行——同一项目同一 `content_hash` 只有一行，重复保存返回既有行——把 `draft_head` 推进到它、写审计事件，并在**同一事务**里执行可选的 `extra_writes(conn)`（本包的质量报告行、WP13 的报告/差异/术语条目、WP25 的对账行都经它进入同一事务）。`save_snapshot` = 自己开启事务并依次调用两者。
  2. 快照行逐字段记录可复现信息（NFR-009）：`content_hash`、`origin`（本包产生 `generated`）、`kernel_version`、`adapter_version`、`params`（`source_ids`、`min_occurrences`、`thresholds`——不参与哈希）、`source_fingerprints`（`[{source_id, content_hash}]`，非空；没有任何来源的空白项目是唯一例外）、`term_map_hash`、`parent_snapshot_id`、`created_by_run_id`（接到运行引擎之前为空）。`entity_count` 等旁路计数不进哈希，随 `params` 的旁路信息保存。
  3. `run_generation` 的收尾调用 `save_snapshot`（`origin = "generated"`，`parent_snapshot_id` = 本次之前的当前草稿），再生成质量报告（T044）；快照行、指针、报告行、审计在同一个立即事务里提交。两次运行内容相同 → 返回同一快照、指针不动、不多出快照行。
  4. `routes/snapshots.py`：`GET /api/projects/{project_id}/snapshots`（时间线）、`POST /api/projects/{project_id}/snapshots`（把当前草稿保存为快照；生成的结果已经直接落成快照，所以它在内容已存在时返回既有快照——幂等；项目还没有草稿时 400 `NO_DRAFT`）、T042 的生成端点。
  5. 测试 `tests/workbench/services/test_snapshot_service.py`、`tests/workbench/routes/test_snapshots.py`：(a) 同一来源与配置连续生成两次 → 同一 `content_hash`，快照表只多一行；(b) **两个独立进程**：以 `PYTHONHASHSEED=0` 与 `PYTHONHASHSEED=3` 各起一个子进程（各自独立的临时工作区）对同一份样本跑生成并输出 `content_hash`，两者相同——参数化不少于 20 组（样本 × `min_occurrences` × 基址 × 是否带人工术语条目，SC-002）；(c) 快照行的 `kernel_version`、`adapter_version`、`params`、`source_fingerprints`、`term_map_hash` 齐全且与生成时的入参一致；(d) 改来源文件中的一个值再生成 → 新快照、新哈希，`source_changes` 里有这个来源，旧快照原样保留；(e) 子进程在写入工件的注入点被 `SIGKILL`：重启后被引用的工件全部存在且重算一致、没有半截工件、没有指向不存在工件的指针（复用 WP01 `conftest.py` 的子进程重启辅助）；(f) 两个并发请求保存同一内容 → 只有一行。
- **Files**: `semantica/workbench/services/snapshot.py`、`semantica/workbench/routes/snapshots.py`、`tests/workbench/services/test_snapshot_service.py`、`tests/workbench/routes/test_snapshots.py`。
- **Parallel?**: 依赖 T041、T042。
- **Notes**: 快照不可变：仓储没有更新路径（WP02）；本包不得绕过仓储直接改快照行。`draft_head` 只在这里与 WP13 的编辑服务里改写；`published_head` 不归本包。
- **验证**: `pytest tests/workbench/services/test_snapshot_service.py tests/workbench/routes/test_snapshots.py -q` 通过；把 `run_generation` 调用 `save_snapshot` 时的 `source_fingerprints` 传成空列表后，(c) 与 (d) 必须变红（改完撤回）。

### Subtask T044 – 质量门与差异的服务和接口

- **Purpose**: 对任一快照都能重跑质量门并把报告绑定快照哈希（FR-030）；任意两个快照之间能看到确定性差异（FR-041）。
- **Steps**:
  1. `services/quality.py`：`create_quality_report(project_id, snapshot_id, thresholds=None, source_ids=None, actor) -> QualityReport`——加载快照的规范形态，在 `kernel_call()` 里调用 `run_quality`（WP07）；阈值缺省取项目的 `default_thresholds`，显式传来的必须保存进报告；报告行绑定快照（`snapshot_id`），报告体里写入 `snapshot_hash`；`kernel_report` 原样保存，其中 `validator_valid` 不出现在任何对外字段里。`source_ids` 的作用：带上来且各来源的当前指纹与快照记录的 `source_fingerprints` 一致时，重新归一化取回 `NormalizedInput`，值级断言（空值计数、数值被判成字符串）可复现；指纹不一致 → 400 `SOURCE_CHANGED`；不带 `source_ids` 时以 `source = None` 运行，依赖来源的断言标为「未评估」而不是「通过」（C-003）。
  2. `services/quality.py`：`create_diff(project_id, base_snapshot_id | None, target_snapshot_id) -> Diff`——调用 `diff.diff`（WP07）；`base` 省略表示首次发布；差异的 `summary` 与 `detail` 经 WP02 的 `repositories/diffs.py` 保存。
  3. `routes/quality.py`：`POST /api/projects/{project_id}/quality-reports`（201）、`GET /api/projects/{project_id}/quality-reports`、`GET /api/projects/{project_id}/quality-reports/{report_id}`（断言明细、所用阈值、绑定的快照哈希；200 / 404）、`POST /api/projects/{project_id}/diffs`（201）与 `GET /api/projects/{project_id}/diffs`（差异列表）。
  4. 报告全文作为工件写入工件库（行里放 `checks` 与 `kernel_report`），供 WP11 的产物卡片按哈希取预览。本包写入的工件类型名（`kind`）固定为 `canonical_ontology`、`quality_report`、`diff`——WP11 的 `GET /api/artifacts/{hash}` 按它决定列。
  5. 测试 `tests/workbench/services/test_quality_service.py`、`tests/workbench/routes/test_quality.py`：同一快照同一阈值两次生成的报告除编号与时间外逐字节相同；改阈值后新报告保存的是新阈值；空本体的报告 `passed = false`；非本项目快照 404；差异：在快照 A 上加一个类、删一个属性得到 B，差异恰好是 1 个新增、1 个删除、0 个修改；`base` 省略时全部是新增；带 `source_ids` 而指纹已变 → 400。
- **Files**: `semantica/workbench/services/quality.py`、`semantica/workbench/routes/quality.py`、`tests/workbench/services/test_quality_service.py`、`tests/workbench/routes/test_quality.py`。
- **Parallel?**: 是（依赖 T043 的快照读取）。
- **Notes**: 生成本身已经产出一份质量报告；本子任务提供的是「事后对任一快照重跑质量门」。WP13 的编辑、WP25 的导入、WP26 的审计报告都调用 `create_quality_report`——签名保持稳定。
- **验证**: `pytest tests/workbench/services/test_quality_service.py tests/workbench/routes/test_quality.py -q` 通过；把阈值保存那一步改成「保存默认值」后，「改阈值后报告里是新阈值」那条用例必须变红（改完撤回）。

### Subtask T045 – 序列化下载、安全基线与性能

- **Purpose**: 让本体「能被别人拿走」，并证明本包立下的每一条安全规矩都是会失败的检查。
- **Steps**:
  1. `services/export.py`：`serialize_snapshot(project_id, snapshot_id, fmt) -> SerializationResult`（文本、格式、`snapshot_hash`）。`fmt` 的取值与 openapi 的枚举一致：`turtle`、`xml`、`pretty-xml`、`json-ld`、`n3`、`shacl-turtle`。OWL 走 `build_export_view` → `export_owl`（内部已做两道核对）→ `verify_export`；`shacl-turtle` 走 `export_shacl`（集合相等才通过）；`version_label` 取项目的。序列化是 L0：不落交付目录、不产生提案。另提供 `write_export_artifacts(project_id, snapshot_id, formats) -> list[ExportFile]`：把若干格式的文本各写入工件库并返回 `{artifact_hash, sha256, bytes, format, kind}`——WP15 的发布与 WP29 的交付编排调用它，不直接调用内核。
  2. `routes/exports.py`：`GET /api/snapshots/{snapshot_id}/serialization?format=…`——`text/plain; charset=utf-8`，响应头 `X-Snapshot-Hash` 与 `Content-Disposition: attachment`（文件名由项目名与哈希前 8 位组成，不含用户输入的路径片段）；格式不在枚举内 → 422；核对失败 → 500。
  3. 测试 `tests/workbench/services/test_export_service.py`、`tests/workbench/routes/test_exports.py`：六种格式的文本都能被 rdflib 重新解析（`shacl-turtle` 解析为形状图）；响应头带来源快照哈希且等于快照行的 `content_hash`；同一快照两次下载逐字节相同；不存在或非本项目的快照 404；没有前端产物时接口照常（仅接口模式不影响 `/api/*`）。
  4. `tests/workbench/test_security_baseline.py`（每一项都是会失败的检查，对应 Test Strategy 的「安全基线」一行）：路径穿越、符号链接逃逸、非常规文件——从接口层再走一遍；密钥只走请求头——对全部新增路由发请求后，断言密钥明文不出现在任何路由的路径模板、`caplog`、审计表的 `detail` 里；非允许的 `Host` 头 403、跨源 `Origin` 被拒、不带密钥 401；**无出站请求**——把 `socket.socket.connect` 与 `socket.create_connection` 换成一调用就记数的假函数，走完「建项目 → 登记来源 → 生成 → 质量门 → 差异 → 下载」，记数为 0；**工具不接受路径**——用 `ast` 遍历 `semantica/workbench/services/*.py` 与 `semantica/workbench/routes/*.py` 的公开函数定义，除 `services/source.py` 与 `routes/sources.py` 外不得有名为 `path`、`file_path`、`location`、`filename` 的参数。
  5. 性能：5 万条实体的样本**不入库**，由测试在临时目录确定性生成（若干类型 × 若干字段，中英文混合）；对 `run_generation` 端到端计时。用例打 `perf` 标记并默认跳过（未设置 `SEMANTICA_WORKBENCH_PERF=1` 时 `skip`——不新增 pytest 标记登记，那要改 `pyproject.toml`）。样本数由实现者实测后决定（不少于 20 次才能算出有意义的 p95）；把 p95、机器配置、内核版本与适配层版本记入活动日志。超过 60 秒不得调大门槛：如实记录，并写明瓶颈在归一化、内核还是落盘，作为风险上报。
  6. 夹具 `tests/workbench/fixtures/`（虚构；供测试、演示与回放共用）：`sample_entities.json`——含中文名的关系类型与字段、一个 `None`、一个空字符串（quickstart M1 第 2 步登记的那份小样本）；`sample_graph_dict.json`——图谱导出的字典（FR-022）；`make_large_sample(n)`——大样本生成函数。与 WP06 的 `tests/workbench/kernel/fixtures/input/` 取材一致，不另造互相矛盾的样本。
  7. 大导出走后台（规格边界情况「大本体」与 FR-062）：快照的三元组数超过配置阈值（`workspace.yaml` 的 `export_sync_max_triples`，默认 200000，待校准）时，序列化接口不同步生成，而是创建一次运行（`kind = "export"`；步骤为「导出 → 两道核对 → 落工件」，都可重入）并返回 `202 {run_id}`；完成后在任务台「今天跑完的」里可见，并产出 `ExportResult` 卡片（WP11）。阈值取自配置，不写死在代码里；测试用把阈值调成 0 的临时工作区验证「返回 202 且运行完成后工件齐全」。
- **Files**: `semantica/workbench/services/export.py`、`semantica/workbench/routes/exports.py`、`tests/workbench/services/test_export_service.py`、`tests/workbench/routes/test_exports.py`、`tests/workbench/test_security_baseline.py`、`tests/workbench/fixtures/**`。
- **Parallel?**: 是（依赖 T043）。
- **Notes**: 性能测试在本机 `.venv` 里跑；若内核在 5 万条上退化到分钟级，那是上游的瓶颈——如实记录，不在本包优化内核。
- **验证**: `pytest tests/workbench/services/test_export_service.py tests/workbench/routes/test_exports.py tests/workbench/test_security_baseline.py -q` 通过；在 `services/export.py` 里临时加一句 `urllib.request.urlopen("http://127.0.0.1:9/")` 后，「无出站请求」必须变红（改完撤回）；`SEMANTICA_WORKBENCH_PERF=1 pytest tests/workbench/services/test_generation_service.py -q -k perf` 的输出记入活动日志。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/services tests/workbench/routes tests/workbench/test_security_baseline.py -q
pytest tests/workbench/kernel -q                                   # 适配层保证（WP06、WP07）仍然成立
SEMANTICA_WORKBENCH_PERF=1 pytest tests/workbench/services/test_generation_service.py -q -k perf   # 5 万实体 p95
pytest tests/workbench/guard -q                                    # 上游零改动 + 分层导入门
uv lock --check                                                    # 只追加了 python-multipart
semantica-workbench --port 8765 --no-browser &                     # 手动冒烟：curl -s localhost:8765/api/health
```

夹具与数据：`tests/workbench/fixtures/` 全部虚构；仓库内 `examples/epcis/events.json`（README 写明不含真实企业数据）作为「仓库根下的只读来源」用例。服务与路由测试用临时工作区（`tmp_path` 下的工作区根 + 隔离的环境变量，WP01 的 `tests/workbench/conftest.py`）。内核调用真实执行，不模拟；数据驱动路径不存在大模型客户端（G-10）。性能用例默认跳过，只在显式要求时运行。

既有测试不受影响：`pytest tests/test_python_support_policy.py tests/test_issue_1513_slim_core.py -q`（Python 版本策略、核心依赖仍为 22 个）。

## Risks & Mitigations

- **术语映射仓储的次序：WP13 依赖本包，而生成就要读写术语映射表** → 本包先用三个模块级函数直连，WP13 交付仓储后改为委托；评审时确认 WP13 的提示文件里有这一步。
- **契约在拆分阶段已对齐**（rest-api 草案 5 / openapi 0.5）：`ProjectPatch` 的版本字段是 `version_label`（并可改 `base_uri`）；序列化格式有六种（M1 只验收 `turtle` 与 `shacl-turtle`）；归档、恢复归档、上传、重新探测端点都已登记。同步生成端点 `POST /generations` 仍是契约之外的过渡端点，记入活动日志；实现时若仍有出入，以 openapi.yaml 为准并报告，不改契约文件。接运行引擎后，生成由 `POST /api/projects/{id}/runs`（`kind = "generate"`）驱动，同步端点与步骤定义保留。`POST /api/projects/{id}/exports`（受治理的交付导出）不在本包：它的守卫依赖提案，留给 WP15/WP29。
- **来源文件在两次运行之间被改动** → 每次运行重算内容指纹并判定「来源已变化」；快照绑定指纹，旧快照可复现，新指纹产生新快照。
- **大来源阻塞事件循环** → 工作线程 + 适配层单锁；超过交互上限直接拒绝；若实测单锁使并发请求排队过久，如实记录并上报（Q-05：更大规模是否需要独立进程留待 M2 末复测）。
- **5 万实体 p95 超过 60 秒** → 不调门槛；记录瓶颈所在并作为风险上报（内核自身的性能不在本包范围）。
- **上游合并后内核行为变化使哈希或金标漂移** → 修适配层而不是改期望值（R-2）；跨进程一致性用例是第一道信号。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/services tests/workbench/routes tests/workbench/test_security_baseline.py -q` 全绿；`pytest tests/workbench/kernel -q`、`pytest tests/workbench/guard -q` 仍然通过。
- [ ] 基础 IRI 以 `#` 结尾被拒；来源路径的三类逃逸在每次打开时都被拒；跨进程一致性不少于 20 组全部相同；「来源已变化」可判定。
- [ ] 快照行带齐内核版本、适配层版本、参数、来源指纹与术语映射哈希；数据驱动路径不构造大模型客户端。
- [ ] 5 万实体 p95 的实测结果（或「未达标 + 瓶颈说明」）已记入活动日志。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；允许清单之外的改动只有 `pyproject.toml` 与 `uv.lock`（追加 `python-multipart`），`uv lock --check` 通过。
- [ ] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 安全基线逐条真的会红：评审者自己把 `resolve()` 改成不解析符号链接、在服务里加一句出站请求，确认测试变红。
2. 路径校验是否在**每次打开**时执行，而不只在登记时；AST 检查覆盖了哪些文件。
3. 快照保存是否两段式、是否在「立即」事务内更新指针；有没有「先查后写」。
4. 生成是否显式关闭大模型客户端；`steps` 里跳过与部分完成的步骤是否写明原因（C-003）。
5. `source_fingerprints` 与 `term_map_hash` 是否齐全；跨进程一致性用例是否真的起了两个 `PYTHONHASHSEED` 不同的子进程。
6. `git diff --stat` 里允许清单外只有 `pyproject.toml` 与 `uv.lock` 的一处可选依赖追加；`uv lock --check` 与核心依赖数守卫通过。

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
