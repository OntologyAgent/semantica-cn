---
schema_version: 1
artifact_type: spec-kitty.analysis-report
command: /spec-kitty.analyze
mission_slug: ontology-workbench-01M8K940
mission_id: 01M8K940HCBX2D15PH2TAFH8D8
generated_at: '2026-11-29T14:54:12.234779+00:00'
analyzer_agent: zcode
input_artifacts:
  spec.md:
    path: kitty-specs/ontology-workbench-01M8K940/spec.md
    sha256: ae23ca6e8c6ebd0f2c9a2d8047eda9ab31fb7c7d7a68a506317f371443588267
  plan.md:
    path: kitty-specs/ontology-workbench-01M8K940/plan.md
    sha256: 92583dc27f1efbbf6a6b3878572dd2ee214dcd7c9dbc29691c7f176b2d56a0aa
  tasks.md:
    path: kitty-specs/ontology-workbench-01M8K940/tasks.md
    sha256: 9b9ec541591ebb3f8fafb7e4623df25ad827a0d0235f29bdc99f933b34d03775
  charter:
    path: .kittify/charter/charter.md
    sha256: a5e01a009b82bb321c397f1f4d566511a1a4713370ab47480516eb838cffce67
verdict: blocked
issue_counts:
  high: 8
  medium: 12
  low: 7
  critical: 0
  info: 0
findings:
- id: I1
  severity: high
  category: inconsistency
  summary: 规格内部冲突：US13 的叙述仍写「用户显式开启后，这类操作降为 L1（自动执行，带撤销和审计）」，而 FR-115、D-15 与 I-19 已定为「只免除批准人数，仍走同一提案与执行入口，执行身份为发起者且须持所需角色」。US13 的验收场景 2 与 FR-115 一致，只有叙述段是旧稿。
- id: I2
  severity: high
  category: ordering
  summary: 顺序矛盾：WP17 要把 WP11 拥有的 `semantica/workbench/services/run_events.py` 里产生 `usage.updated` 的那一段改为由本包供数，但 WP17 只依赖 WP16，依赖闭包里没有 WP11——两条车道并行时会在同一文件上冲突，或要改的代码尚不存在。
- id: I3
  severity: high
  category: ordering
  summary: 顺序矛盾：WP29 是有界面的工作包（要改 WP04 的 `workbench/src/router.tsx` 与 i18n 文案，演示第 9 步还要在界面上批准提案），却只依赖 WP08、WP15；依赖闭包里没有 WP04（应用壳）、WP21（审批卡）、WP22（任务台侧板）。
- id: I4
  severity: high
  category: ordering
  summary: 顺序矛盾：WP30 把「AI 发现」一行挂载进 WP14 的质量报告页（`workbench/src/features/quality/report/**`），但 WP30 只依赖 WP19、WP22，依赖闭包里没有 WP14。
- id: I5
  severity: high
  category: ordering
  summary: 顺序矛盾：WP31 的终裁界面要在审批卡上并列显示双方证据并用「批准并继续」「拒绝」提交，而审批卡是 WP21 的手写组件；WP31 只依赖 WP19、WP26，依赖闭包里没有 WP21。
- id: I6
  severity: high
  category: inconsistency
  summary: 任务与设计冲突：WP31 的提示仍把终裁机制写成未决（「终裁入口（两个候选）」、可能新增 `POST /runs/{id}/arbitrate`、「data-model.md 没有终裁记录实体」、`002_dual_model_arbitration.sql`），而数据模型与计划已定：`adjudicate` 是内置动作类（默认策略 L2）、走同一套提案与审批卡、人在卡上三选一并写入只增不改的终裁记录；它的 frontmatter 已拥有 `031_dual_model.sql`。按现稿实现可能造出第二套审批入口。
- id: I7
  severity: high
  category: inconsistency
  summary: 任务之间及任务与契约冲突：WP14 仍按旧的五个草稿操作书写（含 `exclude_property`、没有 `merge_classes`），并写明「契约里类与属性只有整份 `GET /draft`」；而契约与 WP13 已定六个操作（`exclude_field`、`merge_classes`）和分页端点 `/draft/classes`、`/draft/properties`。前后端按各自的提示实现会对不上。
- id: I11
  severity: high
  category: inconsistency
  summary: 计划与任务对同一道守卫的定义冲突：WP01 的「上游零改动」允许清单漏了 `.kittify/config.yaml` 与 `.kittify/memory/available_tooling.md`（I-7 的清单含这两项；33 个提示文件抄的清单都没有它们），又要求把未跟踪文件也算进去，而 I-7 规定只比对已提交的树、不受未提交改动影响。当前工作区里就有未跟踪的 `ontology_models/…`，守卫按 WP01 实现会在第一天变红；若把 `.kittify/config.yaml` 提交到本分支，也会被它拦下。
- id: I8
  severity: medium
  category: ordering
  summary: 顺序缺口：WP12 的「运行生成」按钮调用 `POST /api/projects/{id}/runs` 并跳到 `/runs/<run_id>`（WP11 的接口与轨迹页），但 WP12 只依赖 WP04、WP08。提示里以「端点未就绪时显示尚未接入」兜底，功能完整要等 WP11。
- id: C1
  severity: medium
  category: coverage
  summary: 需求子句没有任务：FR-031 的「违反项由决策模型分诊『真问题 / 疑似误报』并给出概率，供人复核时排序」被 WP26 写成不在本包，其余工作包也没有对应子任务（WP26 的 frontmatter 已依赖 WP23）。
- id: C2
  severity: medium
  category: coverage
  summary: 验收子句没有任务：「质量报告指出被剔除的空值数量」在任何工作包里都没有对应步骤（33 个提示文件无一处提到该计数）。
- id: C3
  severity: medium
  category: coverage
  summary: 边界情况没有任务：超过设定规模的导出走后台运行并在完成后通知——没有功能需求条目，也没有工作包提到。
- id: C4
  severity: medium
  category: coverage
  summary: 非功能需求缺少强制任务：后端分支覆盖率 ≥ 90% 与「审批卡与『需要你』计数在事件产生后 1 秒内出现」只在目标里出现，没有任何子任务度量或断言它们（WP33 的验收也没有列）。
- id: U1
  severity: medium
  category: underspecification
  summary: 归档、上传、重新探测三个端点已在契约（草案 5）里，但界面归属是有条件的：WP12 明确不做上传控件、归档入口「若 WP08 交付了再补」；两份提示仍写「契约里没有这些端点」。FR-001 的「归档项目」因此没有无条件的界面任务。
- id: U2
  severity: medium
  category: underspecification
  summary: 三个工作包的正文仍提议不带编号的 `002_*.sql` 迁移文件，而它们的 frontmatter 已各自拥有 `029_…`、`030_…`、`031_…`；并行时三个包会撞同一个文件名。
- id: U3
  severity: medium
  category: underspecification
  summary: 计划的结构草图与任务不一致：任务拥有的 183 个后端文件里有 147 个没在计划里出现（如 `db/ids.py`、`db/hashing.py`、`services/queue.py`、`services/stream.py`、`agent/scripted.py`、`tools/`、`mcp/`）；IC-17 同时写了 `services/run_engine.py` 与 `services/run_engine/` 包，两者不能并存。
- id: U4
  severity: medium
  category: underspecification
  summary: 规格的关键实体清单缺 9 个数据模型里已定义的实体：ExecutionGrant、EvidenceVersion、CapabilityQuestion、Requirement、Alignment、ModelingGovernance、Feedback、Adjudication、ViewState（后六个是拆分工作包时补进数据模型的）。
- id: A1
  severity: medium
  category: ambiguity
  summary: 未决问题被任务依赖：暗色主题做不做（Q-02）；审批超时与批量升 L3 的阈值（Q-03）；放权的连续批准阈值、每次运行上限与可委托动作类（Q-04）；判断自动生效的置信度阈值（Q-08）；FR-107 的「预计步骤多」没有数值；预算上限为 0 的语义未定（为空才表示不设预算）。任务里都写了待校准的默认值，但规格没有确认。
- id: A2
  severity: medium
  category: ambiguity
  summary: 重试口径有歧义：规格写「首次立即重试，之后 2/4/8 秒退避，最多 3 次」，读不出「3 次」是否含首次立即重试、8 秒一档何时用到；数据模型已定为「不含首次的 3 次重试，最多 4 次尝试」，但规格原文没有同步，验收场景无法直接判定。
- id: T1
  severity: medium
  category: terminology
  summary: 同一概念多种叫法：`deadline_at` 在规格里叫「停止时刻」（6 次）、在计划里叫「截止时刻」（6 次），提示文件里两种各 18 与 28 次；「批准者」与「批准人」混用；协议里的 surface 在规格里写作「surface」「界面区域」与「产物卡片」；NFR-002 的「对话流式首事件」在计划里是「事件流首事件」（助手文本整段下发，并不逐字流式）。
- id: D1
  severity: low
  category: duplication
  summary: 一次性执行授权在 FR-054 与 FR-118 里各写了一遍。
- id: D2
  severity: low
  category: duplication
  summary: 「线上与回放共用同一个折叠函数」「每批产物卡片挂在一条线程消息上」在 FR-117 与 FR-120 里重复。
- id: D3
  severity: low
  category: duplication
  summary: 「等待审批时在输入旁路里说怎么改，由模型转成修改建议并经确认」在 FR-104 与 FR-112 里重复。
- id: I9
  severity: low
  category: inconsistency
  summary: '后期修正留下的文字漂移：OpenAPI 的术语列表摘要仍写 `origin: manual`（模式与数据模型是 `human`）；AuditEvent 的 `actor_id` 说明仍提「系统身份」（已定为可空加白名单）；sse-events 的标题仍是「事件自足」（该说法已被快照加折叠函数取代）；a2ui-catalog 与 sse-events 仍标草案 4、kernel-adapter 标草案 3，而 rest-api 已是草案 5；WP15 把「改一下」的参数存进 `note`，数据模型已定义 `Decision.params`；WP23 写采纳与撤销接口未定义，契约已有 `PUT/DELETE …/terms/{kind}/{source_name}`。'
- id: I10
  severity: low
  category: underspecification
  summary: 适配层契约点名的 `resolve_source`、`test_generate.py`、`test_source_fingerprint.py` 在计划结构与归属清单里没有位置，WP08、WP05 是临时安放的。
- id: A3
  severity: low
  category: ambiguity
  summary: 三处小的未同步：规格 Status 行仍说「标待确认的条目需用户拍板」，而 17 条决策已全部采纳；US10 场景 1 写 Explorer「以该版本的导出产物启动」，已核实的机制是把版本转成 ContextGraph JSON 再以匿名模式启动；FR-101 的徽标数与单列的「已暂停」组的关系只在契约里说明。
- id: A4
  severity: low
  category: style
  summary: US6 的叙述用「草案」指代草稿，其余各处都是「草稿」（「草案 N」只是契约的版本标签）。
---

## Specification Analysis Report

Mission `ontology-workbench-01M8K940` · 分支 `feature/ontology-workbench` · 分析对象：`spec.md`、`plan.md`、`tasks.md` 及 33 个工作包提示文件、`data-model.md`、`contracts/`、`.kittify/charter/charter.md`。**本次分析没有修改任何规划文件。**

**结论：blocked**——有 8 条 high 发现，须先处理再进入 `/implement`。它们分两类：(1) 拆分工作包之后又修正了契约与数据模型，几份先写好的提示文件没有跟着更新（I1、I6、I7、I11、U1、U2、I9）；(2) 几个工作包要改另一个工作包拥有的文件，却没有声明对它的依赖（I2–I5、I8）。两类都容易修。

| ID | Category | Severity | Location(s) | Summary | Recommendation |
|----|----------|----------|-------------|---------|----------------|
| I1 | inconsistency | HIGH | spec.md:239 ↔ spec.md:349（FR-115）、spec.md:457（D-15）、plan.md I-19 | 规格内部冲突：US13 的叙述仍写「用户显式开启后，这类操作降为 L1（自动执行，带撤销和审计）」，而 FR-115、D-15 与 I-19 已定为「只免除批准人数，仍走同一提案与执行入口，执行身份为发起者且须持所需角色」。US13 的验收场景 2 与 FR-115 一致，只有叙述段是旧稿。 | 把 US13 叙述改为与 FR-115 一致的表述（不降级、只免批准人数）。 |
| I2 | ordering | HIGH | tasks/WP17-usage-budget-core.md:174；tasks.md:642 | 顺序矛盾：WP17 要把 WP11 拥有的 `semantica/workbench/services/run_events.py` 里产生 `usage.updated` 的那一段改为由本包供数，但 WP17 只依赖 WP16，依赖闭包里没有 WP11——两条车道并行时会在同一文件上冲突，或要改的代码尚不存在。 | 给 WP17 增加对 WP11 的依赖。 |
| I3 | ordering | HIGH | tasks/WP29-modeling-governance-delivery.md:244、258；tasks.md:1093 | 顺序矛盾：WP29 是有界面的工作包（要改 WP04 的 `workbench/src/router.tsx` 与 i18n 文案，演示第 9 步还要在界面上批准提案），却只依赖 WP08、WP15；依赖闭包里没有 WP04（应用壳）、WP21（审批卡）、WP22（任务台侧板）。 | 给 WP29 增加对 WP04、WP21、WP22 的依赖。 |
| I4 | ordering | HIGH | tasks/WP30-templates-findings-summary.md:228、232；tasks.md:1129 | 顺序矛盾：WP30 把「AI 发现」一行挂载进 WP14 的质量报告页（`workbench/src/features/quality/report/**`），但 WP30 只依赖 WP19、WP22，依赖闭包里没有 WP14。 | 给 WP30 增加对 WP14 的依赖。 |
| I5 | ordering | HIGH | tasks/WP31-text-driven-dual-model.md:227；tasks.md:1165 | 顺序矛盾：WP31 的终裁界面要在审批卡上并列显示双方证据并用「批准并继续」「拒绝」提交，而审批卡是 WP21 的手写组件；WP31 只依赖 WP19、WP26，依赖闭包里没有 WP21。 | 给 WP31 增加对 WP21 的依赖，并把审批卡的三选一改动明确记为清单外小改动。 |
| I6 | inconsistency | HIGH | tasks/WP31-text-driven-dual-model.md:198–204 ↔ data-model.md Entity 30、plan.md IC-13 | 任务与设计冲突：WP31 的提示仍把终裁机制写成未决（「终裁入口（两个候选）」、可能新增 `POST /runs/{id}/arbitrate`、「data-model.md 没有终裁记录实体」、`002_dual_model_arbitration.sql`），而数据模型与计划已定：`adjudicate` 是内置动作类（默认策略 L2）、走同一套提案与审批卡、人在卡上三选一并写入只增不改的终裁记录；它的 frontmatter 已拥有 `031_dual_model.sql`。按现稿实现可能造出第二套审批入口。 | 按 data-model.md Entity 30 重写 WP31 的 T174/T176：删掉两个候选与 `002_*` 迁移。 |
| I7 | inconsistency | HIGH | tasks/WP14-ontology-quality-snapshot-pages.md:118、267 ↔ contracts/rest-api.md（草案 5）、tasks/WP13-draft-editing-backend.md:127 | 任务之间及任务与契约冲突：WP14 仍按旧的五个草稿操作书写（含 `exclude_property`、没有 `merge_classes`），并写明「契约里类与属性只有整份 `GET /draft`」；而契约与 WP13 已定六个操作（`exclude_field`、`merge_classes`）和分页端点 `/draft/classes`、`/draft/properties`。前后端按各自的提示实现会对不上。 | 更新 WP14：改用六个操作名与分页端点。 |
| I11 | inconsistency | HIGH | tasks/WP01-package-skeleton-entry.md:135、206 ↔ plan.md:80（I-7）| 计划与任务对同一道守卫的定义冲突：WP01 的「上游零改动」允许清单漏了 `.kittify/config.yaml` 与 `.kittify/memory/available_tooling.md`（I-7 的清单含这两项；33 个提示文件抄的清单都没有它们），又要求把未跟踪文件也算进去，而 I-7 规定只比对已提交的树、不受未提交改动影响。当前工作区里就有未跟踪的 `ontology_models/…`，守卫按 WP01 实现会在第一天变红；若把 `.kittify/config.yaml` 提交到本分支，也会被它拦下。 | 让 WP01（及其余提示里的清单）与 I-7 一致：清单加上两份 `.kittify` 文件，只比对基线到 HEAD 的已提交树。 |
| I8 | ordering | MEDIUM | tasks/WP12-project-and-source-pages.md:198、242；tasks.md:453 | 顺序缺口：WP12 的「运行生成」按钮调用 `POST /api/projects/{id}/runs` 并跳到 `/runs/<run_id>`（WP11 的接口与轨迹页），但 WP12 只依赖 WP04、WP08。提示里以「端点未就绪时显示尚未接入」兜底，功能完整要等 WP11。 | 给 WP12 增加对 WP11 的依赖，或明确把该按钮移到 WP11。 |
| C1 | coverage | MEDIUM | tasks/WP26-existing-ontology-audit-ui.md:179、253；spec.md FR-031 | 需求子句没有任务：FR-031 的「违反项由决策模型分诊『真问题 / 疑似误报』并给出概率，供人复核时排序」被 WP26 写成不在本包，其余工作包也没有对应子任务（WP26 的 frontmatter 已依赖 WP23）。 | 在 WP26 的 SHACL 页子任务里加上分诊（复用 WP23 的判断纪律，用途 `triage`）。 |
| C2 | coverage | MEDIUM | spec.md:61（US2 验收场景 1） | 验收子句没有任务：「质量报告指出被剔除的空值数量」在任何工作包里都没有对应步骤（33 个提示文件无一处提到该计数）。 | 在 WP07 的自有质量断言里加「被剔除的空值计数」并在 QualityReport 卡片显示。 |
| C3 | coverage | MEDIUM | spec.md:270（边界情况「大本体」） | 边界情况没有任务：超过设定规模的导出走后台运行并在完成后通知——没有功能需求条目，也没有工作包提到。 | 补一条需求并落到 WP08/WP29，或在规格里明确删去。 |
| C4 | coverage | MEDIUM | spec.md:367（NFR-005）、spec.md:372（NFR-010） | 非功能需求缺少强制任务：后端分支覆盖率 ≥ 90% 与「审批卡与『需要你』计数在事件产生后 1 秒内出现」只在目标里出现，没有任何子任务度量或断言它们（WP33 的验收也没有列）。 | 在 WP33（或各后端包）加覆盖率门槛命令；在 WP21/WP22 的端到端里加 1 秒断言。 |
| U1 | underspecification | MEDIUM | tasks/WP12-project-and-source-pages.md:110、155；tasks/WP08-source-generation-services.md:315；contracts/rest-api.md | 归档、上传、重新探测三个端点已在契约（草案 5）里，但界面归属是有条件的：WP12 明确不做上传控件、归档入口「若 WP08 交付了再补」；两份提示仍写「契约里没有这些端点」。FR-001 的「归档项目」因此没有无条件的界面任务。 | 更新 WP12：归档入口、上传控件、重新探测按钮明确归它；删掉「契约没有端点」的旧话。 |
| U2 | underspecification | MEDIUM | tasks/WP29-modeling-governance-delivery.md:181–213；tasks/WP30-templates-findings-summary.md:189；tasks/WP31-text-driven-dual-model.md:200、202 | 三个工作包的正文仍提议不带编号的 `002_*.sql` 迁移文件，而它们的 frontmatter 已各自拥有 `029_…`、`030_…`、`031_…`；并行时三个包会撞同一个文件名。 | 把正文里的迁移文件名改成各自编号的文件。 |
| U3 | underspecification | MEDIUM | plan.md:131–209（Project Structure）、plan.md:635（IC-17） | 计划的结构草图与任务不一致：任务拥有的 183 个后端文件里有 147 个没在计划里出现（如 `db/ids.py`、`db/hashing.py`、`services/queue.py`、`services/stream.py`、`agent/scripted.py`、`tools/`、`mcp/`）；IC-17 同时写了 `services/run_engine.py` 与 `services/run_engine/` 包，两者不能并存。 | 按任务的实际模块图更新计划的结构树，删去 `services/run_engine.py`。 |
| U4 | underspecification | MEDIUM | spec.md:404–421（Key Entities）↔ data-model.md | 规格的关键实体清单缺 9 个数据模型里已定义的实体：ExecutionGrant、EvidenceVersion、CapabilityQuestion、Requirement、Alignment、ModelingGovernance、Feedback、Adjudication、ViewState（后六个是拆分工作包时补进数据模型的）。 | 把这 9 个实体补进规格的 Key Entities。 |
| A1 | ambiguity | MEDIUM | spec.md:341（FR-107）、spec.md:464–470（Q-02、Q-03、Q-04、Q-08）；data-model.md Budget | 未决问题被任务依赖：暗色主题做不做（Q-02）；审批超时与批量升 L3 的阈值（Q-03）；放权的连续批准阈值、每次运行上限与可委托动作类（Q-04）；判断自动生效的置信度阈值（Q-08）；FR-107 的「预计步骤多」没有数值；预算上限为 0 的语义未定（为空才表示不设预算）。任务里都写了待校准的默认值，但规格没有确认。 | 由用户确认这些默认值并写回规格，或在规格里明确「按策略文件/配置，默认值见 WP03」。 |
| A2 | ambiguity | MEDIUM | spec.md:229（US12 场景 1）、spec.md:342（FR-108）↔ data-model.md 运行不变量 | 重试口径有歧义：规格写「首次立即重试，之后 2/4/8 秒退避，最多 3 次」，读不出「3 次」是否含首次立即重试、8 秒一档何时用到；数据模型已定为「不含首次的 3 次重试，最多 4 次尝试」，但规格原文没有同步，验收场景无法直接判定。 | 把规格的两处措辞改成与数据模型一致。 |
| T1 | terminology | MEDIUM | spec.md、plan.md、tasks/WP*.md | 同一概念多种叫法：`deadline_at` 在规格里叫「停止时刻」（6 次）、在计划里叫「截止时刻」（6 次），提示文件里两种各 18 与 28 次；「批准者」与「批准人」混用；协议里的 surface 在规格里写作「surface」「界面区域」与「产物卡片」；NFR-002 的「对话流式首事件」在计划里是「事件流首事件」（助手文本整段下发，并不逐字流式）。 | 各定一个主叫法，其余在首次出现时注明同义。 |
| D1 | duplication | LOW | spec.md:307（FR-054）、spec.md:352（FR-118） | 一次性执行授权在 FR-054 与 FR-118 里各写了一遍。 | FR-054 只保留「批准即授权执行一次」的引用，细节留在 FR-118。 |
| D2 | duplication | LOW | spec.md:351（FR-117）、spec.md:354（FR-120） | 「线上与回放共用同一个折叠函数」「每批产物卡片挂在一条线程消息上」在 FR-117 与 FR-120 里重复。 | FR-117 只保留回放夹具与录制顺序，折叠函数归 FR-120。 |
| D3 | duplication | LOW | spec.md:338（FR-104）、spec.md:346（FR-112） | 「等待审批时在输入旁路里说怎么改，由模型转成修改建议并经确认」在 FR-104 与 FR-112 里重复。 | 保留在 FR-112（输入旁路），FR-104 引用之。 |
| I9 | inconsistency | LOW | contracts/openapi.yaml:1130、1976；contracts/sse-events.md:13；contracts/a2ui-catalog.md:3；contracts/kernel-adapter.md:3；tasks/WP15-proposal-approval-execution.md:225；tasks/WP23-decision-model-integration.md:243 | 后期修正留下的文字漂移：OpenAPI 的术语列表摘要仍写 `origin: manual`（模式与数据模型是 `human`）；AuditEvent 的 `actor_id` 说明仍提「系统身份」（已定为可空加白名单）；sse-events 的标题仍是「事件自足」（该说法已被快照加折叠函数取代）；a2ui-catalog 与 sse-events 仍标草案 4、kernel-adapter 标草案 3，而 rest-api 已是草案 5；WP15 把「改一下」的参数存进 `note`，数据模型已定义 `Decision.params`；WP23 写采纳与撤销接口未定义，契约已有 `PUT/DELETE …/terms/{kind}/{source_name}`。 | 同步这几处文字与版本号。 |
| I10 | underspecification | LOW | contracts/kernel-adapter.md:14、158、163 | 适配层契约点名的 `resolve_source`、`test_generate.py`、`test_source_fingerprint.py` 在计划结构与归属清单里没有位置，WP08、WP05 是临时安放的。 | 在计划结构里给它们定位置，或在契约里改成按保证描述而不点名文件。 |
| A3 | ambiguity | LOW | spec.md:6、196、335 | 三处小的未同步：规格 Status 行仍说「标待确认的条目需用户拍板」，而 17 条决策已全部采纳；US10 场景 1 写 Explorer「以该版本的导出产物启动」，已核实的机制是把版本转成 ContextGraph JSON 再以匿名模式启动；FR-101 的徽标数与单列的「已暂停」组的关系只在契约里说明。 | 同步这三处措辞。 |
| A4 | style | LOW | spec.md:128 | US6 的叙述用「草案」指代草稿，其余各处都是「草稿」（「草案 N」只是契约的版本标签）。 | 改为「草稿」。 |

**Coverage Summary Table:**

任务覆盖按工作包的 `requirement_refs` 统计（`finalize-tasks` 已校验：77 条功能需求全部映射）。「Has Task?」只表示有归属的工作包；子句级的缺口见 Notes。

| Requirement Key | Has Task? | Task IDs | Notes |
|-----------------|-----------|----------|-------|
| FR-001 项目管理 | 是 | WP08, WP12 | 归档的界面入口是有条件的（U1） |
| FR-002 来源登记 | 是 | WP08, WP12 |  |
| FR-003 来源探测 | 是 | WP08, WP12 |  |
| FR-004 阶段与生命周期分离 | 是 | WP03, WP12 |  |
| FR-010 输入归一化 | 是 | WP06, WP13, WP14, WP23 | WP14 未用分页端点（I7） |
| FR-011 标识符铸造 | 是 | WP06, WP13 |  |
| FR-012 输出规范化 | 是 | WP07 |  |
| FR-013 规范形态与内容哈希 | 是 | WP07, WP13 |  |
| FR-014 自有质量断言 | 是 | WP07, WP13 | 「被剔除的空值数量」没有子任务（C2） |
| FR-020 数据驱动生成 | 是 | WP08 |  |
| FR-021 本体文件导入与对账 | 是 | WP25, WP26 |  |
| FR-022 图谱驱动 | 是 | WP08 |  |
| FR-023 文本驱动生成 | 是 | WP31 |  |
| FR-024 双模型协同 | 是 | WP31 | WP31 的提示仍未按已定机制更新（I6） |
| FR-030 质量门 | 是 | WP07, WP08, WP14 |  |
| FR-031 SHACL 校验 | 是 | WP25, WP26 | 分诊子句没有子任务（C1） |
| FR-032 能力题 | 是 | WP25, WP26 |  |
| FR-040 快照 | 是 | WP02, WP08, WP13, WP14 |  |
| FR-041 确定性差异 | 是 | WP07, WP14, WP27 |  |
| FR-042 生长建议 | 是 | WP27 |  |
| FR-043 版本登记与迁移 | 是 | WP27 |  |
| FR-050 提案状态机 | 是 | WP03, WP15 |  |
| FR-051 风险策略 | 是 | WP03, WP28 |  |
| FR-052 审批卡内容 | 是 | WP21 |  |
| FR-053 审批卡九态 | 是 | WP03, WP21 |  |
| FR-054 角色校验与执行身份 | 是 | WP03, WP15 | 与 FR-118 重叠（D1） |
| FR-055 完整发布 | 是 | WP15 |  |
| FR-056 审批直达 | 是 | WP15, WP21 |  |
| FR-060 命名与模块治理 | 是 | WP29 |  |
| FR-061 需求登记 | 是 | WP29 |  |
| FR-062 导出与交付包 | 是 | WP07, WP08, WP29, WP32 | 「超大规模导出走后台运行」没有任务（C3） |
| FR-063 对齐与词表 | 是 | WP29 |  |
| FR-064 审计日志 | 是 | WP02, WP03, WP15, WP28 |  |
| FR-070 任务线程 | 是 | WP20 |  |
| FR-071 流式事件 | 是 | WP10, WP20 |  |
| FR-072 线程级界面处理器 | 是 | WP10, WP20 |  |
| FR-073 产物卡片目录 | 是 | WP05, WP11, WP26 |  |
| FR-074 数据纪律 | 是 | WP11, WP19 |  |
| FR-075 动作目录 | 是 | WP19 |  |
| FR-076 无模型模式 | 是 | WP19 |  |
| FR-077 对话接地 | 是 | WP19 |  |
| FR-078 上行元数据 | 是 | WP05, WP20 |  |
| FR-079 上下文化的灵活组合 | 是 | WP05, WP11, WP19, WP24, WP31 |  |
| FR-080 管理台外壳 | 是 | WP04, WP12, WP14 |  |
| FR-081 智能体界面状态矩阵 | 是 | WP18, WP21, WP22 |  |
| FR-082 对话是旁路 | 是 | WP04, WP20, WP22 |  |
| FR-083 设计规范先行 | 是 | WP04 |  |
| FR-090 启动入口 | 是 | WP01 |  |
| FR-091 持久化 | 是 | WP02 |  |
| FR-092 身份与角色 | 是 | WP03 |  |
| FR-093 上游零改动守卫 | 是 | WP01, WP33 |  |
| FR-094 草稿可逆编辑 | 是 | WP13, WP14 | WP14 仍写旧的五个操作（I7） |
| FR-100 任务台 | 是 | WP22 |  |
| FR-101 任务队列 | 是 | WP22 |  |
| FR-102 运行视图与步骤轨迹 | 是 | WP11, WP22 |  |
| FR-103 运行可暂停与恢复 | 是 | WP03, WP09, WP16 |  |
| FR-104 批准、改一下、拒绝 | 是 | WP16, WP19, WP21 | 与 FR-112 重叠（D3） |
| FR-105 从这里继续 | 是 | WP15, WP16, WP21 |  |
| FR-106 数据已变化 | 是 | WP15, WP21 |  |
| FR-107 计划预览 | 是 | WP16, WP19, WP22 | 「预计步骤多」没有阈值（A1） |
| FR-108 失败处理 | 是 | WP09, WP16, WP22 | 重试口径在规格里仍有歧义（A2） |
| FR-109 成本条与预算 | 是 | WP11, WP17, WP28 |  |
| FR-110 权限面板 | 是 | WP22, WP28 |  |
| FR-111 运行结束小结 | 是 | WP30 |  |
| FR-112 输入旁路 | 是 | WP20, WP23 |  |
| FR-113 页内 AI 入口 | 是 | WP24, WP30 | 「AI 发现」挂载点缺依赖（I4） |
| FR-114 AI 改动可见可撤销 | 是 | WP24 |  |
| FR-115 逐步放权 | 是 | WP03, WP28 | US13 叙述与之冲突（I1） |
| FR-116 任务模板 | 是 | WP22, WP30 |  |
| FR-117 回放与评测 | 是 | WP18, WP33 | 与 FR-120 重叠（D2） |
| FR-118 一次性执行授权 | 是 | WP03, WP15 |  |
| FR-119 恢复表 | 是 | WP03, WP09, WP16 |  |
| FR-120 事件与折叠函数 | 是 | WP10, WP18, WP20 |  |
| FR-121 依据版本 | 是 | WP15 |  |
| FR-122 决策模型角色 | 是 | WP23 |  |
| FR-123 概念重复判断 | 是 | WP27 |  |
| FR-124 界面任务演示 | 是 | WP04, WP05, WP11, WP12, WP14, WP18, WP20, WP21, WP22, WP23, WP24, WP26, WP27, WP28, WP29, WP30, WP31, WP32, WP33 | 19 个有界面的工作包各带演示清单 |
| NFR-001 确定性 | 是 | WP06, WP07 |  |
| NFR-002 性能 | 是 | WP08, WP12, WP14 |  |
| NFR-003 可靠性 | 是 | WP02, WP09, WP10, WP16, WP17 |  |
| NFR-004 安全 | 是 | WP03, WP04, WP08, WP10, WP15 |  |
| NFR-005 可测试 | 是 | WP05, WP11, WP19 | 分支覆盖率没有强制子任务（C4） |
| NFR-006 可访问性 | 是 | WP04, WP12, WP14, WP22, WP24 |  |
| NFR-007 安装成本 | 是 | WP01 |  |
| NFR-008 兼容性 | 是 | WP01, WP32 |  |
| NFR-009 可审查 | 是 | WP02, WP07, WP25 |  |
| NFR-010 可监督性 | 是 | WP09, WP10, WP11, WP16, WP18, WP21, WP22 | 1 秒内出现没有断言（C4） |
| NFR-011 回放评测 | 是 | WP18, WP21, WP22 |  |
| NFR-012 决策模型时延与可复现 | 是 | WP23 |  |

- C-001 开闭原则: WP01
- C-002 A2UI v1.0: WP05
- C-003 诚实: WP03, WP07, WP11, WP25, WP26
- C-004 示例数据虚构: WP06, WP08
- C-005 依赖最小化: WP01
- C-006 工程规范: WP01, WP04
- C-007 本地优先: WP03
- C-008 界面技能契约: WP04, WP21, WP22
- C-009 模型许可与分发: WP23
- C-010 演示即完成条件: 未映射（约束，非功能需求；由守卫测试与评审清单落实）

FR with owner: 77/77; NFR referenced: 12/12; C referenced: 9/10

- C-010（演示即完成条件）未单独映射到 `requirement_refs`，它通过 FR-124 落实在 19 个有界面的工作包里。

**Charter Alignment Issues:**

- 与宪章的规范性条款（测试方式、质量门、命令行 2 秒、macOS 与 Linux、合并前评审、只用项目声明的工具）**没有直接冲突**。宪章例外 E-1（`@a2ui/*`）、E-2（Playwright 与 axe）、E-3（`workbench` 可选依赖组）仍然准确：任务阶段追加的 `python-multipart` 与 `pyshacl` 都已在仓库既有的依赖组里（`pyproject.toml` 第 138、305 行），没有新的第三方包。

- 宪章指令 1（规格、计划、任务、实现、评审保持一致）被下列发现触及：I1、I2–I7（high）与 U3、U4、I8（medium）。严重度按发现本身的性质评定，没有因涉及指令 1 而上调。

**Unmapped Tasks:**

- 没有不含 `requirement_refs` 的工作包（33/33 都有）。按子任务粒度无法可靠判定，未统计。

**Metrics:**

- Total Requirements: 77 条功能需求 + 12 条非功能需求（另有 10 条约束）
- Total Tasks: 33 个工作包 / 186 个子任务
- Coverage %: 功能需求 100%（77/77 有归属工作包）；非功能需求 12/12 被引用，其中 2 条（NFR-005、NFR-010）没有强制子任务；需求子句级缺口 4 处（C1–C4）
- Ambiguity Count: 3（A1、A2、A3）
- Duplication Count: 3（D1–D3）
- Critical Issues Count: 0

### Next Actions

结论是 blocked，先处理 8 条 high：

1. **I1** 改 `spec.md` US13 的叙述（与 FR-115 一致）。
2. **I2–I5** 给 WP17、WP29、WP30、WP31 补依赖（WP17→WP11；WP29→WP04、WP21、WP22；WP30→WP14；WP31→WP21），然后重跑 `spec-kitty agent mission finalize-tasks --mission ontology-workbench-01M8K940`。
3. **I6** 按 `data-model.md` Entity 30 重写 WP31 的终裁子任务。
4. **I7** 把 WP14 的草稿操作与分页端点更新到契约现状。
5. **I11** 让 WP01 的上游零改动守卫与计划 I-7 一致（清单与比对对象），并同步其余提示里抄的清单。

medium 与 low 的 19 条建议一并处理（多数是同一轮文字同步）；其中 **A1 需要用户拍板**：审批超时、批量升 L3 的阈值、放权的阈值与可委托动作类、判断自动生效的阈值、计划预览的步骤数阈值。处理完后重跑 `/spec-kitty.analyze`，结论应为 ready。
