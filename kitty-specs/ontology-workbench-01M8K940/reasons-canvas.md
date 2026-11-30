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
- 2026-11-30 — WP03 — `adopt-evidence` 保持「作者采用新依据版本」，与 rest-api.md 第 127 行写的「评审者」不一致 — 理由：评审者对提案是「决定」，不是「编辑」；让评审者替作者换依据会绕过作者对提案内容的责任。代码、守卫 docstring 与本条一致，REST 合同文档的更正待文档工作包（该行属 WP15 的路由与文档范围）。
- 2026-11-30 — WP03 — 页面提案「超时或停止后由作者重新提交」在 rest-api.md 第 176 行写的是 `POST /proposals/{id}/submit`，而迁移表里 `submit` 只从 `draft` 出发（评审 N4）——未改表 — 理由：把 `(timed_out, submit)`、`(stopped, submit)` 打开会让「重新提交」绕过 `continuer_allowed` 与「重新校验依据」两道守卫；「从这里继续」(`continue_run`) 已覆盖该场景并带完整守卫。该行属于 REST 文档措辞问题，待文档工作包更正为「重新提交即对停止/超时提案调用 continue」。
- 2026-11-30 — WP03 — D-09/D-10 的 13→9 阶段映射仍然没有实例，也没有认领的工作包（评审 N11 升级为待裁决项）— 理由：映射必须逐条对应外部方法论的公开文档，臆造违反 D-10；需要协调者裁决：由哪个工作包交付、以哪份公开文档为底本、如何在 C-004 下指名它。
- 2026-11-30 — WP03 — 评审 N15 的裁决：`submit_change_set` 与 `delete_class` 的 `required_role` 从 `modeler` 改为 `reviewer` — 理由：批准者必须持有 required_role 且不是作者；预置身份下建模者提案的批准者只能是评审者/发布者，`required_role: modeler` 使这两个 L2 动作在本地永远无人可批（rest-api.md「eligible_approvers 为空时批准不可用」成为死路）。提交者（作者）仍须是建模者，与 REST 合同一致。
- 2026-11-30 — WP03 — 评审 N2 的裁决：采纳新依据版本（adopt-evidence）保持作者限定，不改成评审者 — 理由见上（「决定」与「编辑」分职）；与 REST 合同的措辞冲突已记入上一条待文档更正。
- 2026-11-30 — WP03 — 评审更正提交额外触碰了清单外文件：`tests/workbench/domain/conftest.py` 与 `tests/workbench/domain/test_purity_runtime.py`（B2 运行时守卫）、`pyproject.toml`（`purity_probe` 标记注册）、WP01 拥有的 `tests/workbench/test_app_skeleton.py`（其两条用例编码了「WP03 未投递且无前端构建」，已改为显式空 `frontend_dir` 并期待真实 bootstrap 后 `identity_configured: true`）— 理由：评审 B2 要求的运行时审计钩子需要 conftest 承载；标记必须在 pyproject 注册；骨架测试的旧前提在本包投递后不再成立。
- 2026-11-30 — WP04 — Node 版本钉 `>=24 <27`（本机 26.5.0）— 理由：R-13 要求不沿用已过维护期的 Node 20；Node 24 与 26 是实施时仍在维护期的两条 LTS 线（Node 25 非 LTS），`engines` + `.npmrc` 的 `engine-strict` 双重钉住。
- 2026-11-30 — WP04 — 工具链版本：`@playwright/test` 与 `@axe-core/playwright` 按任务卡钉精确版本（1.65.1 / 4.14.1）；`axe-core` 4.14.1 作为显式 devDependency（a11y 脚本要读它的规则标签清单，不能只经 @axe-core/playwright 传递）；React 19.2.4、i18next 26 / react-i18next 17、Vite 6.4.4、TS ~5.9.3 与 plan 一致。
- 2026-11-30 — WP04 — 不创建 `workbench/vitest.config.ts`，单元测试用 Node 内置 test runner（tsx + jsdom + testing-library，与 Explorer 一致）— 理由：plan 明确规定内置 runner；归属清单里的 vitest.config.ts 与之矛盾（任务卡 Risks 已预料），按 plan 优先。实测内置 runner 满足全部 49 条用例，无环境或模块模拟障碍。
- 2026-11-30 — WP04 — `npm run test:shell` 用 glob（`tests/shell/*.test.ts(x)`）而不是目录参数 — 理由：Node 24+ 把目录参数当作模块路径解析（ERR_UNSUPPORTED_DIR_IMPORT），不再递归发现测试；glob 是内置 runner 的受支持形态。
- 2026-11-30 — WP04 — npm 安装脚本纪律的机制：`.npmrc` 开 `strict-allow-scripts=true` + `package.json` 的 `allowScripts`（esbuild/fsevents=false）— 理由：Q-09 的退路是 `ignore-scripts` + 逐包重建，但 npm 11 的 strict-allow-scripts 更精确：锁文件里每个带安装脚本的包必须有显式裁决，`npm ci` 直接失败，评审可以只看两处配置。两个带脚本包的裁决与理由写在 workbench/README.md（平台二进制由可选依赖提供，构建不依赖其脚本）。
- 2026-11-30 — WP04 — 侧栏在窄屏的折叠由样式表决定（`.sidebar` 在媒体查询内折叠），React 只管理抽屉开关 — 理由：折叠前的首帧与活体缩放时不能闪现宽侧栏（纯 React 状态要等 hydration/监听器），CSS 先行折叠、JS 只加抽屉。
- 2026-11-30 — WP04 — 概览页在语言切换时不重新取数 — 理由：数据与语言无关，文案在渲染期由 i18n 选择；重新取数让每次切换多发两个请求（e2e 的 (b) 同源/零错误断言因此收紧）。语言偏好仍按规格写入 `semantica.workbench.lang`。
- 2026-11-30 — WP04 — `src/styles/a2ui-tokens.css` 目前只映射 @a2ui/web_core 0.16.1 的基础变量组（背景/表面/文字/边框/主按钮），逐组件变量由 WP05 对照安装包补全 — 理由：变量清单要对着实际安装的包核（`npm pack` 取名），壳本身不渲染 A2UI 卡片；先把主题桥放在库里，WP05 只补不改语义 token。
- 2026-11-30 — WP04 — 端到端密钥经「仅属主可读的 Unix 套接字」从启动包装进程传给测试进程，而不是任务卡设想的「包装进程直接注入」— 理由：Playwright 的 `webServer` 命令与测试进程之间没有可注入的内存通道；文件违反「测试结束后临时工作区不残留明文密钥文件」；环境变量会被 `ps` 看到。套接字在应用就绪后才监听，测试结束即删除；trace/video/screenshot 全关，报告里无密钥。
- 2026-11-30 — WP04 — 修正提交额外触碰了清单外文件：`workbench/package.json` 的 test:shell glob（上条）；`tests/setup/workbench-command.d.mts`（.mjs 辅助模块的声明文件，tsc 对无类型 .mjs 导入报错）— 理由：glob 是 Node 26 的要求；声明文件是 tsc 严格模式对 `.mjs` 导入的要求，属测试基建。
- 2026-11-30 — WP04 — `workbench/scripts/lib/session.mjs` 从未被提交（根 `.gitignore` 忽略 `lib/`），事后改为 `scripts/support/`（lane-d `651b69f7`）— 理由：三轮评审都在文件存在的 working tree 里跑门禁，所以没发现；改名而不改根 `.gitignore`（上游文件）。
- 2026-11-30 — WP05 — `registry.json` 把已安装 Basic Catalog 的 18 个组件也列为「渲染端实现」（不只是领域卡片）— 理由：M0 的领域目录没有卡片，若注册表只列领域组件，「删掉一个实现即变红」（评审必做的变异、演示第 5–6 行）在本包就是空话；基础组件由宿主包装后确实由渲染端提供，列出来才能被一致性检查与处理器目录共同引用。清单与已安装包是否一致由 `registry.test.ts` 断言。
- 2026-11-30 — WP05 — 处理器用严格校验（`allowUnknownElements: false`），因此「声明了但没实现」的样本在校验处被整条拒收、两个通道各 1 次，DOM 占位由宿主根据错误通道渲染（声明类型从已安装包的固定文案里读出，`Unknown component type 'X' not found`）；渲染库自身的 `unknown-type` 节点路径只在宽松校验下出现 — 理由：任务卡要求「处理器错误通道一次、界面区域错误回调一次、DOM 出现 `data-a2ui-unknown`」，实测只有严格路径两通道都触发；宽松路径（只触发界面区域通道）由宿主的注册表扫描兜住，并用单测钉住。文案解析依赖精确锁版的包版本，解析规则有测试。
- 2026-11-30 — WP05 — Markdown 策略不用 `@a2ui/markdown-it` 的 `renderMarkdown`，而是用它封装的同一对库（markdown-it + DOMPurify）自行覆盖规则 — 理由：读已安装源码（0.2.4），`renderMarkdown` 只有 tagClassMap 一个选项，默认规则会渲染 `<img>` 与可点击的 `<a href>`，DOMPurify 走默认配置，表达不了「图片不渲染、链接不可导航」；任务卡预见了这一点（「表达不了就用自定义规则覆盖，并在活动日志写明依据」）。两条库作为直接依赖精确锁版。
- 2026-11-30 — WP05 — `catalog.json` 里声明了六个本地函数（任务卡 T024 说「只放骨架与领域文案」，T026 把函数实现在前端）— 理由：契约 §本地函数 的六个函数是 agent 可见的目录内容；不声明它们，「目录里每个函数都有实现」这条一致性检查在本包恒真。
- 2026-11-30 — WP05 — `catalog.json` 带四条种子领域文案（`a2ui.card.sampleData` / `openEvidence` / `copy` / `seeAll`）— 理由：每条文案两种语言都要有的检查需要非空样本；四条都是产物卡片通用的界面文案，WP11 起追加自己的。
- 2026-11-30 — WP05 — 手写卡片的消息只有一个定义：Python 导出的金标 `handwritten-card.json`，前端经构建期虚拟模块 `virtual:a2ui-samples` 读取；Node 单测用同样的 loader 钩子 — 理由：任务卡要求 Node 测试跑「应用自己的处理器工厂」吃金标样本，调试入口又要渲染同一张卡；两处各写一份必然漂移。
- 2026-11-30 — WP05 — 调试入口在路由表登记为 `/dev`（`nav: false`），同时任何地址带 `#dev` 都打开它 — 理由：任务卡写「只在地址带 `#dev` 时可达」并「在 router.tsx 登记为不进侧栏的入口」；WP04 的路由用路径段表示页面、哈希段表示状态，`#dev` 在 WP04 里只用于显示页脚的状态链接（保留）。导航（图标栏与侧栏）都只列 `nav: true` 的条目。
- 2026-11-30 — WP05 — 对 WP04 文件的清单外改动（任务卡允许的之外）：`src/main.tsx`（引入 `dev.css`）、`src/shell/AppShell.tsx`（导航只列 `nav` 条目；`#dev` 打开调试页）、`src/shell/shell.css` 与 `src/styles/base.css`（长哈希换行，修 375px 溢出）、`tests/setup/dom.mjs`（自定义元素需要的全局量与 `CSSStyleSheet.replaceSync` 空实现）、`tests/shell/*.test.tsx`（调试入口不在导航里、`#dev` 可达；i18n 参数袋补 `type/count/prefix`）、`scripts/a11y-scan.mjs`（矩阵加 `/dev`）、`tests/workbench/test_app_skeleton.py`（路由自动发现多了 `a2ui`）— 理由：都是接入本包所需的最小改动；WP04 的 49 条单测与 30 条端到端仍全绿。
- 2026-11-30 — WP05 — 调试页的代码块 674 kB（gzip 203 kB），超过 Vite 的 500 kB 提示线，未拆分 — 理由：这是 A2UI 渲染器本身的体量（Lit、zod、markdown-it、DOMPurify），只有 `#dev` 懒加载它，壳不受影响；拆分留给真正在主应用里渲染卡片的 WP11 去按需要做。
- 2026-11-30 — WP05 — **风险接受：zod 3.25.76 的 GHSA-mrhx-c7xc-m3w5（4 high，无修复路径）** — 理由：`@a2ui/react` 与 `@a2ui/web_core` 声明 `zod ^3.25.76`（`@a2ui/markdown-it` 不依赖 zod），越过的唯一办法是降到 `@a2ui/react` 0.8.0（大版本）。可达性（评审探针）：经应用自己的处理器工厂投递 20 万个未知类型或不合 schema 的组件，已安装处理器每条消息只报一个有界错误（`details` 恒 194 字符），不逐元素累积；代价约 0.9 秒停顿与约 280 MB 瞬时堆。协议消息只由服务端构建、同源、L0，M0 可接受。升级流程（plan R-1）加一步：每次升级 `@a2ui/*` 都重跑 `npm audit` 并重放该探针； advisory 有 3.x 修复版时立即升级。
- 2026-11-30 — WP05 — 清单外新增文件（评审 R4）：`workbench/scripts/support/a2ui-catalog.mjs`（构建期合并与哈希，Vite 配置与 Node 测试共用）、`workbench/scripts/support/a2ui-catalog.d.mts`（它的类型声明，tsc 严格模式对无类型 `.mjs` 导入报错）、`workbench/src/virtual/a2ui-catalog.d.ts`（`virtual:a2ui-catalog` / `virtual:a2ui-samples` 的类型声明——Vite 虚拟模块没有文件可推导类型）、`workbench/tests/setup/virtual-a2ui.mjs`（让 Node 测试也能解析这两个虚拟模块：启动时算出同样的字节，`module.registerHooks` 同步钩子）— 理由：T025 第 6 步允许实现者决定构建期哈希的做法；这些是该做法的基建，没有它们 tsc 与 Node 测试都跑不起来。原先的 `virtual-a2ui-hooks.mjs` 已并入 `virtual-a2ui.mjs`（改用同步钩子后不再需要独立线程文件）。
- 2026-11-30 — WP05 — 哈希等价改为「构造上成立」（评审 R2）：两侧的合并函数都拒绝浮点、绝对值超过 2^53−1 的整数与含孤立代理项的字符串，Node 侧再对原始文本扫一遍数字记号；Node 序列化器直接按码点排序拼 JSON 文本 — 理由：任务卡要求「任一侧改了合并或序列化规则，测试变红」，而原实现对整数样键、浮点等不等价，WP11 的卡片定义一旦带 `"minimum": 1.0` 就会出现与哈希无关的「目录哈希不一致」。入库的刁钻文档夹具让这条测试覆盖到发货样本之外；写夹具时还抓到了我自己第一版拒绝规则把所有 emoji 当成孤立代理项的真缺陷。
- 2026-11-30 — WP04 — 用户裁决（演示第 4 步）：左侧导航由「图标栏 + 侧栏」两栏改为**一栏可折叠**，默认展开「图标 + 名称」，可折叠为只有图标；窄于 980px 默认折叠、展开为浮层 — 理由：用户认为两栏多余，一栏两种状态足够；这是用户对自己产品的设计决定，DESIGN.md 的 Layout 一条随之改写（原文来自界面技能的后台布局默认值，属可被产品所有者覆盖的默认）。
