# Implementation Plan: Semantica-cn 本体建模工作台（ChatUI + A2UI）

**Branch**: `feature/ontology-workbench` | **Date**: 2026-11-29 | **Spec**: [spec.md](./spec.md)
**Input**: `kitty-specs/ontology-workbench-01M8K940/spec.md`（2026-11-29）；事实核查见 [research.md](./research.md)

> **分支契约**：规划与实现均在 `feature/ontology-workbench`（`branch_matches_target: true`），完成后合并回 `main`。

## Summary

在仓库内**纯新增**一个本体建模工作台：后端为新包 `semantica/workbench/`（FastAPI），前端为新目录 `workbench/`（React 19 + Vite，构建产物进包内 `semantica/workbench/static/`）。工作台自己拥有项目、快照、提案、审批、运行与审计的持久化（SQLite + 内容寻址工件库），不把 Explorer 的内存状态当权威源。所有对 Semantica 内核的调用都经过一个**适配层**：进入内核前归一化输入，离开内核后规范化输出并做自有质量断言，从而把已核实的内核缺陷（中文名 IRI 撞车、空值把数值变文本、对象属性在 SHACL 中静默丢失、顺序不稳定等）挡在工作台之外，并用金标测试钉住。界面分两层：手写的壳遵循后台界面技能的规则；每轮会变化的内容以 A2UI v1.0 的界面区域呈现，先由代码构建，再让模型以受目录约束的「卡片计划」参与组织，数字永远由服务端写入。治理上实现完整的「提案 → 审批 → 发布」，风险级别由人配置，审批卡九态齐备。

## Technical Context

**Language/Version**: Python `>=3.11.5,<3.14`（与仓库 `requires-python` 一致；本地 `.venv` 为 3.13.3）；TypeScript `~5.9.3`；Node 20（与持续集成为 Explorer 构建所钉版本一致；实施时核对是否仍处于 Active LTS）

**Primary Dependencies**: 后端——fastapi、starlette、uvicorn（下限与现有 `explorer` 依赖组一致）、pyshacl（复用现有 `shacl` 组）、pyoxigraph（复用现有 `tripletstore-oxigraph` 组）、pydantic（核心已有）、标准库 `sqlite3`；大模型接入复用 `semantica/llms`，提供商依赖按需加装（如 `llm-deepseek`）。前端——react `^19.2.4`、`@a2ui/react` 0.16.1、`@a2ui/web_core` 0.16.1、`@a2ui/markdown-it` 0.2.4（三者精确锁版）、zod `^3.25.76`、vite `^6.4.4`、i18next 与 react-i18next（与 Explorer 同版）。不引入界面组件库、对象关系映射、迁移框架或消息队列。

**Storage**: SQLite（标准库 `sqlite3`，WAL 模式）保存元数据与状态；内容寻址工件库保存快照、报告与导出文件（`<工作区根>/objects/<哈希前两位>/<哈希>`）；工作区根默认 `~/.semantica/workbench/`，环境变量 `SEMANTICA_WORKBENCH_ROOT` 可覆盖。仓库内的 `projects/` 是本地素材目录，不作运行时数据目录。

**Testing**: pytest 按模块运行，大模型调用全部以假实现注入；路由用 TestClient；前端用 Node 内置 test runner（tsx + jsdom + testing-library，与 Explorer 一致）测组件与消息处理器；Playwright 在真实浏览器中断言界面区域的 DOM 与 `--a2ui-*` 变量已渲染；用界面技能的 `shoot.py --widths 1440,768,390` 做截图审查；守卫测试断言上游文件零改动、适配层金标样本不回归。

**Target Platform**: macOS 与 Linux 开发机；浏览器为常青版（Chromium、Firefox、WebKit）。

**Project Type**: web（后端 + 前端），以新增同级目录落在单仓库内。

**Performance Goals**: 5 万实体规模的数据驱动生成端到端 p95 ≤ 60 秒；项目列表与类表首屏（本地）p95 ≤ 500 毫秒；对话流式首事件 ≤ 1 秒；`semantica-workbench --help` 冷启动 < 2 秒（宪章性能目标）。

**Constraints**: 规格 C-001–C-008。要点：上游文件零改动（仅 `pyproject.toml` 与 `uv.lock`）；默认只监听 127.0.0.1；除可选的大模型端点外不发起网络请求；前端构建产物随 wheel 分发，且不能被 Explorer 的构建清空（Explorer 的 `emptyOutDir: true` 会清空整个 `semantica/static/`）。

**Scale/Scope**: 本地单用户、多身份；本体规模至多数千类与属性（表格分页）；交互式运行至多 5 万实体，更大走后台运行；里程碑 M0–M4。

### 供应链安全（新增依赖）

- **注册表真实性**：Python 依赖只从 PyPI 解析，经 `uv lock` 进入锁文件（持续集成有 `uv lock --check`）；npm 依赖只从公共 npm 注册表安装并用 `npm ci` 按锁文件校验完整性；`@a2ui/*` 须核对发布者为官方组织（`a2ui-project`）。
- **包新鲜度**：`@a2ui/*` 三包按 2026-11-29 的最新版精确锁版（0.16.1 / 0.16.1 / 0.2.4，已用 `npm view` 复核）；SDK 仍是 0.x，升级前必须看变更日志；pyshacl 与 pyoxigraph 沿用仓库既有下限，不另行钉版。
- **安装脚本纪律**：默认拒绝安装期脚本。前端锁文件中带 `hasInstallScript` 的包必须等于评审过的允许清单；锁文件差异里出现新的带脚本包即为评审阻断项。
- **Node 版本**：使用持续集成为 Explorer 构建所钉的 Node 20；实施时核对 Active LTS 状态，若已退出 LTS 则在本计划的执行记录中写明并提请升级。
- **对抗性证据**：对上述安全相关决策的挑战与处置记录在 `research.md` 的「对抗性证据」一节。

## Charter Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪章条款 | 结论 | 说明 |
|----------|------|------|
| 只用项目声明的语言、框架与工具 | **有缺口，已申报** | A2UI 渲染包与 Playwright 是项目尚未声明的新工具，属宪章例外，见下方 Complexity Tracking 与「宪章例外」 |
| 变更可预测、可评审 | 通过 | 全部新增文件；对既有文件的改动限于 `pyproject.toml`（入口、依赖组、包数据各一处）与 `uv.lock` |
| 质量门（仅项目已声明的门） | 通过 | pre-commit（black/isort/flake8/mypy）、按模块的 pytest、Explorer 前端测试不受影响；核心依赖数守卫（22 个）不触发 |
| 至少一名聚焦评审人批准后合并 | 通过 | 走 Spec Kitty 的评审与合并门 |
| 命令行操作 2 秒内完成 | 通过 | 入口模块惰性导入；`--help` 不触发重量级导入 |
| 可运行于 macOS 与 Linux | 通过 | 无平台相关依赖 |
| 指令 1：规格、计划、任务、实现、评审保持一致 | 通过 | 规格 FR ↔ 关注点 IC ↔ 后续工作包的追溯在任务阶段以 `requirement_refs` 固化 |
| 测试标准「使用项目已声明的测试方式」 | 通过 | pytest + Node 内置 test runner，均为项目既有方式；Playwright 为新增，见例外 |

**宪章例外**（依据宪章「例外必须含理由与到期标准」）：

| 例外 | 理由 | 到期标准 |
|------|------|----------|
| E-1 `@a2ui/*` 渲染包 | 用户在调研笔记中明确选定 A2UI 作为界面协议；它不是框架而是一层协议渲染，且已有本地先例验证可跑通 | M4 收尾时复核：要么把 A2UI 写入项目宪章的技术栈声明，要么移除依赖 |
| E-2 Playwright | 界面技能的硬规则要求「在浏览器里读到 surface 的 DOM」才算完成；jsdom 无法计算样式变量与真实布局 | 同上 |
| E-3 `workbench` 可选依赖组 | 全部由仓库已有的依赖组与下限组成，未引入新的第三方包；仅申报新的组名 | 随第一版发布自动关闭 |

## Engineering Alignment

规划期间对规格与干系人意图的核对结论。标「默认」的条目对应 §待确认的规划决策，用户确认前按默认值设计。

**不变量**

- **I-1** 快照不可变；内容哈希基于规范形态（列表排序、剔除 `metadata.generated_at` 等易变字段）计算。
- **I-2** 一个提案恰好绑定一对哈希：依据的基线快照与目标快照。任一变化即令已有批准失效（「数据已变化」）。
- **I-3** 发布必须同时满足：提案已由**非作者**的评审者批准；两个证据哈希未变；目标快照的质量门以**已记录的阈值**通过；操作者具备发布者角色。
- **I-4** 界面上的任何数字都等于某份已存工件的字段值，由服务端计算；模型文本不填充任何数值字段。
- **I-5** 动作的风险级别只来自人工编写的策略文件；模型请求的级别一律忽略。
- **I-6** 每次状态迁移在同一数据库事务内写入审计事件。
- **I-7** 上游既有文件零改动（守卫测试）。
- **I-8** 对 Semantica 内核的调用只出现在适配层内；路由与服务层不得直接调用内核。

**状态迁移假设**

- 提案：见下方状态图。「最后两分钟」是由截止时间推导的显示态，「他人已处理」是由当前查看者推导的显示态；两者都不是持久化状态，因此九张卡面状态对应七个持久化状态加两个推导态。
- 运行：排队 → 运行中 →（等待批准）→ 完成｜部分完成｜失败｜已停止。进程异常退出后，重启时把残留的「运行中」标记为失败并保留已完成步骤。
- 项目生命周期：草稿 → 评审中 → 已批准 → 已发布；与流水线阶段（0–9）互不约束。

**对外可见事件**（经 SSE 下发）：`run.started`、`step.updated`、`tool.called`、`tool.completed`、`a2ui`（携带协议消息）、`message.delta`、`approval.required`、`approval.resolved`、`run.completed`、`run.failed`、`run.stopped`、`error`。每个事件带单调递增序号，客户端凭最后序号重连续传。

**默认假设**：见 §待确认的规划决策（首个闭环、A2UI 路线、首个真实项目、默认模型、持续集成接入）。

## Project Structure

### Documentation (this mission)

```
kitty-specs/ontology-workbench-01M8K940/
├── spec.md              # 规格（/spec-kitty.specify 产出）
├── plan.md              # 本文件（/spec-kitty.plan 产出）
├── research.md          # Phase 0：决策、理由与证据（含事实核查表）
├── data-model.md        # Phase 1：实体、关系、不变量、状态迁移
├── quickstart.md        # Phase 1：验证场景
├── contracts/           # Phase 1：REST、SSE 事件、A2UI 目录、内核适配保证
├── decisions/           # 规划决策登记（decision open/defer 产出）
├── research/            # 证据日志与来源登记（CSV）
└── traces/              # 任务追踪文件（工具摩擦、方法演化、设计决策）
```

### Source Code (repository root)

```
semantica/workbench/                    # 后端：新包（被 packages.find 的 semantica* 自动纳入）
├── __init__.py, __main__.py            # 惰性：只暴露 main
├── cli.py                              # semantica-workbench：serve（--host/--port/--workspace/--no-browser）
├── app.py                              # create_app()：生命周期、路由、静态挂载、鉴权依赖
├── settings.py                         # 环境变量 → 配置（工作区根、监听地址、身份、模型）
├── auth.py                             # 密钥 → 身份；本地身份切换；角色校验依赖
├── eventbus.py                         # 进程内发布/订阅，带序号与有界重放缓冲（供 SSE 续传）
├── db/
│   ├── connection.py                   # sqlite3 连接、WAL、事务助手
│   ├── migrations.py                   # 极简迁移器（schema_migrations 表 + 顺序 SQL）
│   └── migrations/001_init.sql         # 首个模式
├── repositories/                       # 每个聚合一个仓储
├── artifacts.py                        # 内容寻址工件库
├── domain/
│   ├── models.py                       # 数据类
│   ├── proposal_state.py               # 提案状态机与守卫
│   ├── risk_policy.py                  # L0–L3 策略加载与查询
│   ├── roles.py                        # 角色与职责分离
│   └── pipeline.py                     # 9 步流水线定义、外部阶段映射表
├── kernel/                             # 内核适配层（唯一直接 import 内核模块的地方）
│   ├── identify.py                     # ASCII 安全标识、标签映射、自铸 IRI
│   ├── normalize_in.py                 # 输入归一化
│   ├── canonical.py                    # 规范形态与内容哈希
│   ├── generate.py, ingest.py          # 生成与导入封装
│   ├── quality.py                      # 质量门 + 自有断言
│   ├── diff.py, grow.py                # 确定性差异、生长建议
│   ├── export.py, shacl.py             # OWL/SHACL/文档导出、数据图构建与校验
│   └── align.py                        # 对齐与词表（持久化三元组库）
├── services/                           # 用例：project、source、generation、quality、proposal、publish、export、run、conversation
├── agent/
│   ├── tools.py                        # 工具注册表（名称、参数 schema、风险级别、处理函数）
│   ├── orchestrator.py                 # 编排循环（无模型=脚本化；有模型=工具调用）
│   ├── grounding.py                    # 快照摘要 → 系统上下文
│   ├── card_plan.py                    # 「卡片计划」schema 与校验
│   ├── llm.py                          # semantica/llms 封装（显式 provider/model，可注入假实现）
│   └── dual_model.py                   # 生成者/审计者交叉复核（M4）
├── a2ui/
│   ├── catalog.json                    # 领域目录：前后端共用的唯一事实源
│   ├── builder.py                      # createSurface / updateComponents / updateDataModel 构建
│   ├── compile.py                      # 卡片计划 → 协议消息
│   └── consistency.py                  # 目录 ↔ 实现一致性清单
├── routes/                             # projects、sources、ontology、quality、proposals、exports、runs、conversations、catalog、events
├── policy/risk_policy.default.yaml     # 默认风险策略（人工可覆盖）
├── policy/stage_maps/*.yaml            # 外部方法论阶段 → 内置 9 步的映射
└── static/                             # 前端构建产物（包内目录，构建生成、不入库）

workbench/                              # 前端：新目录，与 explorer/ 平级
├── DESIGN.md                           # 界面技能要求的设计规范（预设、豁免、每页回答的问题）
├── package.json, package-lock.json, tsconfig.json, vite.config.ts
├── scripts/shoot.py, scripts/measure.js   # 取自界面技能资产
└── src/
    ├── main.tsx, App.tsx, router.tsx
    ├── styles/tokens.css, base.css     # 语义 token（取自界面技能的中性预设）
    ├── i18n/{en,zh}.json, index.ts
    ├── api/client.ts, api/sse.ts
    ├── features/projects/              # 项目列表、设置、来源
    ├── features/ontology/              # 类表、属性表、快照
    ├── features/quality/               # 质量报告、能力题
    ├── features/versions/              # 版本、差异、生长建议
    ├── features/runs/                  # 运行台：StepRow、TaskListItem
    ├── features/proposals/             # ApprovalCard（九态）
    ├── features/evidence/              # EvidencePanel（八种情况）
    ├── features/a2ui/                  # 会话级 MessageProcessor、A2uiSurface 宿主、领域组件实现、主题映射
    └── features/chat/                  # 对话入口（旁路）、脚本化助手模式

tests/workbench/                        # 后端测试，镜像包结构
└── guard/test_upstream_untouched.py    # 上游零改动守卫
```

**Structure Decision**: 采用「单仓库内新增同级目录」：后端是 `semantica` 下的新子包，前端是与 `explorer/` 平级的新目录。选它而不是扩展 Explorer，原因有三：Explorer 的路由、会话与界面都绑定在进程内存状态上，无法承接持久化与审批；开闭原则要求不侵入上游文件；两者并行可以让 Explorer 保持零风险。前端构建产物放在**包内** `semantica/workbench/static/` 而不是 `semantica/static/workbench/`，因为 Explorer 的构建会清空 `semantica/static/`，且现有包数据模式不包含子目录。

对既有文件的改动清单（规格 C-001 允许范围内）：

| 文件 | 改动 | 理由 |
|------|------|------|
| `pyproject.toml` | `[project.scripts]` 增 `semantica-workbench`；`[project.optional-dependencies]` 增 `workbench`；`[tool.setuptools.package-data]` 增 `"semantica.workbench"` 一行 | 入口、可选依赖、包内静态与数据文件的分发 |
| `uv.lock` | `uv lock` 重新生成 | 持续集成有 `uv lock --check` |
| `semantica/workbench/.gitignore`（新文件） | 忽略 `static/` | 构建产物不入库，且不改上游 `.gitignore` |

## Architecture

### 容器与组件（C4 Container，最小够用）

```mermaid
flowchart LR
  subgraph B["浏览器：手写壳"]
    Shell["路由 / 侧栏 / 输入框"]
    MP["MessageProcessor v1.0（每会话一个）"]
    Surf["A2uiSurface + 领域组件实现"]
    Shell --> MP
    MP --> Surf
  end
  subgraph S["semantica/workbench（FastAPI）"]
    API["REST 路由"]
    SSE["SSE 事件流"]
    Svc["服务层（用例）"]
    Agent["编排器 + 工具注册表 + 风险策略"]
    Compiler["卡片计划 → 协议消息 + 数据写入"]
    Kernel["kernel 适配层"]
    Store[("SQLite + 工件库")]
    API --> Svc
    API --> Agent
    Agent --> Svc
    Agent --> Compiler
    Svc --> Kernel
    Svc --> Store
    Compiler --> SSE
    Svc --> SSE
  end
  Up["Semantica 内核：ontology / ingest / change_management / llms"]
  LLM["大模型（可选）"]
  Shell -->|"REST"| API
  SSE -->|"事件 + 协议消息"| MP
  Kernel --> Up
  Agent --> LLM
```

要点：

- **适配层是唯一边界**。路由与服务只认工作台自己的数据类；内核的字典形态只在 `kernel/` 内出现。
- **两条上行路径**。卡片上的动作分两类：需要判断下一步的走对话（新一轮）；审批、拒绝、修改请求直达 REST，不经模型。结果通过 SSE 事件回推，更新同一张卡。
- **无模型可运行**。编排器有两种驱动：脚本化（确定性模板选择工具）与模型驱动。两者产出同样的事件流与协议消息，因此前端与测试不依赖模型。
- **SSE 而非 WebSocket**。需求是服务端到客户端的单向流式推送；SSE 自带断线重连与 `Last-Event-ID`，比 Explorer 的 WebSocket 方案少一半协议代码。

### 提案状态机

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> proposed: 提交，建模者
  proposed --> approved: 批准，评审者且非作者
  proposed --> rejected: 拒绝
  proposed --> revised: 要求修改
  proposed --> stale: 依据快照变化
  proposed --> timed_out: 超时，默认 15 分钟
  proposed --> stopped: 用户停止
  approved --> stale: 证据变化
  approved --> published: 发布，发布者，证据未变
  revised --> draft
  rejected --> draft
  stale --> draft
  published --> [*]
  timed_out --> [*]
  stopped --> [*]
```

显示态映射：「等待」= `proposed` 且距截止 > 2 分钟；「最后两分钟」= `proposed` 且 ≤ 2 分钟；「他人已处理」= 终态或 `revised` 且当前查看者不是操作者。

### 对话轮次序列

```mermaid
sequenceDiagram
  participant U as 用户
  participant S as 壳
  participant P as MessageProcessor
  participant B as 后端
  participant O as 编排器
  participant K as 工具
  U->>S: 输入请求
  S->>B: POST turns，带渲染端能力与界面数据
  B->>O: 启动运行
  loop 每一步
    O->>K: 调用工具
    K-->>O: 事实数据
    O-->>B: 事件 + updateDataModel + createSurface
    B-->>S: SSE 流式下发
    S->>P: 逐条处理消息
    P-->>S: 界面区域创建与数据更新
  end
  B-->>S: run.completed
  U->>S: 点击卡片动作
  S->>B: 审批类动作直达 REST
  B-->>S: approval.resolved，更新卡片
  P-->>B: 消息被拒收时回传 error
```

## 待确认的规划决策

以下决策已登记在决策账本中（状态：推迟确认）。规划按括号内的默认值推进；用户确认或推翻后，只需改动对应条目及受影响的关注点。

- 首个价值闭环（默认：M0 最薄地基 + M1 数据驱动生成；对话在 M2）。[NEEDS CLARIFICATION: 首个价值闭环选哪条] <!-- decision_id: 01M8K9F7DFGV572F2H9DE5PVFE -->
- A2UI 路线（默认：两段式——先由代码构建界面消息，再由服务端把模型的卡片计划编译为协议消息；不引入 agent SDK）。[NEEDS CLARIFICATION: A2UI 采用哪条路线] <!-- decision_id: 01M8K9F8AG4860SASPQ0FJV980 -->
- 首个真实项目（默认：返利本体套件作为 M3 现成本体审计的验收项目，不作 M1 输入）。[NEEDS CLARIFICATION: 返利本体套件是否作为首个真实项目] <!-- decision_id: 01M8K9F99GBB6AGS7BXNKVP5FS -->
- 默认模型（默认：沿用先例的 DeepSeek JSON 模式；仅影响 M2 的配置默认值）。[NEEDS CLARIFICATION: 默认大模型提供商与模型] <!-- decision_id: 01M8K9FA5WFJZBNM2E3HW1KXP1 -->
- 持续集成接入（默认：不改动上游工作流；只新增一个独立工作流跑工作台测试）。[NEEDS CLARIFICATION: 是否接入 CI 与发布的 wheel 构建] <!-- decision_id: 01M8K9FB281YSAV1WEWRND3PB8 -->

## Complexity Tracking

*Fill ONLY if Charter Check has violations that must be justified*

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `@a2ui/*` 渲染包（宪章未声明） | 规格要求每轮变化的内容以 A2UI 界面区域呈现，目录是 agent 与渲染端之间的契约 | 自定义卡片协议等于重新发明一个没有目录校验的声明式界面协议，且失去官方目录与工具链 |
| Playwright（宪章未声明） | 界面技能规定「只看到 HTTP 200 不能报告完成」，必须读到真实 DOM 与样式变量 | jsdom 不计算样式变量与布局，无法满足该规则 |
| 自建 SQLite 持久化（项目既有存储都是各模块自带的轻量存储） | 提案、审批与审计需要事务一致性；重启不能丢状态 | 沿用先例的 JSON 文件无法保证并发与事务完整性；复用 Explorer 内存状态违背规格 FR-091 |
| SSE 事件流（仓库内无先例） | 规格要求流式返回每一步进度并支持断线续传 | 复用 Explorer 的 WebSocket 需要自实现重连与续传，且其信封协议绑定图变更语义 |

## Implementation Concern Map

*关注点不是工作包，也不可执行；`/spec-kitty.tasks` 会把它们翻译成工作包。*

### IC-01 — 包骨架、入口与打包

- **Purpose**: 让工作台能以一条命令安装、启动，且构建产物随 wheel 分发而不与 Explorer 冲突。
- **Relevant requirements**: FR-090、FR-093、NFR-007、NFR-008、C-001、C-005
- **Affected surfaces**: `semantica/workbench/{__init__,__main__,cli,app,settings}.py`、`pyproject.toml`、`uv.lock`、`semantica/workbench/.gitignore`、`workbench/vite.config.ts`
- **Sequencing/depends-on**: none
- **Risks**: 包数据模式漏掉子目录导致 wheel 里没有前端产物；`uv lock` 未同步使持续集成失败；入口模块顶层导入重量级依赖拖慢 `--help`。

### IC-02 — 持久化层

- **Purpose**: 提供事务一致、重启不丢的状态存储，以及按内容寻址的不可变工件库。
- **Relevant requirements**: FR-040、FR-091、NFR-003
- **Affected surfaces**: `semantica/workbench/db/**`、`repositories/**`、`artifacts.py`
- **Sequencing/depends-on**: IC-01
- **Risks**: 迁移器过简导致后续模式演进困难（用顺序 SQL + 版本表缓解）；SQLite 单写者在长运行期间阻塞界面写入（运行在工作线程中执行，写事务保持短小）。

### IC-03 — 领域模型与状态机

- **Purpose**: 把项目的双状态、提案的九态、风险策略、角色与审计规则做成纯 Python 可全量单测的模块。
- **Relevant requirements**: FR-004、FR-050、FR-051、FR-053、FR-054、FR-064、FR-092
- **Affected surfaces**: `semantica/workbench/domain/**`、`policy/**`
- **Sequencing/depends-on**: none（与 IC-02 并行，接口先约定）
- **Risks**: 把「最后两分钟」「他人已处理」误做成持久化状态；角色规则散落在服务层而不是集中在状态机守卫。

### IC-04 — 内核适配层：输入侧

- **Purpose**: 在进入内核前消除已核实的输入侧缺陷：中文名的 IRI 撞车与属性名折叠、空值污染类型推断、关系名与字段名同名导致整次失败、原始类型名不匹配、集合顺序不稳定。
- **Relevant requirements**: FR-010、FR-011、NFR-001
- **Affected surfaces**: `semantica/workbench/kernel/{identify,normalize_in}.py`、`tests/workbench/kernel/`
- **Sequencing/depends-on**: none
- **Risks**: ASCII 化策略（直译、拼音、哈希）影响可读性与稳定性，需要确定性映射并在标签中保留原文；上游行为变化让金标样本失效（这正是守卫的目的，不得改期望值来过关）。

### IC-05 — 内核适配层：输出侧

- **Purpose**: 在离开内核后得到稳定、可比较、可导出的规范形态，并以自有断言取代不可信的内置「通过」标志。
- **Relevant requirements**: FR-012、FR-013、FR-014、FR-030、FR-041、FR-062
- **Affected surfaces**: `semantica/workbench/kernel/{canonical,quality,diff,export}.py`
- **Sequencing/depends-on**: IC-04
- **Risks**: 对象属性在 SHACL 导出中被静默丢弃，必须由断言「导出前后的属性数一致」兜住；差异算法对改名与删除再新增的区分。

### IC-06 — 生成、导入与运行编排

- **Purpose**: 把来源变成草稿的全过程做成可留痕的运行：探测、9 步流水线事件、快照落盘、运行记录。
- **Relevant requirements**: FR-002、FR-003、FR-020、FR-021、FR-022、FR-042
- **Affected surfaces**: `semantica/workbench/kernel/{generate,ingest,grow}.py`、`services/{source,generation,run}.py`
- **Sequencing/depends-on**: IC-02、IC-05
- **Risks**: 大来源阻塞事件循环（运行放线程池）；内核引擎默认会构造大模型客户端并告警，数据驱动路径必须显式关闭。

### IC-07 — A2UI 目录与消息构建

- **Purpose**: 定义本体建模专用的领域目录，并让服务端成为协议消息与数据的唯一书写者。
- **Relevant requirements**: FR-073、FR-074、FR-075、C-002
- **Affected surfaces**: `semantica/workbench/a2ui/**`、`workbench/src/features/a2ui/**`
- **Sequencing/depends-on**: none
- **Risks**: 目录承诺了渲染端没有的实现（唯一不可犯的错）；处理器的协议版本选项默认不是 1.0，必须显式设置；0.x 接口变动。

### IC-08 — 前端壳与设计规范

- **Purpose**: 按后台界面技能建立可交付的壳：设计规范先行、语义 token、五态七态、国际化、可访问性。
- **Relevant requirements**: FR-080、FR-082、FR-083、NFR-006、C-008
- **Affected surfaces**: `workbench/DESIGN.md`、`workbench/src/{App.tsx,router.tsx,styles/**,i18n/**,features/{projects,ontology,quality,versions}/**}`
- **Sequencing/depends-on**: IC-01
- **Risks**: 先写组件后补状态矩阵；对话入口做成常驻侧栏遮挡项目内容；中文与英文资源键不一致导致构建失败（沿用 Explorer 的强约束做法）。

### IC-09 — 会话级渲染与对话传输

- **Purpose**: 每个会话一个消息处理器，SSE 流式送达，断线可续传，被拒收的消息回传错误。
- **Relevant requirements**: FR-070、FR-071、FR-072、FR-078
- **Affected surfaces**: `semantica/workbench/{eventbus.py,routes/conversations.py,routes/events.py,services/conversation.py}`、`workbench/src/api/sse.ts`、`workbench/src/features/a2ui/**`
- **Sequencing/depends-on**: IC-07、IC-08
- **Risks**: 代理或服务器缓冲导致事件不到达（关闭缓冲并加心跳）；重放缓冲无界（设上限并丢弃过期）；多标签页共享会话时的序号错乱。

### IC-10 — 智能体编排与接地

- **Purpose**: 让模型在可信工具之上工作：工具带风险级别，系统上下文含当前快照摘要，输出是受校验的卡片计划。
- **Relevant requirements**: FR-074、FR-075、FR-076、FR-077
- **Affected surfaces**: `semantica/workbench/agent/**`
- **Sequencing/depends-on**: IC-06、IC-07、IC-09
- **Risks**: 结构化输出在自定义接口地址下不生效（自带校验与修复循环，重试有上限）；模型把审批动作当作可调用工具（审批工具不注册给模型）；接地摘要超出上下文预算（按规模截断并标注）。

### IC-11 — 审批与发布体验

- **Purpose**: 把规格 US3 做成完整的治理闭环：审批卡九态、三问的数据由后端计算、职责分离、完整应用增改删、运行台与凭据面板。
- **Relevant requirements**: FR-050–FR-056、FR-081、FR-064
- **Affected surfaces**: `semantica/workbench/services/{proposal,publish}.py`、`domain/proposal_state.py`、`workbench/src/features/{proposals,runs,evidence}/**`
- **Sequencing/depends-on**: IC-03、IC-05、IC-08
- **Risks**: 发布的原子性（版本登记、工件写入、审计必须在同一事务或可补偿的顺序内）；审批期间证据变化的判定依赖哈希稳定性（IC-05）。

### IC-12 — 现成本体审计、演化与治理

- **Purpose**: 支撑手里已有本体的团队：导入、结构检查、SHACL 校验、能力题、版本与差异、生长建议、命名与模块、对齐与词表。
- **Relevant requirements**: FR-021、FR-031、FR-032、FR-043、FR-060、FR-061、FR-063
- **Affected surfaces**: `semantica/workbench/kernel/{ingest,shacl,grow,align}.py`、`services/**`、`workbench/src/features/{quality,versions}/**`
- **Sequencing/depends-on**: IC-05、IC-06
- **Risks**: 大型词表（仓库内 FIBO 全量约 146 MB）不能整体载入浏览器，需要按模块懒加载；校验引擎缺失时必须明确提示而不是静默跳过。

### IC-13 — 文档驱动生成与双模型协同

- **Purpose**: 让业务描述也能变成草稿：生成者与审计者交叉复核，分歧交人终裁。
- **Relevant requirements**: FR-023、FR-024
- **Affected surfaces**: `semantica/workbench/agent/{dual_model,llm}.py`、`kernel/generate.py`
- **Sequencing/depends-on**: IC-10
- **Risks**: 内核的文本生成路径没有默认模型且未经核实可靠，必须显式传入提供商与模型并在适配层兜底；中文文档里模板编号有不一致（H、I 未定义），以 A–G 为准。

### IC-14 — 交付与衔接

- **Purpose**: 让本体「能被别人用」：带清单的交付包、Markdown 文档、到 Explorer 的深链、给外部智能体的 MCP 出口。
- **Relevant requirements**: FR-062、FR-060、FR-061、US10
- **Affected surfaces**: `semantica/workbench/kernel/export.py`、`services/export.py`、新增的 MCP 资源模块
- **Sequencing/depends-on**: IC-05、IC-11、IC-12
- **Risks**: Explorer 要求启动时必须有图文件且其界面不携带密钥，深链只在本地匿名模式下可用，需在界面上如实说明；MCP 出口有两个不一致的服务器实现，以新增模块的方式暴露而不改动它们。

### IC-15 — 验证与质量门

- **Purpose**: 让「完成」可被客观判定：适配层金标、状态机全覆盖、端到端浏览器断言、截图审查、上游零改动守卫、性能基准。
- **Relevant requirements**: NFR-001、NFR-002、NFR-005、NFR-006、NFR-008、SC-001–SC-009
- **Affected surfaces**: `tests/workbench/**`、`workbench/tests/**`、`workbench/e2e/**`
- **Sequencing/depends-on**: 贯穿全部关注点
- **Risks**: 端到端测试依赖浏览器二进制的可用性；截图审查是人工门，需要在工作包的完成定义里写明。

## Key Tradeoffs

| 决策 | 选择 | 放弃的方案 | 理由 |
|------|------|-----------|------|
| 工作台落点 | 仓库内新增同级目录 | 扩展 Explorer；独立仓库 | 开闭原则；Explorer 绑定内存状态；独立仓库会割裂对内核的进程内调用与中文文档 |
| 前端产物位置 | 包内 `semantica/workbench/static/` | `semantica/static/workbench/` | Explorer 构建会清空共享目录；包数据模式不含子目录 |
| 界面样式 | 语义 token + 手写组件，不用组件库 | 沿用先例的 MUI | 界面技能的 token 是 CSS 变量，`--a2ui-*` 可直接映射；原生 HTML 优先；减少依赖面 |
| 状态存储 | 标准库 SQLite + 顺序迁移 | 复用内核某模块自带的 SQLite 存储 | 那些存储的模式是各自的领域专用，且非公开契约 |
| 协议消息书写者 | 服务端 | 模型直出协议消息 | 服务端持有事实数据；协议错误面最小；先例已验证后端白名单可控 |
| 审批路径 | 直达 REST | 经对话轮次 | 模型不得出现在审批链路上（风险不可被模型降级） |
| 内核缺陷处理 | 适配层兜住 + 金标钉住 | 修改上游 | 开闭原则；上游合并零冲突 |

## Risks & Mitigations

| # | 风险 | 可能性 | 影响 | 缓解 |
|---|------|--------|------|------|
| R-1 | A2UI 的 0.x 接口在升级时变动 | 中 | 中 | 精确锁版；协议交互集中在 `features/a2ui` 与 `a2ui/`；升级前读变更日志并重放对话 |
| R-2 | 与上游合并时内核行为变化 | 中 | 高 | 适配层金标测试 + 上游零改动守卫；失败时修适配层而非改期望值 |
| R-3 | 范围过大（M0–M4） | 高 | 中 | 里程碑各有退出标准；M3、M4 可在不改规格的前提下拆为后续 mission |
| R-4 | 产物打包遗漏（wheel 中无前端） | 中 | 高 | 安装后冒烟测试断言 `index.html` 存在；包数据模式显式列出 |
| R-5 | Explorer 深链受鉴权与启动参数限制 | 高 | 低 | 仅在本地匿名模式提供；界面如实标注限制 |
| R-6 | SSE 被中间层缓冲 | 低 | 中 | 关闭缓冲、定期心跳、带序号的重放缓冲（有界） |
| R-7 | 模型结构化输出不稳定 | 中 | 中 | 校验与修复循环、重试上限、失败回退文字并明确标注 |
| R-8 | 大词表拖慢界面 | 中 | 中 | 按模块懒加载；只把摘要送进浏览器 |
| R-9 | 长运行阻塞界面写入 | 中 | 中 | 运行放线程池；写事务短小；SQLite WAL |
| R-10 | 示例或夹具混入真实企业与单号 | 低 | 高 | 所有夹具虚构并在文档标注；评审清单固定一项 |
| R-11 | 文档漂移（中文文档锚定旧版本内核） | 高 | 低 | 以代码核查为准；文档中的模板与阶段编号不一致处在适配层注释里写明 |

## Test Strategy

- **适配层**：金标夹具覆盖中文类型与字段、空值、同名冲突、对象输入、小样本门槛、哈希种子差异（`PYTHONHASHSEED=0/1/2`）；断言导出前后的属性数一致。
- **状态机**：对每条迁移做表驱动测试，覆盖全部非法迁移与角色不符的情形；超时与证据变化用可注入的时钟。
- **服务与路由**：临时工作区目录 + TestClient；重启恢复用「关闭连接、重新打开、断言状态完整」模拟。
- **前端**：组件五态七态；消息处理器对每类领域消息的渲染；目录一致性测试读取同一份 `catalog.json`，断言每个组件与函数都有实现。
- **端到端**：Playwright 打开页面、走完「建项目 → 生成 → 质量 → 快照 → 导出」（无模型），断言 surface 的 DOM 存在、`--a2ui-*` 有值、控制台无错误。
- **守卫**：`tests/workbench/guard/test_upstream_untouched.py` 以基线提交为参照，断言允许清单之外的既有文件无差异；既有 Explorer 与内核模块的测试结果前后一致。
- **人工门**：审批卡九态与步骤行八态在 1440/768/390 三档宽度下的截图审查，写入相关工作的完成定义。

## Rollout

1. **M0**：包骨架、持久化、领域模型、前端壳、A2UI 无模型接入验证。退出：一条命令启动；重启后项目仍在；浏览器里渲染出一张手写卡片。
2. **M1**：适配层、生成与快照、领域目录第一批、项目与本体页面。退出：US1、US2 全部验收场景通过（无模型）。
3. **M2**：流式对话、编排器、提案/审批/发布、运行台。退出：US3、US4 通过。
4. **M3**：导入与审计、SHACL、版本/差异/生长、治理与交付包。退出：US5、US6、US8、US9 通过。
5. **M4**：文本驱动与双模型、Explorer 深链、MCP 出口、整体收尾。退出：US7、US10 通过，全部成功标准满足。

每个里程碑结束执行一次宪章复核；例外 E-1、E-2 在 M4 收尾时裁决去留。
