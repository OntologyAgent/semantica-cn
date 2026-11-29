# Contract: A2UI 领域目录

**Mission**: ontology-workbench-01M8K940 | **Protocol**: A2UI v1.0 | **Version**: 草案 3（按两轮对抗性挑战返工）

## 定位

- **唯一事实源**：`semantica/workbench/a2ui/catalog.json`。前端在构建时直接导入这一个文件；后端在运行时加载同一个文件并通过 `GET /api/a2ui/catalog` 下发其内容与 SHA-256。前端启动时比对本地构建进去的哈希与服务器下发的哈希，不一致即在界面上报错并拒绝渲染。
- **领域文案也在这个文件里**：每个组件的标签、状态名与提示以 `id → {en, zh}` 的形式随目录定义；上行能力里带界面语言（`locale`），服务端据此取文案。审批卡九态、步骤行八态、凭据面板八种情况的文案在测试里逐一核对两种语言齐全。
- **与基础目录的关系**：领域目录叠加在官方 Basic Catalog（18 个组件、15 个函数，`@a2ui/web_core` 0.16.1）之上；通用文本与布局用基础目录的 `Text`、`Row`、`Column`、`Card`、`Divider`、`Button`。
- **目录标识**：`catalogId` 为 `https://semantica.dev/a2ui/ontology-workbench/v1`，`protocolVersion` 为 `"1.0"`。

## 组件

每个领域组件通过 `{"@path": …}` 绑定到界面数据；数据**只由服务端**经 `updateDataModel` 写入。

| 组件 | 回答的问题 | 绑定的数据路径（节选） | 里程碑 |
|------|-----------|------------------------|--------|
| `ProjectCard` | 这个项目是什么、走到哪一步 | `/project/{name, description, baseUri, version, pipelineStage, lifecycle, sourceCount, snapshotCount, publishedVersion}` | M1 |
| `SourceSummary` | 这份来源能不能用、是否被改动过 | `/source/{kind, format, status, recordCount, sizeBytes, contentHash, changedSinceLastRun}` | M1 |
| `ClassTable` | 有哪些类、各自的属性与规模 | `/snapshot/{hash}/classes[{name, label, identifier, parent, propertyCount, entityCount, iri}]`、`/snapshot/{hash}/classCount` | M1 |
| `PropertyTable` | 有哪些属性、定义域与值域是什么 | `/snapshot/{hash}/properties[{name, type, label, domain, range, sourceNames}]` | M1 |
| `QualityReport` | 质量过没过、问题在哪 | `/quality/{reportId}/{passed, thresholds, summary{errors, warnings, coverage}, checks[{code, severity, message, count, details}]}` | M1 |
| `ImportCensus` | 导入覆盖了什么、没覆盖什么 | `/census/{snapshotId}/{sourceTriples, modeledTriples, unmodeled[{category, count}]}` | M3 |
| `DraftDiff` | 两个版本之间改了什么 | `/diff/{diffId}/{summary, changes[{kind, elementType, name, field, before, after}]}` | M1 |
| `ExportResult` | 导出了什么、依据是哪个版本 | `/export/{id}/{kind, format, files[{path, bytes, sha256}], manifestHash, snapshotHash}` | M1 |
| `RunProgress` | 这次运行走到哪一步、每步的结论 | `/run/{id}/{status, currentStep, steps[{seq, step, status, conclusion, evidenceRef}]}` | M2 |
| `ProposalCard` | 要做什么、影响什么、凭什么 | `/proposal/{id}/{title, displayState, evidenceCurrent, impact{classesChanged, propertiesChanged, instancesAffected, downstream}, evidence{baseSnapshotId, targetSnapshotId, qualityReportId, diffId}, deadlineAt, finalMinutesAt, author, decidedBy, riskLevel, requiredApprovals, approvals}` | M2 |
| `EvidencePanel` | 这一步的凭据是什么 | `/evidence/{ref}/{kind, title, rows, truncated, newerVersion}` | M2 |

- `ProposalCard` 的数据来自提案列表或详情接口的响应（服务端来源），而不是协议消息：`displayState` 由服务端按当前查看者计算；`remainingSeconds` 不是数据，由前端按 `deadlineAt` 倒计时。前端只在三种时机重新获取——收到 `proposal.updated`、到达 `finalMinutesAt`、到达 `deadlineAt`——不自行判定状态。
- 通用展示约束（来自界面技能）：表格数字右对齐、等宽；列表默认 6 行加「另外 N 条」，完整列表回到管理台分页；证据面板覆盖 8 种情况。

## 渲染安全策略

- 助手文本经 Markdown 渲染：**禁用原始 HTML**；**不渲染图片**（不含远程与 data URI）；**链接默认渲染为不可导航的文本**并提供复制，只有主机在配置的白名单内才可点击（默认白名单为空）。
- 页面带内容安全策略，只允许同源的脚本、样式与连接。
- 协议消息只由服务端构建；组件属性里的字符串按文本渲染，不作为标记解释。

## 数字纪律

- **卡片数据**：服务端从工件取值写入，模型不能书写。
- **模型文本**：只允许以占位符引用数字，形如 `{{generate.class_count}}`；服务端按本轮工具产物解析占位符、生成 `sources`（占位符 → `{artifact, path, value}`）并校验整段文本后，才随 `message.completed` **整段**下发。解析失败、出现未绑定占位符、或出现占位符以外的数字，整段文本被拒绝并回退为固定说明。不逐字流式——否则文本里的数字无法带来源。整段到达后，前端可以逐字显示（纯呈现效果），不影响来源标注。
- **来源标注**：渲染端对助手文本中与 `sources` 里某个 `value` 完全一致的数字片段包一层带 `data-source="<工件哈希>:<指针路径>"` 的标记；卡片数值单元同样带 `data-source`。端到端测试据此断言与后端产物同值。

## 动作

### 上行动作（开启新一轮对话，需模型判断下一步）

| `action.event` | 上下文字段 | 默认策略下的级别 |
|----------------|-----------|------------------|
| `open_source` | `sourceId` | L0 |
| `run_generation` | `sourceIds, options` | L1 |
| `run_quality` | `snapshotId, thresholds` | L0 |
| `open_snapshot` | `snapshotId` | L0 |
| `propose_change` | `baseSnapshotId, targetSnapshotId, title` | 创建草稿为 L1；提交为 L2，触发审批 |
| `publish` | `proposalId` | L2/L3，触发审批 |
| `export` | `snapshotId, kind, format` | L2，触发审批 |
| `open_evidence` | `ref` | L0 |

上行动作只携带**标识符**，不携带文件路径。表中级别只是默认策略的取值，运行时以策略文件为准；目录本身不携带风险级别。

### 直达动作（不经模型，前端直接调用 REST；不注册给模型）

| 动作 | 目标端点 | 谁可点 |
|------|----------|--------|
| `approve` | `POST /proposals/{id}/approve` | 评审者且非作者 |
| `reject` | `POST /proposals/{id}/reject` | 同上 |
| `request_changes` | `POST /proposals/{id}/request-changes` | 同上；非模态修改 |
| `stop` | `POST /proposals/{id}/stop` | 作者 |

卡片实现根据当前密钥对应的身份决定按钮是否可用；不可用的原因以文字说明，而不是只置灰。

### 本地函数（在渲染端立即完成，不上行）

| 函数 | 用途 |
|------|------|
| `formatIri(iri)` | 缩略显示 IRI，并提供复制 |
| `truncateMiddle(text, max)` | 中段截断 |
| `copyText(text)` | 复制到剪贴板 |
| `formatTimestamp(iso)` | 本地化时间 |
| `formatBytes(n)` | 字节数可读化 |

## 卡片计划（模型 → 服务端的中间形态）

模型**不直接书写协议消息**。它输出受 schema 约束的卡片计划，服务端校验后编译为协议消息：

```json
{ "text": "识别出 {{generate.class_count}} 个类、{{generate.property_count}} 个属性，质量门{{quality.verdict}}。",
  "cards": [
    { "component": "ClassTable", "id": "classes-1", "data": { "snapshot": "tool:generate.snapshot_hash" } },
    { "component": "QualityReport", "id": "quality-1", "data": { "report": "tool:quality.report_id" } }
  ],
  "actions": [ { "component": "Button", "id": "propose-1", "label": "propose_change", "action": "propose_change" } ] }
```

规则：

- `text` 里的数字只能以占位符出现；`cards[].data` 的值只能是对工具产物的引用（`tool:<名称>.<字段>`）或枚举/分页参数。
- `component` 必须在目录内；引用的工具产物必须存在于本轮；占位符必须全部可解析。任一不满足则整张卡被拒并记录原因，回复降级为固定说明。
- `actions[].action` 必须在上行动作清单内；审批类动作出现在卡片计划里即视为违规，整轮输出被拒。
- 一轮的卡片数量有上限（默认 4，可配置）以防失控；种类、顺序与说明由模型按上下文自由组合。静态（代码构建）只是第一阶段与无模型时的兜底，不是上限。
- **敌意假模型**在测试中专门尝试：在文本与数据里直接塞数字、请求 `approve`、引用不存在的组件与工具产物、输出含原始 HTML 的文本——每一条都必须被拒。

## 目录契约的验证（不能恒真）

渲染库对「目录里有、渲染端没有实现」的组件只会登记一个 `unknown-type` 节点、保留声明的类型，并在**渲染时**经界面区域的错误通道上报一次——不写控制台、不抛异常；处理器的错误也只交给错误回调。因此「DOM 存在、样式变量有值、控制台无错误」三条断言在这种错误下全部通过。此外渲染库**不提供**组件类型标注。目录契约改用下面的方式验证：

- **先挂错误钩子再投递**：处理器工厂创建时即挂上处理器的 `errorHandler`；每个界面区域在渲染前挂上错误回调。出现 `UNKNOWN_COMPONENT_TYPE`、`INTEGRITY_ERROR` 等即失败。
- **应用自己输出类型标注**：宿主包装组件在渲染每个领域组件时输出 `data-a2ui-component="<组件名>"`；`unknown-type` 节点渲染为带 `data-a2ui-unknown="<声明的类型>"` 的占位，使「声明了却没渲染」在 DOM 上可见。
- **金标消息样本**：Python 侧导出 `catalog.json` 以及每类卡片、重连场景的协议消息样本；Node 侧用**应用自己的处理器工厂**跑这些样本。
- **零错误与全覆盖**：断言双通道零错误；每个目录组件在样本里至少被渲染过一次（查 `data-a2ui-component`）；样本里没有一个 `data-a2ui-unknown`。
- **版本显式**：单测处理器工厂的两个版本选项（`version` 与 `validationConfig.targetVersion`）均为 1.0。
- **静态一致性**：`tests/workbench/a2ui/test_catalog_consistency.py` 断言目录中每个组件与函数都有实现并被注册，`allowedParents`/`allowedChildren` 引用的组件都存在；前端做对称检查。
- 初始化时缺少实现即抛错，不降级为空白。

## 版本纪律

- 三个 `@a2ui/*` 包精确锁版：`@a2ui/react` 0.16.1、`@a2ui/web_core` 0.16.1、`@a2ui/markdown-it` 0.2.4。
- `MessageProcessor` 必须显式设置协议版本为 1.0（该选项默认不是 1.0）。
- 绑定写法为 `{"@path": …}`；不使用 `beginStreamingUpdate`、`surfaceUpdate`；不发送带 `theme` 的消息。
- 升级任何 `@a2ui/*` 包是单独的变更：须附变更日志摘要，并重放至少三条真实对话。
