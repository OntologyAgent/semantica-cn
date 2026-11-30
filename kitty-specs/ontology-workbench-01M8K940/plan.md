# Implementation Plan: Semantica-cn 本体建模工作台（ChatUI + A2UI）

**Branch**: `feature/ontology-workbench` | **Date**: 2026-11-29（同日经三轮对抗性挑战、用户逐项确认与按 `ai-admin-ui` 任务台模型的人在环上返工） | **Spec**: [spec.md](./spec.md)
**Input**: `kitty-specs/ontology-workbench-01M8K940/spec.md`；事实核查见 [research.md](./research.md)，挑战与复核结论见其 §对抗性证据

> **分支契约**：规划与实现均在 `feature/ontology-workbench`（`branch_matches_target: true`），完成后合并回 `main`。

## Summary

在仓库内**纯新增**一个本体建模工作台：后端为新包 `semantica/workbench/`（FastAPI），前端为新目录 `workbench/`（React 19 + Vite，构建产物进包内 `semantica/workbench/static/`）。工作台自己拥有项目、快照、提案、审批、运行、事件与审计的持久化（SQLite + 内容寻址工件库），不把 Explorer 的内存状态当权威源。所有对 Semantica 内部模块的调用都经过一个**适配层**：进入内核前归一化输入，离开内核后规范化输出、做自有质量断言；导出前构造导出视图，导出后做两道核对（标识符逐一相等、重新导入后哈希相同）；导入以「已建模 + 未建模 = 总数」对账。界面分三层：管理台页面按后台界面技能的规则手写；**任务台**是人在环上的主界面——任务队列、步骤轨迹、审批卡、凭据栏、成本条与输入旁路，全部是由运行记录与事件渲染的手写组件；每一步的**产物卡片**以 A2UI v1.0 呈现，由模型按上下文组合。对话是旁路：任务台没有聊天记录流，输入框只做「再说一件事」。运行在 L2/L3 步骤之前**暂停**等人拍板：批准后以批准者身份执行该步骤并继续，「改一下」则按新参数重新计划，「拒绝」则跳过，超时或停止后可以「从这里继续」。治理上：身份只认密钥，风险级别只来自策略文件，审计带哈希链，「依据是否变化」由项目指针与依据版本判定。

## Technical Context

**Language/Version**: Python `>=3.11.5,<3.14`（与仓库 `requires-python` 一致；本地 `.venv` 为 3.13.3）；TypeScript `~5.9.3`；Node 取实施时仍受支持的 LTS 线并钉版（本机为 Node 26.5.0 / npm 11.17.0；仓库 CI 为 Explorer 钉的 Node 20 已过维护期，接入 CI 时需一并处理）

**Primary Dependencies**: 后端——fastapi、starlette、uvicorn（下限与现有 `explorer` 依赖组一致）、pyshacl（复用现有 `shacl` 组）、pyoxigraph（复用现有 `tripletstore-oxigraph` 组）、pydantic 与 rdflib（核心已有）、标准库 `sqlite3`；大模型接入经适配层封装 `semantica/llms`，提供商依赖按需加装（如 `llm-deepseek`）。前端——react `^19.2.4`、`@a2ui/react` 0.16.1、`@a2ui/web_core` 0.16.1、`@a2ui/markdown-it` 0.2.4（三者精确锁版）、zod `^3.25.76`、vite `^6.4.4`、i18next 与 react-i18next（与 Explorer 同版）。不引入界面组件库、对象关系映射、迁移框架或消息队列。 本地决策模型（与 JEV 同类）经 HTTP JSON 接入其 `/v1/systemone`，使用核心已有的 `requests`，不引入新依赖，也不随包分发权重。

**Storage**: SQLite（标准库 `sqlite3`，WAL 模式）保存元数据、状态、持久化事件日志（含每项目的事件计数器）与审计；内容寻址工件库保存快照、导入原件、导出文件与报告全文（`<工作区根>/artifacts/<哈希前两位>/<哈希>`，写入经临时目录里的临时文件后原子改名，命中时重算校验）；工作区根默认 `~/.semantica/workbench/`，环境变量 `SEMANTICA_WORKBENCH_ROOT` 可覆盖。来源文件只允许位于两个根之下：仓库根（只读引用既有资产）与 `<工作区根>/sources/`（上传件）；工作区根的其余部分不可被来源引用。仓库内的 `projects/` 是本地素材目录，不作运行时数据目录。
**Model endpoints**: 对话模型经 `semantica/llms`（默认 DeepSeek，可配置更换）；本地决策模型默认 `http://127.0.0.1:8090`（环境变量 `SEMANTICA_WORKBENCH_DECISION_URL` 可覆盖），启动时探测其 `/health`；除这两个配置的端点外不发起网络请求。

**Testing**: pytest 按模块运行，大模型调用全部以假实现注入（配合型与敌意型各一）；路由用 TestClient；重启恢复用子进程在注入点 `SIGKILL`；前端用 Node 内置 test runner（tsx + jsdom + testing-library，与 Explorer 一致）；协议消息的金标样本必须经过应用自己的真实消息处理器；Playwright 端到端只针对「构建产物 + 真实 `create_app()` + 临时工作区」，不用开发服务器加伪造接口；自动化可访问性扫描（axe）跑「页面 × 可直达状态 × 四档宽度」，并脚本断言无横向滚动与焦点不被遮挡；界面技能的 `shoot.py --widths 1440,768,390` 做截图审查；守卫与门类测试覆盖上游零改动（路径白名单）、分层导入门（AST，含变异验证）、审计防篡改、安全基线、事务纪律、连接上限、导出往返、导入对账。 任务台界面由六类运行的回放事件流夹具驱动并测试，不用手写的静态假状态。

**Target Platform**: macOS 与 Linux 开发机；浏览器为常青版（Chromium、Firefox、WebKit）。

**Project Type**: web（后端 + 前端），以新增同级目录落在单仓库内。

**Performance Goals**: 5 万实体规模的数据驱动生成端到端 p95 ≤ 60 秒；项目列表与类表首屏（本地）p95 ≤ 500 毫秒；事件流首事件 ≤ 1 秒；审批卡与「需要你」计数在事件产生后 1 秒内出现；`semantica-workbench --help` 冷启动 < 2 秒（宪章性能目标）。

**Constraints**: 规格 C-001–C-008。要点：上游文件零改动（仅 `pyproject.toml`、`uv.lock`、`MANIFEST.in`）；默认只监听回环地址并校验主机头与来源；除可选的大模型端点外不发起网络请求；前端构建产物放在包内，随发布的 wheel 分发受「持续集成接入」决策约束。

**Scale/Scope**: 本地单用户、多身份；本体规模至多数千类与属性（表格分页）；交互式运行至多 5 万实体，更大走后台运行；里程碑 M0–M4。

### 供应链安全（新增依赖）

- **注册表真实性**：Python 依赖只从 PyPI 解析，经 `uv lock` 进入锁文件（持续集成有 `uv lock --check`，锁文件差异须为纯新增）；npm 依赖只从公共 npm 注册表安装并用 `npm ci` 按锁文件校验完整性；`@a2ui/*` 在实施时核对发布者组织与发布时间并记入执行记录。
- **包新鲜度**：`@a2ui/*` 三包按 2026-11-29 的最新版精确锁版（0.16.1 / 0.16.1 / 0.2.4，已用 `npm view` 复核）；SDK 仍是 0.x，升级前必须看变更日志；pyshacl 与 pyoxigraph 沿用仓库既有下限。
- **安装脚本纪律**：不把「评审规则」当防线。前端锁文件中带安装脚本的包维护一份允许清单，并用 npm 的脚本允许机制（实施时核对本机 npm 11.17 的 `allowScripts`/`strict-allow-scripts` 支持；不可用则 `--ignore-scripts` 安装后仅对允许清单内的包单独重建）落到 `package.json` 与 `.npmrc`；锁文件差异里出现新的带脚本包即为评审阻断项。
- **Node 版本**：选定仍受支持的 LTS 线并以 `engines` 钉在 `workbench/package.json`；不沿用已过维护期的 Node 20。
- **对抗性证据**：上述安全相关决策的挑战、返工与复核记录在 `research.md` §对抗性证据。

## Charter Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 宪章条款 | 结论 | 说明 |
|----------|------|------|
| 只用项目声明的语言、框架与工具 | **有缺口，已申报** | A2UI 渲染包、Playwright 与自动化可访问性扫描器是项目尚未声明的新工具，属宪章例外，见下方 Complexity Tracking 与「宪章例外」 |
| 变更可预测、可评审 | 通过 | 全部新增文件；对既有文件的改动限于 `pyproject.toml`（入口、依赖组、包数据各一处）、`uv.lock`、`MANIFEST.in`（一行） |
| 质量门（仅项目已声明的门） | 通过 | pre-commit（black/isort/flake8/mypy）、按模块的 pytest、Explorer 前端测试不受影响；核心依赖数守卫（22 个）不触发 |
| 至少一名聚焦评审人批准后合并 | 通过 | 走 Spec Kitty 的评审与合并门 |
| 命令行操作 2 秒内完成 | 通过 | 入口模块惰性导入；`--help` 不触发重量级导入 |
| 可运行于 macOS 与 Linux | 通过 | 无平台相关依赖 |
| 指令 1：规格、计划、任务、实现、评审保持一致 | 通过 | 规格 FR/NFR/C ↔ 关注点 IC ↔ 后续工作包的追溯在任务阶段以 `requirement_refs` 固化 |
| 测试标准「使用项目已声明的测试方式」 | 通过 | pytest + Node 内置 test runner，均为项目既有方式；Playwright 与 axe 为新增，见例外 |

**设计后复核**（两轮对抗性挑战后）：挑战者指出初稿把安全 NFR 写了却没有归属、把多条保证留成了恒真（比较不可变快照的哈希、靠约定的审计、数个数的导出断言）。复核轮又指出「钉死引擎版本」不是充分条件、「差额可解释」不可证伪、历史消息与事件日志之间会重复投喂。以上全部已落实到 Engineering Alignment 与 Test Strategy：每条保证都写明由什么强制、对应哪个会失败的检查。无新增宪章缺口。

**用户驱动的人在环上返工**（2026-11-29）：用户指出对话、多步时间线与人在环上能力没有按 `ai-admin-ui` 的交互设计考虑。逐条对照后确认：初版让运行遇到审批就结束，丢掉了界面技能里最核心的能力；任务台、页内 AI、成本与权限可见都没有规划。本轮补入运行引擎（暂停与恢复）、任务台、页内 AI 与回放评测，见 research.md §人在环上返工。

**宪章例外**（依据宪章「例外必须含理由与到期标准」）：

| 例外 | 理由 | 到期标准 |
|------|------|----------|
| E-1 `@a2ui/*` 渲染包 | 用户在调研笔记中明确选定 A2UI 作为界面协议；它不是框架而是一层协议渲染，且已有本地先例验证可跑通 | M4 收尾时复核：要么把 A2UI 写入项目宪章的技术栈声明，要么移除依赖 |
| E-2 Playwright 与 axe | 界面技能的硬规则要求「在浏览器里读到 surface 的 DOM」才算完成，规格要求自动化可访问性扫描；jsdom 两者都做不到 | 同上 |
| E-3 `workbench` 可选依赖组 | 全部由仓库已有的依赖组与下限组成，未引入新的第三方包；仅申报新的组名 | 随第一版发布自动关闭 |

## Engineering Alignment

规划期间对规格与干系人意图的核对结论。标「默认」的条目对应 §待确认的规划决策，用户确认前按默认值设计。

**不变量**（每条都注明由什么强制；只靠约定的不算）

- **I-1** 快照不可变；内容哈希基于规范形态（列表排序、剔除易变字段）计算。强制：仓储无更新路径；哈希测试含「去掉排序会变红」的变异检查。
- **I-2** 项目恰有两个指针：当前草稿与当前已发布版本（首次发布前为空）。提案绑定基线快照（首次发布时为空）与目标快照。「依据未变」是可判定的：提交与批准要求当前草稿仍是目标快照；发布要求「若已有已发布版本，其对应的快照仍是基线快照」。依据判定只对 `proposed` 与 `approved` 求值；项目已有已发布版本时，提交必须提供基线，否则拒绝。强制：守卫在写事务内对指针求值。
- **I-3** 发布的守卫在同一个显式开启的立即事务内复核：提案已被足够数量的、互不相同且非作者的评审者批准；两个指针仍指向依据快照；目标快照的质量门以已记录的阈值通过；操作者是发布者。截止时间只约束 `proposed` 阶段的批准；已批准的提案不因截止时间过去而失效（否则它不可发布又没有出口）。发布即把当前已发布版本指向目标快照。强制：事务内复核 + 表驱动的非法迁移测试。被批准步骤的执行身份见 I-16。
- **I-4** 界面上的任何数字都等于某份已存工件的字段值，由服务端计算并带来源标注；模型文本中的数字只能以占位符出现、由服务端填充，整段文本校验通过后才下发。强制：编译器拒绝含未绑定数字的文本；敌意假模型测试；来源标注的端到端断言。
- **I-5** 风险级别与所需批准人数只来自人工编写的策略文件；本 mission 没有修改策略的接口。工具注册表与动作目录只引用动作名，不自带级别；模型请求的级别一律忽略。服务启动时把策略文件哈希写入审计；运行期间策略文件被改动时，检测到的变更同样写入审计并重新加载。强制：单一数据源 + 策略哈希断言 + 变更检测测试。逐步放权是人显式开启的授权（I-19），不是策略之外的另一个来源，模型不能开关。动作类与风险级别一样由服务端按工具名从策略文件解析，模型给出的动作类一律忽略。
- **I-6** 每次状态迁移与对应审计事件在同一事务内提交。审计表带哈希链，并由数据库触发器拒绝更新与删除。**已认证身份**被拒绝或失败的操作，在业务事务回滚之后以独立事务写审计；未通过鉴权的请求（无效密钥、主机或来源不被允许）只进有界的运行日志，不进审计链（否则任意网页都能刷写一张只增不删的表）。强制：首个迁移即带触发器与链；防篡改测试；被拒操作留痕测试；刷写防护测试。
- **I-7** 相对约定基线，允许清单之外的任何路径（含新增文件）没有改动。允许清单是：`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`；既有文件例外只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`。比对对象是**已提交的树**（基线提交号对 HEAD），不受工作区未提交改动影响。强制：守卫测试；基线提交号写死在 `tests/workbench/guard/baseline.json`，每次合并上游后重钉并记入 tracer。
- **I-8** 对 `semantica.*` 内部模块（工作台包自身除外）的导入只允许出现在 `semantica/workbench/kernel/` 下，包括大模型封装。内核调用经适配层内的单锁串行化（内核存在进程级单例）。强制：AST 导入门测试，并以「在禁区加一行导入」验证它会变红。
- **I-9** 每次运行记录全部来源的内容指纹；快照绑定这些指纹与术语映射版本；导入的快照另存原件。强制：非空约束与复现测试。
- **I-10** 卡面状态、项目生命周期、步骤的「等待批准」都是从服务端事实推导的显示态，不持久化，且**只在服务端实现一处**：服务端按当前查看者计算并下发；卡面状态按**有序规则取首个命中**，任何（状态、依据、查看者）组合都有定义。服务端随提案下发进入最后两分钟的时刻 `final_minutes_at` 与截止时刻，前端只在这两个时刻与收到 `proposal.updated` 时重新获取，不自行判定状态；重取的结果来自接口响应（服务端来源），不经过协议消息。强制：单一推导函数 + 表驱动测试（服务端，逐格覆盖）；前端只有渲染与定时重取的测试。
- **I-11** 运行在 L2/L3 步骤之前**暂停**，只由五种事唤醒：批准（执行该步后继续）、修改（按新参数重新计划后回到等待）、拒绝（该步与其后步骤标为已跳过，运行停止，且不可继续）、超时（运行停止）、停止（运行停止）；停下后可以从停下的地方继续，已完成的步骤不重复执行；续跑的目标由恢复表决定。强制：表驱动的状态机测试覆盖全部迁移；等待期间 `SIGKILL` 重启后仍可批准并继续的测试。
- **I-12** 导出前适配层先构造导出视图（全部解析为绝对 IRI、层级写入导出器实际读取的键）；导出后做两道核对——标识符级：解析导出文本，把类、属性、定义域、值域、父类的每个 IRI 与按规范形态独立构造的期望集合逐项比对（空 ⇔ 空）；内容级：以期望形态的基址、名称、版本为来源重新导入并断言内容哈希与原规范形态相同。只做后者不够：规范形态的哈希基于本地名，悬空的 IRI 重新导入后会得到相同的哈希；只做前者则发现不了被丢掉的标签与注释。导出器从不写出属性注释与导入声明，由适配层在导出后补写，核对针对最终文本；标识符级核对按 `rdf:type` 分组比对。强制：导出核对测试，夹具覆盖类层级、待命名术语、多值域、非 `"1.0"` 项目版本与带注释、带导入声明的快照；两个变异用例各让一道核对变红。
- **I-13** 导入可对账：源文件的每个三元组按**有序、命中即止**的判定树恰好归入一类——已建模，或封闭类别（空白节点表达式、外部引用、其他注解、其他公理、个体）之一；「已建模」的数量定义为由规范形态反推得到的三元组集合的大小；已建模加各类别之和等于总数；落不进判定树即判失败。强制：导入对账测试，用仓库内的 FIBO 切片与含个体、限制、外部类引用的夹具，不钉具体数字。
- **I-14** 历史与事件以水位衔接：每条消息记录它所覆盖到的事件编号 `through_event_seq`，并与协议消息同一事务写入；每一批产物卡片都挂在一条线程消息上，不存在只留在事件日志里的卡片；消息提交之后本步不再产生界面消息事件。客户端按唯一的顺序水合：取快照与其事件编号、重放历史消息、再以水位订阅，并丢弃编号不大于水位的事件。强制：历史与保留窗口重叠的用例；去掉去重规则必须变红；没有消息行的产物卡片批次必须被拒。
- **I-15** 事件编号来自每项目的持久计数器，不从保留窗口内的最大编号推导；清理旧事件不触碰计数器。重同步的缺口判据按流计算（会话流取该会话在窗口内的最早事件），续接点取水位与窗口起点的较大者。强制：清理后编号不回退的测试；别的会话把项目级窗口推过本会话水位时不误触发重同步。
- **I-16** 批准即授权执行一次：达到所需人数的批准在同一事务里产生一枚**一次性执行授权**（绑定提案、依据版本与执行身份——投出最后一票合格批准、持有 `required_role` 的人）；运行引擎与页面的执行入口只凭这枚授权执行一次，执行前复核授权未用、依据未变、执行身份仍持有角色；审计同时记录发起者、批准者、执行身份、触发执行者与依据版本（页面上点「发布」的人是触发执行者）。强制：**只有一个执行函数**能调用被批准动作的处理函数（AST 导入门），并以「出现第二个入口即变红」做变异验证；执行身份与审计五方的断言测试。
- **I-17** 任务台里的数字不经过模型：步骤结论里的数字取自该步的结构化结果；计划预览里的耗时与费用标注为「估计」；成本、预算与权限清单来自运行记录与配置。强制：结论数字与结构化结果一致的断言；成本条与用量记录一致的断言。
- **I-18** agent 对页面的改动可见、可撤销、带统一的来源标记；页内 AI 默认只读，要写就生成任务进入风险分级流程。强制：撤销后状态恢复的测试；页内写操作被转成任务的测试。
- **I-19** 逐步放权是人显式开启、可随时关闭、写入审计的授权：只对策略文件里标为可委托的 L2 动作类生效，不可逆的动作类不可委托，L3 永不适用；开启后该发起者的这类操作仍走同一个提案与执行入口，只是不再需要批准；执行身份为发起者且必须持有 `required_role`，否则照旧出卡；每次运行有次数上限；动作类由服务端按工具名从策略解析，模型给的级别与动作类一律忽略；有效级别在每一步开始的同一事务里求值，关闭对在途运行的下一步立即生效。强制：表驱动测试（含在途运行中关闭授权、敌意模型调用开启接口被拒的用例）。
- **I-20** 暂停的运行不执行任何步骤：等待审批、计划预览中与已暂停的运行在进程重启后原样保留；截止时刻按原值生效（重启时已过期的转为超时停止），无进展计时从最后一个事件起算、不因重启清零；被中断的步骤按恢复表处理（先探测效果，再补记、重做或标记失败）。强制：重启测试覆盖每种状态，包括截止时刻在停机期间已过的情况。
- **I-21** 运行视图由**同一个折叠函数**从「快照加之后的事件」算出，线上与回放共用；回放夹具由真实运行的事件流（含录到的协议消息）与按事件编号对齐的查看者快照组成；六类运行各一份；事件结构变更而夹具未重录时测试变红。强制：线上视图与回放视图一致的断言；夹具记录的事件结构哈希与当前一致的断言。
- **I-22** 计划批准绑定计划指纹：L3 的计划批准之后，任何改变步骤或参数的事（重新计划、追加要求、带参数重试）都让批准失效，需重批。强制：指纹变化的表驱动测试。
- **I-23** 用量缺失时默认不动作：任何一次模型调用的用量缺失，预算状态即为「未知」（原因 `budget_unknown`），运行在下一次模型调用或下一步之前暂停，由人决定是否按已知部分继续；不把缺失当零。强制：用量缺失时暂停的测试。
- **I-24** 决策模型只回答有选项的判断题并给出概率：默认关闭长思考（实测开启后，一道低于门槛的题会让整批请求等待数分钟）；只有概率不低于阈值、且可撤销的判断才自动生效，阈值与评测集版本随判断记录保存；风险级别与动作类永不由模型判定；不确定或不可用时退回交给人。强制：阈值与分流的表驱动测试（用固定概率的假决策服务）；每次判断留痕的断言；真实本地服务只做可选的冒烟与评测集校准。

**状态迁移**

- 运行（持久化状态机，见下方状态图）：`queued` → `planning`（计划先行适用时）→ `running` ⇄ `waiting_approval`（在 L2/L3 步骤之前）/ `replanning`（改一下）/ `paused`（预算用完、长时间无进展）→ `completed`｜`partial`｜`failed`｜`stopped`；`stopped` 与 `failed` 可以从这里继续。
- 提案：持久化状态为 `draft`、`proposed`、`approved`、`rejected`、`revised`、`stopped`、`executed`，以及超时后惰性落盘的 `timed_out`。「数据已变化」是推导态（见 I-2）。截止时间只约束 `proposed` 阶段的批准。提案由三种来源产生：任务里的 L2/L3 步骤、页面的「提交提案」、L3 的计划批准。
- 重启规则见 I-20。
- 项目生命周期由事实推导：存在已提交提案为「评审中」；存在已批准且依据未变的提案为「已批准」；存在已发布版本为「已发布」；否则为「草稿」。


**身份**：只由每次请求出示的密钥确定。本地模式首次启动时为预置的建模者、评审者、发布者三个身份各生成一把密钥并打印一次；界面让用户选择本会话使用哪把密钥（只存内存）；服务端没有「代为切换身份」的端点。所有决定与审计带「本地保证级别」标记；需要两名评审者的最高级动作在评审身份不足时被拒绝。 被批准的步骤以持有该动作所需角色的批准者身份执行（I-16）。

**对外可见事件**（经 SSE 下发，全部持久化、带项目内单调编号；能对齐 AG-UI 既有事件名的就对齐）：`run.started`、`plan.proposed`、`step.started`、`step.finished`（带结构化结果与产物引用）、`tool.called`、`tool.completed`、`approval.required`、`run.suspended`、`run.resumed`、`replan.started`、`proposal.updated`、`a2ui`（产物卡片的协议消息）、`thread.message`（输入旁路的一问一答，整段下发）、`usage.updated`、`run.finished`、`resync.required`、`stream.closing`、`error`。事件分两条流：运行/线程流与项目流（提案与指针变化，跨会话广播）。事件只带服务端事实，不带按查看者裁剪的数据。 另有 `judgment.made`（决策模型的一次判断：问题、答案、概率、是否自动生效）。

**默认假设**：见 §待确认的规划决策。

## Project Structure

### Documentation (this mission)

```
kitty-specs/ontology-workbench-01M8K940/
├── spec.md              # 规格（/spec-kitty.specify 产出）
├── plan.md              # 本文件（/spec-kitty.plan 产出）
├── research.md          # Phase 0：决策、理由与证据（含事实核查表、对抗性证据与复核）
├── data-model.md        # Phase 1：实体、关系、不变量、状态迁移
├── quickstart.md        # Phase 1：验证场景
├── contracts/           # Phase 1：REST、OpenAPI、SSE 事件、A2UI 目录、内核适配保证
├── decisions/           # 规划决策登记（decision open/defer 产出）
├── research/            # 证据日志与来源登记（CSV）
└── traces/              # 任务追踪文件（工具摩擦、方法演化、设计决策）
├── demos/               # 有界面的工作包的演示留档（演示清单、证据、用户结论；FR-124、C-010）
```

### Source Code (repository root)

```
semantica/workbench/                    # 后端：新包（被 packages.find 的 semantica* 自动纳入）
├── __init__.py, __main__.py            # 惰性：只暴露 main
├── cli.py                              # semantica-workbench：serve；检测前端产物，缺失时进入仅接口模式并说明
├── app.py                              # create_app()：生命周期、路由、静态挂载、鉴权与主机校验依赖、CSP 头
├── settings.py                         # 环境变量 → 配置（工作区根、监听地址、来源允许根、模型配置）
├── auth.py                             # 密钥 → 身份（fail-closed）；本地预置身份的密钥生成；角色校验依赖
├── eventbus.py                         # 持久化事件日志：每项目计数器、有界保留、按编号查询
├── usage.py                            # 用量与费用记录（每次尝试一行：步数、耗时、token、费用）与预算检查
├── services/run_engine/scanner.py      # 超时、无进展与截止时刻的扫描器（重启后重排）
├── db/
│   ├── connection.py                   # sqlite3 连接、WAL、显式立即事务助手；open_workspace() 启动接线点
│   ├── ids.py, hashing.py               # ULID 与规范 JSON / SHA-256（全仓库唯一一处）
│   ├── migrations.py                   # 极简迁移器（schema_migrations 表 + 顺序 SQL）
│   └── migrations/001_init.sql         # 首个模式：含审计表的哈希链与拒绝改写的触发器、事件计数器表
├── repositories/                       # 每个聚合一个仓储（含 terms、event_log）；审计仓储只增不改
├── artifacts.py                        # 内容寻址工件库：临时文件 + 原子改名；命中时重算校验
├── domain/
│   ├── models.py                       # 数据类
│   ├── proposal_state.py               # 提案状态机与守卫
│   ├── display_state.py                # 卡面状态、项目生命周期、步骤显示态：服务端唯一的推导函数
│   ├── risk_policy.py                  # L0–L3 与所需批准人数：唯一来源是策略文件；哈希与变更检测
│   ├── roles.py                        # 角色与职责分离
│   └── pipeline.py                     # 9 步流水线定义、外部阶段映射表
├── kernel/                             # 适配层：唯一允许导入 semantica.* 内部模块的目录
│   ├── _gate.py                        # 单锁串行化内核调用
│   ├── identify.py, normalize_in.py    # ASCII 安全标识、标签映射、输入归一化
│   ├── canonical.py                    # 规范形态与内容哈希
│   ├── draft_ops.py                    # 草稿可逆编辑的唯一入口
│   ├── generate.py, ingest.py          # 生成；导入（保留原 IRI、导入声明与注释；对账）
│   ├── explorer_graph.py                # 已发布快照 → ContextGraph JSON（Explorer 深链用；以 ContextGraph.save_to_file 的输出为准）
│   ├── quality.py, diff.py, grow.py    # 质量门 + 自有断言、确定性差异、生长建议
│   ├── export.py, shacl.py, align.py   # 导出视图、导出与往返核对、校验、对齐与词表
│   ├── text_generate.py                # 文本驱动生成的内核调用
│   ├── llm.py                          # 对话模型的封装（显式 provider/model，可注入假实现；每次调用带出用量）
│   └── decision.py                    # 本地决策模型客户端（/v1/systemone：选择题/是否题/打分题；默认 think_mode=never；超时与降级）
├── services/                           # 用例（每个聚合一个模块）：project、source、snapshot、generation、quality、export、draft、ingest、shacl、capability、audit、proposal、approval、publish、execution、usage、budget、thread、queue、stream、run_events、replay、judgment、inpage、view_state、delegation、permissions、modeling_governance、requirements、alignment、delivery、growth、versioning、templates、findings、summary、handoff、text_generation；运行引擎是子包 run_engine/（engine、steps、hooks、recovery、scanner、worker、compose、suspension、wake、replan、handoff、budget_gate）
├── agent/                             # 另有 intent.py（输入分流）、term_suggest.py（术语建议）、scripted.py（无模型脚本化助手）
│   ├── tools.py                        # 工具注册表：只引用动作名；只接受标识符
│   ├── planner.py                      # 计划预览：目标、预计步骤、工具（标出需批准）、影响范围、估计值
│   ├── orchestrator.py                 # 编排循环：逐步执行，遇 L2/L3 步骤交给运行引擎暂停；恢复后从游标继续；改一下则重新计划
│   ├── grounding.py                    # 快照摘要 → 系统上下文
│   ├── card_plan.py                    # 「卡片计划」schema 与校验；文本数字占位符
│   ├── judgment.py                     # 决策模型的使用纪律：候选短名单、阈值与自动生效、判断留痕、不可用时交给人
│   └── dual_model.py                   # 生成者/审计者交叉复核（M4）
├── a2ui/
│   ├── catalog.json                    # 领域目录 + 领域文案（id → {en, zh}）：前后端共用的唯一事实源
│   ├── builder.py, compile.py          # 协议消息构建；卡片计划 → 协议消息
│   └── consistency.py                  # 目录 ↔ 实现一致性；金标消息样本导出
├── routes/                             # 按资源一个模块、自动发现：meta、identity、a2ui、projects、sources、snapshots、quality、exports、draft、terms、runs、run_control、plans、events、artifacts、queue、replay、usage、decisions、threads、inpage、proposals、ingest、shacl、capabilities、audit、versions、growth、governance、modeling_governance、delivery、templates、findings、summary、explorer、text_generation
├── policy/risk_policy.default.yaml     # 默认风险策略（人工编辑的文件；加载与变更写审计）
├── policy/stage_maps/*.yaml            # 外部方法论阶段 → 内置 9 步的映射
├── tools/export_replay.py              # 回放夹具导出脚本（测试中调用）
├── mcp/                                 # MCP 出口：手写 stdio JSON-RPC，沿用仓库既有线协议，不引入 SDK
└── static/                             # 前端构建产物（包内目录，构建生成、不入库）

workbench/                              # 前端：新目录，与 explorer/ 平级
├── DESIGN.md                           # 设计规范：预设、豁免、退让顺序、每页回答的问题
├── package.json（含 engines 与安装脚本允许清单）, .npmrc, package-lock.json, tsconfig.json, vite.config.ts
├── scripts/shoot.py, scripts/measure.js   # 取自界面技能资产
└── src/
    ├── main.tsx, App.tsx, router.tsx
    ├── styles/tokens.css, base.css     # 语义 token（取自界面技能的中性预设）
    ├── i18n/{en,zh}.json, index.ts, types.d.ts   # 键集对等约束 + 类型增强（两半都搬）
    ├── api/client.ts, api/sse.ts       # SSE 用带鉴权头的流式 fetch；水位续传与去重
    ├── security/keys.ts                # 密钥只存内存；会话内选择身份
    ├── features/projects/              # 项目列表、设置、来源
    ├── features/ontology/              # 类表、属性表、草稿编辑、术语映射
    ├── features/quality/               # 质量报告、导入对账、能力题
    ├── features/versions/              # 版本、差异、生长建议
    ├── features/console/               # 任务台（手写组件）：RunHeader、TaskQueue、StepTrace、ApprovalCard、EvidenceRail、CostStrip、Composer、PlanPreview
    ├── features/inpage/                 # 页内 AI：选中即委托、问这份数据、AI 发现、运行条、AI 应用的筛选、来源标记
    ├── features/governance/             # 治理页：权限清单、预算条、逐步放权开关
    ├── features/console/replays/        # 六类运行的回放事件流夹具（与后端测试用的是同一份）
    ├── features/a2ui/                  # 处理器工厂（显式版本 1.0）、A2uiSurface 宿主、产物卡片实现、错误钩子

tests/workbench/                        # 后端测试，镜像包结构
├── run_engine/                         # 暂停/恢复/重试/安全点/重启规则的状态机测试
├── replays/                            # 六类运行的回放夹具与回放测试（真实运行录制，不手写）
└── guard/{test_upstream_untouched.py, baseline.json, test_layering.py, test_audit_tamper.py}
    kernel/test_export_roundtrip.py、kernel/test_import_census.py、test_security_baseline.py、
    test_transaction_discipline.py、test_restart.py、test_stream_limits.py
```

**Structure Decision**: 采用「单仓库内新增同级目录」：后端是 `semantica` 下的新子包，前端是与 `explorer/` 平级的新目录。选它而不是扩展 Explorer，原因有三：Explorer 的路由、会话与界面都绑定在进程内存状态上，无法承接持久化与审批；开闭原则要求不侵入上游文件；两者并行可以让 Explorer 保持零风险。前端构建产物放在**包内** `semantica/workbench/static/` 而不是 `semantica/static/workbench/`，因为 Explorer 的构建会清空 `semantica/static/`，且现有包数据模式不包含子目录。大模型封装放进 `kernel/` 而不是 `agent/`，是为了让 I-8 的导入门没有例外。卡面状态的推导函数只放在服务端 `domain/display_state.py`，前端不再有第二份实现。 任务台的 14 个组件是手写的 React 组件，由运行记录与事件渲染；A2UI 只承载产物卡片——任务台回答「它在做什么、要不要继续」，每轮都一样，且关系到审批，不能让模型影响它的结构；产物卡片回答「现在该给人看什么」，每轮不一样。

**工作区布局与配置**（运行时数据，不在仓库里）：工作区根目录下有 `workspace.db`、`artifacts/`（内容寻址工件库）、`sources/`（来源允许根的默认值）、`policy/risk_policy.yaml`（风险策略；首次启动时若不存在，从包内 `policy/risk_policy.default.yaml` 复制一份，之后只由人编辑，哈希与变更检测针对这份工作区文件）、`workspace.yaml`（工作区配置：预算总上限 `budget_cap` 与币种 `currency`、单价表 `pricing`（按模型：每百万输入/输出 token 的价格，未配置的模型算不出费用）、对话模型与本地决策模型的地址等；环境变量可覆盖）、`identities.yaml`（增设身份用）。`settings.py` 的取值顺序：环境变量 > `workspace.yaml` > 内置默认。

**迁移命名**：首个模式 `001_init.sql` 一次建齐全部实体；确有必要时后续工作包以自己的编号命名迁移文件（如 `025_audit.sql`），迁移器按文件名顺序执行。

对既有文件的改动清单（规格 C-001 允许范围内）：

| 文件 | 改动 | 理由 |
|------|------|------|
| `pyproject.toml` | `[project.scripts]` 增 `semantica-workbench`；`[project.optional-dependencies]` 增 `workbench`；`[tool.setuptools.package-data]` 增 `"semantica.workbench"` 一行（静态、目录 JSON、策略与迁移文件） | 入口、可选依赖、包内数据文件的分发 |
| `uv.lock` | `uv lock` 重新生成（差异须为纯新增） | 持续集成有 `uv lock --check` |
| `MANIFEST.in` | 新增一行 `recursive-include semantica/workbench/static *` 并覆盖包内数据文件 | 发布流程由源码分发包再构建 wheel；未进源码包的文件不会进 wheel。仓库尚未改动过此文件，属纯新增；是否为 wheel 所必需以解包断言实测为准 |
| `semantica/workbench/.gitignore`（新文件） | 忽略 `static/` | 构建产物不入库，且不改上游 `.gitignore` |

## Architecture

### 容器与组件（C4 Container，最小够用）

```mermaid
flowchart LR
  subgraph B["浏览器"]
    Shell["管理台页面（手写）"]
    Console["任务台：队列 / 轨迹 / 审批卡 / 凭据栏 / 成本条 / 输入旁路（手写）"]
    Inpage["页内 AI：委托 / 问答 / 发现 / 运行条 / 筛选（手写）"]
    Keys["密钥选择（只存内存）"]
    MP["MessageProcessor v1.0（每线程一个）"]
    Cards["产物卡片（A2UI surface）"]
    Shell --> Inpage
    Shell --> Console
    Console --> Cards
    Cards --> MP
  end
  subgraph S["semantica/workbench（FastAPI）"]
    Guard["鉴权 + 主机校验 + CSP"]
    API["REST 路由"]
    SSE["SSE 事件流（运行流 / 项目流）"]
    Svc["服务层（用例）"]
    Engine["运行引擎：计划、游标、暂停与恢复、重试、安全点"]
    Agent["计划器 + 编排器 + 工具注册表"]
    Approval["提案与审批（批准即授权执行一次）"]
    Compiler["卡片计划 → 协议消息 + 数据写入"]
    Kernel["kernel 适配层（含大模型封装，单锁串行）"]
    Store[("SQLite：状态 + 事件日志 + 哈希链审计 + 用量")]
    Objects[("内容寻址工件库")]
    Guard --> API
    Guard --> SSE
    API --> Svc
    API --> Approval
    API --> Engine
    Engine --> Agent
    Agent --> Svc
    Agent --> Compiler
    Svc --> Kernel
    Svc --> Store
    Svc --> Objects
    Compiler --> SSE
    Engine --> SSE
    Approval --> SSE
  end
  Up["Semantica 内部模块：ontology / ingest / change_management / llms"]
  LLM["大模型（可选）"]
  Shell --> Keys
  Keys -->|"带鉴权头的请求与流"| Guard
  SSE -->|"事件"| Console
  SSE -->|"事件 + 协议消息"| MP
  Kernel --> Up
  Kernel --> LLM
```

要点：

- **适配层是唯一边界**，且没有例外：路由、服务、编排器都只认工作台自己的数据类；对 Semantica 内部模块的导入只出现在 `kernel/`，由 AST 导入门测试强制。
- **导出与导入各自闭环**。导出：规范形态 → 导出视图（绝对 IRI）→ 内核导出器 → 解析核对 → 重新导入 → 哈希相等。导入：解析 → 类与属性进入规范形态（保留原 IRI）→ 其余三元组按判定树计数 → 对账相等。
- **运行引擎拥有运行的状态**。编排器只决定下一步做什么；是否执行、以谁的身份执行、何时暂停由运行引擎按策略与审批状态决定。暂停状态、计划与游标都持久化，重启后等待审批的运行原样保留。
- **审批是运行的暂停点，也是独立对象**。任务里的 L2/L3 步骤、页面的提交、L3 的计划批准都产生同一个提案对象；批准后运行引擎以批准者身份执行该步骤一次并继续；从页面对已批准提案的「发布」按钮走同一个执行入口与同一套守卫。
- **任务台与产物卡片分工**。任务台组件手写，由运行记录与事件渲染，数字不经过模型；产物卡片由模型按上下文组合，数据由服务端写入。
- **无模型可运行**。编排器有两种驱动：脚本化与模型驱动，产出同样的计划、事件与审批。


### 提案状态机

术语约定：「截止时刻」与规格里的「停止时刻」同指 `deadline_at`；「批准人」与「批准者」同义；「surface」「界面区域」「产物卡片」的关系见规格产品原则 5。

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> proposed: 提交，建模者，当前草稿仍是目标快照
  proposed --> approved: 批准人数达标，评审者互不相同且非作者，未超时
  proposed --> rejected: 拒绝，评审者且非作者
  proposed --> revised: 要求修改
  proposed --> timed_out: 超时，默认 15 分钟
  proposed --> stopped: 用户停止
  approved --> stopped: 执行前用户停止所属运行
  revised --> proposed: 重新计划完成，依据版本递增
  approved --> proposed: 采用新依据版本，旧批准作废
  approved --> executed: 凭一次性执行授权执行一次，两个指针未变，质量门有效
  revised --> draft
  rejected --> draft
  stopped --> draft
  executed --> [*]
  timed_out --> proposed: 从这里继续，重新校验依据
  stopped --> proposed: 从这里继续
  timed_out --> [*]
```

「数据已变化」不是持久化状态：只要项目指针不再指向提案的依据快照，处于 `proposed` 或 `approved` 的提案就被推导为该卡面状态，其批准视为失效；要继续就必须基于新的基线重新生成差异（新提案或回到草稿）。「最后两分钟」由截止时间推导，「他人已处理」由当前查看者推导。

### 运行状态机

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> planning: 计划先行适用
  queued --> running: 其余任务
  queued --> failed: 受理后、开始前被中断（重启）
  planning --> running: 开始执行（L0/L1）
  planning --> waiting_approval: L3 的计划批准
  planning --> stopped: 取消
  running --> waiting_approval: 到达 L2 或 L3 步骤之前
  running --> paused: 预算用完或长时间无进展
  running --> stopped: 用户在安全点停止
  running --> failed: 一步失败且重试用尽
  running --> completed
  running --> partial: 有步骤被跳过
  waiting_approval --> running: 批准并继续，以批准者身份执行该步
  waiting_approval --> replanning: 改一下
  replanning --> waiting_approval: 重新计划完成，写明改了什么
  replanning --> failed: 重新计划中被中断
  waiting_approval --> stopped: 拒绝，超时，或用户停止
  running --> handed_off: 转人工
  handed_off --> running: 接手完成
  handed_off --> stopped: 放弃
  paused --> running: 继续
  paused --> stopped: 停止
  stopped --> waiting_approval: 从这里继续，重新校验依据
  stopped --> running: 从这里继续，按恢复表
  failed --> handed_off: 转人工
  failed --> running: 重试该步或改参数
  failed --> stopped: 放弃
  completed --> [*]
  partial --> [*]
```

每条迁移的守卫在写事务内求值：进入 `waiting_approval` 时创建提案并写入停止时刻；离开 `waiting_approval` 只能因为对应该提案的决定（I-11）；`stopped → running` 的续跑以游标为准，不重跑已完成的步骤。被拒绝或取消的运行不可继续；续跑回到等待还是继续执行，由恢复表按停止原因与提案状态决定。

### 审批发生在一个步骤之前

```mermaid
sequenceDiagram
  participant U as 用户
  participant C as 任务台
  participant E as 运行引擎
  participant A as 编排器
  participant P as 提案
  U->>E: 发起任务
  E->>A: 逐步执行
  A-->>E: 下一步是 L2 动作（发布）
  E->>P: 创建提案（三问的数据由服务端填）
  E-->>C: run.suspended 与 approval.required
  Note over E: 不执行任何步骤；状态持久化
  alt 批准并继续（持有发布者角色的评审者）
    U->>P: approve
    P-->>E: 已批准
    E->>E: 以批准者身份执行该步骤一次
    E->>A: 继续
  else 改一下
    U->>P: 新参数
    E->>A: 重新计划（重算差异与质量）
    E-->>C: 回到等待，写明改了什么
  else 拒绝 / 超时 / 停止
    E-->>C: 运行停止，后续步骤已跳过
    U->>E: 从这里继续（可用）
  end
```

### 从批准到执行的授权链

身份只由请求出示的密钥确定，而后台引擎执行被批准的步骤时手里没有批准者的密钥。因此执行必须凭一枚**一次性执行授权**：

```mermaid
sequenceDiagram
  participant R as 评审者
  participant P as 提案
  participant G as 执行授权
  participant E as 运行引擎或页面入口
  participant A as 审计
  R->>P: approve（持 required_role，非作者）
  P->>G: 达到所需人数：同一事务产生一次性执行授权
  P->>A: 发起者、批准者、依据版本
  E->>G: 取用授权（复核：未用、依据未变、执行身份仍持有角色）
  G-->>E: 执行身份
  E->>E: 以该身份执行一次
  E->>A: 执行身份、触发执行者
```

要点：执行身份取投出**最后一票合格批准**、持有 `required_role` 的人（L3 需要两票时同样如此；每一票合格批准都要求批准者持有 `required_role`）；从页面点「发布」的人是触发执行者，执行身份仍取自授权，且**点按钮的人必须就是某枚有效授权的执行身份**，否则只能查看；运行内执行时触发执行者是运行引擎（审计分列记录）；预置的发布者身份同时具备评审者角色，否则本地无人能批准发布；**只有一个执行函数**能调用被批准动作的处理函数，运行内执行与页面执行都经过它。

### 恢复表

进程重启或人工继续之后，运行引擎按这张表决定动作，不靠临场判断：

| 运行状态 | 被中断或等待的步骤 | 提案状态 | 动作 |
|----------|--------------------|----------|------|
| `waiting_approval` | 步骤 k（L2/L3） | `proposed` | 原样保留；截止时刻按原值重新生效 |
| `waiting_approval` | 步骤 k（计划批准） | `proposed` | 同上；批准后校验计划指纹 |
| `planning` | — | — | 原样保留，等用户开始执行 |
| `paused` | — | — | 原样保留；预算恢复或用户继续后从游标继续 |
| `failed(interrupted)` | 步骤 k，不可重入，效果探测为「已发生」 | `executed` | 补记步骤为完成，游标推进到 k+1 |
| `failed(interrupted)` | 步骤 k，不可重入，效果探测为「未发生」或无法判定，授权未用 | `approved` | 凭授权重做一次；无法判定的交给人工选择 |
| `failed(interrupted)` | 步骤 k，可重入 | 任意 | 重做 |
| `failed(interrupted)` | 重新计划中 | `revised` | 从修改后的参数重新开始计划 |
| `stopped(approval_timeout)`、`stopped(by_user)` | 等待中的步骤 k | `timed_out`/`stopped` | 「从这里继续」：重新校验依据与授权，回到等待并给出新的停止时刻 |
| `stopped(rejected)`、`stopped(canceled)` | — | `rejected`/— | 不可继续 |
| `handed_off` | 步骤 k | — | 持所需角色者「接手完成」后从 k+1 继续；作者可放弃 |

效果探测是每个不可重入步骤必须声明的能力（例如发布：提案是否已 `executed`、已发布版本是否存在）；没有声明效果探测的不可重入步骤不允许进入计划。

### 输入旁路按运行状态的处理

| 运行状态 | 追加要求（append） | 追问（question） | 修改（edit_request） |
|----------|--------------------|------------------|----------------------|
| `queued`、`planning` | 并入计划，重新出计划预览 | 受理 | 转为「先改计划」 |
| `running` | 先挂起，在下一个安全点并入计划（L3 计划批准随之失效） | 受理 | 挂起到下一个安全点 |
| `waiting_approval` | 转成修改建议 | 受理 | 受理，转为「改一下」 |
| `replanning` | 不受理（409） | 受理 | 不受理（409） |
| `paused` | 先挂起，继续后并入 | 受理 | 受理 |
| `stopped`、`failed`、终态 | 发起一个新的运行 | 受理 | 不受理（409 `RUN_NOT_RESUMABLE`） |

这张表并入运行状态机的表驱动测试；表外的输入类型一律 400。

### 事件流与重连

```mermaid
sequenceDiagram
  participant U as 用户
  participant C as 任务台
  participant B as 后端
  participant DB[(SQLite 事件日志)]
  U->>C: 打开运行视图
  C->>B: GET run、steps、messages，带鉴权头
  B-->>C: 运行记录、步骤、线程消息与事件水位
  C->>B: 订阅事件流，带水位
  B->>DB: 读取编号大于水位的事件
  alt 水位在保留窗口内
    B-->>C: 逐条补发，之后实时推送
  else 水位早于窗口
    B-->>C: resync.required
    C->>B: 重新拉取，重建后再续接
  end
  U->>C: 在审批卡上点批准
  C->>B: POST approve，带评审者密钥
  B->>DB: 同一事务写决定、改状态、写事件、写审计
  B-->>C: proposal.updated 与 run.resumed，所有会话同步
```


## 待确认的规划决策

以下五项决策都已由用户在 2026-11-29 逐项确认，并登记在决策账本中。

- 首个价值闭环（**已确认**，用户 2026-11-29：M0 最薄地基 + M1 数据驱动生成；对话与审批在 M2）。
- A2UI 路线（**已确认**，用户 2026-11-29：两段式——先由代码构建界面消息，再由服务端把模型的卡片计划编译为协议消息；不引入 agent SDK。第二阶段每轮的组合由模型按上下文自由决定，静态只是第一阶段与无模型时的兜底）。
- 首个真实项目（**已确认**，用户 2026-11-29：返利本体套件作为 M3 现成本体审计的**审计对象**——它是实验性的半成品，用来检验工作台能否把它的问题找出来并如实列出，验收标准是审计结果可复现；不作 M1 输入）。
- 默认模型（**已确认**，用户 2026-11-29：写东西用对话模型，默认 DeepSeek、可配置更换；做判断用本地决策模型（StartLux，与 JEV 同类，`/v1/systemone`），默认关闭长思考；不确定或不可用时判断交给人——见规格 D-17）。
- 持续集成接入（**已确认**，用户 2026-11-29：不改动上游工作流；前端本地构建即可，发布出的 wheel 只含 Python 接口、不含工作台页面；只新增一个独立的工作流跑工作台自己的测试；前端页面进发布包留到确认需要分发时再做）。

## Complexity Tracking

*Fill ONLY if Charter Check has violations that must be justified*

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `@a2ui/*` 渲染包（宪章未声明） | 规格要求每轮变化的内容以 A2UI 界面区域呈现，目录是 agent 与渲染端之间的契约 | 自定义卡片协议等于重新发明一个没有目录校验的声明式界面协议，且失去官方目录与工具链 |
| Playwright 与 axe（宪章未声明） | 界面技能规定「只看到 HTTP 200 不能报告完成」，规格要求自动化可访问性扫描 | jsdom 不计算样式变量与布局，也无法发现焦点被遮挡 |
| 自建 SQLite 持久化（项目既有存储都是各模块自带的轻量存储） | 提案、审批与审计需要事务一致性；重启不能丢状态 | 沿用先例的 JSON 文件无法保证并发与事务完整性；复用 Explorer 内存状态违背规格 FR-091 |
| 审计哈希链与触发器（比「仓储不提供更新方法」多一层） | 约定挡不住直接改库与迁移重写；仓库内已有哈希链先例 | 仅靠仓储接口约束在防篡改上是恒真的 |
| 持久化事件日志（比内存重放缓冲多一张表与一个计数器） | 重启或清理后编号不回退、多标签页与跨会话同步都依赖它 | 内存缓冲在重启或溢出时静默缺失，违反规格 US4 |
| 导出视图（比直接调用内核导出器多一步） | 内核导出器按自己的规则重铸标识符、只读 `subClassOf`；直接调用无法保证往返一致 | 事后数个数拦不住悬空与丢失 |
| SSE 事件流（仓库内无先例） | 规格要求流式返回每一步进度并支持断线续传 | 复用 Explorer 的 WebSocket 需要自实现重连与续传，且其信封协议绑定图变更语义 |
| 运行引擎（持久化计划与游标、暂停与恢复） | 审批必须发生在步骤之前，且运行能在人拍板后继续；内存里的运行无法在重启后恢复 | 让运行遇到审批就结束、事后再审——丢掉改一下、从这里继续等人在环上的能力 |
| 任务台的 14 个手写组件 | 轨迹每轮都一样、关系到审批，必须由运行记录而不是模型渲染 | 把任务台也交给 A2UI——模型就能影响审批界面的结构 |

## Implementation Concern Map

*关注点不是工作包，也不可执行；`/spec-kitty.tasks` 会把它们翻译成工作包。*

### IC-01 — 包骨架、入口与打包

- **Purpose**: 让工作台能以一条命令安装、启动，包内静态与数据文件能进入源码包与 wheel，缺失前端产物时有明确行为，且不与 Explorer 冲突。
- **Relevant requirements**: FR-090、FR-093、NFR-007、NFR-008、C-001、C-005、C-006
- **Affected surfaces**: `semantica/workbench/{__init__,__main__,cli,app,settings}.py`、`pyproject.toml`、`uv.lock`、`MANIFEST.in`、`semantica/workbench/.gitignore`、`workbench/{package.json,.npmrc,vite.config.ts}`、`tests/workbench/test_packaging.py`
- **Sequencing/depends-on**: none
- **Risks**: 包数据或清单漏项导致 wheel 里没有前端产物或目录文件——用「构建源码包 → 解包 → 构建 wheel → 解包 → 断言文件齐全」兜住；`uv lock` 未同步使持续集成失败；入口模块顶层导入重量级依赖拖慢 `--help`；随发布的 wheel 分发受「持续集成接入」决策约束，未接入前入口必须能以仅接口模式运行并说明如何构建前端。

### IC-02 — 持久化层

- **Purpose**: 提供事务一致、强制终止后不丢不坏的状态存储，内容寻址的不可变工件库，以及带持久计数器的持久化事件日志。
- **Relevant requirements**: FR-040、FR-064、FR-071、FR-091、NFR-003、NFR-009
- **Affected surfaces**: `semantica/workbench/db/**`、`repositories/**`、`artifacts.py`、`eventbus.py`、`tests/workbench/test_restart.py`
- **Sequencing/depends-on**: IC-01
- **Risks**: 校验落在事务外形成「先查后写」的竞态——所有带守卫的写入走显式立即事务并在事务内复核；工件半截写入——临时文件加原子改名，命中时重算哈希；事件编号若从保留窗口的最大值推导会在清理后回退——用独立的每项目计数器。

### IC-03 — 领域模型、状态机、身份与审计规则

- **Purpose**: 把项目指针、提案状态机（含首次发布与三类来源）、运行状态机（含暂停与恢复的迁移表）、显示态的单一推导函数、风险策略文件、密钥身份、角色、执行身份与审计规则做成纯 Python、可全量单测的模块。
- **Relevant requirements**: FR-004、FR-050、FR-051、FR-053、FR-054、FR-064、FR-092、FR-103、FR-115、NFR-004、C-003、C-007
- **Affected surfaces**: `semantica/workbench/domain/{models,proposal_state,run_state,display_state,risk_policy,roles}.py`、`auth.py`、`policy/**`、`tests/workbench/guard/test_audit_tamper.py`
- **Sequencing/depends-on**: none（与 IC-02 并行，接口先约定）
- **Risks**: 把「数据已变化」「最后两分钟」「他人已处理」误做成持久化状态，或在前端再写一份推导；批准按「决定数」而不是按互不相同的评审者计；运行状态机出现停下了却无法继续、或批准了却不知由谁执行的迁移；风险级别写在多处而没有优先级；放权授权被当成策略之外的第二来源。


### IC-04 — 内核适配层：输入侧

- **Purpose**: 在进入内核前消除已核实的输入侧缺陷：中文名的 IRI 撞车与属性名折叠、空值与空字符串污染类型推断、关系名与字段名同名导致整次失败、原始类型名不匹配、集合顺序不稳定。
- **Relevant requirements**: FR-010、FR-011、NFR-001
- **Affected surfaces**: `semantica/workbench/kernel/{identify,normalize_in}.py`、`tests/workbench/kernel/`
- **Sequencing/depends-on**: none
- **Risks**: ASCII 化策略影响可读性与稳定性——确定性映射并在标签中保留原文；金标测试判别力不足——直接断言列表已排序去重（与哈希种子无关）、种子扫描不少于 16 个、夹具含空字符串、并以变异验证排序步骤不可删。

### IC-05 — 内核适配层：输出侧、导出与导入

- **Purpose**: 在离开内核后得到稳定、可比较的规范形态，以自有断言取代不可信的内置「通过」标志；导出经导出视图并以往返哈希相等验证；导入保留原貌并可对账。
- **Relevant requirements**: FR-012、FR-013、FR-014、FR-021、FR-030、FR-041、FR-062、NFR-009、C-003
- **Affected surfaces**: `semantica/workbench/kernel/{canonical,quality,diff,export,shacl,ingest}.py`、`tests/workbench/kernel/{test_export_roundtrip.py,test_import_census.py}`
- **Sequencing/depends-on**: IC-04
- **Risks**: 内核导出器以顶层 `uri` 为锚、按 Pascal 规则重铸名字、只读 `subClassOf`——导出视图把全部引用解析为绝对 IRI 并写入导出器实际读取的键，随后以往返相等兜底；SHACL 对多值域只取第一个、`include_inherited` 默认开启——适配层钉死该选项并改为逐项集合相等；导入只覆盖类与属性、注释与导入声明在内核里会丢——适配层自行提取，其余三元组按封闭类别对账。

### IC-06 — 生成、导入与运行编排

- **Purpose**: 把来源变成草稿的全过程做成可留痕、可复现的运行：路径校验、探测与内容指纹、9 步流水线映射为计划里的步骤、快照落盘、运行记录；运行由运行引擎驱动。
- **Relevant requirements**: FR-002、FR-003、FR-020、FR-021、FR-022、FR-042、NFR-004、C-004
- **Affected surfaces**: `semantica/workbench/kernel/{generate,ingest,grow}.py`、`services/{source,generation}.py`、`tests/workbench/test_security_baseline.py`
- **Sequencing/depends-on**: IC-02、IC-05、IC-17
- **Risks**: 来源每次运行重读可变文件——记录内容指纹并在变化时提示；来源路径成为读任意文件的入口——每次打开按真实路径重新校验、只接受常规文件、模型可调工具只收来源标识符；上传写侧（文件名、大小上限）未设计——生成不重复的文件名并限制大小；大来源阻塞事件循环——运行在工作线程中执行；内核引擎默认会构造大模型客户端——数据驱动路径显式关闭；每一步要声明是否可重入，否则恢复时无法判断能否重做。


### IC-07 — 产物卡片目录与消息构建

- **Purpose**: 定义本体建模专用的**产物卡片**目录（不含任务台组件），让服务端成为协议消息、数据与文本的唯一书写者，并让「目录缺实现」成为会失败的检查。
- **Relevant requirements**: FR-073、FR-074、FR-078、FR-079、NFR-004、NFR-005、C-002、C-003
- **Affected surfaces**: `semantica/workbench/a2ui/**`、`semantica/workbench/agent/card_plan.py`、`workbench/src/features/a2ui/**`
- **Sequencing/depends-on**: none
- **Risks**: 渲染库对缺实现的组件只登记 `unknown-type` 节点、不写控制台——必须先挂错误钩子再投喂，并用金标消息样本经过真实处理器；渲染库不提供组件类型标注——由应用的宿主包装组件自行输出；处理器的协议版本选项默认不是 1.0——工厂显式设置并单测；模型文本里的数字无人管——只允许占位符，整段校验后下发；Markdown 链接与图片策略未写——禁用原始 HTML、图片不渲染、链接默认不可导航。把两段式做成固定模板——第二阶段的组合必须由模型按上下文决定，并用「同一请求在不同上下文下组合不同」的用例验证。

### IC-08 — 前端壳与设计规范

- **Purpose**: 按后台界面技能建立可交付的壳：设计规范先行、语义 token、五态七态、国际化、可访问性，以及内容安全策略。
- **Relevant requirements**: FR-080、FR-082、FR-083、NFR-004、NFR-006、C-006、C-008
- **Affected surfaces**: `workbench/DESIGN.md`、`workbench/src/{App.tsx,router.tsx,styles/**,i18n/**,security/**}`、`features/{projects,ontology,quality,versions}/**`、`semantica/workbench/app.py`（响应头）
- **Sequencing/depends-on**: IC-01
- **Risks**: 先写组件后补状态矩阵；对话入口遮挡项目内容——把退让顺序先写进设计规范；国际化只搬一半导致界面显示原始键名——键集约束与类型增强两半都搬；截图审查看不出焦点被遮挡与横向溢出——加自动化扫描与脚本断言。

### IC-09 — 持久化事件与传输

- **Purpose**: 事件先落库再下发、编号永不回退，步骤事件携带结构化结果与产物引用，断线、重启与窗口清理后可按水位续传或显式重同步，连接经鉴权。
- **Relevant requirements**: FR-070、FR-071、FR-072、FR-078、FR-102、FR-120、NFR-003、NFR-004、NFR-010
- **Affected surfaces**: `semantica/workbench/{eventbus.py,routes/{threads,runs,events}.py,services/thread.py}`、`workbench/src/api/sse.ts`、`workbench/src/features/{a2ui,console}/**`、`tests/workbench/test_stream_limits.py`
- **Sequencing/depends-on**: IC-07、IC-08
- **Risks**: 原生事件源不能带请求头，容易把密钥放进地址——改用带鉴权头的流式读取；同一批协议消息既在历史里又在事件日志里，重复投喂会抛完整性错误或静默覆盖旧值——以消息的事件水位为续传起点并丢弃不大于水位的事件；保留窗口不足时静默跳过——显式发重同步信号；长连接无上限——设每进程与每项目的连接数与寿命上限；步骤结论的数字直接写进事件文本——事件携带结构化结果，文案由模板或模型在服务端生成。


### IC-10 — 计划、编排与接地

- **Purpose**: 让模型在可信工具之上工作：先出计划（需要时预览），再逐步执行；遇到 L2/L3 步骤把控制权交给运行引擎暂停，批准后从游标继续，改一下则重新计划；系统上下文含当前快照摘要；输出是受校验的卡片计划。判断类工作（输入分流、术语映射建议、生长建议的选择、重复判断、审计判断）交给本地决策模型，按概率与阈值决定自动生效还是交给人。
- **Relevant requirements**: FR-074、FR-075、FR-076、FR-077、FR-079、FR-104、FR-107、FR-112、FR-122、FR-123、NFR-005、NFR-012、C-003、C-009
- **Affected surfaces**: `semantica/workbench/agent/{planner,orchestrator,tools,grounding,card_plan,judgment}.py`、`semantica/workbench/kernel/{llm,decision}.py`、`tests/workbench/agent/test_judgment.py`（固定概率的假决策服务）
- **Sequencing/depends-on**: IC-06、IC-07、IC-09、IC-17
- **Risks**: 结构化输出在自定义接口地址下不生效——自带校验与修复循环，重试有上限；模型把审批动作当作可调用工具——审批工具不注册给模型并用敌意假模型验证；接地摘要超出上下文预算——按规模截断并标注；计划里的估计数字被当成实测——标注「估计」；等待审批时用户用自然语言说怎么改——模型只把它转成参数修改的建议，经用户确认后才生效。决策模型的时延随状态长度与题数增长——状态只放短名单与摘要，不把整个本体塞进去；题目的措辞要可核对，不问「你有多大把握」这类元问题（实测这种题概率几乎均匀，会触发长思考）。


### IC-11 — 提案、审批与执行的语义

- **Purpose**: 把「需要人拍板的一件事」做成统一对象：由任务的 L2/L3 步骤、页面的提交或 L3 的计划产生；批准即授权执行一次；改一下重新计划；拒绝跳过；从这里继续；数据已变化可查看并采用新版本。
- **Relevant requirements**: FR-050–FR-056、FR-104、FR-105、FR-106、FR-118、FR-121、FR-064、FR-081
- **Affected surfaces**: `semantica/workbench/services/{proposal,approval,publish}.py`、`domain/{proposal_state,display_state}.py`、`tests/workbench/test_transaction_discipline.py`
- **Sequencing/depends-on**: IC-03、IC-05、IC-17
- **Risks**: 批准与执行之间证据变化（事务内复核）；执行身份不确定（I-16）；重新计划后的依据版本与旧批准的关系（旧批准失效、依据版本递增）；从页面发起的发布与运行内的执行必须走同一个入口与同一套守卫。


### IC-12 — 现成本体审计、演化与治理

- **Purpose**: 支撑手里已有本体的团队：导入对账、结构检查、SHACL 校验、能力题、版本与差异、生长建议、命名与模块、对齐与词表。
- **Relevant requirements**: FR-031、FR-032、FR-043、FR-060、FR-061、FR-063
- **Affected surfaces**: `semantica/workbench/kernel/{shacl,grow,align}.py`、`services/**`、`workbench/src/features/{quality,versions}/**`
- **Sequencing/depends-on**: IC-05、IC-06
- **Risks**: 大型词表（仓库内 FIBO 全量约 146 MB）不能整体载入浏览器——按模块懒加载；校验引擎缺失时必须明确提示而不是静默跳过。

### IC-13 — 文档驱动生成与双模型协同

- **Purpose**: 让业务描述也能变成草稿：生成者与审计者交叉复核，分歧交人终裁。
- **Relevant requirements**: FR-023、FR-024
- **Affected surfaces**: `semantica/workbench/agent/dual_model.py`、`kernel/{generate,llm}.py`
- **Sequencing/depends-on**: IC-10
- **Risks**: 内核的文本生成路径没有默认模型且未经核实可靠——显式传入提供商与模型并在适配层兜底；中文文档里模板编号有不一致（H、I 未定义），以 A–G 为准。分歧的裁决不另起机制：`adjudicate` 是内置动作类（默认策略 L2），走同一套提案与审批卡，人在卡上三选一并写入只增不改的终裁记录（data-model.md Entity 30）。

### IC-14 — 交付与衔接

- **Purpose**: 让本体「能被别人用」：带清单的交付包、Markdown 文档、到 Explorer 的深链、给外部智能体的 MCP 出口。
- **Relevant requirements**: FR-060、FR-061、FR-062、US10
- **Affected surfaces**: `semantica/workbench/kernel/export.py`、`services/export.py`、新增的 MCP 资源模块
- **Sequencing/depends-on**: IC-05、IC-11、IC-12
- **Risks**: 已核实：Explorer 只以 `--graph <ContextGraph JSON>` 启动且加载的是上下文图而不是本体，其鉴权只认环境变量（`SEMANTICA_ALLOW_ANONYMOUS=true` 即匿名）。深链 = 适配层把已发布快照转成 ContextGraph JSON（`kernel/explorer_graph.py`，以 `ContextGraph.save_to_file` 的输出为准）→ 以匿名模式、仅回环地址启动 Explorer；界面如实写明「匿名、仅本机」。MCP 出口不引入 SDK（C-005）：仓库两个既有实现都是手写的 stdio JSON-RPC，新增模块沿用该线协议并以新增方式暴露，不改动它们。

### IC-15 — 验证与质量门

- **Purpose**: 让「完成」可被客观判定，且每项检查在缺陷出现时都会变红。
- **Relevant requirements**: FR-093、FR-117、NFR-001–NFR-011、SC-001–SC-014、FR-124、C-001、C-004、C-006、C-010
- **Affected surfaces**: `tests/workbench/**`、`workbench/tests/**`、`workbench/e2e/**`、`kitty-specs/ontology-workbench-01M8K940/demos/**`
- **Sequencing/depends-on**: 贯穿全部关注点
- **Risks**: 恒真的测试是最大的风险——逐项按 Test Strategy 的对照表落实；端到端测试依赖浏览器二进制的可用性；截图审查是人工门，需要在工作包的完成定义里写明。**界面演示同样是人工门（C-010）**：每个有界面可见的工作包都带一份演示清单，开发完成后在「构建产物 + 真实应用 + 临时工作区」上逐项向用户演示并留档，未演示的工作包不得标记完成。

### IC-16 — 草稿编辑服务与术语映射

- **Purpose**: 提供不经内核就能改写本体的唯一写路径：可逆编辑与术语映射，并保证它与生成走同一套规范化与断言。
- **Relevant requirements**: FR-001、FR-004、FR-094、FR-010、FR-012、FR-013、FR-014、FR-040
- **Affected surfaces**: `semantica/workbench/services/draft.py`、`kernel/draft_ops.py`、`repositories/terms.py`、`workbench/src/features/ontology/**`
- **Sequencing/depends-on**: IC-02、IC-05
- **Risks**: 编辑绕过规范化——编辑服务只能产出「待规范化草稿」，落盘前必经 `canonicalize` 与 `run_quality`；人工命名与自动命名互相覆盖——人工条目为权威。

### IC-17 — 运行引擎

- **Purpose**: 拥有运行的状态：持久化的计划与游标、在 L2/L3 步骤之前暂停、凭一次性执行授权执行并继续、改一下后重新计划、重试策略、安全点停止、无进展与预算暂停、按恢复表处理重启与中断（含效果探测）、超时与无进展扫描器。
- **Relevant requirements**: FR-103、FR-105、FR-108、FR-109、FR-117、FR-118、FR-119、NFR-003、NFR-010
- **Affected surfaces**: `semantica/workbench/services/run_engine/`（子包：engine、steps、hooks、recovery、scanner、worker、compose，以及 WP16/WP17 接入的 suspension、wake、replan、handoff、budget_gate）、`repositories/{runs,plans,execution_grants}.py`
- **Sequencing/depends-on**: IC-02、IC-03、IC-06
- **Risks**: 幂等重入——恢复或重试时重复执行已完成的步骤（游标持久化、每一步声明是否可重入、执行一次的动作靠唯一约束）；长步骤的取消点（每一步声明安全点）；截止与无进展的定时器在重启后重排；正在执行中被强制终止的步骤算未完成，恢复时按可重入声明决定重做还是标记失败。

### IC-18 — 任务台界面

- **Purpose**: 按界面技能做人在环上的主界面：四区布局、任务队列、运行视图与步骤轨迹、审批卡、凭据栏、成本条、输入旁路、计划预览；14 个手写组件配齐状态矩阵与五态七态。
- **Relevant requirements**: FR-081、FR-082、FR-100、FR-101、FR-102、FR-110、FR-111、FR-112、FR-116、NFR-006、NFR-010、NFR-011、C-008
- **Affected surfaces**: `workbench/src/features/console/**`、`workbench/DESIGN.md`、`workbench/src/router.tsx`
- **Sequencing/depends-on**: IC-08、IC-09、IC-17、IC-21
- **Risks**: 用手写静态假状态搭界面——必须用回放事件流；焦点与播报——审批卡出现时焦点落在标题并用 assertive 播报，步骤更新用 polite；1280 以下的退让（凭据栏变抽屉、队列进抽屉、审批卡吸顶）；深色任务队列是签名元素，理由必须写进设计规范；运行条吸底时遮挡焦点。

### IC-19 — 页内 AI 与来源标记

- **Purpose**: 让 AI 出现在用户已经在工作的地方：选中即委托、问这份数据、AI 发现、运行条、AI 应用的筛选；agent 的改动可见、可撤销、带来源标记；页内 AI 默认只读。
- **Relevant requirements**: FR-113、FR-114、FR-079、NFR-006
- **Affected surfaces**: `workbench/src/features/inpage/**`、`semantica/workbench/services/{inpage,thread}.py`
- **Sequencing/depends-on**: IC-10、IC-18
- **Risks**: 做成常驻聊天侧栏；AI 改动没有撤销入口；问答没有依据链接；选中对象没有作为第 0 步凭据显式传入，让 agent 自己去找；筛选条件没写进地址。

### IC-20 — 成本、预算、权限与逐步放权

- **Purpose**: 能力、代价与边界可见：每次运行的步数、耗时、token 与费用；本期预算与用量、用满时在安全点暂停；「它能看到什么」「它能动什么」两张清单；由人显式开启、可关闭的逐步放权。
- **Relevant requirements**: FR-051、FR-109、FR-110、FR-115、FR-054
- **Affected surfaces**: `semantica/workbench/{usage.py,services/budget.py,services/delegation.py}`、`workbench/src/features/governance/**`、`workbench/src/features/console/{CostStrip,BudgetBar,PermissionList}.tsx`
- **Sequencing/depends-on**: IC-10、IC-18
- **Risks**: 费用数字的来源——只取提供商返回的用量记录，按配置单价折算并标注，缺失时显示缺失而不是估算；放权被模型利用——授权只能由人开启，有效级别的计算有表驱动测试；预算用满时不得中途截断正在执行的已批准步骤。

### IC-21 — 回放与评测

- **Purpose**: 用录制的回放事件流而不是手写假状态来搭建和测试任务台；六类运行各一份夹具；走查的数据与断言固化为回归测试。
- **Relevant requirements**: FR-117、FR-120、FR-081、NFR-011、NFR-010
- **Affected surfaces**: `tests/workbench/run_engine/scenarios/**`（驱动引擎的场景脚本）、`tests/workbench/replays/**`（导出的夹具：事件流、录到的协议消息、按事件编号对齐的查看者快照、事件结构哈希）、`tests/workbench/test_replays.py`、`workbench/src/features/console/replays/**`、唯一的折叠函数 `workbench/src/features/console/fold.ts`、导出脚本 `semantica/workbench/tools/export_replay.py`
- **Sequencing/depends-on**: IC-09、IC-17
- **Risks**: 夹具与真实事件漂移——夹具必须由真实运行录制，事件 schema 变更后重录；回放只测前端就测不到后端——后端回放测试用同一份夹具重建运行状态。


## Key Tradeoffs

| 决策 | 选择 | 放弃的方案 | 理由 |
|------|------|-----------|------|
| 工作台落点 | 仓库内新增同级目录 | 扩展 Explorer；独立仓库 | 开闭原则；Explorer 绑定内存状态；独立仓库会割裂对内核的进程内调用与中文文档 |
| 前端产物位置 | 包内 `semantica/workbench/static/` | `semantica/static/workbench/` | Explorer 构建会清空共享目录；包数据模式不含子目录 |
| 界面样式 | 语义 token + 手写组件，不用组件库 | 沿用先例的 MUI | 界面技能的 token 是 CSS 变量，`--a2ui-*` 可直接映射；原生 HTML 优先；减少依赖面 |
| 状态存储 | 标准库 SQLite + 顺序迁移 | 复用内核某模块自带的 SQLite 存储 | 那些存储的模式是各自的领域专用，且非公开契约 |
| 协议消息书写者 | 服务端 | 模型直出协议消息 | 服务端持有事实数据；协议错误面最小；先例已验证后端白名单可控 |
| 助手文本 | 整段校验与占位符填充后下发 | 逐字流式 | 逐字流式让「文本里的数字带来源」无法验证 |
| 审批路径 | 直达 REST | 经对话轮次 | 模型不得出现在审批链路上（风险不可被模型降级） |
| 身份 | 只认每请求出示的密钥 | 服务端提供「切换身份」端点 | 可被代为切换的身份让职责分离与审计归属都只是界面约定 |
| 策略变更 | 只经人工编辑文件，服务检测并审计 | 提供修改策略的接口 | 本地模式下该接口的审批链不可达，等于一条无人看守的旁路 |
| 依据是否变化 | 由项目指针判定 | 比较快照哈希 | 快照不可变，哈希比较恒真 |
| 发布语义 | 以目标快照整体替换当前已发布版本 | 把差异叠加到已发布版本 | 叠加在并发发布时会静默覆盖；整体替换可由指针守卫判定 |
| 卡面状态 | 服务端一处推导并下发 | 前端再写一份推导 | 两份实现必有一份缺测试 |
| 事件续传 | 持久化事件日志 + 持久计数器 + 消息水位 | 内存重放缓冲 | 重启与溢出时内存缓冲静默缺失；按最大值编号在清理后会回退 |
| 导出 | 导出视图 + 标识符逐一相等 + 往返哈希相等 | 直接调用内核导出器并数个数；只做往返哈希 | 导出器按自己的规则重铸标识符；数量断言拦不住丢失；只做往返哈希发现不了「路径错、本地名没错」的悬空 |
| 导入 | 类与属性进入建模，其余按封闭类别对账 | 承诺「往返不丢三元组」 | 后者对现成本体不可达，只能被含糊措辞掩盖 |
| 审计完整性 | 触发器 + 哈希链 | 仓储不暴露更新方法 | 约定挡不住直接改库 |
| 内核缺陷处理 | 适配层兜住 + 金标钉住 | 修改上游 | 开闭原则；上游合并零冲突 |
| 遇到审批 | 运行在步骤前暂停，批准后继续 | 让运行结束、事后再审 | 后者丢掉改一下、从这里继续等人在环上的能力；暂停的唤醒者与执行身份可以明确定义 |
| 任务台界面 | 手写组件，由运行记录与事件渲染 | 也交给 A2UI | 任务台每轮都一样且关系到审批，不能让模型影响它的结构；产物卡片才每轮不一样 |
| 对话形态 | 轨迹为主、输入旁路为辅 | 聊天记录流 | 结构化轨迹回答「它在做什么、要不要继续」，聊天流会把注意力从轨迹移开 |

## Risks & Mitigations

| # | 风险 | 可能性 | 影响 | 缓解 |
|---|------|--------|------|------|
| R-1 | A2UI 的 0.x 接口在升级时变动 | 中 | 中 | 精确锁版；协议交互集中在 `features/a2ui` 与 `a2ui/`；升级前读变更日志并重放对话；升级时重跑 `npm audit` 并重放 zod 公告的可达性探针（WP05，2026-11-30 加入——见 reasons-canvas 的风险接受条目） |
| R-2 | 与上游合并时内核行为变化 | 中 | 高 | 适配层金标测试 + 上游零改动守卫；失败时修适配层而非改期望值 |
| R-3 | 范围过大（M0–M4） | 高 | 中 | 里程碑各有退出标准；M3、M4 可在不改规格的前提下拆为后续 mission |
| R-4 | 分发链路不可达：包内静态不入库、发布流程只构建 Explorer 的前端，发布的 wheel 里没有工作台页面甚至目录文件 | 高 | 高 | `MANIFEST.in` 纳入允许清单；「源码包 → wheel → 解包断言」测试；入口在缺前端产物时进入仅接口模式并说明；把发布接入作为显式决策（已登记），未接入前 NFR-007 后半句如实标为受阻 |
| R-5 | Explorer 深链受鉴权与启动参数限制 | 高 | 低 | 仅在本地匿名模式提供；界面如实标注限制 |
| R-6 | SSE 被中间层缓冲或连接失控 | 低 | 中 | 关闭缓冲、心跳、连接数与寿命上限 |
| R-7 | 模型结构化输出不稳定 | 中 | 中 | 校验与修复循环、重试上限、失败回退文字并明确标注 |
| R-8 | 大词表拖慢界面 | 中 | 中 | 按模块懒加载；只把摘要送进浏览器 |
| R-9 | 长运行阻塞界面写入 | 中 | 中 | 运行放线程池；写事务短小；SQLite WAL |
| R-10 | 示例或夹具混入真实企业与单号 | 低 | 高 | 所有夹具虚构并在文档标注；评审清单固定一项 |
| R-11 | 文档漂移（中文文档锚定旧版本内核） | 高 | 低 | 以代码核查为准；文档中的模板与阶段编号不一致处在适配层注释里写明 |
| R-12 | 内核存在进程级单例，并发调用互相干扰 | 中 | 中 | 适配层内单锁串行化内核调用 |
| R-13 | 仓库 CI 的 Node 20 已过维护期 | 高 | 低 | 工作台自带 `engines` 钉受支持的 LTS 线；接入 CI 时一并处理 |
| R-14 | 目录缺实现时渲染端静默留白 | 中 | 高 | 先挂错误钩子再投递；金标消息过真实处理器；「每个组件至少渲染一次」断言 |
| R-15 | 导出与内核行为不一致：按 Pascal 规则重铸标识符、只读 `subClassOf`、多值域只取第一个 | 高 | 高 | 导出视图全部解析为绝对 IRI；标识符逐一相等加往返哈希相等；SHACL 钉死继承选项并逐项集合相等 |
| R-16 | 导入丢失：内核不提取导入声明、注释存取字段不一致；类与属性之外的内容不进规范形态 | 高 | 中 | 适配层自行提取并保留原 IRI；其余按封闭类别对账；原件随快照保留 |
| R-17 | 历史消息与事件日志重复投喂：重复创建界面区域抛错，仅含数据更新的重复会静默用旧值覆盖新值 | 中 | 高 | 消息带事件水位；以水位为续传起点；重叠用例与去重变异验证 |
| R-18 | 事件清理后编号回退 | 中 | 中 | 每项目持久计数器，清理不触碰 |
| R-19 | 未鉴权请求的失败被写进只增不删的审计表而被刷写 | 中 | 中 | 只有已认证身份的操作进审计链；其余进有界运行日志 |
| R-20 | 运行引擎的幂等重入：恢复或重试时重复执行已完成的步骤 | 中 | 高 | 游标持久化；每一步声明是否可重入；执行一次的动作靠唯一约束；重启测试覆盖三种状态 |
| R-21 | 审批疲劳：审批太多，用户习惯性点同意 | 中 | 高 | 只有 L2/L3 出卡；L3 先批计划；逐步放权由人显式开启 |
| R-22 | 计划预览里的估计数字被当成实测 | 中 | 中 | 标注「估计」；成本条只显示实测 |
| R-23 | 回放夹具与真实事件漂移；「夹具由真实运行录制」与「任务台从夹具开始搭」互相等待 | 中 | 中 | 先写驱动运行引擎的场景脚本（含预算暂停的最小实现），再导出夹具，再搭任务台；夹具记录事件结构哈希，结构变更而未重录时测试变红；线上与回放共用同一个折叠函数 |
| R-24 | 决策模型时延：本机实测约 130–160 个输入 token 的状态，每题一次前向约 2.5 秒；开启长思考后一道没把握的题可达数分钟；状态越长越慢 | 高 | 中 | 默认 `think_mode=never`；状态不超过 300 个 token（先用确定性检索取短名单）；批量判断作为可见、可停止的步骤；长思考只在用户显式触发时对单题开启并限时；服务不可用时判断交给人 |
| R-25 | 决策模型权重为非商业许可；Q4_K_M 量化有精度损失（仓库自述最多 4.3 分） | 中 | 中 | 不随包分发权重（C-009）；在工作台自己的评测集上校准阈值，审计类用途阈值更高；阈值与评测集版本随判断留痕 |
| R-26 | 某条流的事件在客户端离线期间被全部清理、且此后再无新事件：按流判断缺口的判据不会触发重同步，客户端可能停在旧视图上而不自知 | 低 | 中 | 当前以重连时核对运行快照的 `as_of_seq` 兜底；后续决策候选：每条流保留一个不清理的「流头」事件（登记为待定项） |

## Test Strategy

每类保证都对应一个**会失败**的检查，并注明它在什么缺陷下变红。

| 保证 | 检查 | 变红条件 |
|------|------|----------|
| 确定性哈希 | 规范形态所有列表已排序去重的直接断言；不少于 16 个哈希种子；变异检查 | 去掉排序步骤；出现新的不稳定字段 |
| 输入侧归一化 | 金标夹具：中文类型与字段（含会撞 IRI 的组合）、数值字段含 `None` 与 `""`、同名冲突、对象输入、小样本 | IRI 撞车、属性折叠、数值变字符串、整次调用抛错 |
| 空本体、无大模型客户端、质量门不读内置标志 | 类数为 0 的夹具；断言引擎无大模型客户端且无告警；把内置 `validation.valid` 改成假后报告不变 | 空本体被判通过；构造了客户端；报告随内置标志变化 |
| 导出核对 | 夹具含类层级、待命名术语（`Term_xxxxxxxx`）、多值域、非 `"1.0"` 项目版本、带属性注释与导入声明的快照。标识符级：解析最终文本，按类型分组后类/属性/定义域/值域/父类的 IRI 集合与期望逐项相等。内容级：以期望形态的基址、名称、版本重新导入 → 规范化 → 内容哈希等于原快照。变异验证两个：基址路径改错而本地名不变 → 标识符级红、内容级不变；删去 `rdfs:label` → 标识符级不变、内容级红 | 层级丢失；标识符被重铸或悬空；值域被截断；属性注释或导入声明丢失；标签丢失 |
| SHACL 完整性 | 钉死 `include_inherited`；(目标类、路径、类或数据类型) 集合与期望逐项相等 | 属性丢失；多值域只剩第一个 |
| 导入对账 | 仓库内 FIBO 切片与含导入声明、注释、个体、限制、外部类引用的夹具：每个三元组按有序判定树恰好归入一类；由规范形态反推的已建模数 + 各类别计数 = 源文件总数；不钉具体数字 | 出现落不进判定树的三元组；注释或导入声明丢失；公共 IRI 被改写；按树数出的已建模数与由规范形态反推的不一致 |
| 编辑同断言 | 自指父类、值域指向不存在的类、与既有标识符重名 | 非法编辑被接受 |
| 状态机 | 表驱动：每条合法迁移与全部非法迁移；角色不符、自批、批准人重复、超时、指针已变、首次发布 | 任何放行了非法迁移 |
| 审计完整性 | 直接更新或删除审计行必须失败；改动链上任意一条后校验必须报告位置；已认证身份的被拒操作在回滚后仍留痕；未鉴权请求不产生审计行 | 触发器缺失；链校验漏报；拒绝事件丢失；刷写可写入 |
| 策略文件 | 启动时写入带哈希的加载事件；运行中改动文件后出现变更事件并重新加载 | 文件被改而审计无记录 |
| 安全基线 | 来源路径指向允许根之外、经符号链接逃逸、非常规文件；密钥出现在地址、日志或审计正文；非允许的主机头或跨源请求；模型文本含原始 HTML、脚本、远程图片或可导航链接；除模型端点外无出站请求 | 任一被接受或未被拒 |
| 事务纪律 | 两个并发批准请求只有一个成功；守卫读取的指针在事务内被并发改动时后到者失败 | 出现「先查后写」竞态 |
| 重启恢复 | 子进程在写入的注入点被 `SIGKILL`，重启后断言：被引用的工件全部存在且重算一致、无残留运行、已提交状态完整 | 半截工件、悬挂运行 |
| 分层与上游零改动 | AST 导入门；路径白名单守卫（比对已提交的树与写死的基线提交号）；各自做一次变异验证 | 禁区出现导入；允许清单外出现改动（含新增） |
| 协议与目录 | Python 导出目录与每类卡片、重连场景的金标消息样本；Node 用应用的处理器工厂跑，**先挂错误钩子再投递**；断言双通道零错误、每个目录组件至少渲染一次（应用自己输出的类型标注）、工厂选项的版本为 1.0 | 目录缺实现；处理器被配置成其他协议版本 |
| 数字来源 | 每个数值单元（含助手文本中的数字）带来源标注并与后端产物同值；敌意假模型（文本与数据塞数字、请求审批动作、引用不存在的产物） | 出现无来源数字；敌意输出未被拒 |
| 灵活组合 | 用配合型假模型给出两轮不同上下文的卡片计划（不同种类、数量、顺序），经真实处理器渲染；目录外的组件被拒 | 每轮只能是固定模板；目录外组件被接受 |
| 断线续传 | 历史消息与保留窗口重叠时重放零错误、卡片与数据一致；事件中途重启；越出保留窗口；第二个标签页；清理旧事件后编号不回退；别的会话把项目级窗口推过本会话水位时不误触发重同步；去掉水位去重规则必须变红 | 重复投喂；静默跳过；编号回退；每次重连都被迫重建 |
| 连接上限 | 第 65 个进程级连接、第 17 个项目级连接被拒；连接到期前收到关闭通知；身份变化后流被重建 | 超限被接受 |
| 暂停与恢复 | 表驱动覆盖运行状态机的全部迁移；五种唤醒事各一例；等待期间 `SIGKILL` 重启后批准并继续；恢复后已完成的步骤不重跑 | 出现无法继续的停下；批准了却不知由谁执行；步骤被执行两次 |
| 执行身份与授权 | 发起者只有建模者角色、步骤需要发布者：批准达到人数的同一事务产生一次性执行授权，执行身份为投出最后一票合格批准的发布者；审计同时有发起者、批准者、执行身份、触发执行者与依据版本；授权只能用一次；执行前复核执行身份仍持有角色；在执行函数之外调用被批准动作的处理函数会使 AST 导入门变红 | 以发起者身份越权执行；授权被用两次；审计缺任一方；出现第二个执行入口 |
| 重新计划与数据已变化 | 改参数后依据版本递增、旧批准失效、写明改了什么；采用新依据版本后差异与质量报告重算 | 旧批准仍有效；依据版本不递增 |
| 计划预览 | L3 与多步骤任务先出计划；估计值带标注；L0/L1 直接开始 | L0/L1 也要确认；估计值没有标注 |
| 失败、无进展与预算 | 重试策略（立即、2/4/8 秒、最多 3 次）用尽后停下保留现场；长时间无进展暂停；预算用满在下一步前暂停且已批准单步执行完 | 中途截断正在执行的已批准步骤；无限重试 |
| 回放 | 六类运行的夹具驱动任务台：队列、轨迹、审批卡、凭据、预算五处同步；焦点位置正确 | 任一处不同步；夹具是手写假状态 |
| 恢复表与折叠函数 | 恢复表的每一行各一例（含截止时刻在停机期间已过、批准后执行前被中断、重新计划中被中断、计划预览中被重启）；效果探测为已发生时补记而不重做；线上视图与回放视图由同一折叠函数产出且一致；夹具的事件结构哈希与当前一致；没有消息行的产物卡片批次被拒 | 被中断的步骤被重做两次；线上与回放不一致；夹具过期仍通过 |
| 决策模型接入 | 用固定概率的假决策服务测试分流、阈值、自动生效的可撤销性、留痕与不可用时的降级；真实本地服务只做可选的冒烟与评测集校准，不进常规回归 | 概率低于阈值的判断被自动生效；判断没有留痕；服务不可用时运行失败而不是交给人；模型给出的风险级别被采信 |
| 页内 AI | 选中即委托的第 0 步凭据等于选中对象；问答带依据链接；AI 应用的筛选可撤销并恢复；筛选在地址里；页内写操作转成任务 | 选中对象丢失；撤销不恢复；页内直接写 |
| 逐步放权与预算 | 只有策略标为可委托的动作类出现开启入口，且达阈值；开启后仍生成提案并走同一执行入口、无需批准，执行身份为发起者且须持所需角色；每次运行有次数上限；在途运行中关闭授权后下一步立即恢复审批；L3 与不可逆动作类不可委托；敌意模型调用开启接口被拒；用量缺失时预算为「未知」并暂停；每次模型调用前查预算；工作区总上限不可被项目预算超过 | 未达阈值出现；关闭后仍自动；发起者缺角色却自动执行；缺失被当成零；一步内多次调用绕过预算 |
| 端到端 | 只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行，含深链刷新；缺前端产物时启动进入仅接口模式并给出说明 | 用开发服务器或伪造接口时测不到生产挂载 |
| 可访问性 | 自动化扫描跑「页面 × 可直达状态 × 四档宽度」，严重即失败；脚本断言无横向滚动、侧板打开时焦点不被遮挡 | 新增严重问题；布局溢出 |
| 分发 | 构建源码包 → 解包 → 构建 wheel → 解包 → 断言静态与数据文件齐全 | 清单或包数据漏项 |
| 内核串行化 | 用能探测并发重叠的假内核，多线程调用下断言无重叠 | 出现重叠调用 |
| 覆盖率门槛 | `pytest tests/workbench --cov=semantica.workbench --cov-branch --cov-fail-under=90`（WP33 的验收脚本） | 后端新增代码分支覆盖率低于 90% |
| 时延 | 端到端里断言：`approval.required` 事件到审批卡出现 ≤ 1 秒；到「需要你」计数、侧栏徽标与运行条徽标更新各 ≤ 1 秒（WP21、WP22） | 超过 1 秒 |
| 人工门 | 审批卡九态与步骤行八态在 1440/768/390 三档宽度下的截图审查 | 写入相关工作包的完成定义 |
| 界面演示（人工门，C-010） | 每个有界面可见的工作包开发完成后，在「构建产物 + 真实应用 + 临时工作区」上按其演示清单逐项向用户演示；清单、证据（截图或录屏）与用户结论留档在 `kitty-specs/ontology-workbench-01M8K940/demos/<工作包编号>/` | 工作包未经演示即标记完成；演示用的是开发服务器、伪造接口或静态截图 |

其余既有做法不变：服务与路由用临时工作区目录加 TestClient；前端组件覆盖五态七态（卡面状态只测渲染）；既有 Explorer 与内核模块的测试结果前后一致。

## Rollout

1. **M0**：包骨架、持久化、领域模型与身份、前端壳、A2UI 接入验证。退出：一条命令启动；强制终止后重启，项目仍在且无残留运行；浏览器里渲染出一张手写卡片，且故意声明一个缺实现的组件时测试会失败。
2. **M1**：适配层、生成与快照、草稿编辑与术语映射、产物卡片第一批、项目与本体页面、生成运行的步骤轨迹。退出：US1、US2 全部验收场景通过（无模型）；每一组导出夹具重新导入后哈希相同；生成运行以步骤轨迹呈现。
3. **M2**：任务台（队列、运行视图、审批卡、暂停与恢复、改一下、从这里继续、计划预览、凭据栏、成本条、输入旁路）、页内 AI 的四个入口与来源标记、编排器、提案/审批/发布。退出：US3、US4 验收场景通过；审批卡九态齐备；六类运行的回放全部通过；敌意假模型的输出被拒。。顺序：先做运行引擎与六类运行的场景脚本，导出夹具，再用夹具搭任务台；预算暂停的最小实现随运行引擎，预算条的界面在 M3 决策模型接入（健康探测、判断留痕、输入分流、术语映射建议）也在 M2；决策服务不在时判断交给人，其余功能不受影响。
4. **M3**：导入与对账、SHACL、版本/差异/生长、治理与交付包、权限与预算面板、运行结束小结、AI 发现、逐步放权、任务模板。退出：US5、US6、US8、US9、US11、US12、US13 通过。 生长建议与重复判断使用决策模型。
5. **M4**：文本驱动与双模型、Explorer 深链、MCP 出口、回放评测集固化、整体收尾。退出：US7、US10 通过，全部成功标准满足。

每个里程碑结束执行一次宪章复核；例外 E-1、E-2 在 M4 收尾时裁决去留。M2 的任务台必须从回放夹具开始搭，不从手写假状态开始。每个里程碑内有界面的工作包开发完成后逐个向用户演示并留档（FR-124、C-010），演示留档齐备才进入下一里程碑。
