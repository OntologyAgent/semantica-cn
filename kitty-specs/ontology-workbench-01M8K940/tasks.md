# Work Packages: Semantica-cn 本体建模工作台（ChatUI + A2UI）

**Inputs**: Design documents from `/kitty-specs/ontology-workbench-01M8K940/`
**Prerequisites**: plan.md (required), spec.md (user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: 测试工作只按各工作包的 Test Strategy 落实（仓库规范：测试按模块运行，不要全量 `pytest`）。每条「验证」都是一条在缺陷出现时会变红的检查。

**Organization**: 细粒度子任务（`Txxx`）归入工作包（`WPxx`），共 33 个工作包、186 个子任务，按里程碑 M0–M4 分五个阶段。每个工作包可独立交付与测试。

**Prompt Files**: 每个工作包对应 `/tasks/` 下的一个提示文件（由 `/spec-kitty.tasks` 生成）。本文件是高层检查清单；实现细节在提示文件里。

**演示（硬性要求）**: 19 个有界面可见的工作包（WP04、WP05、WP11、WP12、WP14、WP18、WP20、WP21、WP22、WP23、WP24、WP26、WP27、WP28、WP29、WP30、WP31、WP32、WP33）在开发完成后都必须在真实构建产物加真实应用上向用户演示，按提示文件里的「演示清单」逐项操作，证据与用户结论留档在 `kitty-specs/ontology-workbench-01M8K940/demos/<工作包编号>/`；**没有演示留档的工作包不得标记完成**（FR-124、C-010、SC-014）。纯后端工作包以自动化测试与接口走查代替。

## Subtask Format: `[Txxx] [P?] Description`

- **[P]** indicates the subtask can proceed in parallel (different files/components).
- Include precise file paths or modules.
- Subtasks are **reference rows**, not checkboxes: record completion with `spec-kitty agent tasks mark-status <Txxx> --status done`. The reduced event-log snapshot is the sole subtask-completion authority — there is no `- [ ]` box to tick.

## Path Conventions

- 后端：`semantica/workbench/`（新子包；`kernel/` 是唯一允许导入 Semantica 内部模块的目录）
- 前端：`workbench/`（新目录，与 `explorer/` 平级；构建产物进包内 `semantica/workbench/static/`）
- 后端测试：`tests/workbench/`（镜像包结构）；前端测试：`workbench/tests/`、`workbench/e2e/`
- 对既有文件：只允许 `pyproject.toml`、`uv.lock`、`MANIFEST.in` 三处（C-001）

## 里程碑总览

| 阶段 | 里程碑 | 工作包 | 有界面（需演示） |
|------|--------|--------|------------------|
| Phase 0 | M0 地基 | WP01, WP02, WP03, WP04, WP05 | WP04, WP05 |
| Phase 1 | M1 内核适配与数据驱动闭环 | WP06, WP07, WP08, WP09, WP10, WP11, WP12, WP13, WP14 | WP11, WP12, WP14 |
| Phase 2 | M2 任务台与人在环上 | WP15, WP16, WP17, WP18, WP19, WP20, WP21, WP22, WP23, WP24 | WP18, WP20, WP21, WP22, WP23, WP24 |
| Phase 3 | M3 现成本体与演化 | WP25, WP26, WP27, WP28, WP29, WP30 | WP26, WP27, WP28, WP29, WP30 |
| Phase 4 | M4 文档驱动与衔接 | WP31, WP32, WP33 | WP31, WP32, WP33 |

---

## Work Package WP01: 包骨架、入口、打包与守卫测试 (Priority: P0)

**Phase**: Phase 0 - 地基（M0）  
**Goal**: 让工作台能以一条命令安装、启动：新包骨架、控制台入口、FastAPI 应用壳（主机校验、CSP、静态挂载、路由自动发现、统一错误形态）、打包清单，以及上游零改动与分层导入两道守卫。
**Independent Test**: `uv pip install -e ".[workbench]"` 后 `semantica-workbench --help` 可用；不带前端产物启动时页面路径返回 503 与构建说明；`pytest tests/workbench/test_packaging.py tests/workbench/guard -q` 通过，且两道守卫各做一次变异验证（故意在禁区加导入/加文件必须变红）。
**Prompt**: `/tasks/WP01-package-skeleton-entry.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T001 包骨架、可选依赖组与控制台入口 (WP01)
T002 应用壳：`create_app()` (WP01)
T003 打包清单与「源码包 → wheel → 解包」断言 (WP01)
T004 [P] 守卫一：上游零改动 (WP01)
T005 [P] 守卫二：分层导入门与测试基座 (WP01)

### Implementation Notes

- 对应 IC-01。允许触碰的既有文件只有三处：`pyproject.toml`（`[project.scripts]` 加 `semantica-workbench`、`[project.optional-dependencies]` 加 `workbench` 组、`[tool.setuptools.package-data]` 加 `"semantica.workbench"` 一行）、`uv.lock`（`uv lock` 重新生成，差异必须是纯新增）、`MANIFEST.in`（新增一行，使包内静态与数据文件进入源码分发包）。核心依赖清单不得增加（仓库测试钉死为 22 个）。
- `__init__.py` 与 `__main__.py` 保持惰性：只暴露 `main`，入口模块顶层不得导入重量级依赖（`--help` 要快）。CLI 用仓库已有的 click。
- `app.py` 的 `create_app(settings)`：生命周期管理；主机校验中间件（`Host` 非回环地址或 `localhost[:port]` → 403）；跨源 `Origin` 校验；所有页面响应带内容安全策略（只允许同源的脚本、样式与连接）；页面路径在没有 `semantica/workbench/static/index.html` 时返回 503 与构建说明（仅接口模式）；统一错误形态 `{"error": {"code", "message", "details"}}`；`routes/__init__.py` **自动发现** `routes/*.py` 里暴露 `router` 的模块（后续工作包只新增路由文件，不改 `app.py` 与 `routes/__init__.py`）。

### Parallel Opportunities

- T004、T005 可与本包内其他子任务并行（不同文件）。

### Dependencies

- 无（起始工作包）。

### Risks & Mitigations

- **`uv.lock` 未同步使持续集成的锁文件检查失败** → 改完 `pyproject.toml` 立刻 `uv lock`，并把 `uv lock --check` 写进测试。
- **入口模块顶层导入重量级依赖拖慢 `--help`** → 惰性导入 + `test_cli.py` 的导入差集断言。

---

## Work Package WP02: 持久化层：数据库、迁移、工件库与基础仓储 (Priority: P0)

**Phase**: Phase 0 - 地基（M0）  
**Goal**: 提供事务一致的 SQLite 存储（WAL、显式立即事务）、极简迁移器、首版完整模式（按 data-model.md 的全部实体，含带触发器与哈希链的审计表和每项目事件计数器）、内容寻址的不可变工件库，以及项目、来源、快照、质量报告、差异、审计、事件日志、身份的基础仓储。
**Independent Test**: 子进程在写入的注入点被 `SIGKILL` 后重启：已提交状态零丢失、被引用的工件全部存在且重算一致、无半截工件；直接更新或删除审计行失败（数据库层拒绝）；`pytest tests/workbench/test_persistence.py tests/workbench/test_migrations.py tests/workbench/test_artifacts.py tests/workbench/test_restart.py -q` 通过。
**Prompt**: `/tasks/WP02-persistence-layer.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T006 连接、立即事务助手、工作区打开与标识符 (WP02)
T007 极简迁移器 (WP02)
T008 [P] `001_init.sql`：一次建齐全部实体 (WP02)
T009 [P] 内容寻址工件库 `artifacts.py` (WP02)
T010 仓储约定与基础仓储 (WP02)
T011 重启测试：子进程在注入点被 `SIGKILL` (WP02)

### Implementation Notes

- 对应 IC-02。只用标准库 `sqlite3`：`db/connection.py`（连接、WAL、显式「开始立即事务」助手）、`db/migrations.py`（`schema_migrations` 表 + 顺序 SQL）、`db/migrations/001_init.sql`。
- `001_init.sql` 一次建齐 data-model.md 里的全部实体（Entity 1–30）：项目（含 `draft_head_snapshot_id` / `published_head_version_id` 两个指针）、来源、术语映射、快照、导入对账、质量报告、差异、提案、审批决定、已发布版本、计划（含 `fingerprint`）、运行、步骤、工具调用、执行授权、依据版本、线程、消息、事件日志、每项目事件计数器、交付包、审计事件、身份、用量、预算、放权授权、判断记录、视图状态、能力题、需求、对齐、建模治理配置、运行反馈、终裁记录。原则上不需要后续迁移；确有必要时，后续工作包以**自己的编号**命名迁移文件（如 `025_audit.sql`、`029_governance_delivery.sql`），迁移器按文件名顺序执行，不改 `001`。
- 审计事件表：只增不改不删——触发器拒绝 `UPDATE`/`DELETE`，每行带前一条哈希算出的链哈希；仓储不暴露更新方法。**未通过鉴权的请求不产生审计行。**

### Parallel Opportunities

- T008、T009 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP01.

### Risks & Mitigations

- **`app.py` 的接线点没有约定**（WP01 只写了「WP02 接管存储」）→ 本包定下 `open_workspace` 与 `app.state.workbench`；接不上时只改生命周期里那一处调用并记入活动日志。
- **后续工作包需要新表或新列** → 以它自己的编号新增迁移文件（如 `017_budget.sql`），不回头改 `001`（迁移器的哈希核对会拒绝后者）；缺口记入该包的活动日志。

---

## Work Package WP03: 领域模型、状态机、身份、风险策略与审计规则 (Priority: P0)

**Phase**: Phase 0 - 地基（M0）  
**Goal**: 把项目指针与生命周期、提案状态机、运行状态机（含暂停与恢复的迁移表）、显示态的唯一推导函数、风险策略文件、密钥身份、角色与职责分离、执行授权与恢复表做成纯 Python、可全量单测的模块。
**Independent Test**: 表驱动测试覆盖每条合法迁移与全部非法迁移（角色不符、自批、批准人重复、超时、指针已变、首次发布）；卡面九态由服务端一处推导；直接改写审计行失败、改动链上任意一条后校验必须报告位置；不带密钥 401、换 `Host` 头 403 且两者都不产生审计行；`pytest tests/workbench/domain tests/workbench/test_auth.py tests/workbench/test_risk_policy.py tests/workbench/guard/test_audit_tamper.py -q` 通过。
**Prompt**: `/tasks/WP03-domain-state-machines.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T012 [P] 数据类与角色 (WP03)
T013 提案状态机与守卫 (WP03)
T014 运行状态机、恢复表与输入旁路表 (WP03)
T015 显示态的唯一推导 (WP03)
T016 [P] 风险策略、流水线与阶段映射 (WP03)
T017 密钥身份、启动接线与审计防篡改 (WP03)

### Implementation Notes

- 对应 IC-03。`domain/models.py`（数据类）、`domain/proposal_state.py`（提案状态机与守卫：草稿→已提交→已批准/已拒绝；改一下→重新计划→等待；超时、停止独立且可从这里继续；首次发布以空本体为基线；三类来源：变更集、单个动作、计划）、`domain/run_state.py`（运行状态机：`queued, planning, running, waiting_approval, replanning, paused, stopped, failed, completed, partial, handed_off`；含「需要你」的取值表）、`domain/display_state.py`（卡面九态、项目生命周期、步骤显示态——**服务端唯一的推导函数**，有序首个匹配，含 `final_minutes_at`）、`domain/risk_policy.py`（L0–L3 与所需批准人数：唯一来源是策略文件；加载时写带哈希的审计事件；运行中检测文件变更、写审计并重新加载；没有修改策略的接口）、`domain/roles.py`、`domain/pipeline.py`（9 步流水线与外部阶段映射表）、`domain/recovery.py`（恢复表：以数据表达「先探测效果 → 补记/重做/失败交人工」的每一行）。
- **不得**把「数据已变化」「最后两分钟」「他人已处理」做成持久化状态，也不得在前端再写一份推导。
- 批准按**互不相同的评审者**计，不按「决定数」计。L3 需要两名互不相同的评审者并先批计划；本地模式下评审身份不足时最高级动作被拒绝并说明原因，不降级放行。逐步放权是策略之外的**授权**（由人显式开启），不是风险级别的第二来源。

### Parallel Opportunities

- T012、T016 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP02.

### Risks & Mitigations

- **两份文档的迁移表不完全一致**（`plan.md` 的状态图缺 `revised → proposed` 等几条）→ 以 `data-model.md` 的迁移表与 I-11 为准并集实现，差异记入活动日志。
- **把推导态做成持久化，或前端再写一份推导** → `domain/` 不含任何写库代码；评审时核对 WP21、WP22 没有第二份卡面状态推导。

---

## Work Package WP04: 前端壳与设计规范 (Priority: P0)

**Phase**: Phase 0 - 地基（M0）  
**Goal**: 按后台界面技能建立可交付的前端壳：设计规范先行（预设、豁免、退让顺序、每个界面回答的问题）、语义 token、五态七态、国际化（键集对等 + 类型增强两半都搬）、密钥只存内存、带鉴权的接口客户端、应用壳（图标栏、侧栏、内容区）、构建到包内 `semantica/workbench/static/`。
**Independent Test**: `cd workbench && npm ci && npm run build` 产物落在 `semantica/workbench/static/`；真实应用启动后粘贴密钥进入壳：无控制台错误、无远程资源加载、地址里没有密钥；两套语言键集对等检查通过；`npx playwright test e2e/shell.spec.ts`（针对构建产物 + 真实应用）通过；a11y 扫描无严重问题。
**Prompt**: `/tasks/WP04-frontend-shell-design.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T018 设计规范先行：`DESIGN.md` (WP04)
T019 工程骨架与构建到包内目录 (WP04)
T020 语义 token、基础样式与国际化 (WP04)
T021 密钥、身份与接口客户端 (WP04)
T022 应用壳、页面框架、路由与状态原语 (WP04)
T023 测试、端到端与审查工具链 (WP04)

### Implementation Notes

- 对应 IC-08；界面规则以 `/Users/luofisher/ToolsChain/UI Design/skill/ai-admin-ui/SKILL.md` 与 `references/agent-interaction-design.md`（只读参考，不复制进仓库）为准。**不使用渐变、模糊、表情符号图标等被禁止的视觉手法。**
- `DESIGN.md` 先于任何组件：中性预设、语义 token、状态矩阵（五态七态）、数字排版（表格数字右对齐、等宽）、退让顺序（折叠导航 → 收起侧板 → 表格转两行列表）、每个界面回答的问题，以及为任务台预先写下的裁决位置（深色任务队列作为签名元素的理由、1280 以下的响应式特例）。
- `vite.config.ts` 的输出目录指向包内 `../semantica/workbench/static`（**不能**是 `semantica/static/`——Explorer 的构建会清空它）。`package.json` 含 `engines`（钉受支持的 LTS 线）与「安装脚本允许清单」；依赖精确锁版。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP01, WP03.

### Risks & Mitigations

- **输出目录写错会清空 Explorer 的静态目录** → 配置里写死包内路径并在 T019 的「验证」里断言；评审第一眼就看这个文件。
- **演示与端到端依赖 WP03 的身份，而它不在本包的依赖声明里** → 单测用替身先把壳做完；端到端、扫描与演示以 WP03 合入为前置。若演示时 WP03 未合入，只能演示「服务端尚未配置身份」的错误态，完整清单顺延到它合入之后补做，工作包在此之前不得标记完成。

---

## Work Package WP05: A2UI 接入验证与手写卡片 (Priority: P0)

**Phase**: Phase 0 - 地基（M0）  
**Goal**: 验证 A2UI v1.0 接入可行并钉住契约：精确锁版的 `@a2ui/*`、显式协议版本 1.0 的处理器工厂、目录加载与哈希下发、目录 ↔ 实现一致性检查、先挂错误钩子再投递、应用自己输出类型标注；在调试入口用一张手写的产物卡片在真实浏览器里渲染出来。
**Independent Test**: 浏览器打开 `#dev` 调试入口可见一张手写卡片，零错误；「故意声明一个缺实现的组件」用例**必须失败**（目录契约不是恒真的证据）；Node 用应用自己的处理器工厂跑金标消息样本：双通道零错误、每个目录组件至少渲染一次、没有任何 `data-a2ui-unknown`；`npm run test:a2ui` 通过。
**Prompt**: `/tasks/WP05-a2ui-integration-check.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T024 目录骨架、加载器、哈希与下发端点 (WP05)
T025 处理器工厂、错误钩子、宿主与类型标注 (WP05)
T026 渲染安全、本地函数与上行信封 (WP05)
T027 目录契约验证：一致性检查与金标样本 (WP05)
T028 `#dev` 调试入口 (WP05)

### Implementation Notes

- 契约见 `contracts/a2ui-catalog.md`。三个包精确锁版：`@a2ui/react` 0.16.1、`@a2ui/web_core` 0.16.1、`@a2ui/markdown-it` 0.2.4；协议写法以已安装包的类型声明与官方当前文档为准，不凭记忆书写。
- `MessageProcessor` 必须显式设置协议版本为 1.0（该选项默认不是 1.0），单测断言 `version` 与 `validationConfig.targetVersion` 均为 1.0。绑定写法为 `{"@path": …}`；不使用 `beginStreamingUpdate`、`surfaceUpdate`；不发带 `theme` 的消息。
- `a2ui/catalog.json`：`catalogId` 为 `https://semantica.dev/a2ui/ontology-workbench/v1`、`protocolVersion` 为 `"1.0"`，只放产物卡片与领域文案（`id → {en, zh}`）；本包只建目录骨架与加载器（`loader.py` 把 `catalog.json` 与 `cards/*.json` 合并——卡片定义由 WP11 起按文件追加），`routes/a2ui.py` 的 `GET /api/a2ui/catalog` 下发合并结果、SHA-256 与两种语言的文案。前端启动时比对构建进去的哈希与服务器下发的哈希，不一致即报错并拒绝渲染。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP01, WP04.

### Risks & Mitigations

- **0.x 接口在升级时变动（R-1）** → 精确锁版；协议交互只集中在 `features/a2ui` 与 `a2ui/`；升级是单独的变更，须附变更日志摘要并重放至少三条真实运行。
- **目录缺实现时渲染端静默留白（R-14）** → 先挂错误钩子再投递、应用输出类型标注、初始化校验抛错、金标样本过真实处理器、负样本与变异验证。

---

## Work Package WP06: 内核适配层：输入侧 (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 在进入内核前消除已核实的输入侧缺陷：中文名的 IRI 撞车与属性名折叠、空值与空字符串污染类型推断、关系名与字段名同名导致整次失败、原始类型名不匹配、集合顺序不稳定；并以单锁串行化内核调用。
**Independent Test**: 金标夹具（中文类型与字段含会撞 IRI 的组合、数值字段含 `None` 与 `""`、同名冲突、对象输入、小样本）全部得到期望的标识与标签；中文名的关系各自成为独立的对象属性；用能探测并发重叠的假内核做多线程调用，断言无重叠；`pytest tests/workbench/kernel/test_identify.py tests/workbench/kernel/test_normalize_in.py tests/workbench/kernel/test_gate.py -q` 通过。
**Prompt**: `/tasks/WP06-kernel-input-normalization.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T029 适配层包骨架：异常、版本、契约数据类与测试基座 (WP06)
T030 [P] `_gate.py`：内核调用的单锁串行化 (WP06)
T031 [P] `identify.py`：ASCII 安全标识、标签映射与 IRI 铸造 (WP06)
T032 `normalize_in.py`：对象转字典、空值剔除、端点归一、集合稳定 (WP06)
T033 [P] 金标夹具与判别力：把缺陷钉成会失败的测试 (WP06)

### Implementation Notes

- 对应 IC-04；已核实的缺陷清单见 `research.md` R1 与 `contracts/kernel-adapter.md` 的保证 G-1…G-16。`kernel/` 是**唯一**允许导入 `semantica.*` 内部模块的目录（WP01 的 AST 导入门会拦住别处）。
- `identify.py`：ASCII 安全标识（确定性映射，同一原名永远得到同一标识）、标签保留中文原文、`None` 与空字符串剥离、名字冲突消歧；每个类与属性得到合法、绝对、唯一的标识符，不受基础 IRI 写法影响（基础 IRI 必须是 `http://` 或 `https://` 开头、以 `/` 结尾、不含 `#`——不含 `#` 是因为已核实中文类名会在 `…/Entity` 这类路径上撞车）。
- `normalize_in.py`：对象转字典；空值与空字符串不参与类型推断（内核会把它们变成 `xsd:string`）；关系两端类型归一到规范类名；原始类型名不匹配的处理；集合排序去重。

### Parallel Opportunities

- T030、T031、T033 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP01.

### Risks & Mitigations

- **金标测试判别力不足（只用种子 0 与 2 时，不排序也能通过——R11 X-7）** → 直接断言排序去重、不少于 16 个种子、变异验证；评审时评审者自己跑一次变异。
- **期望文件由实现输出生成而恒真** → 期望文件手写并逐条核对；先在未归一化的数据上确认 R3 的现象仍在。

---

## Work Package WP07: 内核适配层：输出侧、导出与序列化 (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 在离开内核后得到稳定、可比较的规范形态与内容哈希；以自有断言取代不可信的内置「通过」标志；导出经导出视图（Turtle、SHACL）并做标识符级与内容级两道核对；确定性差异。
**Independent Test**: 夹具含类层级、待命名术语、多值域、非 `"1.0"` 项目版本、带属性注释与导入声明的快照：标识符级（按类型分组的 IRI 集合逐一相等）与内容级（重新导入后内容哈希相等）两道核对都通过；两个变异（基址路径改错而本地名不变 → 标识符级红、内容级不变；删去 `rdfs:label` → 标识符级不变、内容级红）各自成立；把内置 `validation.valid` 改成假后报告不变；空本体不被判通过；`pytest tests/workbench/kernel/test_canonical.py tests/workbench/kernel/test_quality.py tests/workbench/kernel/test_diff.py tests/workbench/kernel/test_export_roundtrip.py -q` 通过。
**Prompt**: `/tasks/WP07-kernel-output-export.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T034 `canonical.py`：规范形态与内容哈希 (WP07)
T035 [P] `quality.py`：质量门 = 内核质量检查 + 自有断言 (WP07)
T036 [P] `diff.py`：确定性差异 (WP07)
T037 `export.py`（一）：导出视图与导出后补写 (WP07)
T038 `export.py`（二）：两道核对与两个变异 (WP07)
T039 SHACL 导出：钉死选项、逐项集合相等 (WP07)

### Implementation Notes

- 对应 IC-05；缺陷清单见 `research.md` R1（`validation.valid` 恒真、OWL 导出器按 PascalCase 重铸名字且不写属性注释与导入声明、只读 `subClassOf`、SHACL 对多值域只取第一个且 `include_inherited` 默认开启）。
- `canonical.py`：规范形态与内容哈希——排除易变字段（`source_names`、`entity_count` 等）、全部列表排序去重、统一的取值类型写法；内容哈希 = 规范形态的 SHA-256。
- `quality.py`：质量门 = 内核质量检查 + 自有断言（非空、无兜底残留、数值类型正确、标识符合法唯一、值域指向存在的类、覆盖率），阈值显式给定并随报告保存；**不读**内置的 `validation.valid`。

### Parallel Opportunities

- T035、T036 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP06.

### Risks & Mitigations

- **上游合并后内核行为变化使金标变红** → 修适配层而不是改期望值（R-2）；评审时先看排序变异与两个导出变异是否真的会红。
- **「钉死引擎版本 1.0」被当成保证** → 它不是；评审时若发现有人删掉核对只留版本钉死，直接打回（R-31）。

---

## Work Package WP08: 来源、生成、快照与导出服务及其接口 (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 把来源变成草稿的全过程做成可留痕、可复现的服务：项目与指针、来源登记（路径校验、探测、内容指纹、脱敏预览）、数据驱动生成（9 步流水线映射为计划里的步骤）、快照落盘、质量门、序列化下载；并提供对应 REST 接口。
**Independent Test**: 基础 IRI 填成以 `#` 结尾被拒绝；来源路径指向允许根之外、经符号链接逃逸、非常规文件均被拒；同一来源与配置重复生成的快照哈希相同；来源文件改动后再运行界面能判定「来源已变化」（内容指纹不同）；5 万条实体的生成端到端 p95 ≤ 60 秒（本机实测记录）；`pytest tests/workbench/services tests/workbench/routes tests/workbench/test_security_baseline.py -q` 通过。
**Prompt**: `/tasks/WP08-source-generation-services.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T040 项目服务与接口：校验、两个指针、阶段与生命周期分离 (WP08)
T041 [P] 来源服务与接口：路径校验、探测、内容指纹、脱敏预览、上传写侧 (WP08)
T042 `kernel/generate.py` 与 `services/generation.py`：数据驱动生成与 9 步映射 (WP08)
T043 快照落盘与项目指针：可复现、跨进程一致 (WP08)
T044 [P] 质量门与差异的服务和接口 (WP08)
T045 [P] 序列化下载、安全基线与性能 (WP08)

### Implementation Notes

- 对应 IC-06。每个产物记录内核版本、适配层版本、参数、来源内容指纹与术语映射版本（NFR-009）。
- 来源路径是读任意文件的入口：每次打开按真实路径重新校验（解析符号链接后必须位于允许根之内）、只接受常规文件、后缀与类型相符；上传写侧生成不重复的文件名并限制大小；**模型可调用的任何工具都不接受路径参数**（只接受来源标识符）——本包先立规矩，WP19 的工具注册表沿用。
- 来源每次运行重读可变文件：记录内容指纹，变化时给出「来源已变化」的判定。

### Parallel Opportunities

- T041、T044、T045 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP02, WP03, WP06, WP07.

### Risks & Mitigations

- **术语映射仓储的次序：WP13 依赖本包，而生成就要读写术语映射表** → 本包先用三个模块级函数直连，WP13 交付仓储后改为委托；评审时确认 WP13 的提示文件里有这一步。
- **契约在拆分阶段已对齐**（rest-api 草案 5 / openapi 0.5）：`ProjectPatch` 的版本字段是 `version_label`（并可改 `base_uri`）；序列化格式有六种（M1 只验收 `turtle` 与 `shacl-turtle`）；归档、恢复归档、上传、重新探测端点都已登记。同步生成端点 `POST /generations` 仍是契约之外的过渡端点，记入活动日志；实现时若仍有出入，以 openapi.yaml 为准并报告，不改契约文件。接运行引擎后，生成由 `POST /api/projects/{id}/runs`（`kind = "generate"`）驱动，同步端点与步骤定义保留。`POST /api/projects/{id}/exports`（受治理的交付导出）不在本包：它的守卫依赖提案，留给 WP15/WP29。

---

## Work Package WP09: 运行引擎核心：计划、游标、步骤、重试与恢复表 (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 拥有运行的状态：持久化的计划与游标、工作线程里逐步执行、重试策略、安全点停止、无进展扫描器，以及按公开的恢复表处理重启与中断（含不可重入步骤的效果探测）。本包交付 M1 需要的核心；审批前暂停、重新计划、转人工由 WP16 以钩子接入。
**Independent Test**: 恢复表的每一行各一例（含截止时刻在停机期间已过、批准后执行前被中断等由 WP16 补）；效果探测为「已发生」时补记而不重做；重试策略（首次立即，之后 2/4/8 秒，最多 3 次）用尽后停下并保留现场；长时间无进展暂停；恢复后已完成的步骤不重跑；`pytest tests/workbench/run_engine/test_engine_core.py tests/workbench/run_engine/test_recovery_table.py tests/workbench/run_engine/test_retry_policy.py tests/workbench/run_engine/test_scanner.py -q` 通过。
**Prompt**: `/tasks/WP09-run-engine-core.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T046 步骤声明、计划校验、执行器协议与计划仓储 (WP09)
T047 扩展协议与运行仓储 (WP09)
T048 引擎主循环：逐步执行、游标、门与重试 (WP09)
T049 重启处置与恢复表的执行 (WP09)
T050 扫描器与线程池 (WP09)
T051 组装根：关键字注入与登记表 (WP09)

### Implementation Notes

- 对应 IC-17 的核心部分；状态机定义在 WP03 的 `domain/run_state.py`，本包只执行迁移、不另写一份。
- `engine.py`：按计划逐步执行；游标持久化（每一步的开始、结束都落库）；`queued → running → completed / partial / failed / stopped`；每一步声明是否可重入、是否为安全点（`steps.py`）；「停止」只在安全点生效，不能中途截断不可重入的步骤。
- `hooks.py` 定义扩展协议：`EventSink`（事件先落库再下发，由 WP10/WP11 提供）、`StepGate`（某一步之前要不要暂停——WP16 的审批门与 WP17 的预算门都实现它）、`EffectProbe`（恢复表的效果探测）、`Clock`。`compose.py` 是组装根：以关键字注入可选组件，后续工作包不改 `engine.py` 就能接入。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP02, WP03.

### Risks & Mitigations

- **后续包为了接钩子而改了本包文件** → 协议与登记表已经给出全部接入点；若开工时发现没有可用的注入点，不要改 `engine.py` 或 `recovery.py`，把缺口写进活动日志并交评审。
- **幂等重入：恢复或重试时把已完成的步骤又执行一遍** → 游标持久化、每一步声明可否重入、执行一次的动作靠唯一约束；子进程用例覆盖三种被中断的状态。

---

## Work Package WP10: 持久化事件日志与事件流传输 (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 事件先落库再下发、编号永不回退；三个流（运行流、线程流、项目流）按 `contracts/sse-events.md` 的归属表分发；断线、重启与窗口清理后可按水位续传或显式重同步；连接经鉴权并有上限；前端带鉴权头的流式读取客户端。
**Independent Test**: 第 65 个进程级连接、第 17 个项目级连接被拒；连接到期前 60 秒收到 `stream.closing`；清理旧事件后编号不回退；客户端水位早于保留窗口时先收到 `resync.required`；心跳每 15 秒；未带密钥订阅被拒；`pytest tests/workbench/test_event_log.py tests/workbench/test_stream_limits.py tests/workbench/test_resync.py -q` 通过，`npm run test` 中 `sse.ts` 的去重与续传用例通过（去掉水位去重规则必须变红）。
**Prompt**: `/tasks/WP10-event-log-and-stream.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T052 `eventbus.py`：先落库再下发、归属表与有界保留 (WP10)
T053 `services/stream.py`：订阅、续传、按流的缺口判据与资源上限 (WP10)
T054 `routes/events.py`：三个 SSE 端点 (WP10)
T055 [P] `workbench/src/api/sse.ts`：带鉴权头的流式读取客户端 (WP10)
T056 跨进程与多会话场景、既有测试 (WP10)

### Implementation Notes

- 对应 IC-09；契约见 `contracts/sse-events.md`。`eventbus.py`：每项目持久计数器分配编号（表由 WP02 建好）、有界保留（默认每项目 5000 条或 7 天）、按编号查询；**事件只写一次**，它属于哪些流由事件类型决定（归属表），不是分别投递。
- `services/stream.py` + `routes/events.py`：`GET /api/runs/{id}/events`、`/api/threads/{id}/events`、`/api/projects/{id}/events`；SSE 帧 `id:`/`event:`/`data:`（单行 JSON）；续传用 `Last-Event-ID` 头或 `?last_event_id=`；缺口判据**按流**计算（窗口是项目级的）；项目流不重放，订阅时从当前最新编号开始。
- 资源上限：每进程 64、每项目 16、单连接 30 分钟、空闲 300 秒、单事件 1 MB（超出改走工件引用）、每事件 32 条协议消息。关闭缓冲。

### Parallel Opportunities

- T055 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP02, WP03, WP04.

### Risks & Mitigations

- **同一批协议消息既在历史里又在事件日志里，重复投喂会让渲染库抛完整性错误或静默覆盖旧值**（R-17）→ 水位衔接：`sse.ts` 丢弃编号不大于水位的全部事件；去重规则有用例，去掉即变红；消息行的水位由 WP20 落实。
- **重同步判据取项目级窗口起点时，别的会话一活跃就恒满足**（X-24）→ 判据按流计算，续接点取水位与起点的较大者；有「不误触发」的用例。

---

## Work Package WP11: 产物卡片 v1 与生成运行的步骤轨迹 (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 把生成运行接到运行引擎并以**步骤轨迹**呈现：运行头、每步一行、耗时格式、展开看工具与产物；每一步的产物以产物卡片出现（项目卡、来源摘要、类表、属性表、质量报告、草稿差异、导出结果），数字由服务端经 `updateDataModel` 写入并带来源标注；本阶段卡片由代码静态构建（无模型兜底）。
**Independent Test**: 对虚构样本运行生成：轨迹里逐步出现；类表、属性表、质量报告卡片里的数字与后端产物逐一同值并带 `data-source`；耗时格式（10 秒内两位小数、1 分钟内取整秒、超过 1 分钟 `1m03s`、进行中显示已用时间）正确；深链到某一步可用；`pytest tests/workbench/a2ui tests/workbench/routes/test_runs.py tests/workbench/services/test_run_events.py -q` 与 `npx playwright test e2e/trace.spec.ts` 通过。
**Prompt**: `/tasks/WP11-artifact-cards-and-trace.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T057 运行事件汇：`services/run_events.py` (WP11)
T058 协议消息构建与七张卡片定义 (WP11)
T059 运行读取接口与工件预览 (WP11)
T060 视图模型与步骤轨迹组件 (WP11)
T061 产物卡片展示位与脱敏预览 (WP11)
T062 端到端、深链回放与演示 (WP11)

### Implementation Notes

- 对应 IC-06 的编排接线与 IC-07 的消息构建；卡片契约见 `contracts/a2ui-catalog.md`。`services/run_events.py` 把运行引擎的钩子（`EventSink`）接到事件日志：`run.started/resumed`、`step.started/finished`（携带结构化 `result`、`artifacts`、`attempts`）、`tool.called/completed`、`a2ui`（协议消息批次，**与携带同一批消息的线程消息行在同一事务写入**——M1 阶段没有助手说明时也写一条空说明的消息）、`usage.updated`。
- `a2ui/builder.py` + `a2ui/compile.py`：协议消息构建（显式协议版本 1.0；`{"@path": …}` 绑定）；卡片数据只由服务端从工件取值写入，模型不能书写。`a2ui/cards/*.json` 是七张卡片的定义（WP05 的加载器会把它们并入目录）；每个卡片在渲染端都有实现（渲染组件放在 `workbench/src/features/a2ui/**` 已有的宿主里——本包在 `console/artifact-preview/**` 与卡片展示位实现，若需在 WP05 的 `features/a2ui/**` 内新增卡片组件文件，按「允许清单外的小改动」记录一行理由）。
- 数字纪律：模型文本里的数字只能以占位符 `{{generate.class_count}}` 出现（M2 起用）；步骤结论里的数字来自同事件的 `result`；渲染端对与 `sources` 某个 `value` 完全一致的数字片段包 `data-source`。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP05, WP08, WP09, WP10.

### Risks & Mitigations

- **发起生成的入口不在本包的接口清单里**：创建运行 `POST /api/projects/{id}/runs` 归 WP19（M2），而本包的独立测试、演示与整个 M1 闭环都要发起一次生成 → 本包在 `routes/runs.py` 提供 M1 最小版（只接受脚本化的生成）并标注待 WP19 接管；若调度者另有安排，以那条安排为准，本包只依赖「存在一个返回 `202 { run_id, status, plan_id, thread_id }` 的创建端点」。
- **「停止」的后端归 WP16（M2）** → 按钮按 FR-102 始终可见；端点未就绪时点击给出明确说明，不静默、不自行注册同路径；停止生效的验收留给 WP16。

---

## Work Package WP12: 项目与来源页面 (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 管理台的项目列表、项目设置（名称、描述、基础 IRI、版本、频次门槛、默认阈值）、流水线阶段与生命周期的独立展示、来源登记与探测结果（格式、规模、编码、内容指纹、可用性、脱敏预览）。
**Independent Test**: 基础 IRI 以 `#` 结尾被拒绝并说明原因；登记允许根之外的路径被拒；登记样本数据集后探测结果与文件实际一致；项目列表与首屏 p95 ≤ 500 毫秒；`npx playwright test e2e/projects.spec.ts e2e/sources.spec.ts` 通过；a11y 扫描无严重问题。
**Prompt**: `/tasks/WP12-project-and-source-pages.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T063 路由登记、接口模块与项目列表页 (WP12)
T064 新建与项目设置表单（基础 IRI 校验） (WP12)
T065 流水线阶段与生命周期的独立展示 (WP12)
T066 来源登记、探测结果与脱敏预览 (WP12)
T067 端到端、首屏性能与可访问性 (WP12)

### Implementation Notes

- 对应 IC-08 的管理台部分；接口来自 WP08。遵循后台界面技能：表格数字右对齐、等宽；列表默认 6 行加「另外 N 条」；五态七态齐全。
- 来源只被引用不搬迁；页面每次打开都重新取探测结果（路径在每次打开时重新校验）。
- 页面路由登记在 WP04 的 `router.tsx`（允许清单外的小改动，记录一行理由）。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP04, WP08, WP11.

### Risks & Mitigations

- **「运行生成」的页面入口在本包**：创建运行的接口与轨迹页来自 WP11（本包已声明依赖 WP11），WP19 接管创建接口后形态不变；M1 的退出标准「不写代码就能发起生成」由这个按钮满足。
- **契约缺口已在分析后补齐**：`ProjectPatch` 可改基础 IRI 与版本号；归档、恢复归档、上传与「重新探测」端点都在契约（草案 5）里 → 以 WP08 的实际交付为准；实现与契约不一致时在活动日志报告，界面上不冒充。

---

## Work Package WP13: 草稿编辑服务与术语映射（后端） (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 提供不经内核生成就能改写本体的唯一写路径：改标签、改注释、指定父类、重命名、排除一次性字段、维护术语映射；每次修改都重新经过规范化与质量断言并产生新快照。
**Independent Test**: 自指父类、值域指向不存在的类、与既有标识符重名均被拒绝并说明违反的断言；合法修改保存后出现新快照且差异恰好列出本次修改；人工术语条目覆盖自动条目；`pytest tests/workbench/kernel/test_draft_ops.py tests/workbench/services/test_draft_service.py tests/workbench/routes/test_draft.py tests/workbench/routes/test_terms.py -q` 通过。
**Prompt**: `/tasks/WP13-draft-editing-backend.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T068 `repositories/terms.py`：术语映射仓储 (WP13)
T069 [P] `kernel/draft_ops.py`：可逆编辑的唯一入口 (WP13)
T070 `services/draft.py`：编辑服务（规范化 → 质量断言 → 新快照 → 差异）与撤销 (WP13)
T071 `routes/draft.py`：草稿读取、分页、编辑与撤销接口 (WP13)
T072 `routes/terms.py`：术语映射的读取与人工命名 (WP13)

### Implementation Notes

- 对应 IC-16。`kernel/draft_ops.py` 是草稿可逆编辑的唯一入口（它在 `kernel/` 里，因为要调用内核的规范化）；编辑服务只能产出「待规范化草稿」，落盘前必经 `canonicalize` 与 `run_quality`。
- 人工命名与自动命名互相覆盖的问题：人工条目为权威（`repositories/terms.py` 记录来源：人工/自动）。
- `routes/draft.py`：草稿读取、`GET …/draft/classes` 与 `…/draft/properties` 分页列表（`q`、`offset`、`limit`，供大词表懒加载）、`PATCH …/draft` 的六种操作（`set_label`、`set_comment`、`set_parent`、`rename`、`exclude_field`、`merge_classes`，字段名见 `contracts/rest-api.md` 的草稿编辑操作表）；`routes/terms.py`：术语映射列表（人工条目在前，带 `origin`）、人工命名与维护。术语映射的**建议**接口 `GET …/term-suggestions` 由 WP23 接入（本包先返回空列表）。

### Parallel Opportunities

- T069 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP07, WP08.

### Risks & Mitigations

- **编辑或合并绕过规范化** → 唯一入口 + 结构断言兜底；评审时 grep `commit_snapshot` 的调用点，确认每个调用点之前都有 `canonicalize` 与 `run_quality`。
- **契约已在分析后对齐**：`contracts/openapi.yaml` 与 `rest-api.md` 都是「一次一个操作、六种操作」→ 实现以两份契约为准；若实现中再发现出入，以 rest-api.md 为准并在活动日志报告，不迁就任何一方。

---

## Work Package WP14: 类表、属性表、草稿编辑、术语映射、质量与快照页面 (Priority: P1)

**Phase**: Phase 1 - 内核适配与数据驱动闭环（M1）  
**Goal**: 本体工作页面：类表、属性表（管理台表格，支持大词表分页/懒加载）、草稿编辑（改标签、注释、父类、重命名、排除字段）、术语映射表、质量报告页、快照时间线与草稿差异、序列化下载（Turtle 与 SHACL）。
**Independent Test**: 给一个类指定父类后下载 Turtle 与 SHACL：两者都能被 rdflib 重新解析、Turtle 含对应 `rdfs:subClassOf`；自指父类被拒并说明违反的断言；保存合法修改后出现新快照且差异恰好列出本次修改；`npx playwright test e2e/ontology.spec.ts e2e/draft-edit.spec.ts e2e/quality.spec.ts` 通过。
**Prompt**: `/tasks/WP14-ontology-quality-snapshot-pages.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T073 路由登记、接口模块与类表 (WP14)
T074 属性表 (WP14)
T075 草稿编辑与被拒原因 (WP14)
T076 术语映射表 (WP14)
T077 质量报告页与快照时间线、草稿差异 (WP14)
T078 序列化下载、端到端与演示 (WP14)

### Implementation Notes

- 对应 IC-08 与 IC-16 的界面部分；接口来自 WP08、WP13、WP07。大型词表不能整体载入浏览器——类表与属性表用 WP13 的分页端点（`GET …/draft/classes`、`…/draft/properties`）按页取数，整份草稿只在导出与差异时用（FIBO 全量约 146 MB）。草稿编辑按契约的六个操作调用（`set_label`、`set_comment`、`set_parent`、`rename`、`exclude_field`、`merge_classes`）。
- 编辑被拒时说明违反的断言，不只置灰；差异恰好列出本次修改（无顺序或时间戳造成的伪差异）。
- 序列化下载走 `routes/exports.py`；下载后界面提示依据的快照哈希。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP11, WP12, WP13.

### Risks & Mitigations

- **大词表的懒加载**：类表与属性表用 WP13 的分页端点 `GET …/draft/classes`、`…/draft/properties`（`q`、`offset`、`limit`）按页取数，只渲染当前页；整份 `GET …/draft` 只在导出与差异时用。FIBO 全量（约 146 MB）的按模块懒加载记入活动日志并上报，不在本包加端点。若实现中发现单页取数仍让首屏超时，同样上报而不是硬扛。
- **`PATCH` 各 op 的字段名契约没有钉死** → 以 WP13 已交付代码为准，开工第一步就把字段名记入活动日志；前端不猜字段。

---

## Work Package WP15: 提案、审批、一次性执行授权与统一执行入口 (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 把「需要人拍板的一件事」做成统一对象：由任务的 L2/L3 步骤、页面的提交或 L3 的计划产生；批准达到人数的同一事务里产生一枚一次性执行授权；改一下重新计划并递增依据版本；拒绝跳过；从这里继续；数据已变化可查看并采用新版本；页面发布与运行内执行走同一个执行函数。
**Independent Test**: 两个并发批准请求只有一个成功；发起者只有建模者角色而步骤需要发布者时，执行身份为投出最后一票合格批准的发布者，审计同时有发起者、批准者、执行身份、触发执行者与依据版本；授权只能用一次；执行前复核执行身份仍持有角色；依据已变化返回 409、自批与角色不符返回 403；AST 导入门：在执行函数之外调用被批准动作的处理函数会变红；`pytest tests/workbench/services/test_proposal_service.py tests/workbench/services/test_approval_service.py tests/workbench/services/test_publish_service.py tests/workbench/services/test_execution_service.py tests/workbench/routes/test_proposals.py tests/workbench/test_transaction_discipline.py tests/workbench/guard/test_execution_gate.py -q` 通过。
**Prompt**: `/tasks/WP15-proposal-approval-execution.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T079 提案服务与依据版本 (WP15)
T080 审批服务与一次性执行授权 (WP15)
T081 唯一的执行函数 (WP15)
T082 [P] 发布动作 (WP15)
T083 [P] AST 导入门：只有一个执行入口 (WP15)
T084 [P] 事务纪律测试 (WP15)
T085 提案与审批的路由 (WP15)

### Implementation Notes

- 对应 IC-11；接口契约见 `contracts/rest-api.md` 的「提案与审批（不经模型）」；状态机与守卫在 WP03 的 `domain/proposal_state.py`，本包不重写规则，只编排事务。
- **守卫全部在写事务内求值**（用 WP02 的「开始立即事务」助手）。依据是否变化由项目指针判定（快照不可变，比较快照哈希恒真）。
- 一次性执行授权（FR-118）：与达到所需人数的批准在同一事务里产生；绑定提案、依据版本与执行身份（投出最后一票合格批准、持有该动作所需角色的人）；只能用一次；用后或依据变化即作废。`services/execution.py` 是**唯一的执行函数**：消费授权 → 事务内复核授权未用、依据未变、执行身份仍持有所需角色 → 调用动作处理函数 → 记审计 → 作废授权。`test_execution_gate.py` 用 AST 检查：发布、导出交付等被批准动作的处理函数只允许从 `execution.py` 调用。

### Parallel Opportunities

- T082、T083、T084 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP03, WP08, WP09.

### Risks & Mitigations

- **先查后写的竞态让两个批准都成功，或让依据已变的提案被执行** → 所有带守卫的写入走「开始立即事务」、守卫在事务内读；T084 用真线程证明，评审时由评审者跑一次变异。
- **出现第二个执行入口（某个路由或服务绕开 `execution.py` 直接调用发布）** → T083 的 AST 导入门加变异验证；评审清单固定一项。

---

## Work Package WP16: 运行引擎：审批前暂停、五种唤醒、重新计划与转人工 (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 以 `StepGate` 钩子接入 WP09 的引擎：在 L2/L3 步骤之前暂停进入 `waiting_approval`，五种唤醒事件（批准、改一下、拒绝、超时、停止）各有确定的迁移；批准后凭一次性执行授权执行该步骤一次并继续；改一下则重新计划；失败步骤可转人工并由持所需角色的人接手；提供运行控制接口。
**Independent Test**: 表驱动覆盖运行状态机的全部迁移与五种唤醒各一例；等待审批期间 `SIGKILL` 重启后运行原样保留、截止时刻按原值生效、仍可批准并继续；L0/L1 步骤没有任何确认；计划指纹变化后旧批准失效；没有「停下了却无法继续」或「批准了却不知由谁执行」的状态；`pytest tests/workbench/run_engine tests/workbench/routes/test_run_control.py -q` 通过。
**Prompt**: `/tasks/WP16-run-engine-suspension.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T086 审批前暂停：`suspension.py` (WP16)
T087 五种唤醒：`wake.py` (WP16)
T088 计划指纹与重新计划：`replan.py` (WP16)
T089 [P] 转人工、接手完成与放弃：`handoff.py` (WP16)
T090 状态矩阵与等待期间重启 (WP16)
T091 运行控制接口：`routes/run_control.py` (WP16)

### Implementation Notes

- 对应 IC-17 的暂停与恢复部分；状态机表、恢复表在 WP03；授权消费在 WP15 的 `services/execution.py`。**不得修改 WP09 拥有的 `engine.py` 等文件**——通过 `hooks.py` 的协议接入；确需一行注册时在活动日志记录理由。
- `suspension.py` 实现 `StepGate`：步骤的风险级别为 L2/L3（来自 WP03 的策略）→ 创建提案 → 迁移到 `waiting_approval` → 发 `approval.required`（三问的服务端字段齐全）与 `run.suspended`。暂停的运行不执行任何步骤，重启后原样保留。
- `wake.py`：批准 → 运行引擎以该批准者身份执行该步骤一次（凭 WP15 的执行授权）并继续，发 `run.resumed (reason=approved)`；改一下 → `replanning` → 按新参数重新计划 → 依据版本递增 → 回到等待；拒绝 → 该步骤与后续步骤标为已跳过，运行停止；超时 → `approval.required` 里的 `stop_at` 到点即停止、该步骤不执行；用户停止 → 同上且提案转「用户停止」。超时与用户停止之后可以「从这里继续」：重新校验依据与执行授权、重新给出停止时刻；被拒绝或被取消的运行返回 409。

### Parallel Opportunities

- T089 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP10, WP15.

### Risks & Mitigations

- **为了接钩子而改了 WP09 的文件** → 只通过 `hooks.py` 的协议与 `compose.py` 的关键字注入；确需在 `compose.py` 加一行注册时在活动日志记录理由。若开工时发现没有可用的注入点，不要改 `engine.py` 或 `recovery.py`：把缺口写进活动日志并交评审。
- **批准与执行之间被强制终止，步骤做两次或一次都没做** → 回调不在决定的事务内，恢复不依赖回调；「批准后执行前被中断」有子进程用例；效果探测为已发生就补记、不重做（R-20）。

---

## Work Package WP17: 用量、预算与成本核心 (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 每次尝试记录用量与费用（步数、耗时、token、费用），预算检查接入运行引擎：用满或未知时在下一次模型调用或下一步之前暂停，已批准的单步执行完；成本条数据来自运行记录。预算条与提额界面在 WP28。
**Independent Test**: 费用只取提供商返回的用量；任何一次调用的用量缺失时预算状态为「未知」而不是 0，运行在下一次模型调用或下一步之前暂停；预算用满时在下一步开始前暂停且已批准的单步执行完；工作区总上限不可被项目预算超过；一步内多次模型调用不能绕过预算；`pytest tests/workbench/services/test_usage_service.py tests/workbench/services/test_budget_service.py tests/workbench/run_engine/test_budget_pause.py tests/workbench/routes/test_usage.py -q` 通过。
**Prompt**: `/tasks/WP17-usage-budget-core.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T092 [P] 用量与费用的数据模型、单价折算与用量仓储 (WP17)
T093 用量服务：每次尝试一行、成本条汇总与 `usage.updated` (WP17)
T094 预算服务：工作区总上限、项目本期预算与预算状态 (WP17)
T095 预算门：把预算检查接入运行引擎 (WP17)
T096 成本条接口、与后续包的衔接及既有测试 (WP17)

### Implementation Notes

- 对应 IC-20 的核心部分（D-14）。`usage.py`：每次尝试一行（步数、耗时、token、费用、`missing_usage`）；按配置单价折算并标注，缺失时显示缺失而不是估算。
- `services/budget.py`：工作区总上限、项目本期预算、本期用量；预算状态 = 已知 / 用满 / 未知。
- `services/run_engine/budget_gate.py` 实现 WP09 的 `StepGate` 与模型调用前的检查：用满或未知 → 在安全点暂停（`run.paused`，原因 `budget_exhausted` / `budget_unknown`），由人决定是否按已知部分继续；不得中途截断正在执行的已批准步骤。

### Parallel Opportunities

- T092 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP11, WP16.

### Risks & Mitigations

- **提供商不返回用量，或缺失被求和成零**（H-10）→ 记缺失、三值状态、暂停交给人；汇总里缺失时 token 与费用为空而不是 0；不估算；每一条都有用例。
- **WP19 的 `LlmClient` 可能不把提供商返回的用量带出来**（它的提示文件没有规定）→ 开工先读 `kernel/llm.py`：不暴露用量时每次调用都按缺失记录（每次模型调用后都会暂停）；需要的最小改动是让 `kernel/llm.py` 把用量带出来，属 WP19 的文件，按「允许清单外的小改动」处理并记录理由。判定标准：假提供商返回用量时费用可复算。

---

## Work Package WP18: 回放：场景脚本、夹具导出、折叠函数与回放查看器 (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 用真实运行录制回放夹具，而不是手写假状态：六类运行（顺利、部分失败、等待审批、超时停止、失败、预算用完）各一份场景脚本驱动运行引擎，导出完整事件流 + 录到的协议消息 + 按事件编号对齐的查看者快照 + 事件结构哈希；实现唯一的折叠函数（线上与回放共用）；提供回放查看器。
**Independent Test**: 六类夹具全部由真实运行导出且后端回放重建的运行状态与夹具快照逐项一致；线上视图与回放视图由同一折叠函数产出且一致；夹具的事件结构哈希与当前一致（事件结构变更而未重录时测试变红）；没有消息行的产物卡片批次被拒；`pytest tests/workbench/test_replays.py -q` 与 `npm run test:console`（回放驱动）通过。
**Prompt**: `/tasks/WP18-replay-scenarios-and-fold.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T097 场景脚本：六类运行驱动运行引擎 (WP18)
T098 夹具导出 (WP18)
T099 后端回放与事件结构哈希 (WP18)
T100 唯一的折叠函数：`fold.ts` (WP18)
T101 回放查看器 (WP18)
T102 端到端走查与演示留档 (WP18)

### Implementation Notes

- 对应 IC-21（R-23 的顺序：先写驱动运行引擎的场景脚本，再导出夹具，再用夹具搭任务台）。`tests/workbench/run_engine/scenarios/**` 是场景脚本；`semantica/workbench/tools/export_replay.py` 在测试中调用引擎导出到 `tests/workbench/replays/<类型>/`：`events.jsonl`、`a2ui_messages.json`、`viewer_snapshots.json`（按 `as_of_seq` 对齐）、`schema_hash.txt`、`manifest.json`（录制用的引擎版本与参数）。
- **唯一的折叠函数** `workbench/src/features/console/fold.ts`：输入「一份快照 + 快照之后的事件」，产出 WP11 `console/model.ts` 定义的视图模型；`needs_you` 是运行级事实（取值表见 `contracts/sse-events.md`），按查看者不同的只有「这个人能不能处理」，由事件里的 `eligible_approvers` 在客户端算出。
- 夹具与前端共用同一份文件（`tests/workbench/replays/**` 由前端测试直接读取，不复制）。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP11, WP16, WP17.

### Risks & Mitigations

- **「夹具由真实运行录制」与「任务台从夹具开始搭」互相等待（R-23）** → 顺序写死：场景脚本 → 导出 → 折叠函数与查看器；场景脚本只依赖引擎，不依赖任何界面。
- **夹具与真实事件漂移** → 夹具记录事件结构哈希，回放测试在临时工作区重跑场景比对哈希；结构变更而未重录即变红。

---

## Work Package WP19: 计划预览、编排器、工具注册表与卡片计划（后端） (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 让模型在可信工具之上工作：工具注册表（只引用动作名、只接受标识符）、计划预览（目标、预计步骤、工具标出需批准、影响范围、标注为估计的耗时与费用）、编排循环（逐步执行，遇 L2/L3 交给运行引擎暂停，恢复后从游标继续，改一下则重新计划）、对话接地、受校验的「卡片计划」（M2 起模型按上下文自由组合）、无模型脚本化助手与对话模型封装。
**Independent Test**: 敌意假模型（文本与数据塞数字、请求审批动作、引用不存在的组件与工具产物、输出含原始 HTML）每一条都被拒；配合型假模型给出两轮不同上下文的卡片计划（不同种类、数量、顺序）经真实处理器渲染；审批工具不在模型工具目录里；L3 与多步骤任务先出计划、L0/L1 直接开始；估计值带标注；`pytest tests/workbench/agent tests/workbench/kernel/test_llm.py tests/workbench/routes/test_plans.py -q` 通过。
**Prompt**: `/tasks/WP19-planner-and-orchestrator.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T103 工具注册表：`agent/tools.py` (WP19)
T104 对话模型封装与假模型：`kernel/llm.py`、`tests/workbench/agent/fakes/**` (WP19)
T105 对话接地与卡片计划：`agent/grounding.py`、`agent/card_plan.py` (WP19)
T106 计划预览：`agent/planner.py` (WP19)
T107 编排循环：`agent/orchestrator.py` (WP19)
T108 无模型脚本化助手：`agent/scripted.py` (WP19)
T109 创建运行与计划类接口：`routes/plans.py` (WP19)

### Implementation Notes

- 对应 IC-10（除决策模型部分，它在 WP23）。大模型调用在测试中全部模拟（`kernel/llm.py` 可注入假实现；显式 provider/model；自带结构化输出的校验与修复循环，重试有上限）。`kernel/llm.py` 放在 `kernel/` 是为了让 I-8 的导入门没有例外。
- `agent/tools.py`：工具只接受标识符（来源、快照、提案的编号），不接受路径；风险级别只来自策略文件；审批类动作不注册。
- `agent/planner.py`：L3、预计步骤多或用户主动发起的复杂任务进入 `planning`；计划指纹绑定批准（WP16）；`estimates` 全部带 `is_estimate`。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP11, WP16.

### Risks & Mitigations

- **结构化输出在自定义接口地址下不生效、或输出不稳定（R-7）** → 自带校验与有上限的修复循环；仍失败则按失败处理并标注原因。
- **模型越界：把数字、审批动作或危险标记塞进输出，或审批工具经别名、「发起」类工具混进模型目录** → `test_hostile_model.py` 四类各至少一例；`for_model()` 的断言；评审者自己跑一次「去掉某条规则」的变异，并对注册表全量搜 `approve`、`reject`、`risk_level`。

---

## Work Package WP20: 线程、输入旁路与消息水位（后端 + 输入框组件） (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 每个运行一条线程：保存用户在输入旁路里说的话与助手的回答，消息、下发的协议消息与事件水位持久化；同一线程同时只处理一条输入；输入按运行状态处置（追加要求并入计划、运行中先挂起到安全点、等待审批时只接受追问与修改、重新计划期间不受理、已停止或失败的运行上发起新运行）；输入框组件按状态变化。
**Independent Test**: 同一线程并发两条输入返回 409；历史消息与保留窗口重叠时重放零错误；失败的输入也写一条固定的失败说明使水位前进；按运行状态的处置表逐行有用例；`pytest tests/workbench/services/test_thread_service.py tests/workbench/routes/test_threads.py tests/workbench/test_message_watermark.py -q` 与 `npm run test:console` 中输入框用例、`npx playwright test e2e/composer.spec.ts` 通过。
**Prompt**: `/tasks/WP20-threads-and-composer.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T110 线程仓储与「每个运行一条线程」 (WP20)
T111 输入受理与按运行状态处置：`services/thread.py` (WP20)
T112 消息水位与产物卡片挂靠 (WP20)
T113 线程路由：`routes/threads.py` (WP20)
T114 线程水合：`console/thread/**` (WP20)
T115 输入框组件、端到端与演示留档：`console/composer/**` (WP20)

### Implementation Notes

- 对应 IC-09 的线程部分与 FR-112。契约：`GET /api/threads/{id}/messages` 在同一读事务里返回消息与 `last_event_seq`；`POST /api/threads/{id}/messages` → `202 {message_id, run_id?}`，请求携带 `a2uiRendererCapabilities` 与界面语言。
- 输入是追加要求、追问还是修改，由 WP23 的决策模型按概率分流；本包定义可注入的 `classify_intent` 接口，默认实现为「按追问处理并提示用户可以改」（低于阈值时的行为，也是决策模型不可用时的降级）。
- **每一批产物卡片都挂在一条线程消息上**：`a2ui` 事件与携带同一批协议消息的消息行在同一事务写入（没有助手说明时也写一条空说明的消息）。

### Parallel Opportunities

- 本包子任务按顺序执行。

### Dependencies

- Depends on WP10, WP19.

### Risks & Mitigations

- **重复投喂（R-17）** → 消息带水位；以水位为续传起点；重叠用例与去重的变异验证；`a2ui` 事件与消息行同一事务。
- **两处各写各的 `a2ui` 事件**（WP11 的 `services/run_events.py` 与本包的出口）→ 开工先核对 M1 的写法；不一致时交评审统一到一个出口，不擅改 WP11 的文件。

---

## Work Package WP21: 审批卡（九态、三问、改一下、从这里继续） (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 手写的审批卡：三问（要做什么、影响什么、凭什么）全部由后端计算；九种卡面状态由服务端下发、前端只渲染；动作是批准并继续、改一下（卡内内联表单）、拒绝、查看变化、从这里继续；按当前密钥的身份与 `eligible_approvers` 决定按钮是否可用，不可用时以文字说明原因。
**Independent Test**: 九态各有可直达的界面状态（由回放夹具驱动：等待、最后两分钟、数据已变化、已修改、他人已处理、超时停止、用户停止、已批准、已拒绝）；卡片出现时焦点落在标题、不在主按钮上，并用 assertive 播报；作者密钥点批准被拒并写审计；持发布者角色的评审者密钥批准后该步骤以其身份执行一次；1440/768/390 三档宽度截图审查通过；`npm run test:console` 与 `npx playwright test e2e/approvals.spec.ts` 通过。
**Prompt**: `/tasks/WP21-approval-card.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T116 审批卡骨架与三问渲染 (WP21)
T117 九态渲染与定时重取 (WP21)
T118 动作、按钮可用性与焦点 (WP21)
T119 [P] 回放驱动的九态走查与端到端 (WP21)
T120 三档宽度截图审查与演示留档 (WP21)

### Implementation Notes

- 对应 IC-18 的审批卡部分；字段见 `contracts/rest-api.md` 的 `GET /proposals/{id}` 样例与 `contracts/sse-events.md` 的 `approval.required`。卡面状态由服务端按当前查看者计算并下发，**前端不自行判定状态**；前端只在服务端给出的 `final_minutes_at` 与截止时刻重新获取。「最后两分钟」只把标题条加深一档，不做动画。
- 审批卡在侧板或抽屉里时，「改一下」用卡内的内联表单。直达动作直接调用 REST，不经过模型。
- 必须用回放夹具驱动（WP18 的「等待审批」「超时停止」等），不用手写假状态。

### Parallel Opportunities

- T119 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP04, WP15, WP16, WP18, WP19.

### Risks & Mitigations

- **六类夹具只直接产生「等待」与「超时停止」两态** → 为其余七态增补场景脚本并重新导出（真实运行录制），不手写快照；若发现 WP18 的夹具已覆盖，以夹具为准。
- **前端悄悄长出第二份推导（例如为了显示剩余时间自己比较时间）** → 组件源码里 `Date.now()` 只允许用来算定时器延迟；T117 的变异用例与 Review Guidance 第 1 条兜住。

---

## Work Package WP22: 任务台：队列、运行视图、凭据面板、运行条、计划预览与失败处理 (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 按界面技能做人在环上的主界面：四区并列（图标栏、任务队列、运行视图、凭据栏）；任务队列按状态分组；运行视图组合轨迹、审批卡与输入框；凭据面板跟随焦点步骤；计划预览；失败步骤的三问与转人工；管理台里的运行条与「需要你」徽标；在管理台以右侧非模态侧板出现时复用同一组组件。
**Independent Test**: 六类夹具驱动：队列、轨迹、审批卡、凭据、预算五处同步变化，焦点落在正确位置；「需要你」计数等于侧栏入口徽标数也等于运行条徽标数；输入「生成并发布」出现计划预览（目标、预计步骤、要批准的工具、影响范围、标注为估计的耗时），点「开始执行」后 L0/L1 无确认；失败步骤显示三问并可转人工，持所需角色者接手后从下一步继续；1280 以下按退让顺序（凭据栏变抽屉、队列进抽屉、审批卡吸顶）；`npm run test:console`、`npx playwright test e2e/console.spec.ts`、a11y 扫描通过。
**Prompt**: `/tasks/WP22-task-console.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T121 [P] 队列与运行条的数据：`services/queue.py`、`routes/queue.py` (WP22)
T122 [P] 任务队列组件 (WP22)
T123 运行视图与凭据面板 (WP22)
T124 [P] 计划预览 (WP22)
T125 [P] 失败步骤的三问与转人工 (WP22)
T126 运行条与管理台侧板 (WP22)
T127 回放走查、窄屏退让与端到端 (WP22)

### Implementation Notes

- 对应 IC-18 的主体。设计规范里的裁决（深色任务队列是签名元素、1280 以下的响应式特例）在 WP04 的 `DESIGN.md` 已留位，本包落实。
- `services/queue.py` + `routes/queue.py`：`GET /api/projects/{id}/queue`（需要你、正在跑、排队、已暂停、今天跑完的，每项带状态摘要、时刻与 `as_of_seq`）、`GET /api/projects/{id}/run-strip`（正在跑的任务摘要、「需要你」计数与徽标）。「需要你」是运行级事实，由事件折叠得出。
- 任务队列：每项两行（标题、状态摘要「状态 · 进度 · 原因」最多三段）并带等待或开始的时刻；「需要你」置顶；状态点只给需要行动或异常的状态上色。

### Parallel Opportunities

- T121、T122、T124、T125 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP11, WP18, WP19, WP20, WP21.

### Risks & Mitigations

- **六类夹具的「预算」一处需要预算条，而预算条在 WP28** → 本包把预算验证到视图模型与轨迹、队列的呈现；WP28 交付后补第五处的断言。
- **「需要你」组与「已暂停」组的关系有两种读法** → 判定函数只有服务端一处，取舍只改一行；见 T121 的 Notes。

---

## Work Package WP23: 决策模型接入：判断纪律、输入分流、术语映射建议与判断留痕 (Priority: P1)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 把判断类工作交给本地决策模型（与 JEV 同类，经 `POST /v1/systemone`）：客户端封装（三题型、默认关闭长思考、超时与降级）、使用纪律（候选短名单、阈值与自动生效的可撤销、留痕、不可用时交给人）、输入旁路的意图分流、术语映射建议、判断留痕的展示与调试接口。
**Independent Test**: 用固定概率的假决策服务：分流、阈值、自动生效的可撤销性、留痕与不可用时的降级全部有用例；概率低于阈值的判断不被自动生效；服务不可用时判断交给人而运行不失败；模型给出的风险级别被拒绝采信；状态不超过 300 个 token；`pytest tests/workbench/agent/test_judgment.py tests/workbench/agent/test_intent.py tests/workbench/agent/test_term_suggest.py tests/workbench/kernel/test_decision_client.py tests/workbench/routes/test_decisions.py -q` 通过（真实服务只做可选冒烟与评测集校准，不进常规回归）。
**Prompt**: `/tasks/WP23-decision-model-integration.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T128 [P] 决策模型客户端 `kernel/decision.py` (WP23)
T129 判断纪律 `agent/judgment.py` (WP23)
T130 [P] 判断记录与留痕 `services/judgment.py`、`repositories/judgments.py` (WP23)
T131 [P] 输入旁路的意图分流 `agent/intent.py` (WP23)
T132 [P] 术语映射建议 `agent/term_suggest.py` (WP23)
T133 调试接口、判断留痕界面、评测集与端到端 (WP23)

### Implementation Notes

- 对应 IC-10 的决策模型部分（D-17）；实测记录见 `research.md`「本地决策模型（StartLux-Decision）实测」。请求：`state` + `questions`（choice / noul（是否题）/ score 三题型）+ `return_details`，取返回的 `answers`；答案带 `probabilities`、`confidence`、`none_probability`。
- **默认 `think_mode: never`**（开启长思考后一道没把握的题可达数分钟）；不问「你有多大把握」这类元问题（概率几乎均匀，会触发长思考）；状态只放短名单与摘要（先由确定性检索取候选）；批量判断作为可见、可停止的步骤。
- 只有概率不低于阈值的判断才自动生效、且都可撤销；其余交给人；每次判断的概率、阈值、耗时与评测集版本留痕为只增不改的判断记录；**它不生成文本，也不判定风险级别与动作类**。

### Parallel Opportunities

- T128、T130、T131、T132 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP13, WP14, WP18, WP19, WP20.

### Risks & Mitigations

- **服务的请求与响应格式只核实到规划者实测的粒度** → 实现者对真实服务实测后定，样本写进 `test_decision_client.py`；若发现与卡片不符，以实测为准并在活动日志记录。
- **阈值未校准就自动生效（Q-08）** → 评测集建立前用保守的占位值并标注「未校准」；在评测集上被自动生效的部分零错误之前，不把占位值当作已校准的阈值。

---

## Work Package WP24: 页内 AI 入口与来源标记 (Priority: P2)

**Phase**: Phase 2 - 任务台与人在环上（M2）  
**Goal**: 让 AI 出现在用户已经在工作的地方：选中后「交给 AI…」（选中对象作为第 0 步凭据生成计划预览）、「问这份数据」（带当前视图上下文的一句结论加依据链接）、AI 应用的筛选（可见、可撤销、写进地址）、统一的「AI」来源标记；页内 AI 默认只读，要写就生成任务。「AI 发现」在 WP30。
**Independent Test**: 选中 3 个类点「交给 AI…」：计划预览把这 3 个类（类型、标识、所属快照）列为第 0 步凭据并纳入依据校验；「问这份数据」给一句结论加依据链接并标明基于哪个视图；AI 应用的筛选可一键撤销并恢复原状、筛选与标记写在地址里且刷新后仍在；页内写操作被转成任务而不是直接执行；`pytest tests/workbench/services/test_inpage_service.py tests/workbench/services/test_view_state_service.py tests/workbench/routes/test_inpage.py -q` 与 `npx playwright test e2e/inpage.spec.ts` 通过。
**Prompt**: `/tasks/WP24-inpage-ai-and-source-tag.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T134 [P] 「交给 AI…」：委托服务与入口 (WP24)
T135 [P] 「问这份数据」 (WP24)
T136 AI 应用的筛选与地址 (WP24)
T137 [P] 视图状态的原状记录与撤销（后端） (WP24)
T138 [P] 统一的「AI」来源标记 (WP24)
T139 端到端、可访问性与演示 (WP24)

### Implementation Notes

- 对应 IC-19。没有常驻聊天侧栏，入口挂在已有位置。`routes/inpage.py`：`POST /api/projects/{id}/delegate`、`POST /api/projects/{id}/ask`（问答各有线程）。
- agent 对**视图状态**的改动（筛选、排序、选中）由服务端记下原状并可一键撤销；标记不靠颜色区分；对业务对象的改动不走这条路，一律生成任务。
- 「问这份数据」的回答带 `sources`（占位符 → 工件、路径、值）与依据链接，整段下发。

### Parallel Opportunities

- T134、T135、T137、T138 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP14, WP19, WP22.

### Risks & Mitigations

- **做成常驻聊天侧栏** → 入口只挂在标题行、批量操作栏、筛选行三处；评审时确认没有新增侧栏容器或浮动按钮。
- **agent 改动没有撤销入口，或筛选条件没写进地址** → 原状由服务端记录；地址与撤销后恢复都有会失败的用例。

---

## Work Package WP25: 内核适配层：导入、对账与 SHACL（后端） (Priority: P2)

**Phase**: Phase 3 - 现成本体与演化（M3）  
**Goal**: 导入 Turtle/OWL/XML/JSON-LD 本体文件：保留原标识符、导入声明与注释，原件随快照保留；可对账——每个三元组按有序判定树恰好归入一类（已建模或五个封闭的未建模类别），两者之和等于源文件总数；SHACL 校验实例数据（违反的形状、焦点节点、路径），校验引擎缺失时明确提示；能力题登记与核对。
**Independent Test**: 导入仓库内 FIBO 切片：注释与导入声明被保留、公共 IRI 不被改写、由规范形态反推的已建模数加上各类别计数等于源文件总数（不钉具体数字）；每个三元组落进判定树恰好一类；对 `examples/epcis/` 的两份数据分别校验：合格数据通过、`events_missing_parent.json` 报出具体的违反路径；卸掉校验引擎时界面明确提示而不是静默跳过；`pytest tests/workbench/kernel/test_import_census.py tests/workbench/kernel/test_shacl.py tests/workbench/services tests/workbench/routes -q` 中本包用例通过。
**Prompt**: `/tasks/WP25-kernel-import-census-shacl.md`
**演示**: 无（纯后端工作包，以自动化测试与接口走查代替）。

### Included Subtasks

T140 `kernel/ingest.py`：导入本体文件，保留原 IRI、导入声明与注释 (WP25)
T141 对账：有序判定树与「已建模 + 未建模 = 总数」 (WP25)
T142 [P] `kernel/shacl.py`：形状校验与可选引擎 (WP25)
T143 服务层：导入运行、校验运行、结果行与能力题 (WP25)
T144 路由：导入、对账读取、校验、能力题 (WP25)

### Implementation Notes

- 对应 IC-05 的导入部分与 IC-12；判定树见 `contracts/kernel-adapter.md`；缺陷见 `research.md` R1（内核导入不提取导入声明、注释存取字段不一致、类与属性之外的内容不进规范形态）。
- 适配层自行提取导入声明与注释；类与属性进入建模；个体、限制、外部类引用等按封闭类别计入「未建模元素」并给出告警（引用了文件外类或数据类型的关系）。
- SHACL 引擎是可选依赖（C-005 允许的「SHACL 校验引擎」）：缺失时明确提示。

### Parallel Opportunities

- T142 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP07, WP08.

### Risks & Mitigations

- **判定树「已建模」与规范形态的反推不一致**（无值域的数据属性、多个本地父类、带语言标签的标签）→ 等式必须成立且不静默丢三元组；不成立就判导入失败并说明；把做法与例子记入活动日志并作为契约缺口上报。按 research.md 的提醒，在本包完成时对导入对账再做一次独立复核。
- **依赖清单没列运行引擎，而契约要求导入与校验是运行（202）** → 引擎（WP09）、事件（WP10）与接线做法（WP11）都属于 M1；开工先确认它们已合入。未合入时不改成同步执行：端点以 503 明确拒绝并在活动日志上报。

---

## Work Package WP26: 现成本体审计界面：导入对账、SHACL 校验、能力题与可复现审计报告 (Priority: P2)

**Phase**: Phase 3 - 现成本体与演化（M3）  
**Goal**: 支撑手里已有本体的团队：导入对账页（已建模与未建模清单，导入对账卡片）、SHACL 校验页（违反的形状、焦点节点、路径）、能力题页，以及把它们汇总成可复现审计报告的审计总览页。
**Independent Test**: 导入 FIBO 切片后对账页显示「已建模 + 各类别未建模 = 源文件总数」；对合格与不合格实例数据分别得到通过与具体的违反路径；审计报告可复现（同一输入两次结果一致）；`npx playwright test e2e/existing-ontology.spec.ts` 通过。
**Prompt**: `/tasks/WP26-existing-ontology-audit-ui.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T145 [P] `ImportCensus` 产物卡片与导入对账页 (WP26)
T146 [P] SHACL 校验页 (WP26)
T147 [P] 能力题页 (WP26)
T148 [P] 审计报告服务与路由（后端） (WP26)
T149 审计总览页与端到端用例 (WP26)

### Implementation Notes

- 对应 IC-12 的界面部分；接口来自 WP25。验收对象之一是返利工作台同级目录里的返利本体（实验性的半成品，作为**审计对象**而非基准：只写「返利工作台/同级目录」，不写真实企业名；它不在本仓库里，演示前复制到工作区根目录的 `sources/` 下）。
- SHACL 违反项的分诊（FR-031：「真问题 / 疑似误报」的概率，供人复核时排序）复用 WP23 的 `agent/judgment.py`（用途 `triage`）：状态只放单条违反的形状、焦点节点与路径；概率只用于排序与标注，不自动忽略任何违反项。
- `services/audit.py` + `routes/audit.py`：把对账、结构检查、SHACL、能力题的结果汇总成审计报告工件（带输入指纹，可复现）。

### Parallel Opportunities

- T145、T146、T147、T148 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP14, WP23, WP25.

### Risks & Mitigations

- **WP25 的端点路径与响应形态没有进 `contracts/openapi.yaml`（只登记了 `import-census`）** → 以 WP25 的实际交付为准；若二者与契约不一致，在活动日志记录，不改契约文件。
- **渲染端缺实现被渲染库静默登记为 `unknown-type`（R-14）** → 先注册、再加金标样本、跑目录一致性检查；评审时评审者自己注释掉注册行看它会不会红。

---

## Work Package WP27: 版本、差异、生长建议与重复判断 (Priority: P2)

**Phase**: Phase 3 - 现成本体与演化（M3）  
**Goal**: 版本比较（任意两个快照的确定性差异）、版本登记与旧版本迁移、生长建议（新数据出现既有本体未覆盖的类型或字段时，建议新增的类与属性及依据，可转为提案；在现有类的候选短名单上由决策模型选择并给出「都不是」的概率）、概念重复判断（确定性规则筛候选，决策模型给概率，可撤销的合并进入提案）。
**Independent Test**: 同一输入两次比较的差异清单相同；生长建议的候选短名单来自确定性检索、决策调用用固定概率的假服务；重复候选的合并在撤销后恢复原快照；`pytest tests/workbench/kernel/test_grow.py tests/workbench/services/test_growth_service.py tests/workbench/services/test_versioning_service.py tests/workbench/routes/test_versions.py tests/workbench/routes/test_growth.py -q` 与 `npx playwright test e2e/versions.spec.ts` 通过。
**Prompt**: `/tasks/WP27-versions-growth-duplicates.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T150 [P] `kernel/grow.py`：确定性的生长候选与重复候选 (WP27)
T151 `services/growth.py` + `routes/growth.py`：生长建议、重复判断与「转为提案」 (WP27)
T152 [P] `services/versioning.py` + `routes/versions.py`：版本比较、登记表与迁移 (WP27)
T153 [P] 前端：版本比较页与迁移页 (WP27)
T154 [P] 前端：生长建议与重复判断页 + 端到端用例 (WP27)

### Implementation Notes

- 对应 IC-12；判断纪律复用 WP23 的 `agent/judgment.py`（状态只放短名单）。合并进入提案（走审批），不直接改本体。

### Parallel Opportunities

- T150、T152、T153、T154 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP14, WP23.

### Risks & Mitigations

- **决策模型时延随状态长度与题数增长（R-24）** → 状态只放短名单与摘要（不超过 300 个 token）；默认 `think_mode: never`；批量判断作为可见、可停止的步骤；用「短名单不超过 300 个 token」的用例钉住。
- **权重为非商业许可且有量化精度损失（R-25）** → 不随包分发权重；阈值与评测集版本随判断留痕；阈值由 WP23 的评测集校准，本包不自行调低。

---

## Work Package WP28: 治理页：权限清单、预算条、逐步放权与审计检索 (Priority: P2)

**Phase**: Phase 3 - 现成本体与演化（M3）  
**Goal**: 凭据栏里的两张清单（「它能看到什么」「它能动什么」）与预算条；治理页：本期预算与用量、提额、逐步放权的开启与关闭、风险策略查看、审计事件检索与哈希链校验。
**Independent Test**: 只有策略标为可委托的动作类且达到阈值才出现开启入口；开启后仍生成提案并走同一执行入口、无需批准，执行身份为发起者且须持所需角色（缺角色照旧出卡）；每次运行有次数上限；在途运行中关闭授权后下一步立即恢复审批；L3 与不可逆动作类不可委托；敌意模型调用开启接口被拒；预算调到很小再发起任务：预算用满时在下一步开始前暂停、已批准的单步执行完、预算条变红并给出提额或缩小范围的出路；用量缺失时成本条显示缺失、预算状态为「未知」；`pytest tests/workbench/services/test_delegation_service.py tests/workbench/services/test_permissions_service.py tests/workbench/routes/test_governance.py -q` 与 `npx playwright test e2e/governance.spec.ts` 通过。
**Prompt**: `/tasks/WP28-governance-permissions-budget.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T155 [P] 权限清单 (WP28)
T156 [P] 预算条与提额 (WP28)
T157 逐步放权的服务 (WP28)
T158 [P] 逐步放权的界面 (WP28)
T159 [P] 治理页：策略查看与审计检索 (WP28)
T160 端到端、回放与演示 (WP28)

### Implementation Notes

- 对应 IC-20 的界面部分；服务核心在 WP17。`routes/governance.py`：`GET/PUT /projects/{id}/budget`（提额写入审计，不得超过工作区总上限）、`GET/POST/DELETE /projects/{id}/delegations`、`GET /projects/{id}/permissions`、`GET /policy/risk`、`GET /audit-events` 与 `/audit-events/verify`。
- 逐步放权的授权只能由人在界面上显式开启，模型不能开关；有效级别在每一步开始时重新求值。
- 审批卡脚注「以后这类操作自动执行？」是 WP21 文件的小改动（记录理由）；不可逆动作不提供入口。

### Parallel Opportunities

- T155、T156、T158、T159 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP17, WP21, WP22.

### Risks & Mitigations

- **阈值、次数上限与可委托动作类的清单未定（Q-04）** → 本包只读取策略与配置，不写死数字；默认策略里若没有可委托的类，演示前在工作区的策略文件里把一个可逆的 L2 动作类标为可委托（服务会写审计并重新加载），不为演示改代码。
- **放权被模型利用** → 授权只能由人开启；模型工具目录里没有对应工具；AST 守卫加敌意用例；有效级别的求值有表驱动测试。

---

## Work Package WP29: 建模治理与交付：命名、模块、需求、对齐词表、交付包与文档 (Priority: P2)

**Phase**: Phase 3 - 现成本体与演化（M3）  
**Goal**: 命名空间、命名规范、模块划分与导入关系的维护；需求登记并关联到能力题；「我的类等于外部词汇的哪个概念」的对齐与按标签检索受控词表；带清单的交付包（文件哈希、来源快照、质量报告、审批记录、工具版本）与 Markdown 文档。
**Independent Test**: 受治理的交付包没有已批准且依据未变的提案时被拒（L2）；交付包清单里的文件哈希与实际文件一致；对齐关系持久化并可检索；`pytest tests/workbench/services/test_modeling_governance_service.py tests/workbench/services/test_requirements_service.py tests/workbench/services/test_alignment_service.py tests/workbench/services/test_delivery_service.py tests/workbench/routes/test_modeling_governance.py tests/workbench/routes/test_delivery.py -q` 与 `npx playwright test e2e/delivery.spec.ts` 通过。
**Prompt**: `/tasks/WP29-modeling-governance-delivery.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T161 [P] 建模治理：命名空间、命名规范、模块与导入关系 (WP29)
T162 [P] 需求登记与能力题关联 (WP29)
T163 [P] 对齐与受控词表检索 (WP29)
T164 交付包编排、清单与审批门 (WP29)
T165 [P] 前端：建模治理页、需求、对齐与词表检索 (WP29)
T166 前端：交付页与端到端用例 (WP29)

### Implementation Notes

- 对应 IC-12 与 IC-14 的交付部分；导出核心在 WP07，本包只做编排、清单与审批门（走 WP15 的执行入口）。
- 本包已声明依赖 WP04（应用壳：路由与文案登记）、WP21（审批卡）与 WP22（管理台侧板）：页面挂进应用壳，演示第 9 步的「批准」在审批卡上完成。

### Parallel Opportunities

- T161、T162、T163、T165 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP04, WP08, WP15, WP21, WP22.

### Risks & Mitigations

- **大词表拖慢界面（R-8）** → 按模块懒加载、只送摘要；用「未命中的模块没有被打开」的用例兜住。
- **交付绕过审批或被执行两次** → 交付动作只能经 `execute_approved` 调用；AST 守卫加变异验证（评审者在路由里直接调用 `commit` 一次，确认守卫变红）；授权只能用一次的用例。

---

## Work Package WP30: 任务模板、AI 发现与运行结束小结 (Priority: P2)

**Phase**: Phase 3 - 现成本体与演化（M3）  
**Goal**: 常用任务模板（侧栏或命令面板，发起时给出预填好的计划）；「AI 发现」（有发现时一句话加计数与依据链接）；运行结束小结（做了多少、跳过多少、耗时、费用；影响的对象最多 5 条并可查看全部；建议的后续最多 3 条且每条可以直接交给 agent；可留下反馈）。
**Independent Test**: 结束小结的数字与运行记录同值；「影响的对象」不超过 5 条、「建议的后续」不超过 3 条；每条后续可以直接发起任务；AI 发现带计数与依据链接；`pytest tests/workbench/services/test_templates_service.py tests/workbench/services/test_findings_service.py tests/workbench/services/test_summary_service.py tests/workbench/routes/test_templates.py tests/workbench/routes/test_findings.py tests/workbench/routes/test_summary.py -q` 与 `npx playwright test e2e/summary.spec.ts` 通过。
**Prompt**: `/tasks/WP30-templates-findings-summary.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T167 [P] 任务模板：服务与路由 (WP30)
T168 [P] 运行结束小结：唯一计算处与接口 (WP30)
T169 [P] AI 发现：服务与路由 (WP30)
T170 前端：模板入口与结束小结 (WP30)
T171 前端：AI 发现条与端到端用例 (WP30)

### Implementation Notes

- 对应 IC-18 与 IC-19 的收尾部分。小结数据来自 `run.finished` 的 `summary`（折叠函数产出），不在前端另算。
- 小结进入 `run.finished` 会改变事件结构：交付后要用 WP18 的场景脚本**重录六类回放夹具**并更新事件结构哈希（WP18 的 `tools/export_replay.py`；重录是本包的一个步骤）。反馈落在运行反馈实体（data-model.md Entity 29），只增不改。
- 「AI 发现」挂载在 WP14 的质量报告页（本包已声明依赖 WP14）。

### Parallel Opportunities

- T167、T168、T169 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP14, WP19, WP22.

### Risks & Mitigations

- **小结在前端另算一份** → 组件只读视图模型里的 `summary`；用「小结数字与夹具 summary 逐项相同」的用例钉住，评审时看组件里有没有计数逻辑。
- **夹具与真实事件漂移（R-23）** → 重录六类夹具并更新事件结构哈希；`test_replays.py` 保持绿色。

---

## Work Package WP31: 文本驱动生成与双模型协同 (Priority: P3)

**Phase**: Phase 4 - 文档驱动与衔接（M4）  
**Goal**: 从需求文档或业务描述生成草稿（每条类与属性带来源依据）；生成者模型与审计者模型交叉复核：确定性质量门优先，二者一致则自动通过，核心规则上的分歧交人终裁并留痕；审计报告覆盖语法、一致性、规范性、业务接地四个维度（审计方用决策模型给概率，说明文字由对话模型撰写）。
**Independent Test**: 确定性质量门不通过时无论两模型是否一致都不自动通过；两模型一致则自动通过并留痕；分歧进入人工终裁且留痕；中文文档模板编号以 A–G 为准；`pytest tests/workbench/agent/test_dual_model.py tests/workbench/kernel/test_text_generate.py tests/workbench/services/test_text_generation_service.py tests/workbench/routes/test_text_generation.py -q`（全部用假模型）通过。
**Prompt**: `/tasks/WP31-text-driven-dual-model.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T172 [P] `kernel/text_generate.py`：文本 → 带来源依据的草稿 (WP31)
T173 [P] `agent/dual_model.py`：交叉复核、辩论与一致性判定 (WP31)
T174 编排为一次运行、人工终裁与路由 (WP31)
T175 [P] `AuditReport` 产物卡片 (WP31)
T176 前端：文本驱动生成页、审计报告与终裁 (WP31)
T177 模型接入开关、假模型模式、虚构样例与端到端用例 (WP31)

### Implementation Notes

- 对应 IC-13。内核的文本生成路径没有默认模型且未经核实可靠——显式传入提供商与模型并在适配层兜底。中文文档里模板编号有不一致（H、I 未定义），以 A–G 为准。
- 分歧的裁决机制（已定，见 data-model.md 的 Entity 30）：`adjudicate` 是内置动作类，默认风险策略定为 L2、所需角色评审者、不可委托；确定性质量门不通过则不进入交叉复核；两模型在**核心规则**（`kernel/quality.py` 里严重级别为错误的断言）上不一致即构成分歧——运行在「应用生成结果」之前暂停并出一张 `kind = action` 的提案，人在审批卡上三选一（接受生成者 / 接受审计者 / 都不接受），选择与理由写入只增不改的终裁记录；二者一致则自动通过并留痕。
- 来源依据：文本驱动生成的每个类与属性带 `evidence[]`（来源标识 + 文档内定位），进入规范形态并参与内容哈希（data-model.md 值对象一节）。审批卡为 `adjudicate` 动作显示三选一，是 WP21 文件的小改动（记录理由）。重放夹具在 WP30 之后重录的约定同样适用于本包新增的事件。

### Parallel Opportunities

- T172、T173、T175 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP19, WP21, WP26.

### Risks & Mitigations

- **内核的文本生成路径没有默认模型且未经核实可靠** → 显式传入提供商与模型；探针入库；适配层用 `kernel/llm.py` 兜底；两条路过同一套校验。
- **结构化输出不稳定（R-7）** → 校验与有限次修复循环、重试上限；失败回退为固定说明并明确标注；敌意假模型的每一条输出都必须被拒。

---

## Work Package WP32: 出口与衔接：Explorer 深链与 MCP 出口 (Priority: P3)

**Phase**: Phase 4 - 文档驱动与衔接（M4）  
**Goal**: 在已发布版本上「在 Explorer 中查看」：Explorer 以该版本的导出产物启动（仅本地匿名模式，界面如实说明限制）；给外部智能体的 MCP 出口：以新增模块暴露已发布版本与产物，不改动仓库里已有的两个 MCP 服务器实现。
**Independent Test**: 深链生成的启动参数指向该版本的导出产物；非本地匿名模式下按钮不可用并写明原因；MCP 出口只读且只暴露已发布版本；Explorer、命令行与 REST 服务的既有测试结果前后一致（守卫与既有测试各跑一遍）；`pytest tests/workbench/test_mcp_exit.py tests/workbench/services/test_handoff_service.py tests/workbench/routes/test_explorer.py -q` 与 `npx playwright test e2e/handoff.spec.ts` 通过。
**Prompt**: `/tasks/WP32-exits-and-handoffs.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T178 [P] `services/handoff.py`：为已发布版本准备 Explorer 的启动 (WP32)
T179 `routes/explorer.py` 与「在 Explorer 中查看」入口 (WP32)
T180 [P] `semantica/workbench/mcp/`：只读的 MCP 出口 (WP32)
T181 既有行为前后一致、MCP 说明页与端到端用例 (WP32)

### Implementation Notes

- 对应 IC-14（R-5）。已核实（`semantica/explorer/__init__.py`、`dependencies.py`）：Explorer 只以 `--graph <ContextGraph JSON 文件>` 启动，加载的是上下文图而不是本体；其鉴权只认环境变量——`SEMANTICA_ALLOW_ANONYMOUS=true` 即匿名模式。「本地匿名模式」的定义：工作台把已发布快照的规范形态经适配层 `kernel/explorer_graph.py` 转成 ContextGraph JSON（用 `ContextGraph.add_nodes`/`add_edges` 构图、`save_to_file` 落盘——**以它的输出形状为准，不手写 JSON 结构**；类为节点，父类与属性的定义域/值域为边，标签与注释为节点属性），存为导出工件，再以 `SEMANTICA_ALLOW_ANONYMOUS=true`、仅回环地址启动 Explorer 并打开；深链按钮只在回环监听时可用，界面上如实写明「匿名、仅本机」。
- 仓库里 MCP 出口有两个不一致的服务器实现，二者都是手写的 stdio JSON-RPC（`protocolVersion` 为 `'2024-11-05'`），`mcp` SDK 不在依赖里——新增模块同样手写 stdio JSON-RPC 并沿用该协议版本，**不引入 SDK**（C-005），不改动既有两个实现。

### Parallel Opportunities

- T178、T180 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP15, WP26.

### Risks & Mitigations

- **Explorer 深链受鉴权与启动参数限制（R-5）** → 只在本地匿名模式提供；子进程显式设置 `SEMANTICA_ALLOW_ANONYMOUS=true` 且只绑回环地址；界面如实标注限制；不可用时写明原因。
- **Explorer 要的是 ContextGraph JSON，交付物是 OWL 与 SHACL，派生方式文档未定义** → 按 T178 的五条判定标准实现并写进活动日志；实测走不通就停下上报，不改 Explorer。

---

## Work Package WP33: 整体验收、里程碑退出的核对与回放评测固化 (Priority: P3)

**Phase**: Phase 4 - 文档驱动与衔接（M4）  
**Goal**: 按 quickstart.md 逐里程碑走一遍全部验收场景并固化：M0–M4 的退出标准、SC-001–SC-014 十四条成功标准的逐条核对、回放评测集固化（六类夹具 + 评测断言）、上游既有测试前后一致、分发链路（源码包 → wheel → 解包）复验；产出验收记录。
**Independent Test**: quickstart.md 里 M0–M4 的每条「预期」都有对应的自动化用例或人工走查记录；SC-001–SC-014 逐条有结论与证据；`npx playwright test e2e/acceptance.spec.ts` 通过；验收记录在 `kitty-specs/ontology-workbench-01M8K940/acceptance/` 下。
**Prompt**: `/tasks/WP33-final-acceptance.md`
**演示**: 有——开发完成后按提示文件的「演示清单」在真实构建产物加真实应用上向用户演示并留档（FR-124、C-010）。

### Included Subtasks

T182 [P] 验收记录骨架与成功标准逐条核对 (WP33)
T183 里程碑退出的核对用例：quickstart 的每条「预期」都有归属 (WP33)
T184 [P] 回放评测集固化 (WP33)
T185 [P] 上游既有测试前后一致与分发链路复验 (WP33)
T186 端到端验收、演示留档齐全性与验收记录定稿 (WP33)

### Implementation Notes

- 对应 IC-15 与 IC-21 的收口。验收记录只写事实：通过、未通过、受阻（如 NFR-007 后半句如实标为受阻）。
- 演示留档目录 `demos/` 的齐全性核对也在这里：每个有界面的工作包都有一份留档。
- 覆盖率门槛（NFR-005）在这里强制：用仓库已有的 `pytest-cov` 跑 `pytest tests/workbench -m "not e2e and not perf" --cov=semantica.workbench --cov-branch --cov-fail-under=90`，结果写进验收记录；低于 90% 如实标未达标，不调低门槛。

### Parallel Opportunities

- T182、T184、T185 可与本包内其他子任务并行（不同文件）。

### Dependencies

- Depends on WP27, WP28, WP29, WP30, WP31, WP32.

### Risks & Mitigations

- **恒真的测试是最大的风险（IC-15）** → 每项核对都配变异验证并写进本文件：删一行映射、改一个事件字段、改一个留档文件名、改一个基线计数，都必须变红；评审者自己各跑一次。
- **范围过大、上游工作包未齐（R-3）** → WP27 至 WP32 未全部合并时不开始；发现缺陷只记录不修，交调度者安排返工，返工后重跑本包检查。

---

## Dependency & Execution Summary

- **Sequence**: {WP01} → {WP02, WP06} → {WP03, WP07} → {WP04, WP08, WP09} → {WP05, WP10, WP13, WP15, WP25} → {WP11, WP16} → {WP12, WP17, WP19} → {WP14, WP18, WP20} → {WP21, WP23} → {WP22, WP26, WP27} → {WP24, WP28, WP29, WP30, WP31, WP32} → {WP33}（同一层内没有依赖关系的工作包可并行；上一步必须先合入）。
- **Parallelization**: 同一里程碑内无依赖关系的工作包可并行（如 WP02 与 WP04、WP06 与 WP07 之后的 WP08 与 WP09、WP12 与 WP13、WP21 与 WP19/WP20 的后端部分）；文件归属互不重叠（见各提示文件的 `owned_files`）。
- **MVP Scope**: M0 + M1（WP01–WP14）即第一个价值闭环——无模型走通「建项目 → 生成 → 质量 → 编辑 → 快照 → 序列化下载」。
- **关键顺序约束**: M2 的任务台必须从回放夹具开始搭——先 WP16（引擎暂停）与 WP17（预算暂停最小实现），再 WP18（场景脚本 → 导出夹具 → 折叠函数），再 WP21/WP22（界面）。
- **演示**: 每个有界面的工作包完成后逐个向用户演示并留档；演示留档齐备才进入下一里程碑。

## Subtask Index (Reference)

| Subtask ID | Summary | Work Package | Priority | Parallel? |
|------------|---------|--------------|----------|-----------|
| T001 | 包骨架、可选依赖组与控制台入口 | WP01 | P0 | No |
| T002 | 应用壳：`create_app()` | WP01 | P0 | No |
| T003 | 打包清单与「源码包 → wheel → 解包」断言 | WP01 | P0 | No |
| T004 | 守卫一：上游零改动 | WP01 | P0 | Yes |
| T005 | 守卫二：分层导入门与测试基座 | WP01 | P0 | Yes |
| T006 | 连接、立即事务助手、工作区打开与标识符 | WP02 | P0 | No |
| T007 | 极简迁移器 | WP02 | P0 | No |
| T008 | `001_init.sql`：一次建齐全部实体 | WP02 | P0 | Yes |
| T009 | 内容寻址工件库 `artifacts.py` | WP02 | P0 | Yes |
| T010 | 仓储约定与基础仓储 | WP02 | P0 | No |
| T011 | 重启测试：子进程在注入点被 `SIGKILL` | WP02 | P0 | No |
| T012 | 数据类与角色 | WP03 | P0 | Yes |
| T013 | 提案状态机与守卫 | WP03 | P0 | No |
| T014 | 运行状态机、恢复表与输入旁路表 | WP03 | P0 | No |
| T015 | 显示态的唯一推导 | WP03 | P0 | No |
| T016 | 风险策略、流水线与阶段映射 | WP03 | P0 | Yes |
| T017 | 密钥身份、启动接线与审计防篡改 | WP03 | P0 | No |
| T018 | 设计规范先行：`DESIGN.md` | WP04 | P0 | No |
| T019 | 工程骨架与构建到包内目录 | WP04 | P0 | No |
| T020 | 语义 token、基础样式与国际化 | WP04 | P0 | No |
| T021 | 密钥、身份与接口客户端 | WP04 | P0 | No |
| T022 | 应用壳、页面框架、路由与状态原语 | WP04 | P0 | No |
| T023 | 测试、端到端与审查工具链 | WP04 | P0 | No |
| T024 | 目录骨架、加载器、哈希与下发端点 | WP05 | P0 | No |
| T025 | 处理器工厂、错误钩子、宿主与类型标注 | WP05 | P0 | No |
| T026 | 渲染安全、本地函数与上行信封 | WP05 | P0 | No |
| T027 | 目录契约验证：一致性检查与金标样本 | WP05 | P0 | No |
| T028 | `#dev` 调试入口 | WP05 | P0 | No |
| T029 | 适配层包骨架：异常、版本、契约数据类与测试基座 | WP06 | P1 | No |
| T030 | `_gate.py`：内核调用的单锁串行化 | WP06 | P1 | Yes |
| T031 | `identify.py`：ASCII 安全标识、标签映射与 IRI 铸造 | WP06 | P1 | Yes |
| T032 | `normalize_in.py`：对象转字典、空值剔除、端点归一、集合稳定 | WP06 | P1 | No |
| T033 | 金标夹具与判别力：把缺陷钉成会失败的测试 | WP06 | P1 | Yes |
| T034 | `canonical.py`：规范形态与内容哈希 | WP07 | P1 | No |
| T035 | `quality.py`：质量门 = 内核质量检查 + 自有断言 | WP07 | P1 | Yes |
| T036 | `diff.py`：确定性差异 | WP07 | P1 | Yes |
| T037 | `export.py`（一）：导出视图与导出后补写 | WP07 | P1 | No |
| T038 | `export.py`（二）：两道核对与两个变异 | WP07 | P1 | No |
| T039 | SHACL 导出：钉死选项、逐项集合相等 | WP07 | P1 | No |
| T040 | 项目服务与接口：校验、两个指针、阶段与生命周期分离 | WP08 | P1 | No |
| T041 | 来源服务与接口：路径校验、探测、内容指纹、脱敏预览、上传写侧 | WP08 | P1 | Yes |
| T042 | `kernel/generate.py` 与 `services/generation.py`：数据驱动生成与 9 步映射 | WP08 | P1 | No |
| T043 | 快照落盘与项目指针：可复现、跨进程一致 | WP08 | P1 | No |
| T044 | 质量门与差异的服务和接口 | WP08 | P1 | Yes |
| T045 | 序列化下载、安全基线与性能 | WP08 | P1 | Yes |
| T046 | 步骤声明、计划校验、执行器协议与计划仓储 | WP09 | P1 | No |
| T047 | 扩展协议与运行仓储 | WP09 | P1 | No |
| T048 | 引擎主循环：逐步执行、游标、门与重试 | WP09 | P1 | No |
| T049 | 重启处置与恢复表的执行 | WP09 | P1 | No |
| T050 | 扫描器与线程池 | WP09 | P1 | No |
| T051 | 组装根：关键字注入与登记表 | WP09 | P1 | No |
| T052 | `eventbus.py`：先落库再下发、归属表与有界保留 | WP10 | P1 | No |
| T053 | `services/stream.py`：订阅、续传、按流的缺口判据与资源上限 | WP10 | P1 | No |
| T054 | `routes/events.py`：三个 SSE 端点 | WP10 | P1 | No |
| T055 | `workbench/src/api/sse.ts`：带鉴权头的流式读取客户端 | WP10 | P1 | Yes |
| T056 | 跨进程与多会话场景、既有测试 | WP10 | P1 | No |
| T057 | 运行事件汇：`services/run_events.py` | WP11 | P1 | No |
| T058 | 协议消息构建与七张卡片定义 | WP11 | P1 | No |
| T059 | 运行读取接口与工件预览 | WP11 | P1 | No |
| T060 | 视图模型与步骤轨迹组件 | WP11 | P1 | No |
| T061 | 产物卡片展示位与脱敏预览 | WP11 | P1 | No |
| T062 | 端到端、深链回放与演示 | WP11 | P1 | No |
| T063 | 路由登记、接口模块与项目列表页 | WP12 | P1 | No |
| T064 | 新建与项目设置表单（基础 IRI 校验） | WP12 | P1 | No |
| T065 | 流水线阶段与生命周期的独立展示 | WP12 | P1 | No |
| T066 | 来源登记、探测结果与脱敏预览 | WP12 | P1 | No |
| T067 | 端到端、首屏性能与可访问性 | WP12 | P1 | No |
| T068 | `repositories/terms.py`：术语映射仓储 | WP13 | P1 | No |
| T069 | `kernel/draft_ops.py`：可逆编辑的唯一入口 | WP13 | P1 | Yes |
| T070 | `services/draft.py`：编辑服务（规范化 → 质量断言 → 新快照 → 差异）与撤销 | WP13 | P1 | No |
| T071 | `routes/draft.py`：草稿读取、分页、编辑与撤销接口 | WP13 | P1 | No |
| T072 | `routes/terms.py`：术语映射的读取与人工命名 | WP13 | P1 | No |
| T073 | 路由登记、接口模块与类表 | WP14 | P1 | No |
| T074 | 属性表 | WP14 | P1 | No |
| T075 | 草稿编辑与被拒原因 | WP14 | P1 | No |
| T076 | 术语映射表 | WP14 | P1 | No |
| T077 | 质量报告页与快照时间线、草稿差异 | WP14 | P1 | No |
| T078 | 序列化下载、端到端与演示 | WP14 | P1 | No |
| T079 | 提案服务与依据版本 | WP15 | P1 | No |
| T080 | 审批服务与一次性执行授权 | WP15 | P1 | No |
| T081 | 唯一的执行函数 | WP15 | P1 | No |
| T082 | 发布动作 | WP15 | P1 | Yes |
| T083 | AST 导入门：只有一个执行入口 | WP15 | P1 | Yes |
| T084 | 事务纪律测试 | WP15 | P1 | Yes |
| T085 | 提案与审批的路由 | WP15 | P1 | No |
| T086 | 审批前暂停：`suspension.py` | WP16 | P1 | No |
| T087 | 五种唤醒：`wake.py` | WP16 | P1 | No |
| T088 | 计划指纹与重新计划：`replan.py` | WP16 | P1 | No |
| T089 | 转人工、接手完成与放弃：`handoff.py` | WP16 | P1 | Yes |
| T090 | 状态矩阵与等待期间重启 | WP16 | P1 | No |
| T091 | 运行控制接口：`routes/run_control.py` | WP16 | P1 | No |
| T092 | 用量与费用的数据模型、单价折算与用量仓储 | WP17 | P1 | Yes |
| T093 | 用量服务：每次尝试一行、成本条汇总与 `usage.updated` | WP17 | P1 | No |
| T094 | 预算服务：工作区总上限、项目本期预算与预算状态 | WP17 | P1 | No |
| T095 | 预算门：把预算检查接入运行引擎 | WP17 | P1 | No |
| T096 | 成本条接口、与后续包的衔接及既有测试 | WP17 | P1 | No |
| T097 | 场景脚本：六类运行驱动运行引擎 | WP18 | P1 | No |
| T098 | 夹具导出 | WP18 | P1 | No |
| T099 | 后端回放与事件结构哈希 | WP18 | P1 | No |
| T100 | 唯一的折叠函数：`fold.ts` | WP18 | P1 | No |
| T101 | 回放查看器 | WP18 | P1 | No |
| T102 | 端到端走查与演示留档 | WP18 | P1 | No |
| T103 | 工具注册表：`agent/tools.py` | WP19 | P1 | No |
| T104 | 对话模型封装与假模型：`kernel/llm.py`、`tests/workbench/agent/fakes/**` | WP19 | P1 | No |
| T105 | 对话接地与卡片计划：`agent/grounding.py`、`agent/card_plan.py` | WP19 | P1 | No |
| T106 | 计划预览：`agent/planner.py` | WP19 | P1 | No |
| T107 | 编排循环：`agent/orchestrator.py` | WP19 | P1 | No |
| T108 | 无模型脚本化助手：`agent/scripted.py` | WP19 | P1 | No |
| T109 | 创建运行与计划类接口：`routes/plans.py` | WP19 | P1 | No |
| T110 | 线程仓储与「每个运行一条线程」 | WP20 | P1 | No |
| T111 | 输入受理与按运行状态处置：`services/thread.py` | WP20 | P1 | No |
| T112 | 消息水位与产物卡片挂靠 | WP20 | P1 | No |
| T113 | 线程路由：`routes/threads.py` | WP20 | P1 | No |
| T114 | 线程水合：`console/thread/**` | WP20 | P1 | No |
| T115 | 输入框组件、端到端与演示留档：`console/composer/**` | WP20 | P1 | No |
| T116 | 审批卡骨架与三问渲染 | WP21 | P1 | No |
| T117 | 九态渲染与定时重取 | WP21 | P1 | No |
| T118 | 动作、按钮可用性与焦点 | WP21 | P1 | No |
| T119 | 回放驱动的九态走查与端到端 | WP21 | P1 | Yes |
| T120 | 三档宽度截图审查与演示留档 | WP21 | P1 | No |
| T121 | 队列与运行条的数据：`services/queue.py`、`routes/queue.py` | WP22 | P1 | Yes |
| T122 | 任务队列组件 | WP22 | P1 | Yes |
| T123 | 运行视图与凭据面板 | WP22 | P1 | No |
| T124 | 计划预览 | WP22 | P1 | Yes |
| T125 | 失败步骤的三问与转人工 | WP22 | P1 | Yes |
| T126 | 运行条与管理台侧板 | WP22 | P1 | No |
| T127 | 回放走查、窄屏退让与端到端 | WP22 | P1 | No |
| T128 | 决策模型客户端 `kernel/decision.py` | WP23 | P1 | Yes |
| T129 | 判断纪律 `agent/judgment.py` | WP23 | P1 | No |
| T130 | 判断记录与留痕 `services/judgment.py`、`repositories/judgments.py` | WP23 | P1 | Yes |
| T131 | 输入旁路的意图分流 `agent/intent.py` | WP23 | P1 | Yes |
| T132 | 术语映射建议 `agent/term_suggest.py` | WP23 | P1 | Yes |
| T133 | 调试接口、判断留痕界面、评测集与端到端 | WP23 | P1 | No |
| T134 | 「交给 AI…」：委托服务与入口 | WP24 | P2 | Yes |
| T135 | 「问这份数据」 | WP24 | P2 | Yes |
| T136 | AI 应用的筛选与地址 | WP24 | P2 | No |
| T137 | 视图状态的原状记录与撤销（后端） | WP24 | P2 | Yes |
| T138 | 统一的「AI」来源标记 | WP24 | P2 | Yes |
| T139 | 端到端、可访问性与演示 | WP24 | P2 | No |
| T140 | `kernel/ingest.py`：导入本体文件，保留原 IRI、导入声明与注释 | WP25 | P2 | No |
| T141 | 对账：有序判定树与「已建模 + 未建模 = 总数」 | WP25 | P2 | No |
| T142 | `kernel/shacl.py`：形状校验与可选引擎 | WP25 | P2 | Yes |
| T143 | 服务层：导入运行、校验运行、结果行与能力题 | WP25 | P2 | No |
| T144 | 路由：导入、对账读取、校验、能力题 | WP25 | P2 | No |
| T145 | `ImportCensus` 产物卡片与导入对账页 | WP26 | P2 | Yes |
| T146 | SHACL 校验页 | WP26 | P2 | Yes |
| T147 | 能力题页 | WP26 | P2 | Yes |
| T148 | 审计报告服务与路由（后端） | WP26 | P2 | Yes |
| T149 | 审计总览页与端到端用例 | WP26 | P2 | No |
| T150 | `kernel/grow.py`：确定性的生长候选与重复候选 | WP27 | P2 | Yes |
| T151 | `services/growth.py` + `routes/growth.py`：生长建议、重复判断与「转为提案」 | WP27 | P2 | No |
| T152 | `services/versioning.py` + `routes/versions.py`：版本比较、登记表与迁移 | WP27 | P2 | Yes |
| T153 | 前端：版本比较页与迁移页 | WP27 | P2 | Yes |
| T154 | 前端：生长建议与重复判断页 + 端到端用例 | WP27 | P2 | Yes |
| T155 | 权限清单 | WP28 | P2 | Yes |
| T156 | 预算条与提额 | WP28 | P2 | Yes |
| T157 | 逐步放权的服务 | WP28 | P2 | No |
| T158 | 逐步放权的界面 | WP28 | P2 | Yes |
| T159 | 治理页：策略查看与审计检索 | WP28 | P2 | Yes |
| T160 | 端到端、回放与演示 | WP28 | P2 | No |
| T161 | 建模治理：命名空间、命名规范、模块与导入关系 | WP29 | P2 | Yes |
| T162 | 需求登记与能力题关联 | WP29 | P2 | Yes |
| T163 | 对齐与受控词表检索 | WP29 | P2 | Yes |
| T164 | 交付包编排、清单与审批门 | WP29 | P2 | No |
| T165 | 前端：建模治理页、需求、对齐与词表检索 | WP29 | P2 | Yes |
| T166 | 前端：交付页与端到端用例 | WP29 | P2 | No |
| T167 | 任务模板：服务与路由 | WP30 | P2 | Yes |
| T168 | 运行结束小结：唯一计算处与接口 | WP30 | P2 | Yes |
| T169 | AI 发现：服务与路由 | WP30 | P2 | Yes |
| T170 | 前端：模板入口与结束小结 | WP30 | P2 | No |
| T171 | 前端：AI 发现条与端到端用例 | WP30 | P2 | No |
| T172 | `kernel/text_generate.py`：文本 → 带来源依据的草稿 | WP31 | P3 | Yes |
| T173 | `agent/dual_model.py`：交叉复核、辩论与一致性判定 | WP31 | P3 | Yes |
| T174 | 编排为一次运行、人工终裁与路由 | WP31 | P3 | No |
| T175 | `AuditReport` 产物卡片 | WP31 | P3 | Yes |
| T176 | 前端：文本驱动生成页、审计报告与终裁 | WP31 | P3 | No |
| T177 | 模型接入开关、假模型模式、虚构样例与端到端用例 | WP31 | P3 | No |
| T178 | `services/handoff.py`：为已发布版本准备 Explorer 的启动 | WP32 | P3 | Yes |
| T179 | `routes/explorer.py` 与「在 Explorer 中查看」入口 | WP32 | P3 | No |
| T180 | `semantica/workbench/mcp/`：只读的 MCP 出口 | WP32 | P3 | Yes |
| T181 | 既有行为前后一致、MCP 说明页与端到端用例 | WP32 | P3 | No |
| T182 | 验收记录骨架与成功标准逐条核对 | WP33 | P3 | Yes |
| T183 | 里程碑退出的核对用例：quickstart 的每条「预期」都有归属 | WP33 | P3 | No |
| T184 | 回放评测集固化 | WP33 | P3 | Yes |
| T185 | 上游既有测试前后一致与分发链路复验 | WP33 | P3 | Yes |
| T186 | 端到端验收、演示留档齐全性与验收记录定稿 | WP33 | P3 | No |

---

> 子任务完成以 `spec-kitty agent tasks mark-status` 写入的事件日志为准；本文件与各提示文件里的行都是参考行，不是复选框。
