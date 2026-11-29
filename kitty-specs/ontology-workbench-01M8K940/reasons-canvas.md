# REASONS Canvas — Semantica-cn 本体建模工作台（ChatUI + A2UI）

> Mission: ontology-workbench-01M8K940
> Generated: 2026-11-29
> Charter activation: **未在宪章里正式启用**（`.kittify/charter/governance.yaml` 的 `doctrine.selected_*` 为空）。本画布是实现与评审的**参考层**，不是门；它与宪章冲突时以宪章为准，与规格/计划/契约冲突时以后者为准并更新本画布。
> 原则：链接而不复制。每一条都指向它的出处；工作包范围内的理由以各 WP 提示文件为准（`tasks/WPxx-*.md`）。

## Requirements
- Problem statement：在仓库内纯新增一个以项目为单位、状态可持久化、人在环上的本体建模工作台，把来源经确定性内核变成受治理的本体版本（[spec.md §Overview](../spec.md)）。
- Acceptance criteria：13 条用户旅程的验收场景（spec.md §User Scenarios）、77 条功能需求与 12 条非功能需求（spec.md §Requirements）、里程碑 M0–M4 的退出标准（spec.md §里程碑与退出标准）。
- Definition of done：14 条成功标准 SC-001…SC-014；有界面的工作包以「已向用户演示并留档」为完成条件（FR-124、C-010；`demos/<WP>/`）；每个工作包的完成定义写在其提示文件的「Definition of Done」一节。

## Entities
- 领域概念与关系：`data-model.md` 的 Entity 1–31（项目与两个指针、来源、术语映射、快照、质量报告、差异、提案与决定、执行授权、依据版本、运行/计划/步骤、线程/消息/事件、审计、身份与策略等）。
- 规范术语：[plan.md §提案状态机 前的术语约定](../plan.md)（停止时刻 = 截止时刻 = `deadline_at`；批准者 = 批准人）；[spec.md 产品原则 5](../spec.md)（surface / 界面区域 / 产物卡片）。规格里的用词是主叫法。

## Approach
- Selected strategy：单仓库内新增同级目录（后端 `semantica/workbench/`，前端 `workbench/`）；内核调用全部经过适配层；SQLite + 内容寻址工件库；任务台手写组件、产物卡片走 A2UI v1.0；运行在 L2/L3 步骤之前暂停（[plan.md §Summary](../plan.md)、§Architecture）。
- Tradeoffs considered：[plan.md §Key Tradeoffs](../plan.md)（22 条已定的取舍）与 §Risks（R-1…R-26）。

## Structure
- Code surfaces affected：[plan.md §Project Structure](../plan.md)（含「工作区布局与配置」与迁移命名）。
- Components and dependencies：[plan.md §Implementation Concern Map](../plan.md)（IC-01…IC-21）；工作包依赖图见 [tasks.md §Dependency & Execution Summary](../tasks.md) 与 `lanes.json`。
- Ownership boundaries：每个工作包提示文件 frontmatter 的 `owned_files` / `authoritative_surface`；跨包改动必须在提示里标「允许清单外的小改动」并写理由，且被改方必须是本包的依赖。

## Operations
- Ordered implementation steps：M0（WP01–WP05）→ M1（WP06–WP14）→ M2（WP15–WP24）→ M3（WP25–WP30）→ M4（WP31–WP33）；同一层内可并行。M2 的任务台必须先有 WP16/WP17 的引擎与预算暂停、再由 WP18 导出回放夹具，然后才搭界面。
- Test strategy：[plan.md §Test Strategy](../plan.md)（每条保证对应一个会失败的检查）；验证脚本见 [quickstart.md](../quickstart.md)；分析结论见 [analysis-report.md](./analysis-report.md)。

## Norms
- Coding/style：仓库 `CLAUDE.md`（开闭原则、`uv`、惰性导入、可选依赖守护、Conventional Commits、测试按模块运行）；界面规则见 spec.md C-008 与 `workbench/DESIGN.md`（WP04 交付）。
- Testing：pytest 按模块运行；大模型调用全部模拟并含「敌意假模型」；端到端只针对「构建产物 + 真实应用 + 临时工作区」；任务台界面由回放夹具驱动（spec.md NFR-005、NFR-011）。
- Observability：每个产物记录内核版本、适配层版本、参数与来源指纹（NFR-009）；审计带哈希链（I-6）。

## Safeguards
- Hard constraints and invariants：spec.md C-001–C-010；plan.md §Engineering Alignment 的 I-1…I-24。
- Security rules：NFR-004（路径穿越零容忍、密钥不进地址/日志/审计正文、模型输出永不作为原始超文本渲染、默认只监听回环地址并校验主机头与来源）。
- Performance limits：NFR-002、NFR-012；宪章的命令行 2 秒（`semantica-workbench --help`）。
- Things not to break：上游既有文件只允许改 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（I-7，允许清单另含两份 `.kittify` 文件）；对 `semantica.*` 内部模块的导入只在 `semantica/workbench/kernel/`（I-8）；风险级别只来自策略文件、模型不能降级（I-5）；审批类端点不经模型；被批准动作只从唯一的执行函数调用（FR-118）；`examples/fibo-lei/records/` 是真实企业记录，不得用作测试或示例数据（C-004）。

## Deviations (append-only)
- 2026-11-29 — WP01 — `uv.lock` 的差异不只是新增 `workbench` 组（那部分只有 10 行纯新增）：基线上的锁文件相对 `pyproject.toml` 本来就已过期（未改动前 `uv lock --check` 即失败），按 CI 钉死的 uv 0.13.7 重新生成时连带补上了其它依赖组早已声明的包与新的标记格式 — 理由：CI 的锁文件检查要求整体最新；`workbench` 组本身没有引入任何新的第三方包。
- 2026-11-29 — WP01 — 归属清单之外的改动：删除 `kitty-ops/01M8K8PGS19YS38DY1YM7HDVQA.jsonl`（规划阶段由工具误提交的运行日志） — 理由：上游零改动守卫在真实树上立刻报出它；仓库此前也清理过同类文件（cfbc5ceb）。
- 2026-11-29 — WP01 — 给后续工作包的接线约定（app.py 不再随工作包改动）：WP02 提供 `db.connection.open_workspace(settings)` 与 `close_workspace(settings)`；WP03 提供 `auth.bootstrap(settings)`、`auth.is_configured(settings) -> bool` 与 FastAPI 依赖 `auth.current_identity()` — 理由：接线点按名字惰性解析，模块未交付时安全跳过（身份则 fail-closed 返回 503）。
- 2026-11-29 — WP01 — 重新生成的锁文件里有一处版本变化：`tomlkit 0.15.1 → 0.14.0`（上游锁过期后由解析器重新定版，不属于 `workbench` 组） — 理由：与上一条同一原因，补记评审指出的遗漏。
- 2026-11-29 — WP01 — `test_packaging.py` 用文本检查代替 `uv lock --check`，也没有登记 `packaging` 标记 — 理由：测试不依赖外部工具版本，且登记标记要改 `pyproject.toml` 的 pytest 配置（超出 C-001 允许的三处改动）；锁文件的新鲜度由持续集成的 `uv lock --check` 负责。
- 2026-11-29 — WP01 — 打包变异同时删掉清单行与包数据行：实测单独删任一行，源码包与 wheel 仍然齐全（setuptools 会把包数据文件带进源码包，清单行又喂给 wheel） — 理由：两行是互为冗余的保险，测试如实反映这一点。
- 2026-11-29 — WP01 — 往 Starlette 的全局路径转换器表登记了名字 `nonapi`（仅接口模式与前端回退共用） — 理由：工作台只有一个应用，没有命名的归属问题；记录以便日后排查。
- 2026-11-29 — WP01 — 上游零改动守卫的允许清单从 `kitty-specs/` 收紧为 `kitty-specs/ontology-workbench-01M8K940/` — 理由：与计划 I-7 一致（评审建议）。
- 2026-11-29 — WP02 — 工作区多了一个 `tmp/` 目录（工件写入的临时文件，打开工作区时清空） — 理由：原子写入需要同一文件系统上的临时文件；计划的「工作区布局」段落只列了 `workspace.db`、`artifacts/`、`sources/`，在此补记而不回改计划。
- 2026-11-29 — WP02 — 连接以 `check_same_thread=False` 打开 — 理由：FastAPI 依赖在线程池线程之间交接连接；一个连接在同一时刻仍只属于一个逻辑工作单元（模块文档已写明）。
- 2026-11-29 — WP02 — FastAPI 依赖 `get_connection` 放在 `db/connection.py`，不在 `app.py` — 理由：WP01 已把 `app.py` 定为「不随工作包改动」的接线点；依赖与工作区同模块，应用层只通过 `app.state.workbench` 取用。
- 2026-11-29 — WP02 — 钩子约定补充：除 `open_workspace(settings)`、`close_workspace(settings)` 外，同一模块还提供 `current_workspace(root)`，`app.py` 用它填 `app.state.workbench`；WP01 钩子测试里的假模块按真实模块的表面对齐 — 理由：应用层需要拿到工作区对象；WP01 该测试的意图（投递即调用）不变，并多断言了一项。
- 2026-11-29 — WP02 — 首版模式建了 34 张表（任务卡写 Entity 1–30；数据模型在补救轮加到 31，`view_states` 即 Entity 31，另有 `event_counters`），迁移器自建 `schema_migrations` — 理由：以 `data-model.md` 为准。
- 2026-11-29 — WP02 — 仓储多了一个共享的行转换助手 `_many`；`Connection.execute/executemany/executescript` 的参数改为仅位置参数 — 理由：去掉 6 处 `type: ignore`，新增模块以零忽略通过 mypy。
- 2026-11-29 — WP02 — 下限版本的验证方式与任务卡设想不同：本机 CPython 3.13 的 `_sqlite3` 静态链接 SQLite 3.47.1，测试进程里加载不了旧库；改为编译官方 3.24.0 合并包，用其命令行壳执行迁移测试的全部 SQL（55 条建表语句、21 条唯一性、8 条只追加语句） — 理由：任务卡要求「在最低支持版本上各跑一次」；下限按实际用到的特性定为 3.24.0（UPSERT）加 JSON1。
- 2026-11-29 — WP02 — 变异验证发现并修正两处恒真断言（一条唯一性用例漏列报的是 NOT NULL，两处主键没有用例） — 理由：任务卡要求每条保证配变异验证；记录以免后续工作包照抄旧写法。
- 2026-11-29 — WP02（评审第 1 轮）— 模式加固：每个文本主键显式 `NOT NULL`；整数列的 `CHECK` 一律钉 `typeof(col) = 'integer'`（原先三个可空的步骤序号列没有任何检查）；`content_hash`、`fingerprint`、`entry_hash` 钉 64 位小写十六进制；`run_steps.seq >= 1`；`delegation_grants.per_run_cap >= 0`（原为 `>= 1`，比数据模型严） — 理由：SQLite 行表的非整数主键不隐含 `NOT NULL`、`CHECK (length(x))` 对 NULL 恒真、文本排在一切数字之上（`'abc' >= 1` 为真）；模式在本包被接受后不再可改，只能现在补。
- 2026-11-29 — WP02（评审第 1 轮）— 连接的写保护改成「只放行读」：`SELECT`、`VALUES`、`EXPLAIN` 与查询型 `PRAGMA` 之外一律要在 `immediate()` 内，游标同样受管，赋值型 `PRAGMA`、DDL、`WITH … DELETE` 与任何非立即的 `BEGIN` 都算写；连接设置用的三条 `PRAGMA` 走私有旁路 — 理由：按前缀识别写语句可以被游标、前导注释、CTE、DDL 与赋值型 `PRAGMA` 绕过（评审实测）。
- 2026-11-29 — WP02（评审第 1 轮）— `Repository._require_tx` 只认 `immediate()` 打开的立即事务（连接上的标志位），`BEGIN DEFERRED`、裸 `BEGIN`、`SAVEPOINT` 不算 — 理由：这一层承诺的是写锁，不是「SQLite 认为有事务」。
- 2026-11-29 — WP02（评审第 1 轮）— `app.py` 的改动超出任务卡允许的 5 行：取工作区的辅助函数、生命周期里把它挂到 `app.state.workbench`、关机时清掉 — 理由：钩子只拿到 settings，应用层需要工作区对象；关机后不得再有请求打开连接。评审同时要求 WP01 的钩子测试按真实模块表面对齐（已在首轮记录）。
- 2026-11-29 — WP02（评审第 1 轮）— 删除 `IdentityRepository.find_by_key_hash` — 理由：每个身份有自己的盐，按哈希值查找永远命中不了；留在那里只会让 WP03 在死方法上搭东西（评审提醒）。
- 2026-11-29 — WP02（评审第 1 轮）— `view_states` 按 `data-model.md` Entity 31 的完整列建表，任务卡只列了最小列集并写了「待 WP24 补列」 — 理由：数据模型在补救轮更新，以它为准，后续不再需要补列。工作区的 `tmp/` 目录名由本包定（文档只规定了 `artifacts/` 与 `sources/`），且不得是符号链接。
- 2026-11-29 — WP03 — 提案状态机多开了两条任务卡说「不开放」的迁移：`approved → stopped` 与 `proposed → adopt_evidence` — 理由：`data-model.md` 的迁移表明确列出前者（「执行前用户停止所属运行；授权作废」），后者来自同一张表的「等待或已批准期间依据有了新版本且用户采用」；任务卡自己规定以数据模型为准。`approved → rejected` 仍未开放。
- 2026-11-29 — WP03 — 输入旁路表里 `handed_off` 一行是补的（计划里没有这一行） — 理由：任何组合都要有定义；转人工的运行和 `paused` 一样在等人，按 `paused` 处置。
- 2026-11-29 — WP03 — `PolicyWatcher` 的文件读取改为注入（必填的 `read` 回调），`load_stage_map` 接收文本或字节而不是路径 — 理由：任务卡同时要求「domain 不读文件」和把这两个放进 domain；实际读文件发生在 `auth.bootstrap`（domain 之外），并新增守卫测试钉住「domain 只导入标准库、pyyaml 和纯哈希/标识符助手，且没有任何文件或数据库调用」。
- 2026-11-29 — WP03 — `app.py` 改了 5 行（任务卡允许的「不超过 5 行」范围内）：惰性接线点 `require_identity` 把请求和 `X-API-Key` 头转交给投递的依赖，而不是无参调用 `current_identity()` — 理由：FastAPI 依赖需要请求对象才能读头。没有为启动钩子改 `app.py`：WP01 已把 `semantica.workbench.auth.bootstrap` 列在启动钩子里，打印密钥默认走进程标准输出，无需再接线。
- 2026-11-29 — WP03 — WP01/WP02 的三个测试按「WP03 已投递」的状态更新（路由模块清单多了 `identity`；`require_identity` 的用例从「未投递时 503」改为「无密钥 401、未配置 503」，并保留一条「模块未投递时仍 503」的用例；工作区钩子测试里的身份数从 0 改为 3 个预置身份）；`conftest.client_factory` 返回的测试客户端在应用运行期间捕获启动输出 — 理由：这些测试编码的是「WP03 尚未投递」；预置密钥不能在测试运行时打印到标准输出。
- 2026-11-29 — WP03 — 多了一个 `domain/delegation.py`（任务卡的文件清单里没有） — 理由：T013 第 7 步要求「连续批准的计数在有一次拒绝后清零（放权阈值由决定记录派生）」，这条规则需要一处纯函数来落；放权授权本身的存储与开启接口仍在 WP28。
- 2026-11-29 — WP03 — 新增 `RolelessIdentity`：密钥有效但角色在签发后被清空的身份得到 403，而不是构造领域对象时抛错 — 理由：领域 `Identity` 要求至少一个角色；鉴权路径必须对这种行给出明确的拒绝。
- 2026-11-29 — WP03 — 没有随包提供任何阶段映射文件，只有说明 — 理由：任务卡要求映射按外部方法论的公开文档「实测后填写」，不臆造；D-10 的约束（13 阶段方法论只以映射表接入）由加载器的严格校验保证。
- 2026-11-29 — WP03 — 车道 lane-c 是手工建的（`git worktree add` 在 lane-b 的 `cb4c4611` 上），没有经过 `spec-kitty agent action implement` — 理由：该命令只认主检出，而主检出目前在 `main` 上；`lanes.json` 的登记与状态流转待主检出切回 `feature/ontology-workbench` 后补做。
