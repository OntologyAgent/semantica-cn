---
schema_version: 1
artifact_type: spec-kitty.analysis-report
command: /spec-kitty.analyze
mission_slug: ontology-workbench-01M8K940
mission_id: 01M8K940HCBX2D15PH2TAFH8D8
generated_at: '2026-11-29T15:06:22.478214+00:00'
analyzer_agent: zcode
input_artifacts:
  spec.md:
    path: kitty-specs/ontology-workbench-01M8K940/spec.md
    sha256: 712d2d7d39b472d22f03c83182d060e9404c6124c24584f5bcf4df2693d16dbd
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
  high: 0
  medium: 0
  critical: 0
  low: 1
  info: 0
findings:
- id: T1
  severity: low
  category: terminology
  summary: 同一概念仍有多种叫法（停止时刻 / 截止时刻、批准者 / 批准人、surface / 界面区域 / 产物卡片）；已在规格与计划里加了同义说明，NFR-002 改为「事件流首事件」。各工作包提示里的用词没有逐一统一。
---

## Specification Analysis Report

Mission `ontology-workbench-01M8K940` · 分支 `feature/ontology-workbench` · 第三轮（第二轮之后，用户确认了全部待定默认值并写回 `spec.md`；实现门要求报告晚于最后一次规划改动，故重新分析落盘）。分析对象：`spec.md`、`plan.md`、`tasks.md` 及 33 个工作包提示文件、`data-model.md`、`contracts/`、`.kittify/charter/charter.md`。

**结论：ready**——没有 high、critical 或 medium 发现。与第二轮相比只有一处变化：第二轮的 A1（待用户确认的默认值）已由用户确认并写入规格的开放问题（审批超时、批量阈值、计划预览步骤数、放权参数、判断阈值、不做暗色主题），不再成立。

| ID | Category | Severity | Location(s) | Summary | Recommendation |
|----|----------|----------|-------------|---------|----------------|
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
| FR-107 计划预览 | 是 | WP16, WP19, WP22 | 「预计步骤多」的阈值默认 8 步，用户已确认 |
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

- 没有与宪章规范性条款的冲突；宪章例外 E-1 至 E-3 仍然准确。

**Unmapped Tasks:**

- 没有不含 `requirement_refs` 的工作包（33/33）。

**Metrics:**

- Total Requirements: 77 条功能需求 + 12 条非功能需求（另有 10 条约束）
- Total Tasks: 33 个工作包 / 186 个子任务
- Coverage %: 功能需求 100%（77/77）；非功能需求 12/12 被引用且各有强制子任务
- Ambiguity Count: 0
- Duplication Count: 0
- Critical Issues Count: 0

### Next Actions

结论是 ready，可以进入 `/spec-kitty.implement`，从 WP01 开始。
