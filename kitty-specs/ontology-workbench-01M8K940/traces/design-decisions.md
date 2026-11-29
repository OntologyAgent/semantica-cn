# Design Decisions

> Capture the rationale that would otherwise evaporate.

**Prompting questions**
- What decision was made?
- What alternatives were considered?
- What was the rationale — why this option over the others?

---

## Context

产品层决策见 `spec.md` §决策记录（D-01 至 D-10）；技术层决策的完整理由见 `research.md` §决策记录（D-T1 至 D-T18）；取舍表见 `plan.md` §Key Tradeoffs。本文件只记一句话版本与后续变化。

## Entries

- 2026-11-29 — Decision: 工作台落在仓库内的新增同级目录（`semantica/workbench/` + `workbench/`），不扩展 Explorer。Alternatives: 扩展 Explorer；独立仓库。Rationale: 开闭原则；Explorer 绑定内存状态；独立仓库会割裂进程内调用与中文文档。
- 2026-11-29 — Decision: 前端产物进包内 `semantica/workbench/static/`。Alternatives: `semantica/static/workbench/`。Rationale: Explorer 构建会清空共享目录；包数据模式不含子目录。
- 2026-11-29 — Decision: 所有对 Semantica 内部模块的调用经过适配层，缺陷在适配层兜住并用金标测试钉住。Alternatives: 修改上游。Rationale: 开闭原则；上游合并零冲突。
- 2026-11-29 — Decision: 标识符三级来源（人工术语表 → 确定性占位符 → 待命名告警）。Alternatives: 拼音转换；仅哈希；模型翻译。Rationale: 与方法论的术语归一步骤一致，不新增依赖，完全确定。
- 2026-11-29 — Decision: 审批动作直达 REST，不经模型；风险级别只来自人工策略文件。Alternatives: 审批经对话轮次。Rationale: 模型不得出现在审批链路上。
- 2026-11-29 — Decision: 界面数字只由服务端写入界面数据；模型输出受 schema 约束的卡片计划。Alternatives: 模型直出协议消息。Rationale: 服务端持有事实；协议错误面最小。
- 2026-11-29 — Decision: 持久化用标准库 SQLite + 顺序迁移；对话用 SSE。Alternatives: JSON 文件（先例做法）；复用内核某模块的 SQLite 存储；WebSocket。Rationale: 事务一致性；那些存储的模式非公开契约；SSE 自带重连续传。
- 2026-11-29 — Decision: 审批卡的九张卡面状态对应持久化状态加推导态。Alternatives: 九个都持久化。Rationale: 「最后两分钟」依赖时钟、「他人已处理」依赖查看者，持久化会立刻过时。
- 2026-11-29 — Decision: 宪章例外 E-1（`@a2ui/*`）、E-2（Playwright 与 axe）、E-3（`workbench` 依赖组）显式申报，到期标准为 M4 收尾复核。Alternatives: 默默引入。Rationale: 宪章要求例外必须含理由与到期标准。
- 2026-11-29（对抗性挑战后）— Decision: 「依据是否变化」由项目指针（当前草稿、当前已发布版本）判定；发布即以目标快照整体替换当前已发布版本。Alternatives: 比较快照哈希（恒真）；把差异叠加到已发布版本（并发时静默覆盖）；持久化一个「已失效」状态（与指针裂脑）。Rationale: 快照不可变，会变的只有指针；整体替换可由指针守卫判定。
- 2026-11-29（对抗性挑战后）— Decision: 身份只由每请求出示的密钥确定；本地预置身份各持独立密钥。Alternatives: 单个默认身份加「身份帽子」请求头。Rationale: 可被代为切换的身份让职责分离与审计归属都只是界面约定。
- 2026-11-29（对抗性挑战后）— Decision: 审计表带哈希链并由数据库触发器拒绝改写；被拒操作在回滚后独立事务留痕。Alternatives: 仓储不暴露更新方法。Rationale: 约定挡不住直接改库与迁移重写；仓库已有哈希链先例。
- 2026-11-29（对抗性挑战后）— Decision: 事件先落库再下发，项目内单调编号；分会话流与项目流。Alternatives: 内存重放缓冲加 `{纪元}:{序号}`。Rationale: 重启与溢出时内存缓冲静默缺失；持久化后编号不回退，不需要纪元。
- 2026-11-29（对抗性挑战后）— Decision: 导出完整性按解析后的图逐项核对，而不是数个数；引擎固定以 `version="1.0"` 构造。Alternatives: 属性形状数量断言。Rationale: 数量拦不住多值域截断，预期计数本身也不成立；项目版本号进内核会让定义域与值域悬空。
- 2026-11-29（对抗性挑战后）— Decision: 导入模式保留原标识符，由适配层自行提取导入声明与注释。Alternatives: 依赖内核导入器的输出；对导入件也重铸标识符。Rationale: 内核不提取导入声明、注释存取字段不一致；重铸会覆盖公共标识符。
- 2026-11-29（对抗性挑战后）— Decision: L2/L3 动作不挂起运行；发布恒为独立动作。Alternatives: 运行进入「等待批准」并在批准后续跑。Rationale: 挂起的运行没有明确的唤醒者与执行身份，且会把批准与发布合并。
- 2026-11-29（对抗性挑战后）— Decision: `MANIFEST.in` 纳入允许改动的既有文件清单。Alternatives: 只靠 `pyproject.toml` 的包数据模式。Rationale: 发布流程由源码包再构建 wheel；是否必需未经实际构建验证，以解包断言实测为准（Q-08）。
- 2026-11-29（第二轮修订）— Decision: 导出前构造导出视图（绝对 IRI、`subClassOf` 由 `parent` 映射），导出后做两道核对——标识符与期望逐一相等、重新导入后哈希相等。Alternatives: 直接调用内核导出器并数个数；只做往返哈希。Rationale: 导出器以顶层 `uri` 为锚按 Pascal 规则重铸名字、只读 `subClassOf`；数量断言拦不住截断；只做往返哈希发现不了悬空 IRI（规范形态的哈希基于本地名）。
- 2026-11-29（第二轮修订）— Decision: 导入只把类与属性纳入建模，其余三元组按六条判定树计入封闭类别，`已建模 + 未建模 = 总数`。Alternatives: 承诺「往返不丢三元组」；把差额写成「可解释」。Rationale: FIBO 切片直接往返丢 129 条三元组，前者不可达，后者不可证伪。
- 2026-11-29（第二轮修订）— Decision: 助手文本不逐字流式，整段校验与占位符填充后下发。Alternatives: 保留 `message.delta`。Rationale: 逐字流式让文本里的数字无法带来源。
- 2026-11-29（第二轮修订）— Decision: 卡面状态只在服务端一处推导并按查看者下发；前端只渲染与倒计时。Alternatives: 前端再写一份推导。Rationale: 两份实现必有一份缺测试归属。
- 2026-11-29（第二轮修订）— Decision: 历史与事件以消息的事件水位衔接；事件编号来自每项目的持久计数器。Alternatives: 用消息序号当游标；按保留窗口最大值分配编号。Rationale: 同一批协议消息既在历史里又可能在窗口内，重复投喂会抛完整性错误或静默覆盖；按最大值分配会在清理后回退。
- 2026-11-29（第二轮修订）— Decision: 风险策略只经人工编辑的文件，没有修改接口；加载与变更写审计。未鉴权请求的失败不进审计链。Alternatives: 提供修改策略的接口；所有失败都写审计。Rationale: 该接口在本地模式下审批链不可达；只增不删的审计表会被任意网页刷写。
- 2026-11-29（第二轮修订）— Decision: `source_names` 与 `entity_count` 不参与内容哈希。Alternatives: 把溯源字段序列化进 OWL。Rationale: 它们不出现在任何文件里，参与哈希则往返核对必然失败；由 `term_map_hash` 覆盖溯源。
- 2026-11-29（人在环上返工）— Decision: 运行在 L2/L3 步骤之前暂停；批准后以持有该动作所需角色的批准者身份执行该步一次并继续；改一下则重新计划；拒绝则跳过；超时或停止后可从这里继续。Alternatives: 运行遇到审批即结束、事后再审（初版 D-T18，已取代）。Rationale: 后者丢掉了界面技能里人在环上最核心的能力；暂停的唤醒者与执行身份可以明确定义。
- 2026-11-29（人在环上返工）— Decision: 任务台的 14 个组件手写、由运行记录与事件渲染；A2UI 只承载产物卡片。Alternatives: 任务台也交给 A2UI。Rationale: 任务台每轮都一样且关系到审批，不能让模型影响它的结构；产物卡片才每轮不一样。这让 A2UI 两段式与技能的 Static 结论相容。
- 2026-11-29（人在环上返工）— Decision: 轨迹为主、对话为旁路；线程挂在运行或页面上。Alternatives: 以聊天消息为中心。Rationale: 界面技能的原则 6。
- 2026-11-29（人在环上返工）— Decision: 逐步放权是人显式开启、可关闭、写审计的授权；只免除批准人数——提案与执行入口不变，执行身份为发起者且须持所需角色；不可逆动作类与 L3 不适用（初稿写的是「把 L2 降为 L1」，对抗性复核后收紧，见规格 D-15）。Alternatives: 不做放权；让模型自行降级。Rationale: 回应审批疲劳而不违背「风险分级由人配置、模型不能降级」。
- 2026-11-29（任务拆分）— Decision: 有界面可见的工作包以「已向用户演示并获确认」为完成条件（FR-124、C-010、SC-014），演示在真实构建产物加真实应用上按清单逐项进行并留档。Alternatives: 只靠截图与自动化测试。Rationale: 用户明确要求「每个有界面可见的任务，开发后都给我演示一下」；截图审查看不出交互与焦点问题，自动化测试也替代不了人的验收。
- 2026-11-29（任务拆分）— Decision: 拆分工作包时把规划文档翻译成可执行提示，发现并修正了约四十处契约与设计文档的缺口：数据模型补 Entity 25–31 与计划指纹、提案动作名、决定参数等字段；REST/OpenAPI 补齐 M3/M4 端点并把运行详情定为带 `as_of_seq` 的快照；SSE 归属表与事件表对齐；每名批准者都须持有 `required_role`；重试口径定为「不含首次的 3 次重试」；双模型分歧的终裁走现有提案机制（`adjudicate` 动作类，L2）；Explorer 深链按已核实事实改为「快照 → ContextGraph JSON → 匿名模式启动」；MCP 出口不引入 SDK；`examples/fibo-lei/records/` 是真实 LEI 记录，与 C-004 冲突，禁用。Alternatives: 缺口留给实现者临场判断。Rationale: 这些缺口若留到实现阶段，各工作包会各自做出不一致的默认选择；在拆分时集中裁决成本最低。这些修正**没有**再经过对抗性复核，属于已知未复核项。
- 2026-11-29（/spec-kitty.analyze 第一轮后）— Decision: 分析给出 27 条发现（8 high，结论 blocked），全部当轮修正：给 WP12、WP17、WP29、WP30、WP31 补上它们实际依赖的工作包（此前要改别人的文件却没声明依赖）；WP31 的终裁按已定机制重写（`adjudicate` 动作类走提案与审批卡）；WP14 改用契约的六个草稿操作与分页端点；上游零改动守卫与计划 I-7 对齐（清单含两份 `.kittify` 文件，只比对已提交的树）；规格 US13 的叙述与 FR-115 对齐；补上 FR-031 分诊、超大规模导出的后台运行、覆盖率门槛与 1 秒时延断言的归属。Alternatives: 只修 high。Rationale: 多数发现是拆分后期修正文档后没同步到先写好的提示文件造成的，一并修掉成本最低。待用户确认的默认值（超时、阈值、放权参数）已写进规格的开放问题并标注「待用户确认」。一条 medium（C2「被剔除的空值数量」没有任务）是分析误报——WP07 的 `dropped_values` 断言早已覆盖。
