---
schema_version: 1
artifact_type: spec-kitty.analysis-report
command: /spec-kitty.analyze
mission_slug: ontology-workbench-01M8K940
mission_id: 01M8K940HCBX2D15PH2TAFH8D8
generated_at: '2026-11-29T15:02:38.738680+00:00'
analyzer_agent: zcode
input_artifacts:
  spec.md:
    path: kitty-specs/ontology-workbench-01M8K940/spec.md
    sha256: c6bfc0e139c0f5963e7d4f57c3ca73bc331367f03629b6f4cabb60b3818ec47f
  plan.md:
    path: kitty-specs/ontology-workbench-01M8K940/plan.md
    sha256: 1e2acde789e28112bb6c6e0d56a24eb5d8daeb6dc560597332b52464a1c33067
  tasks.md:
    path: kitty-specs/ontology-workbench-01M8K940/tasks.md
    sha256: 61cdfc6f1c6f62d39e4ece77462687004e4e84f1d19db4e075f8f611667eee80
  charter:
    path: .kittify/charter/charter.md
    sha256: a5e01a009b82bb321c397f1f4d566511a1a4713370ab47480516eb838cffce67
verdict: ready
issue_counts:
  medium: 1
  low: 1
  critical: 0
  high: 0
  info: 0
findings:
- id: A1
  severity: medium
  category: ambiguity
  summary: 几个默认值已写进规格并标「待用户确认」，但用户尚未确认：审批超时 15 分钟与最后两分钟 2 分钟；批量动作升 L3 的阈值 20 个对象；计划预览的步骤数阈值 8 步；放权的连续批准阈值 3 次、每次运行上限 5 次、可委托动作类 `export_delivery` 与 `delete_class`；判断自动生效的阈值（术语映射 0.8、生长建议 0.7、重复判断 0.9、审计 0.9、分诊 0.8，规划者取的起点）；是否做暗色主题（Q-02，默认不做）。实现按这些默认值进行不会分叉，所以不再阻塞。
- id: T1
  severity: low
  category: terminology
  summary: 同一概念仍有多种叫法（停止时刻 / 截止时刻、批准者 / 批准人、surface / 界面区域 / 产物卡片）；已在规格与计划里加了同义说明，NFR-002 改为「事件流首事件」。各工作包提示里的用词没有逐一统一。
---

## Specification Analysis Report

Mission `ontology-workbench-01M8K940` · 分支 `feature/ontology-workbench` · 第二轮（第一轮报告的 27 条发现修正之后）。分析对象：`spec.md`、`plan.md`、`tasks.md` 及 33 个工作包提示文件、`data-model.md`、`contracts/`、`.kittify/charter/charter.md`。

**结论：ready**——没有 high 或 critical 发现。第一轮的 8 条 high 与 19 条 medium/low 已全部修正并提交（规划文档 `56d528f2`，任务 `3608cdaf`）；其中一条 medium（C2「质量报告指出被剔除的空值数量没有任务」）是第一轮的误报——WP07 的 `dropped_values` 断言早已产出该计数，WP11 的质量报告卡片按 `checks[].count` 展示。

修正要点：给 WP12、WP17、WP29、WP30、WP31 补上它们实际依赖的工作包（依赖闭包检查：128 处跨包改动全部落在依赖之内，越界 0 处）；WP31 的终裁按数据模型 Entity 30 重写；WP14 改用契约的六个草稿操作与分页端点；上游零改动守卫与计划 I-7 对齐；规格 US13 叙述与 FR-115 对齐；补上 FR-031 分诊、超大规模导出的后台运行、覆盖率门槛与 1 秒时延断言的归属。

| ID | Category | Severity | Location(s) | Summary | Recommendation |
|----|----------|----------|-------------|---------|----------------|
| A1 | ambiguity | MEDIUM | spec.md 遗留的开放问题（Q-02、Q-03、Q-04、Q-08）与 FR-107 | 几个默认值已写进规格并标「待用户确认」，但用户尚未确认：审批超时 15 分钟与最后两分钟 2 分钟；批量动作升 L3 的阈值 20 个对象；计划预览的步骤数阈值 8 步；放权的连续批准阈值 3 次、每次运行上限 5 次、可委托动作类 `export_delivery` 与 `delete_class`；判断自动生效的阈值（术语映射 0.8、生长建议 0.7、重复判断 0.9、审计 0.9、分诊 0.8，规划者取的起点）；是否做暗色主题（Q-02，默认不做）。实现按这些默认值进行不会分叉，所以不再阻塞。 | 请用户逐项确认或改数；确认后把「待用户确认」改为「已确认」。 |
| T1 | terminology | LOW | spec.md 产品原则 5 与 NFR-002、plan.md「提案状态机」前的术语约定、tasks/WP*.md | 同一概念仍有多种叫法（停止时刻 / 截止时刻、批准者 / 批准人、surface / 界面区域 / 产物卡片）；已在规格与计划里加了同义说明，NFR-002 改为「事件流首事件」。各工作包提示里的用词没有逐一统一。 | 实现时按术语约定书写界面文案与代码标识；提示文件里的用词可在实现各包时顺手统一。 |

**Coverage Summary Table:**

按工作包的 `requirement_refs` 统计（`finalize-tasks` 已校验：77 条功能需求全部映射）。

| Requirement Key | Has Task? | Task IDs | Notes |
|-----------------|-----------|----------|-------|
| FR-001 项目管理 | 是 | WP08, WP12 | 归档与恢复归档的界面入口在 WP12（已无条件归属） |
| FR-002 来源登记 | 是 | WP08, WP12 |  |
| FR-003 来源探测 | 是 | WP08, WP12 | 重新探测端点与按钮：WP08 / WP12 |
| FR-004 阶段与生命周期分离 | 是 | WP03, WP12 |  |
| FR-010 输入归一化 | 是 | WP06, WP13, WP14, WP23 |  |
| FR-011 标识符铸造 | 是 | WP06, WP13 |  |
| FR-012 输出规范化 | 是 | WP07 |  |
| FR-013 规范形态与内容哈希 | 是 | WP07, WP13 |  |
| FR-014 自有质量断言 | 是 | WP07, WP13 |  |
| FR-020 数据驱动生成 | 是 | WP08 |  |
| FR-021 本体文件导入与对账 | 是 | WP25, WP26 |  |
| FR-022 图谱驱动 | 是 | WP08 |  |
| FR-023 文本驱动生成 | 是 | WP31 |  |
| FR-024 双模型协同 | 是 | WP31 |  |
| FR-030 质量门 | 是 | WP07, WP08, WP14 |  |
| FR-031 SHACL 校验 | 是 | WP25, WP26 | 分诊在 WP26（复用 WP23 的判断纪律，只排序与标注） |
| FR-032 能力题 | 是 | WP25, WP26 |  |
| FR-040 快照 | 是 | WP02, WP08, WP13, WP14 |  |
| FR-041 确定性差异 | 是 | WP07, WP14, WP27 |  |
| FR-042 生长建议 | 是 | WP27 |  |
| FR-043 版本登记与迁移 | 是 | WP27 |  |
| FR-050 提案状态机 | 是 | WP03, WP15 |  |
| FR-051 风险策略 | 是 | WP03, WP28 |  |
| FR-052 审批卡内容 | 是 | WP21 |  |
| FR-053 审批卡九态 | 是 | WP03, WP21 |  |
| FR-054 角色校验与执行身份 | 是 | WP03, WP15 |  |
| FR-055 完整发布 | 是 | WP15 |  |
| FR-056 审批直达 | 是 | WP15, WP21 |  |
| FR-060 命名与模块治理 | 是 | WP29 |  |
| FR-061 需求登记 | 是 | WP29 |  |
| FR-062 导出与交付包 | 是 | WP07, WP08, WP29, WP32 | 超配置规模的导出走后台运行（WP08、WP29） |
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
| FR-094 草稿可逆编辑 | 是 | WP13, WP14 |  |
| FR-100 任务台 | 是 | WP22 |  |
| FR-101 任务队列 | 是 | WP22 |  |
| FR-102 运行视图与步骤轨迹 | 是 | WP11, WP22 |  |
| FR-103 运行可暂停与恢复 | 是 | WP03, WP09, WP16 |  |
| FR-104 批准、改一下、拒绝 | 是 | WP16, WP19, WP21 |  |
| FR-105 从这里继续 | 是 | WP15, WP16, WP21 |  |
| FR-106 数据已变化 | 是 | WP15, WP21 |  |
| FR-107 计划预览 | 是 | WP16, WP19, WP22 | 「预计步骤多」的阈值默认 8 步，待用户确认（A1） |
| FR-108 失败处理 | 是 | WP09, WP16, WP22 | 重试口径已与数据模型对齐 |
| FR-109 成本条与预算 | 是 | WP11, WP17, WP28 |  |
| FR-110 权限面板 | 是 | WP22, WP28 |  |
| FR-111 运行结束小结 | 是 | WP30 |  |
| FR-112 输入旁路 | 是 | WP20, WP23 |  |
| FR-113 页内 AI 入口 | 是 | WP24, WP30 |  |
| FR-114 AI 改动可见可撤销 | 是 | WP24 |  |
| FR-115 逐步放权 | 是 | WP03, WP28 | US13 叙述已对齐 |
| FR-116 任务模板 | 是 | WP22, WP30 |  |
| FR-117 回放与评测 | 是 | WP18, WP33 |  |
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
| NFR-005 可测试 | 是 | WP05, WP11, WP19 | 覆盖率门槛在 WP33 的验收脚本 |
| NFR-006 可访问性 | 是 | WP04, WP12, WP14, WP22, WP24 |  |
| NFR-007 安装成本 | 是 | WP01 |  |
| NFR-008 兼容性 | 是 | WP01, WP32 |  |
| NFR-009 可审查 | 是 | WP02, WP07, WP25 |  |
| NFR-010 可监督性 | 是 | WP09, WP10, WP11, WP16, WP18, WP21, WP22 | 1 秒断言在 WP21、WP22 的端到端与回放用例 |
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
- C-010 演示即完成条件: 未映射到 requirement_refs（约束；由守卫测试、评审清单与 C-010 经 FR-124 落实）

FR with owner: 77/77; NFR referenced: 12/12; C referenced: 9/10


**Charter Alignment Issues:**

- 没有与宪章规范性条款的冲突。指令 1（规格、计划、任务保持一致）在第一轮被 8 条 high 触及，本轮已消除；宪章例外 E-1 至 E-3 仍然准确（`python-multipart` 与 `pyshacl` 都已在仓库既有依赖组里）。

**Unmapped Tasks:**

- 没有不含 `requirement_refs` 的工作包（33/33）。

**Metrics:**

- Total Requirements: 77 条功能需求 + 12 条非功能需求（另有 10 条约束）
- Total Tasks: 33 个工作包 / 186 个子任务
- Coverage %: 功能需求 100%（77/77）；非功能需求 12/12 被引用且各有强制子任务（覆盖率门槛在 WP33，1 秒断言在 WP21、WP22）
- Ambiguity Count: 1（A1，待用户确认的默认值）
- Duplication Count: 0
- Critical Issues Count: 0

### Next Actions

结论是 ready，可以进入 `/spec-kitty.implement`。两件收尾的事：

1. **A1**：请用户确认或修改那几个默认值（超时、阈值、放权参数、是否做暗色主题）；不确认也可以先开工，实现按默认值进行。
2. **T1**（low）：实现各工作包时按术语约定统一用词。
