# Research: Semantica-cn 本体建模工作台（ChatUI + A2UI）

**Mission**: ontology-workbench-01M8K940 | **Date**: 2026-11-29（同日按两轮对抗性挑战、复核与一次聚焦复核返工） | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

## 来源质量分级

| 级别 | 含义 | 本文中的条目 |
|------|------|-------------|
| A | 代码阅读 **并** 在仓库 `.venv`（Python 3.13.3，semantica-cn 0.8.0）运行探针核实 | R1、R2、R3 |
| A− | 挑战者在对抗性评审中运行探针得到，**规划者未复跑**，但所引代码位置已由规划者重读确认 | R11 中标「挑战者探针」的条目 |
| B | 仅代码阅读，未运行 | R4、R7、R8、R9、R10 |
| C | 用户调研笔记中的陈述，未经逐条核实或已被更正 | R1 的「笔记原话」列、R5 的路径 |
| D | 外部技能文档与注册表查询（2026-11-29 快照） | R6 |

路径缩写：`ont/` = `semantica/ontology/`，`cm/` = `semantica/change_management/`，`xr/` = `semantica/explorer/routes/`。全部相对仓库根。

## R1: 内核缺陷断言核查（调研笔记的 21 条）

结论：**18 条属实，3 条部分属实，0 条被推翻**。但有三处措辞必须更正（标 ★），否则会误导适配层设计。

| # | 笔记原话（摘要） | 判定 | 证据 | 对工作台的影响 |
|---|------------------|------|------|----------------|
| C1 | `validation.valid` 永远为真，校验器是占位 | 属实 | `ont/ontology_validator.py:326-369, 371-382`；`ont/ontology_generator.py:212-219` | 质量结论必须来自自有断言（FR-014）；质量门里的 `validator_valid` 恒为 1.0，不可展示 |
| C2 | `build_hierarchy` 基本无效 | 部分 | `ont/class_inferrer.py:332-351`；`ont/naming_conventions.py:361-368` | 按词拆分找父类的分支已死；但回退分支仍生效：只要存在名为 Entity/Thing/Resource 的类，所有类（含它自己）都会挂到它下面——适配层须检测并纠正自指父类 |
| C3 | 频次门槛不管数据属性 | 属实 | `ont/property_generator.py:179` 对比 `:285-331`；`ont/class_inferrer.py:161, 186` | 数据属性的频次过滤由适配层自己做 |
| C4 ★ | 中文类名/属性名折叠成 `Entity`/`hasProperty` | 属实但需更正 | `ont/namespace_manager.py:264-286`；`ont/naming_conventions.py:365` 对比 `:376` | **只有 IRI 和属性名折叠；类名与标签保留中文**。更严重的是：`公司` 与 `人物` 的 IRI **静默撞成同一个** `…/Entity`，不报错；同一类上的所有中文字段合并成一个属性；中文字段与中文关系类型同时存在会抛 `ValidationError`（`ont/property_generator.py:238`）；`use_speaking_iris=False` 无济于事 |
| C5 | `urljoin` 在 base 无结尾斜杠或带 `#` 时丢路径/片段 | 属实 | `ont/namespace_manager.py:35, 99, 118, 144` | 适配层自铸绝对 IRI |
| C6 | 一个 `None` 把数值字段变成 `xsd:string` | 属实 | `ont/property_generator.py:405-406, 441-444` | 进入内核前剔除空值并计数 |
| C7 | 重名直接抛错 | 属实 | `ont/class_inferrer.py:167-177`；`ont/property_generator.py:232-242` | 生成前做冲突检测与显式消歧 |
| C8 ★ | domain/range 顺序跨进程不稳定 | 部分 | `ont/property_generator.py:181-182, 212-213` | 只有对象属性的 domain/range 不稳定（5 个哈希种子得到 5 种顺序）；类列表与属性列表是插入序、稳定。规范化时排序即可 |
| C9 | SHACL 属性挂不上（原始类型 vs 类名） | 属实 | `ont/property_generator.py:184-195`；`ont/ontology_generator.py:1090-1114` | 见 R3：探针中**三个对象属性在 SHACL 输出里全部丢失**，唯一信号是 DEBUG 日志。适配层须归一 domain 并在导出后断言属性数 |
| C10 | SHACL 校验缺 `pyshacl` | 属实 | `ont/ontology_validator.py:167-173`；`ont/engine.py:377-380` | 未安装时抛 `ImportError`；仓库已有 `shacl` 依赖组 |
| C11 | `compare_versions` 易碎 | 属实 | `cm/ontology_version_manager.py:247-252, 299-389` | 缺 `metadata["structure"]` 时差异静默为空；传字典列表时抛 `TypeError`。`diff_ontologies` 对字典处理正确 |
| C12 | 对齐/词表需要 `TripletStore`，只有 oxigraph 是嵌入式 | 属实 | `ont/engine.py:80-81, 421, 536`；`semantica/triplet_store/oxigraph_store.py:53` | 其余四个后端都是 HTTP 客户端；仓库已有 `tripletstore-oxigraph` 依赖组 |
| C13 | CLI 的 generate/align/skos 调用不存在的方法 | 属实 | `semantica/cli.py:4862, 5018, 5041, 5074` | 四处均抛 `AttributeError`；工作台不依赖 CLI |
| C14 ★ | REST `POST /api/ontology/create` 的 data 模式不可用 | 属实但位置需更正 | `xr/ontology.py:222, 1689, 1717-1728, 1740`；`semantica/server.py:232` | 路由**定义在 Explorer**、由 server 挂载，不在 `server.py`。字典体返回 422，字符串返回 500 |
| C15 | Explorer 状态全在内存 | 属实 | `xr/ontology.py:551-578`；`semantica/server.py:65-66, 88-89` | 草稿、提案、版本、注册表、对齐都是 `app.state` 字典；文件无任何磁盘写入 |
| C16 | 发布只应用新增；无角色校验；作者被静默丢弃 | 属实 | `xr/ontology.py:3407-3461, 3508-3535, 3193-3201`；`cm/change_log.py:82-85` | 发布后删除与修改的节点原样不变；作者 `"user"` 因不是邮箱被丢弃 |
| C17 | 提案路径的 SHACL 预校验总是跳过 | 属实 | `xr/ontology.py:3288, 3307, 3342-3343` | 返回 `{"status": "skipped", "reason": "No store configured"}` |
| C18 | 无 `POST /api/decisions`；无对话/流式端点 | 属实 | `xr/decisions.py:15, 31-146`；`semantica/explorer/ws.py:28` | 该路径返回 405；全仓库唯一的推送通道是 WebSocket `/ws/graph-updates` |
| C19 | 两个 MCP 服务器不一致；本体 schema 资源失效 | 属实 | `semantica_mcp/mcp/resources/registry.py:81-91`；`pyproject.toml:347` | 22 对 16 个工具；`semantica-mcp` 入口用的是**没有**本体资源的那个服务器 |
| C20 ★ | `bootstrap_schema` 的 TTL 在后处理前生成 | 部分属实（该半句被推翻） | `ont/bootstrap_schema.py:107-122` | 返回形态属实；但 TTL 在端点对齐**之后**才序列化，笔记此半句错误 |
| C21 | 导出格式 | 属实并有补充 | `ont/owl_generator.py:325-334`；`ont/ontology_generator.py:122` | turtle、xml（别名 rdfxml）、pretty-xml、json-ld、n3 可用；`owl` 与 `rdf` 虽被 `supported_formats` 列出却抛 `PluginException` |

## R2: 内核公开签名（A 级）

- `OntologyEngine.__init__(self, **config)`（`ont/engine.py:18-37`）：无具名参数，未知键被静默保留。有效键：`base_uri`（默认 `https://semantica.dev/ontology/`）、`version`、`use_speaking_iris`、`min_occurrences`（默认 2）、`store`、`version_manager`、`provider`、`model`。**默认 `provider="openai"`，构造时即尝试建立大模型客户端**；当前 `.venv` 未装 `openai`，每次构造都会告警。
- `from_data(self, data, **options)`（`ont/engine.py:39-51`）：选项 `name`、`build_hierarchy`、`min_occurrences`、`validate`。
- `ontology_quality_check(ontology, graph_data=None, *, thresholds=None, fail_on_warnings=False, competency_questions=None, validator=None, evaluator=None) -> OntologyQualityReport`（`ont/quality_gate.py:834-855`）。报告有 `.to_dict()` 与 `.passed`，**没有 `.score`**；阈值键只有 `min_coverage`、`max_errors`、`max_warnings`。
- `to_owl(self, ontology, format="turtle", **options) -> str`（`ont/engine.py:609-610`）。
- `to_shacl(self, ontology, *, format="turtle", base_uri=None, shapes_uri=None, include_inherited=True, severity="Violation", quality_tier="standard", target_namespace=None, attach_domainless_properties=False, validate_output=False, **options) -> str`（`ont/engine.py:200-284`）。
- `from_text(self, text, provider=None, model=None, **options)`（`ont/engine.py:53-56`）：需要带凭据的大模型提供商，否则抛 `ProcessingError`（`ont/llm_generator.py:27-28`）。
- `bootstrap_schema(entities, relationships, min_occurrences=2, base_uri=None, **options)`（`ont/bootstrap_schema.py:61-67`）→ `{ontology, ttl, draft: True, min_occurrences}`。
- 导入：`OntologyIngestor.ingest_ontology(file_path, format=None, **kwargs) -> OntologyData`（`semantica/ingest/ontology_ingestor.py:82`）；`OntologyData` 有 `.data`、`.source_path`、`.format`、`.metadata`、`.ingested_at`；扩展名映射见 `:131-139`（`.ttl`、`.owl`/`.rdf`、`.jsonld`、`.n3`、`.nt`）。
- `VersionManager`（`cm/ontology_version_manager.py`）：`create_version(version, ontology, **options)`（**不保存本体副本**，且会改写入参的 `version`/`uri`/`versionInfo`，`:147-149`）；`diff_ontologies(base, target) -> Dict`（`:299`，返回 `added_/removed_/changed_{classes,properties,individuals,axioms}`）；`migrate_ontology` 只改版本标签；版本记录在内存字典（`:97`）。
- 本体字典形态（`ont/ontology_generator.py:497-509`）：顶层 `uri, name, version, classes, properties, imports, metadata{generated_at, concept_count, class_count, property_count}`，`validate=True` 时另有 `validation`。**没有 `namespace` 或 `hierarchy` 键**；层级写在类条目的 `subClassOf`/`parent` 上。
  - 类条目（`ont/class_inferrer.py:292-302`）：`name, uri, label, comment, properties: List[str], entity_count, metadata, @type`。
  - 对象属性（`ont/property_generator.py:202-218`）：`name, type: "object", uri, label, comment, domain: List[str]（原始来源类型）, range: List[str], metadata, @type`。
  - 数据属性（`:314-327`）：`name, type: "data", uri, label, comment, domain: List[str]（已规范化的类名）, range: str（标量，如 "xsd:string"）, metadata, @type`。

## R3: 端到端探针（A 级）

数据：6 个实体（3 个 `person`、2 个 `organization`、1 个 `公司`），5 条关系（`worksFor` ×3、`knows`、`invests in`），字段 name、age（含一个 `None`）、email、revenue、founded、收入、city。调用形态与调研笔记 §3.2 一致，签名无需调整。

| 步骤 | 结果 | 耗时 |
|------|------|------|
| 构造引擎 | 成功 | 0.003 秒 |
| `from_data` | 成功 | 0.001 秒 |
| `ontology_quality_check` | 成功：`passed=True`，0 个问题，覆盖率 1.0 | 0.001 秒 |
| `to_owl(turtle)` | 成功：1791 字符，可重新解析为 54 个三元组 | 0.003 秒 |
| `to_shacl(turtle)` | 成功：2276 字符，49 个三元组 | < 0.001 秒 |

整段脚本含导入共 1.06 秒。观察到的现象：

- `公司` 的类名与标签是中文，但 IRI 是 `https://example.org/onto/Entity`；OWL 与 SHACL 中均出现 `Entity`。
- 字段「收入」成为 `hasProperty`（`xsd:integer`）。
- `age` 为 `[30, None, 41]` 时得到 `xsd:string`；把 `None` 换成 25 则得到 `xsd:integer`。
- **三个对象属性全部从 SHACL 输出中丢失**，唯一信号是每个属性一行 DEBUG 日志。
- 质量门对以上问题全部报告「通过，0 个问题」。

该探针脚本当时放在仓库外的临时目录、未入库，**无法重放**——已列为任务阶段的第一个修正项（见 §未解决问题 Q-07）。

## R4: Explorer 架构与打包事实（B 级）

- 后端 `semantica/explorer/`：`create_app()`（`app.py:60`）；路由以 `dependencies=[Depends(require_auth)]` 挂载（`app.py:168-195`）；鉴权是**单把共享密钥** `SEMANTICA_API_KEY`，未设返回 503、错误返回 401，`SEMANTICA_ALLOW_ANONYMOUS=true` 可绕过（`dependencies.py:33-34, 48-74`）；没有角色。CORS 的允许方法漏了 PATCH（`app.py:138-146`）。
- 命令行 `--graph` 是**必填**，无法以空图启动（`__init__.py:57-61`）；默认端口 8000、主机 127.0.0.1。
- 状态：`GraphSession`（`session.py:40-69`）只读不写；本体路由的全部状态在 `app.state` 的惰性字典里（`xr/ontology.py:551-578`）。
- **没有**后端插件注册表、没有 SSE、没有流式响应；工作区在前端靠 `App.tsx` 四处硬编码接入（`:29-42, :44, :97-104, :1834-2021`）。
- 前端 `explorer/`：React `^19.2.4`；**没有路由库、没有界面组件库、没有 vitest**——导航是 `useState` + `React.lazy`，样式是内联样式串，测试用 Node 内置 `node --test` + tsx + jsdom + testing-library。依赖：sigma、graphology、`@xyflow/react`、react-markdown、Monaco、vis-timeline、i18next；工具链 vite `^6.4.4`、TypeScript `~5.9.3`。
- 构建：`build.outDir = ../semantica/static` 且 **`emptyOutDir: true`**（`vite.config.ts:20-21`）——会清空整个共享目录。
- 国际化：`src/i18n/locales/{en,zh}.json`，`satisfies` 约束保证两种语言键集一致（`i18n/index.ts:13-24`）；另有 `CustomTypeOptions` 类型增强让写错的键名编译失败（`i18n/types.d.ts:3-10`）——两半都要搬。
- 打包：`[tool.setuptools.packages.find] include = ["semantica*", …]`（`pyproject.toml:352`）会自动纳入新子包；包数据模式 `"semantica" = ["static/*", "static/assets/*", "ontology/vocabulary/*.ttl"]`（`:357`）**不包含 `static/` 下的子目录**（已安装的 setuptools 对目录匹配项直接丢弃）。`semantica/static/` 被 `.gitignore:121` 忽略。持续集成、发布流程与 Dockerfile 都有 Explorer 的前端构建步骤（`.github/workflows/ci.yml:87-101`、`release.yml:38-69`、`Dockerfile:2-10`）；发布流程由源码包再构建 wheel，且只构建 Explorer 的前端。`MANIFEST.in:1` 只有 Explorer 静态目录一行，仓库尚未改动过此文件。

## R5: 返利工作台先例（C 级，位置已更正）

- **不在本仓库**。它位于 `/Users/luofisher/ToolsChain/marimo/` 下与 `semantica-cn` 同级的目录，且**不是 git 仓库**（无 `.git`，历史靠手工备份目录保留）。调研笔记里的 `marimo/...` 路径相对的是 `ToolsChain/`。
- 技术栈：Vite 8.3.5、React 19.3.1、TypeScript 7.0.2、MUI 9.5.0；`@a2ui/react` 0.16.1、`@a2ui/web_core` 0.16.1、`@a2ui/markdown-it` 0.2.4；FastAPI 0.162.0；Python 3.13.3。
- 对话端点：`POST /api/projects/{project_id}/chat`，一次性 JSON，无流式；请求 `{message, history}`，响应 `{answer, a2ui, a2ui_error, model, latency_ms}`；模型为 DeepSeek `deepseek-chat`，JSON 模式，温度 0.2。模型返回 `{answer, a2ui: [...]}`，后端白名单校验（仅 Card/Column/Row/Text/Divider/Button，上限 40 个组件，根必须是 Card 或 Column，并检查环、可达性与绑定路径）。
- 前端**每条助手消息一个 `MessageProcessor`**，且从包根而非 `/v1_0` 导入；动作全部在本地处理，不上行。
- 持久化只有一个 `projects.json`（带锁原子写）；对话历史只在 React 状态里；**没有鉴权**。
- 方法论与资产：13 个阶段（0–12）在前后端各硬编码一份；本体套件 v1.0.0 含 12 个模块的 Turtle、11 个形状、规则、词表、实例结构、测试脚本与黄金案例。
- 可借鉴的模式：后端白名单 + 失败回退文字；`--a2ui-*` 变量映射到主题；DeepSeek JSON 模式。必须避免的做法：每消息一个处理器、业务数值写进模型卡片、无鉴权、JSON 文件当数据库。

## R6: 两个界面技能的要点（D 级）

- **`ai-admin-ui`**：三种深度（原型/可交付页面/智能体界面）；工作流固定为澄清 → 先落 `DESIGN.md` → 盘点 → 先写数据集再搭壳 → 造状态 → 截图审查 → 交付报告。风险分级 L0–L3 由人配置，模型不能降级。审批卡三问（做什么/影响什么/凭什么）、三动作（批准并继续为唯一实心按钮/改一下非模态/拒绝为文字按钮）、超时默认 15 分钟、九态（等待、最后两分钟、数据已变化、已修改、他人已处理、超时停止、用户停止、已批准、已拒绝）。步骤行 8 态、队列项 7 态、凭据面板 8 种情况。「对话是旁路，不因为『有 AI』就加常驻聊天侧栏」；空间不足时按「折叠导航 → 收起侧板 → 表格转两行列表」退让（`SKILL.md:97`）。焦点不被遮挡（2.4.11）与 24×24 触控目标（2.5.8）是 WCAG 2.2 新增、截图看不出的两条（`SKILL.md:89-90`）。硬数字：侧栏 210–260px；测试断点 375/768/1024/1440；正文对比度 ≥ 4.5:1。
- **`a2ui-frontend`**：只写 v1.0；目录是契约、两端同一份；结构与数据分开；该走代码的不走模型；壳与界面区域分清；锁版本；验证之后才报告。该技能自述《GenUI 落地方案调研》的结论是「**静态优先**」——这是决策 D-05 采用两段式的直接依据。
- **实测与文档的差异**（以已安装的 0.16.1 为准）：Basic Catalog 是 18 个组件、**15 个函数**（文档写 14，多出的是系统函数 `@index`）；`MessageProcessor` 的 `version` 选项**默认是 `'v0.9'`**，必须显式设为 1.0，且只有设置了 `validationConfig.targetVersion` 才会拒收版本不符的消息（`web_core/src/processing/message-processor.js:621-623`）；0.16.1 的 React 作用域是 `^17 || ^18 || ^19`，另有 `zod ^3.25.76`，`engines` 为 `node >=18.0.0`；`MessageProcessor(catalogs, actionHandler?, options?)`，事件为 `onSurfaceCreated`/`onSurfaceDeleted`，投递用 `processMessagesAsync` 或 `processMessagesWithErrors`；`<A2uiSurface surface={surface} />`；`updateDataModel` 的路径是 RFC 6901 指针、`value` 为 `null` 表示删除。

## R7: 方法论文档（B 级，`docs_zh/best-practices/`）

文档锚定 Semantica 0.6.7，而仓库是 0.8.0——引用时以代码为准。

**9 步流水线**（`本体建模-02-流水线落地.md`）与工作台的对应：

| # | 步骤 | 执行者 | 出口标准 | 工作台落点 |
|---|------|--------|----------|-----------|
| 1 | 多源萃取 | 工具 | 无空分块、按语义边界切分 | 来源探测与预览（FR-003） |
| 2 | 语义标准化 | 模型，或无密钥的规则方法 | 置信度阈值、结果非空 | 标「部分」：数据驱动来源跳过；文本来源在 M4 接入 |
| 3 | 术语归一 | 人 + 工具（30–50 条人工种子别名） | 一个概念一个标识 | 项目术语映射表（人工权威）+ 待命名告警 |
| 4 | 冲突去重 | 工具；关键字段由人裁决 | 冲突清零或排队、无静默覆盖 | 标「部分」：适配层做同名冲突检测；来源间冲突不在范围 |
| 5 | 本体建模 | 工具（确定性）或模型 | 校验通过、能力题可答、类无环 | 适配层生成 + 自有断言 + 能力题 |
| 6 | 规则推理与审计 | 推理器 + 审计模型 | 正反样例行为正确、审计通过 | 标「手工/部分」：M4 的双模型审计；规则推理不在范围 |
| 7 | 建图与校验 | 工具；领域专家评审 | 图校验与形状校验通过 | 快照上的 SHACL 校验（FR-031）；实例建图标「部分」 |
| 8 | 场景测试 | 人（黄金案例）+ 模型 | 核心案例通过 | 能力题核对（FR-032）；黄金案例标「部分」 |
| 9 | 资产入库 | 工具 | 溯源可达、往返计数一致 | 提案/发布/交付包/审计 |

**双模型协同**（`本体建模-03-提示词与双模型协同.md`）：模型 A 生成、模型 B 审计，宜来自不同模型家族；流程是交叉复核 → 逻辑辩论 → 一致则自动通过；**核心规则上的分歧由人终裁**（领域专家 + 工程师，`:321`）。模板只有 A–G（文档自称 A–I，但 H、I 从未定义；审计者是 E，`02:323` 把它误写成 F）。

**须更正的文档陈述**：不存在 `本体建模-01-*`，总纲是 `本体建模最佳实践.md`；`04:32` 称缺少时序与逻辑冲突检测，代码中已存在（`semantica/conflicts/conflict_detector.py:818, 1025`）；文档反复引用的 `projects/StockInsight/` 不在仓库中。

**能力边界**（`本体建模-04`）：无 SWRL/OWL-S/ODRL/OWL 属性逻辑特征/内置推理机/三元组级访问控制/PROV-O 序列化的原生实现，文档给出的替代方案是规则字符串、SHACL 基数约束、`record_decision`、`RDFExporter(include_provenance=True)`、外部推理机。工作台沿用这套表述，不宣称支持。

## R8: 种子资产（B 级）

| 资产 | 内容 | 工作台用途 |
|------|------|-----------|
| `examples/fibo-lei/` | `fibo-slice.ttl`（9 个类）、`run.py`、`records/` 5 份 LEI Turtle | 导入 → 形状生成 → 校验的 PASS/FAIL 示例；离线可跑 |
| `examples/epcis/` | `events.json`（8 个事件）、`events_missing_parent.json`（反例） | 缺父级的反例 |
| `ontology_models/FIBO/master_2026Q3/` | 1,641 个文件、约 146 MB | 对齐目标；**必须按模块懒加载** |
| `ontology_models/OMG Commons/20250801/` | 23 个模块（ttl/rdf/svg/png） | 上层本体与组织/角色 |
| `ontology_models/SchemaOrg/30.1/` | `schemaorg.ttl` 与 `schemaorg-zh.ttl`（各 4,018 个类） | 中文标签、对齐 |
| `ontology_models/fibo_*.json` | 模块摘要（317 键）与翻译（按标签 4,581 条） | 摘要检索 |
| `cookbook/introduction/corporate_ontology.ttl` | 4 个类、4 个对象属性、3 个数据属性 | 最小冒烟夹具 |
| `standards/catalog.yaml` | 5 个标准（OWL 2、SHACL、RDF 1.1、JSON-LD 1.1、PROV-O） | 文档面板与交付清单的标准引用 |
| `cheatsheet/` | 24 个标准目录，约 73 MB | 仅作引用，不进工作台 |

`projects/` 当前只有 `__marimo__/`、`demo.py`、`feynman-notes/`，确认它是本地素材目录。

## R9: 大模型层事实（B 级）

- `create_provider(name, use_pool=True, **kwargs)`（`semantica/semantic_extract/providers.py:2227`）；内置名 `openai, gemini, groq, anthropic, ollama, huggingface_llm, deepseek, novita`。密钥解析：显式 `api_key` → 内存配置 → `{NAME}_API_KEY`。
- `OpenAIProvider(api_key=None, model="gpt-4o-mini", base_url=None)`；`base_url` 必须是 http(s)。
- `generate_structured(prompt) -> dict|list`；**`response_format=json_object` 只在未设置 `base_url` 时发送**（`:908-912`）——自定义接口地址下不能依赖 JSON 模式。`generate_typed(prompt, schema, max_retries=3)` 使用 instructor（需 `llm-instructor` 依赖组），并有校验修复回退。
- 智谱走 OpenAI 兼容接口：`create_provider("openai", base_url="https://open.bigmodel.cn/api/coding/paas/v4", api_key=…)`，密钥须显式传入。
- Explorer 的文本生成路径没有默认模型：界面不传 `provider`/`model`，最终以 `model=None` 调用——工作台必须显式传入。

## R10: 仓库工程约束（B 级）

- **`uv.lock` 存在**（1.29 MB，随 2026-11-16 的上游合并进入），且持续集成有 `uv lock --check`（`.github/workflows/ci.yml:276-278`）。`CLAUDE.md` 中「本仓库没有 `uv.lock`」的说明已过期。
- 核心依赖被测试钉死为恰好 22 个（`tests/test_issue_1513_slim_core.py:19`）——新依赖只能进可选依赖组。
- 现有可选依赖组 `shacl = ["pyshacl>=0.25.0"]`、`tripletstore-oxigraph = ["pyoxigraph>=0.5.0"]`、`llm-deepseek = ["openai>=1.0.0"]`；`explorer` 组含 fastapi、starlette、uvicorn、websockets、python-multipart、defusedxml（均为下限）。
- 持续集成为 Explorer 构建钉的是 Node 20（`ci.yml:80-82`）——该版本已过维护期（挑战者指出；各线当前状态离线未能核实）；本机实际为 Node 26.5.0 / npm 11.17.0。
- 仓库历史上有两次「清洗真实企业名」的提交（`b82d0ae3`、`2632fb0c`），并有把真实企业名替换为虚构名的约定——夹具与文档必须虚构。
- `requires-python = ">=3.11.5,<3.14"`。

## R11: 对抗性挑战中确认的事实（规划初稿遗漏）

切面是「计划完成后」。四个视角的挑战者除评审外还运行了只读探针。下表是**改变设计**的事实；「确认方式」一栏区分规划者重读代码确认与挑战者探针。

| # | 事实 | 证据 | 确认方式 | 影响 |
|---|------|------|----------|------|
| X-1 | OWL 导出的 `rdfs:domain`/`rdfs:range` 不读类条目的 `uri`，而是把名字经命名空间管理器重铸 | `ont/owl_generator.py:192-201`（`_resolve_class_uri`）、`:290, :296` | 规划者重读 | 适配层覆盖 `uri` 不够，必须解析导出图核对 |
| X-2 | 引擎版本不等于 `"1.0"` 时，base 被追加 `v{版本}/`；探针：版本为 `"1.0.0"` 时定义域与值域全部悬空在 `…/v1.0.0/v1.0.0/` 下 | `ont/namespace_manager.py:98-100` | 代码由规划者重读；悬空现象为挑战者探针 | 适配层固定以 `version="1.0"` 构造引擎；项目版本号不进内核 |
| X-3 | SHACL 对列表型值域只取第一个元素；探针：值域 {Organization, Company} 只出一条 `sh:class`，计数断言却是 12 = 12 通过 | `ont/ontology_generator.py:1135-1137` | 规划者重读；截断现象为挑战者探针 | 保证从「数量相等」改为「集合逐项相等」 |
| X-4 | 10 个属性本就产出 12 个形状，「属性形状数等于属性数」这个预期本身不成立 | 挑战者探针 | 仅挑战者探针 | 同上 |
| X-5 | 导入不提取 `owl:imports`；注释写入 `description` 而导出读 `comment`。探针：直接往返注释 4 → 0 | `semantica/ingest/ontology_ingestor.py:264-348`（无 imports 处理）、`:334`；`ont/owl_generator.py:262-263` | 规划者重读；往返丢失为挑战者探针 | 导入模式由适配层自行提取并保留原 IRI；做往返对账 |
| X-6 | 空字符串 `""` 与 `None` 一样把数值字段变成 `xsd:string` | `ont/property_generator.py:389-406` | 挑战者（代码与探针） | 归一化同时剔除两者 |
| X-7 | 哈希种子 0、1、2、4 下对象属性值域顺序相同，只有 3 翻转——只用种子 0 与 2 做金标，不排序也能通过 | 挑战者探针 | 仅挑战者探针 | 直接断言排序去重；种子不少于 16 个；变异验证 |
| X-8 | `sqlite3` 默认在第一条写语句时才隐式开启事务，纯读取之后 `in_transaction` 为假 | 挑战者在本机 Python 3.13.3 实测 | 仅挑战者探针 | 带守卫的写入显式以「立即」模式开启事务 |
| X-9 | 渲染库对「目录有、实现无」的组件只登记 `unknown-type` 节点并上报一次错误，不写控制台；重复创建界面区域、向不存在的区域发更新都会抛错 | `@a2ui/web_core` 0.16.1：`src/resolution/node-resolver.js:241-245`、`src/processing/message-processor.js:511-520, 843, 1275, 1295` | 规划者重读已安装包源码 | 目录契约必须用真实处理器验证；重连前先全量重放 |
| X-10 | Explorer 的 WebSocket 把密钥放在查询参数里（因为浏览器接口不能带请求头） | `semantica/explorer/ws.py:37-41` | 规划者重读 | SSE 不用原生事件源，改带鉴权头的流式读取 |
| X-11 | 内核有进程级单例（进度追踪器） | `semantica/utils/progress_tracker.py:1617-1621`；`ont/engine.py:20` | 规划者重读 | 适配层单锁串行化内核调用 |
| X-12 | 仓库内已有哈希链留痕的先例 | `semantica/context/decision_methods.py:394-438` | 规划者重读 | 审计哈希链沿用该做法 |
| X-13 | 本机 Node 为 26.5.0、npm 为 11.17.0；`@a2ui/react` 的 `engines` 为 `node >=18.0.0`，Vite 6.4.5 接受 Node 20 | 本机 `node --version`；已安装包的 `package.json` | 规划者实测 | Node 20 兼容但已过维护期；选受支持的 LTS 线 |
| X-14 | OWL 导出器只读类条目的 `subClassOf`/`subclassOf`，不读 `parent`；SHACL 生成读的恰是 `parent` | `ont/owl_generator.py:266`；`ont/ontology_generator.py:1186` | 规划者重读 | 规范形态的层级必须在导出视图里写到 `subClassOf`，否则 OWL 中层级静默丢失 |
| X-15 | OWL 导出器以顶层 `ontology["uri"]` 为锚新建命名空间管理器，按 Pascal 规则重铸名字（`Term_1a2b3c4d` 会变成 `Term1a2b3c4d`）；只有 `http(s)` 开头的值直通；类声明优先取条目自带的 `uri` | `ont/owl_generator.py:177-186, 192-194, 366`；`ont/namespace_manager.py:104-126, 264-272` | 规划者重读；「以绝对 IRI 传入后零悬空」为挑战者探针 | 只钉死引擎版本不充分；导出视图把引用全部解析为绝对 IRI |
| X-16 | FIBO 切片直接往返 167 → 53 个三元组，丢 129 条（个体、限制、`skos:definition` 等） | 挑战者探针 | 仅挑战者探针 | 「往返不丢三元组」对现成本体不可达；改为封闭类别对账 |
| X-17 | 渲染库对重复投喂：含创建消息的一轮重复会抛完整性错误并丢掉同批后续消息；仅含数据更新的重复不报错、旧值静默覆盖新值 | `@a2ui/web_core` 0.16.1：`src/processing/message-processor.js:843` | 挑战者实测；规划者重读 843 行 | 历史与事件必须以水位衔接 |
| X-18 | 渲染库不提供组件类型标注；`unknown-type` 节点保留声明类型，错误只在渲染时派发一次 | 挑战者对照已安装包源码 | 仅挑战者报告 | 类型标注由应用自己输出；错误钩子必须先于投递 |
| X-19 | SHACL 生成的 `include_inherited` 默认开启，期望集合依赖该选项 | 挑战者报告 | 仅挑战者报告 | 适配层钉死为关闭 |
| X-20 | OWL 导出器对非 `http(s)` 基址把引用铸成 `file:///` 路径；数据值域只放行 `xsd:` 与绝对地址（`rdf:langString` 被铸成 `<base>RdfLangstring`，空串铸成 `<base>Entity`）；空标签回退为名字 | `ont/owl_generator.py:209-214, 259-261` | 挑战者探针并给出行号；规划者未重读 | 基址限 `http(s)`；值域限非空 `xsd:`；空标签规范化为名字 |
| X-21 | OWL 导出器从不写出属性条目的注释，也不写导入声明；顶层名称只经本体头的标签往返 | `ont/owl_generator.py:271-322, 244-245` | 挑战者探针并给出行号；规划者未重读 | 适配层在导出后补写；视图加入名称；核对针对最终文本 |
| X-22 | 导出视图完整时引擎版本不影响结果（2.3.0 与 1.0 相同） | 挑战者探针 | 仅挑战者探针 | 「钉死版本」不作任何保证的依据 |
| X-23 | FIBO 切片按另一口径数出 178 条三元组；初版判定树无序，只认文件内注解属性时 25 条、把 skos/dct 算作注解时 8 条落不进任何类别；按树「已建模」57 条而能进规范形态的只有 41 条 | 挑战者探针 | 仅挑战者探针 | 判定树改为有序并补类别；「已建模」由规范形态反推；测试不钉具体数字 |
| X-24 | 初版重同步判据取项目级窗口起点，别的会话或项目流把窗口推过本会话水位后恒满足；没有新消息时每次重连都被迫重建 | 挑战者推演 | 仅挑战者报告 | 缺口判据按流计算；续接点取水位与窗口起点的较大者 |

**挑战者对 research.md 本身的保留意见**（已接受）：R3 的探针脚本未入库、无法重放；三个最严重的问题都落在 R3 没有触碰的路径上（导出、重启、导入）。规划者确认了 R3 的核心现象可复现（排序后跨种子哈希稳定），但覆盖面不足是事实，已由本节与测试策略补上。

## 决策记录（技术层）

格式：决策 — 理由 — 考虑过的替代方案。产品层决策见规格 §决策记录，取舍表见计划 §Key Tradeoffs。D-T12 至 D-T18 为对抗性挑战后新增或改写。

- **D-T1 标识符策略**：三级来源——项目术语映射表（人工权威）→ 确定性占位符 `Term_<哈希前 8 位>` + 中文写入 `rdfs:label` → 质量报告标「待命名」告警。理由：与 methodology 第 3 步「人 + 工具的术语归一」一致；不引入拼音或翻译依赖（受 C-005 约束）；完全确定。替代：拼音转换（需新增依赖）、仅哈希（不可读）、模型翻译（不确定且需模型）。
- **D-T2 自铸 IRI**：生成与编辑的草稿，由适配层用 `base_uri`（强制结尾斜杠）+ 本地名拼绝对 IRI，并覆盖内核给出的 `uri`。理由：R1 的 C4、C5。替代：继续用 `NamespaceManager` 并修补（无法避免撞车且不可注入）。
- **D-T3 空值处理**：进入内核前剔除 `None` 与空字符串并分别计数，写入质量报告。理由：R1 的 C6、R11 的 X-6。替代：改上游类型推断（违反 C-001）。
- **D-T4 冲突消歧**：生成前检测「关系名与字段名同名」及「类型名归一后重名」，默认规则为关系类型保留原名、字段加 `_value` 后缀，并写入术语映射表以保持稳定；用户可改。理由：R1 的 C7（整次调用失败）。替代：报错后让用户手改来源（体验差且不可重复）。
- **D-T5 导出完整性（两轮改写）**：导出前构造导出视图（D-T19）；导出后做两道核对——标识符级：解析导出文本，把类、属性、定义域、值域、父类的每个 IRI 与按规范形态独立构造的期望集合逐项比对（空 ⇔ 空）；内容级：重新导入并规范化后内容哈希等于原规范形态。SHACL 钉死 `include_inherited=False` 并按（目标类、路径、类或数据类型）集合逐项相等核对。理由：R3 的静默丢失；R11 的 X-1 至 X-4、X-14、X-15、X-19——数量断言拦不住截断，「⊆」只是上界，导出器会按自己的规则重铸标识符；只做内容级核对发现不了「路径错、本地名没错」的悬空（规划者自查发现）。替代：数量断言；包含性断言；只做往返哈希。
- **D-T6 确定性差异**：在规范形态上自实现差异，并与 `VersionManager().diff_ontologies` 交叉校验。理由：R1 的 C8、C11。替代：只用 `compare_versions`（易碎）。
- **D-T7 数据驱动路径关闭大模型客户端**：构造引擎时显式传 `provider=None`。理由：R2（默认构造即建客户端并告警）。
- **D-T8 持久化选型**：标准库 SQLite + 顺序迁移；不复用内核各模块自带的 SQLite 存储。理由：那些存储的模式是各自的领域专用且非公开契约（`semantica/provenance/storage.py:391`、`semantica/change_management/version_storage.py:267`）；仓库没有 ORM 或迁移框架。
- **D-T9 前端产物位置**：包内 `semantica/workbench/static/`。理由：R4（Explorer 清空共享目录；包数据模式不含子目录）。
- **D-T10 界面样式**：语义 token + 手写组件，不引入组件库。理由：R6（token 即 CSS 变量，`--a2ui-*` 可直接映射；原生 HTML 优先）；R4（Explorer 无组件库）；减少依赖面。替代：沿用先例的 MUI（多一层主题映射与覆盖成本）。
- **D-T11 结构化输出**：不依赖 JSON 模式；用 schema 校验 + 有限次修复的循环。理由：R9（自定义接口地址下 JSON 模式不生效）。
- **D-T12 依据是否变化（改写）**：由项目的两个指针（当前草稿、当前已发布版本）判定，守卫在写事务内对指针求值；发布即把当前已发布版本指向目标快照。理由：快照不可变，比较哈希恒真（挑战发现）；整体替换可由指针守卫判定，叠加差异在并发发布时会静默覆盖。替代：持久化一个「已失效」状态（会与指针裂脑）。
- **D-T13 身份（改写）**：身份只由每请求出示的密钥确定；本地预置身份各持独立密钥；服务端没有代为切换的端点；决定与审计带「本地保证级别」标记。理由：可被代为切换的身份让职责分离与审计归属都只是界面约定（挑战发现）。替代：单个默认身份加「身份帽子」请求头（已否决）。
- **D-T14 审计完整性（改写）**：首个迁移即带拒绝更新的触发器与哈希链；被拒操作在业务事务回滚后以独立事务留痕；策略变更写审计。理由：约定挡不住直接改库与迁移重写（挑战发现）；仓库已有哈希链先例（R11 的 X-12）。替代：仓储不暴露更新方法（恒真）。
- **D-T15 事件续传（改写）**：所有事件先落库再下发，项目内单调编号，重启不回退；窗口外发显式重同步信号；客户端先按消息表重建再续接。理由：内存缓冲在重启或溢出时静默缺失；处理器状态只在标签页内存（挑战发现）。替代：`{纪元}:{序号}`（持久化编号后不再需要纪元）。
- **D-T16 导入模式（两轮改写）**：保留原 IRI；适配层自行从解析图提取导入声明与注释；只把类与属性这一层纳入规范形态，其余三元组按判定树计入封闭类别的「未建模元素」，`已建模 + 未建模 = 总数`，落不进判定树即判失败；原件随快照保留。理由：内核不提取导入声明、注释存取字段不一致（R11 的 X-5）；重铸会覆盖公共标识符；FIBO 切片直接往返 167 → 53（X-16）说明「不丢三元组」不可达，而「可解释」不可证伪。替代：承诺往返不丢三元组；把差额笼统写成「可解释」；设一个笼统的「外部引用」类别（定义不清，已删除）。
- **D-T17 引擎版本参数（新增，第三轮修正）**：适配层固定以 `version="1.0"` 构造引擎，项目版本号只在导出后写入版本信息。第二轮曾把它写成「必要而非充分条件」，聚焦复核的探针证伪了前半句：导出视图完整时它并非必要。现在只把它当作少一个变量的做法，不作为任何保证的依据；充分的保证来自导出视图与两道核对。理由：R11 的 X-2、X-15、X-22。替代：把项目版本号传给内核（导出图悬空）；把钉死版本当作保证（不成立）。
- **D-T18 审批不挂起运行（新增）**：L2/L3 动作以「工具调用被拒 + 创建提案」结束，运行照常收尾；发布恒为独立动作。理由：挂起的运行没有明确的唤醒者与执行身份，且会把批准与发布合并（挑战发现）。替代：运行进入「等待批准」并在批准后续跑（已否决）。
- **D-T19 导出视图（新增）**：调用内核导出器之前，构造一份全部解析为绝对 IRI 的视图——顶层 `uri` 取 base、`version` 为 `"1.0"`、开启可读 IRI、每个类与属性带绝对 `uri`、`domain`/`range` 用绝对 IRI（导出器对 `http(s)` 值直通）、`subClassOf` 由 `parent` 映射。理由：导出器以顶层 `uri` 为锚、按 Pascal 规则重铸名字、只读 `subClassOf`（R11 的 X-14、X-15）。替代：修改上游导出器（违反 C-001）；直接调用并事后数个数（拦不住丢失）。
- **D-T20 导入对账判定树（新增，第三轮改写）**：对每个三元组**按序、命中即止**地归入一类：空白节点表达式 → 注解 → 本地声明 → 本地类/数据类型之间的子类、定义域、值域 → 导入声明 → 本地声明上的其他公理 → 个体；都不命中即导入失败。封闭类别五类：`restriction`、`external_reference`、`annotation_other`、`axiom_other`、`individual`；「已建模」的数量由规范形态反推。理由：封闭且有序才能证伪；初版无序的树对 FIBO 切片仍有落不进任何类别的三元组（R11 的 X-23）。替代：无序的规则清单；带「其他」的类别。
- **D-T21 助手文本整段下发（新增）**：取消逐字流式；服务端完成占位符填充、生成来源映射并校验整段文本后，随 `message.completed` 下发。理由：逐字流式让「文本里的数字带来源」无法验证。替代：保留 `message.delta` 并事后标注来源（没有机制）。
- **D-T22 卡面状态服务端一处推导（新增）**：卡面状态、项目生命周期、步骤显示态只在服务端 `domain/display_state.py` 推导，按查看者计算后下发；前端只渲染与倒计时。理由：复核指出「单一函数」前后端各有一份，前端那份没有测试归属。替代：前端再写一份推导（必有一份缺测试）。
- **D-T23 消息水位（新增）**：每条消息记录 `through_event_seq`，与协议消息同一事务写入；客户端重放历史后以水位为续传起点并丢弃不大于水位的事件。理由：同一批协议消息既在历史里又可能在事件窗口内，重复投喂会抛完整性错误或静默覆盖（R11 的 X-17）。替代：用消息自身序号当游标（与事件编号是两套）。
- **D-T24 事件编号持久计数器（新增）**：编号来自每项目的计数器表，不从保留窗口的最大值推导；清理不触碰计数器。理由：按最大值分配会在清理后回退。替代：`{纪元}:{序号}`（持久计数器后不再需要纪元）。
- **D-T25 策略只经文件（新增）**：风险策略是人工编辑的文件，没有修改它的接口；启动时把哈希写入审计，运行中检测到文件变化时写审计并重新加载。理由：复核指出经接口修改策略在本地模式下审批链不可达，等于一条无人看守的旁路。替代：保留修改接口（不可达且无检测）。
- **D-T26 未鉴权失败不进审计链（新增）**：只有已认证身份的操作进审计链；未通过鉴权的请求只进有界且限流的运行日志。理由：否则任意网页都能向一张只增不删的表刷写。替代：全部写审计（可被刷写）。
- **D-T27 首次发布以空本体为基线（新增）**：提案的基线可为空；发布守卫在项目尚无已发布版本时只复核当前草稿指针。理由：复核指出首次发布没有基线可比。替代：把首个快照当作基线（与「无已发布版本」的事实矛盾）。
- **D-T28 允许清单与基线重钉（新增）**：守卫的允许清单逐项枚举，比对已提交的树与写死的基线提交号，每次合并上游后重钉并记入 tracer。理由：复核指出不枚举清单则首日即红、变基后基线不明。替代：只查既有文件是否被改（漏掉新增文件）。
- **D-T29 溯源字段不参与内容哈希（新增，规划者自查）**：`source_names` 与 `entity_count` 不参与内容哈希，由 `term_map_hash` 覆盖。理由：`source_names` 不出现在任何文件里，参与哈希则往返核对必然失败。替代：把 `source_names` 序列化进 OWL（混淆溯源与本体内容）。
- **D-T30 导出后补写与最终文本核对（新增）**：导出器从不写属性注释与导入声明，适配层在导出后补写（连同版本信息）再序列化；两道核对针对最终文本；内容级核对以期望形态的基址、名称、版本为来源；标识符级核对按 `rdf:type` 分组；两个变异用例各让一道核对变红。理由：R11 的 X-20、X-21；只做往返哈希发现不了悬空 IRI，只做标识符核对发现不了丢失的标签。替代：直接把导出器输出当作最终文本（带注释或导入声明的快照永远过不了核对）。
- **D-T31 截止时间只约束 proposed（新增）**：批准的截止时间只作用于 `proposed` 阶段；已批准的提案不因截止时间过去而失效。理由：初版发布守卫含「未超时」而超时状态只能从未提交态进入，已批准的提案会不可发布又没有出口。替代：增加「已批准 → 超时」迁移（让批准结果随时间蒸发，且没有对应的卡面状态）。
- **D-T32 进入最后两分钟的时刻（新增）**：提案带 `final_minutes_at`；前端只在该时刻、截止时刻与收到 `proposal.updated` 时重新获取，不自行判定状态；重取的数据来自接口响应。理由：否则越过两分钟既没有事件也没有刷新规则，前端自行判越线就成了第二处推导。替代：服务端定时推送（多一套需要重启后重排的定时器）。
- **D-T33 重同步判据按流计算（新增）**：保留窗口是项目级的，缺口判据对会话流取「该会话在窗口内的最早事件」，项目流不重放；续接点取水位与窗口起点的较大者。理由：初版取项目级起点，别的会话一活跃就恒满足（R11 的 X-24）。替代：按会话分别编号（两套编号又回到水位衔接之前的问题）。

## 供应链安全

见计划 §供应链安全。实施口径：

- 前端安装固定用 `npm ci`；安装脚本的允许清单用 npm 的脚本允许机制落到 `package.json` 与 `.npmrc`（实施时核对本机 npm 11.17 的支持情况；不可用则 `--ignore-scripts` 安装后仅对允许清单内的包单独重建）；锁文件差异里出现新的带脚本包即阻断评审。
- `@a2ui/*` 三包与 `zod` 精确或按作用域锁版；升级是单独的变更，须附变更日志摘要与对话重放结果。
- Node 选仍受支持的 LTS 线并以 `engines` 钉版。
- Python 侧只通过 `uv lock` 更新锁文件，差异须为纯新增；不新增核心依赖。

## 对抗性证据

**切面**：计划完成后。**问题**：这份规划里哪些决策会在安全、数据完整性或「完成不可造假」上造成代价高昂的疏漏？**方法**：按 `adversarial-squad-deployment` 规程，派出四个互补视角的只读挑战者，各自先加载自己的 profile 与治理上下文，输出「[严重度] 位置 — 问题 — 建议」的结构化裁决并说明自身视角的局限。

**执行情况如实记录**：本节初稿曾在挑战执行前预写了 8 条「处置」，写文件前被发现并撤回；下表是挑战实际执行后的结果。挑战者提出的承重断言中，X-1 至 X-3、X-5、X-9 至 X-13 已由规划者重读所引代码确认；标为「仅挑战者探针」的动态现象规划者未复跑。

### 裁决汇总（返工前）

| 视角（profile） | 裁决 | HIGH | MEDIUM |
|------------------|------|------|--------|
| 安全与数据完整性（reviewer-renata） | NEEDS REWORK | 3 | 4 |
| 结构与边界（architect-alphonso） | NEEDS REWORK | 3 | 3 |
| 证据与可验证性（debugger-debbie） | PASS WITH CONDITIONS | 3 | 5 |
| 前端、A2UI 与可访问性（frontend-freddy） | PASS WITH CONDITIONS | 2 | 4 |

视角局限（挑战者自述）：本地单用户下机主即信任根，防机主篡改与多人访问控制不在范围；未实际构建 wheel；未核实 `@a2ui/*` 的发布者与各 Node 线的当前状态；未评估模型提示注入面。

### 发现与处置（合并同义项；处置只有三种）

| # | 发现 | 提出视角 | 处置 | 落点 |
|---|------|----------|------|------|
| F-01 | 安全 NFR 在计划里没有归属关注点；本地身份切换的机制、授权与审计未定义，同一调用方可自批自发；回环监听不防跨源与重绑定 | 安全 | changed | 身份只认密钥；删除代为切换端点；主机与来源校验；NFR-004 归 IC-03/08/09/15；保证级别标记 |
| F-02 | 审计完整性只是约定；被拒操作按字面不落审计且会随回滚丢失；策略变更不审计 | 安全、证据 | changed | 触发器 + 哈希链；拒绝事件独立事务；`policy.update` 审计；防篡改测试 |
| F-03 | 来源每次运行重读可变文件且无路径设计；「打开来源」是模型可驱动的读文件入口；无内容指纹 | 安全 | changed | 允许根限 `repo` 与 `uploads`；每次打开重校验；工具只收标识符；来源指纹绑定快照 |
| F-04 | 「证据哈希未变」对不可变快照恒真；发布无守卫；替换还是叠加未选；超时与失效的执行点未定 | 架构 | changed | 两个项目指针；事务内复核；发布即整体替换；失效为推导态；超时惰性落盘加兜底任务 |
| F-05 | P1 的草稿可逆编辑没有 FR、没有服务、没有关注点认领；术语映射表在计划里零出现 | 架构 | changed | FR-094、IC-16、`services/draft.py`、G-14 |
| F-06 | 分发链路不可达：包内静态不入库，发布流程只构建 Explorer，清单文件不在改动清单 | 架构、前端 | changed | `MANIFEST.in` 纳入 C-001；源码包 → wheel 解包断言；NFR-007 如实标受阻并绑定已登记的决策 |
| F-07 | OWL 导出没有任何导出后保证，定义域与值域按名字重铸、版本非 `"1.0"` 时悬空 | 证据 | changed | 引擎版本钉死；G-12 解析后核对；夹具含非 `"1.0"` 版本 |
| F-08 | SHACL 的数量断言拦不住截断（只取第一个值域），预期计数本身不成立 | 证据 | changed | G-7 改为集合逐项相等；多值域显式展开或判失败 |
| F-09 | 重启验证全是优雅关闭；工件可能半截；「等待批准」的运行永久悬挂 | 证据、架构 | changed | 注入点强制终止测试；原子改名加命中重算；运行状态去掉「等待批准」 |
| F-10 | 目录契约的验证可以恒真：缺实现时渲染库只登记 `unknown-type` 节点、不写控制台 | 前端 | changed | 金标消息过真实处理器；错误钩子；每个组件至少渲染一次；版本选项单测 |
| F-11 | 续传保证不了「不重复、不缺失」：序号重启归零，处理器状态只在内存，刷新与新标签页未定义 | 前端、安全、架构 | changed | 持久化事件日志；项目内单调编号；先重建再续接；显式重同步 |
| F-12 | 校验落在事务外，构成先查后写 | 安全、架构 | changed | 显式立即事务并在事务内复核；工件先落盘校验再单次提交 |
| F-13 | 模型输出渲染没有内容安全策略、链接与图片策略；绑定路径校验不在风险清单 | 安全 | changed | 内容安全策略；禁原始 HTML 与远程资源；绑定只指向服务端已写的键 |
| F-14 | Node 20 已过维护期；安装脚本纪律只是评审规则 | 安全 | changed | 选受支持的 LTS 线并钉 `engines`；脚本允许清单落到包清单（实施时核实 npm 支持） |
| F-15 | 密钥如何到达事件流未定；原生事件源不能带请求头，先例把密钥放进地址 | 前端、架构 | changed | 带鉴权头的流式读取；票据作为备选；密钥只存内存 |
| F-16 | 两条上行路径汇合处缺拓扑：编号范围、按查看者的数据、跨会话广播 | 架构 | changed | 会话流加项目流；事件只带服务端事实；卡面状态由客户端单一函数推导 |
| F-17 | 分层约束与风险级别单一来源只是声明：无导入门且计划自身破例；级别写在三处；双人复核在状态机里不存在；内核有进程级单例 | 架构 | changed | 大模型封装移入适配层；AST 导入门加变异验证；策略文件唯一来源；`required_approvals`；单锁串行 |
| F-18 | 端到端针对哪个服务未定；安装后冒烟测试在默认决策下恒真 | 前端 | changed | 只针对构建产物加真实应用；断言落在构建发布包的环节（受 CI 决策约束，已如实标注） |
| F-19 | 可访问性没有自动化门；对话的退让顺序未采纳 | 前端 | changed | 扫描矩阵；横向滚动与焦点遮挡脚本断言；退让顺序写进设计规范与 FR-082 |
| F-20 | 国际化只搬了 Explorer 的一半；领域文案不受任何一端约束 | 前端 | changed | 两半都搬；文案进目录文件；上行带语言 |
| F-21 | 导入「保留导入声明与注释」内核不支持、承诺不可证伪；重铸会覆盖公共标识符 | 证据 | changed | 导入模式保留原 IRI；自行提取；往返对账；补夹具 |
| F-22 | 金标测试判别力不足：种子 0 与 2 顺序相同；空字符串同空值 | 证据 | changed | 直接断言排序去重；不少于 16 个种子；变异验证；夹具加空字符串 |
| F-23 | 散文里的数字无人管，契约示例自相矛盾 | 证据、安全 | changed | 占位符规则；敌意假模型；来源标注 |
| F-24 | M1 退出标准里的「导出」按契约不可达 | 证据 | changed | M1 改为序列化下载；规格与里程碑同步 |
| F-25 | 守卫只查既有文件的改动，不查新增；基线在变基下未定 | 证据 | changed | 路径白名单；写死基线提交号 |
| F-26 | 连接数与寿命无上限；身份变化后不重估查看者 | 安全 | changed | 进程与项目连接上限、寿命上限；身份变化重建流 |

第一轮处置统计：changed 26，accepted 0，deferred_with_rationale 2——(a) 「随发布的 wheel 分发」受「持续集成接入」决策约束，已登记为推迟决策并在 NFR-007 如实标注；(b) 「双人复核」在本地单评审身份下无法强制，规格 FR-051 改为如实拒绝而非降级放行。

**分歧裁决**（来自源码而非折中）：

- 失效与超时是否都改成推导态——架构视角主张都推导。裁决：「数据已变化」纯推导（无副作用）；「超时停止」是需要落盘与审计的终态，保留为惰性落盘的状态，并加后台兜底。
- 事件编号带纪元还是不带——前端视角主张 `{纪元}:{序号}`。裁决：事件持久化后编号不会回退，按项目单调编号即可；保留窗口之外用显式重同步信号。
- 事件流鉴权用票据还是带请求头的流——两位挑战者各主张一种。裁决：首选带鉴权头的流式读取（无需存储票据），票据列为备选。

**第二轮（复核轮）**：返工后由同样的四个视角逐条判定，只依据文档里实际写了的内容。

### 复核结果

| 视角 | 裁决 | 已闭合 | 部分闭合 | 新发现 |
|------|------|--------|----------|--------|
| 安全 | RESIDUAL | F-03、F-12、F-14、F-26 | F-01、F-02、F-13 | 无新 HIGH；指出测试策略缺安全检查行、策略变更路径默认不可达、未鉴权失败会被写进只增不删的审计表 |
| 架构 | RESIDUAL | F-04、F-05、F-16、F-17、F-09/F-18 | F-06 | 无新 HIGH；指出九态推导前后端各有一份、首次发布没有基线、事件编号分配未写 |
| 证据 | RESIDUAL | F-08、F-09、F-22、F-24 | F-07、F-21、F-23、F-25 | **3 条新 HIGH**：OWL 层级静默丢失；「钉死 1.0」不充分且与占位符命名冲突；FIBO 往返 167 → 53 使「不丢三元组」不可达 |
| 前端 | RESIDUAL | F-10、F-15、F-18、F-19、F-20 | F-11 | 无新 HIGH；实测证明重复投喂时「断线续传」断言是盲的；另有 3 条 MEDIUM |

复核的教训很直接：第一轮返工把「比较哈希」换成了「比较指针」、把「靠约定」换成了「靠触发器」，但新写下的三条保证仍然是恒真的——「钉死版本」不是充分条件，「差额可解释」没有判据，「断线续传」对重复投喂是盲的。于是做了第二轮修订：

| # | 残留或新发现 | 处置 | 落点 |
|---|--------------|------|------|
| R-01 | 测试策略没有安全基线的检查行 | changed | plan §Test Strategy「安全基线」「连接上限」「事务纪律」 |
| R-02 | 策略变更路径默认不可达；改文件无人知晓 | changed | 删除修改策略的接口；策略只经文件，启动与变更检测写审计（I-5、D-T25） |
| R-03 | 未鉴权失败会刷写审计表 | changed | 只有已认证身份进审计链（I-6、D-T26） |
| R-04 | Markdown 链接与图片策略未写 | changed | a2ui-catalog §渲染安全策略 |
| R-05 | 分发链路取决于待确认决策；缺前端产物时入口行为未定义 | changed + deferred_with_rationale | 入口以仅接口模式启动并给出构建说明；发布接入仍为已登记的推迟决策 |
| R-06 | 九态推导前后端各一份；指针变化不通知 | changed | 服务端单一推导函数（I-10、D-T22）；`proposal.updated` 事件 |
| R-07 | 首次发布没有基线可比 | changed | 基线可为空（I-2、D-T27） |
| R-08 | 事件清理后编号可能回退 | changed | 每项目持久计数器（I-15、D-T24） |
| R-09 | OWL 层级静默丢失；钉死版本不充分 | changed | 导出视图（D-T19）；G-12 改为两道核对 |
| R-10 | 「差额可解释」不可证伪；SC-008 不可达 | changed | 判定树对账（I-13、D-T20）；规格 FR-021、US5、SC-008 同步 |
| R-11 | G-12 的「⊆」只是上界 | changed | 改为标识符逐项相等（空 ⇔ 空） |
| R-12 | G-9/10/11/14/16 没有夹具与测试行 | changed | kernel-adapter §保证 逐条指向测试 |
| R-13 | 历史与事件日志重复投喂；两套编号并存 | changed | 消息水位（I-14、D-T23） |
| R-14 | `message.delta` 无法给文本数字带来源 | changed | 取消逐字流式，整段下发并附来源映射（D-T21） |
| R-15 | 事件与卡面数据按查看者裁剪，违背「只带服务端事实」 | changed | 事件只带事实；卡面状态经详情接口按查看者下发 |
| R-16 | 渲染库不提供组件类型标注；错误钩子须先于投递 | changed | 应用自行输出类型标注；先挂钩子再投递 |
| R-17 | 契约示例自相矛盾；`Run.kind` 枚举不一致；事件清单漏项 | changed | 示例改为已声明的类；枚举统一并含 `chat_turn`；事件清单补 `stream.closing` |
| R-18 | 允许清单未枚举；比对对象未定；变基后重钉规则未写 | changed | I-7、D-T28 |
| R-19 | `apply_draft_ops` 无落点；级别未注明为默认取值；批准按决定数计 | changed | `kernel/draft_ops.py`；动作表加「默认策略取值」；批准须来自互不相同的评审者 |
| R-20 | `uploads` 写侧未设计 | changed | 服务端生成落盘文件名并限制大小 |
| R-21 | `include_inherited` 默认开启 | changed | 适配层钉死为关闭 |
| R-22 | 规划者自查：只做「往返哈希相等」发现不了「路径错、本地名没错」的悬空 IRI（规范形态的哈希基于本地名） | changed | 两道核对；变异用例写明哪一道变红 |
| R-23 | 规划者自查：`source_names` 不出现在文件里却参与哈希，往返核对必然失败 | changed | D-T29 |
| R-24 | 规划者自查：「外部引用」类别定义不清 | changed | 删除该类别，改用判定树（D-T20） |

第二轮处置统计：changed 22，deferred_with_rationale 1（R-05 的发布接入部分）。

**第三轮（聚焦复核）**：第二轮修订引入的五处新设计交由证据视角做一次只审这五处的复核（可运行只读探针）。结论：**五处都需要再改文档才能进入任务阶段**；导出视图、消息水位、发布后的草稿指针的主干成立，矛盾在细节。

| 设计 | 判定 | 探针或依据 | 修订 |
|------|------|-----------|------|
| A 导出视图与两道核对 | 主干成立，细节有矛盾 | 按视图构造后五种格式各 23 条三元组，标识符全部等于期望；但非 `http(s)` 基址被铸成 `file:///`、数据值域只放行 `xsd:` 与绝对地址、空标签回退为名字；导出器从不写属性注释与导入声明；顶层名称只经本体标签往返；「内容级不变」只在基址取自期望形态时成立；比对不分类型 | 基址限 `http(s)`；值域限非空 `xsd:`；空标签规范化；适配层补写注释与导入声明；核对针对最终文本并按类型分组；两个变异用例（R-25、R-26） |
| B 导入对账判定树 | 有矛盾 | 未写判定顺序；FIBO 切片按两种口径分别有 25 条与 8 条落不进任何类别；按树「已建模」57 条而能进规范形态的只有 41 条 | 有序、命中即止；空白节点规则前置；类别改为五类；「已建模」由规范形态反推；不钉具体数字（R-27） |
| C 消息水位 | 主干成立，两处缺句；重同步判据有矛盾 | 缺「同一会话同时至多一个运行」「失败轮次也写消息行」；重同步判据取项目级窗口起点，别的会话一活跃就恒满足，没有新消息时每次重连都被迫重建 | 补两句；缺口判据按流计算；续接点取水位与窗口起点的较大者（R-28） |
| D 首次发布与项目指针 | 指针成立，守卫与九态有矛盾 | 发布守卫含「未超时」而超时状态只能从未提交态进入——过期的已批准提案不可发布又没有出口；依据判定未限状态；九态有未定义的格子；已有发布版本仍可提交空基线 | 截止时间只约束 `proposed`；依据判定只对两态求值；九态按序取首个命中；提交时拒绝空基线（R-29） |
| E 服务端单一推导 | 有矛盾 | 越过两分钟既没有事件也没有刷新规则；重取结果由谁写入未写；OpenAPI 缺提案详情接口 | 提案带 `final_minutes_at`，前端只在该时刻与截止时刻重取；数据来自接口响应；补详情接口（R-30） |

| # | 第三轮发现 | 处置 | 落点 |
|---|------------|------|------|
| R-25 | 导出视图漏三个重铸点；导出器不写属性注释与导入声明；顶层名称未进视图 | changed | kernel-adapter §导出视图、§规范形态 规则 2/4/6/7；plan I-12 |
| R-26 | 内容级核对的来源未写；只有一个变异用例；比对不分类型 | changed | G-12 两道核对各配一个变异；按 `rdf:type` 分组 |
| R-27 | 判定树无序、类别不全、「已建模」口径不一 | changed | §导入对账的判定树（有序）；data-model Entity 5；openapi 枚举 |
| R-28 | 水位缺两句；重同步判据误触发 | changed | sse-events §水位 第 1、4 条；plan I-14、I-15；data-model |
| R-29 | 发布守卫与超时状态矛盾；九态有未定义格；空基线可提交 | changed | plan I-2、I-3；data-model Entity 7 的九态有序表；rest-api |
| R-30 | 两分钟越线无刷新规则；缺提案详情接口 | changed | plan I-10；a2ui-catalog ProposalCard；openapi |
| R-31 | 「钉死版本是必要条件」被证伪 | changed | kernel-adapter §引擎版本参数；D-T17 |

第三轮处置统计：changed 7。

**如实保留的状态**：第三轮修订之后**没有再做复核**。三轮的经验是每一轮都能找到上一轮没覆盖的问题——第二轮之后的两个恒真保证是规划者自查发现的，第三轮的五处矛盾是聚焦复核发现的。因此不能断言规划已无恒真之处。建议在任务阶段开工前，以及 M1 的导出与导入工作包完成时，再对导出核对与导入对账各复核一次。标为「仅挑战者探针」的事实规划者未复跑。


## 假设

- AS-1 仓库在实施期间继续与上游同步；适配层以行为而非实现为契约。
- AS-2 用户在本机使用，数据规模在计划 §Scale/Scope 之内。
- AS-3 返利本体套件保持当前目录位置且可作为只读来源引用（决策待确认）。
- AS-4 大模型提供商由用户在本地配置密钥；仓库不保存任何密钥。

## 未解决问题（供任务阶段跟进）

- Q-01 默认提供商与模型（已登记为推迟决策）。
- Q-02 是否需要暗色主题。
- Q-03 审批超时与 L3 批量阈值的具体数值。
- Q-04 是否接入持续集成与发布的 wheel 构建（已登记为推迟决策；同时决定 NFR-007 后半句能否成立）。
- Q-05 大来源（超过 5 万实体）是否需要独立的 worker 进程；本计划先以线程池覆盖，M2 末复测。
- Q-06 术语映射表是否需要导入导出格式（建议 CSV），留待 M1 实现时定。
- Q-07 把 R3 与 R11 的探针脚本入库为可重放的回归测试（任务阶段的第一个修正项）。
- Q-08 `MANIFEST.in` 是否为 wheel 所必需未经实际构建验证；以解包断言实测为准。
- Q-09 npm 11.17 的安装脚本允许机制是否可用，实施时核实。
- Q-10 三轮挑战与复核之后仍有未复跑的挑战者探针（见 R11 的「确认方式」列）；任务阶段开工前建议对导出核对与导入对账再做一次复核（见 §对抗性证据 末尾「如实保留的状态」）。
- Q-11 是否需要助手文本逐字流式（当前定为整段下发，以保证数字来源可验证；规格 FR-071 不要求逐字流式）。
- Q-12 未建模元素是否需要完整保真导出（当前做法：原件随快照与交付包保留，不进入规范形态）。
- Q-13 指向文件外类或数据类型的子类关系与值域目前不进入规范形态（计入 `external_reference` 并告警）；是否在后续里程碑把它们纳入建模。
