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
