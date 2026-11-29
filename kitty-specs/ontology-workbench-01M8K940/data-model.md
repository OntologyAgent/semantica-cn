# Data Model: 本体建模工作台

**Mission**: ontology-workbench-01M8K940 | **Date**: 2026-11-29（同日按两轮对抗性挑战返工） | **Spec**: [spec.md](./spec.md) §Key Entities | **Plan**: [plan.md](./plan.md) §Engineering Alignment

## 关系总览

```mermaid
erDiagram
  PROJECT ||--o{ SOURCE : has
  PROJECT ||--o{ TERM_MAP : has
  PROJECT ||--o{ SNAPSHOT : has
  PROJECT ||--o{ PROPOSAL : has
  PROJECT ||--o{ RUN : has
  PROJECT ||--o{ CONVERSATION : has
  PROJECT ||--o{ EVENT_LOG : has
  SNAPSHOT ||--o{ QUALITY_REPORT : evaluated_by
  SNAPSHOT ||--o| IMPORT_CENSUS : accounted_by
  SNAPSHOT ||--o{ DIFF : base_or_target
  PROPOSAL }o--|| SNAPSHOT : base
  PROPOSAL }o--|| SNAPSHOT : target
  PROPOSAL ||--o{ DECISION : has
  PROPOSAL ||--o| PUBLISHED_VERSION : produces
  RUN ||--o{ RUN_STEP : has
  RUN ||--o{ TOOL_CALL : has
  CONVERSATION ||--o{ MESSAGE : has
  MESSAGE }o--o| RUN : triggers
```

存储分工：**SQLite** 存下面全部实体行的元数据与状态；**内容寻址工件库**存大体量、不可变的内容（本体的规范形态、导入原件、导出文件、报告全文）。行里只放工件的哈希引用。

四个设计约定（对应计划的 I-2、I-6、I-10、I-14）：

1. **会变的是指针，不是快照。** 项目只有「当前草稿」与「当前已发布版本」两个指针；提案的依据是否变化，看这两个指针是否仍指向提案绑定的快照。
2. **审计靠约束与哈希链，不靠约定。** 首个迁移就带上拒绝改写的触发器；只有已认证身份的操作进审计链。
3. **显示态不持久化，且只在服务端推导。** 项目生命周期、审批卡的「数据已变化/最后两分钟/他人已处理」、步骤的「等待批准」都由服务端的单一函数按当前查看者算出并下发。
4. **历史与事件以水位衔接。** 每条消息记录它覆盖到的事件编号，重连时以它为续传起点。

## Entity 1: Project（项目）

| 字段 | 类型 | 约束 |
|------|------|------|
| id | ULID | 主键 |
| name | str | 非空 |
| description | str \| None | |
| base_uri | str | 以 `http://` 或 `https://` 开头、以 `/` 结尾、不含 `#` 的绝对 IRI |
| version_label | str | 默认 `"1.0"`；只作展示与交付版本号，**不传给内核引擎的版本参数** |
| default_min_occurrences | int | ≥ 1 |
| default_thresholds | json | 质量门阈值；键限定为 `min_coverage`、`max_errors`、`max_warnings` 加自有断言开关 |
| pipeline_stage | int | 0–9，表示方法论进度 |
| draft_head_snapshot_id | ULID \| None | 指针：当前草稿 |
| published_head_version_id | ULID \| None | 指针：当前已发布版本（首次发布前为空） |
| archived | bool | 默认 false |
| created_by | ULID | 外键 → Identity |
| created_at / updated_at | datetime(UTC) | |

**派生、不存储**：`lifecycle`（见 Entity 7 的推导规则）；当前已发布快照经 `published_head_version_id → PublishedVersion.snapshot_id` 得到。

**不变量**：
- `pipeline_stage` 与 `lifecycle` 互不约束（规格 FR-004）。
- 两个指针只能在各自的写事务内变更：`draft_head` 由「保存草稿/生成」改写；`published_head` 只由发布改写。
- 归档不删除任何快照、事件与审计记录。

## Entity 2: Source（来源）

| 字段 | 类型 | 约束 |
|------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| kind | enum | `dataset` \| `entities_relationships` \| `text` \| `ontology` \| `graph` \| `blank` |
| allowed_root | enum | `repo`（仓库根，只读引用）\| `uploads`（`<工作区根>/sources/`） |
| location | str | 相对允许根的路径；不得含 `..` 段，不得为绝对路径 |
| declared_format | str \| None | 用户声明 |
| detected_format | str \| None | 探测结果 |
| status | enum | `available` \| `missing` \| `invalid` |
| content_hash | str \| None | 最近一次探测到的文件内容 SHA-256 |
| probe | json \| None | 记录数、编码、字节数、预览（已脱敏、有行数上限） |
| created_at | datetime(UTC) | |

**不变量**：
- 路径在**每次打开时**重新校验：解析真实路径后必须位于允许根之下；必须是常规文件；不得超过大小上限。工作区根的其余部分（数据库、工件、审计）不可被引用。
- 上传件写入 `uploads` 根时由服务端生成不重复的文件名（ULID + 经清洗的扩展名），并限制大小；不采用客户端提供的文件名作为落盘名。
- `kind` 与 `detected_format` 的允许后缀表由配置给出；不符则 `status = invalid` 并写明原因。
- 来源只被引用，不被搬迁或改写。
- `status = missing` 时允许项目存在，但任何以它为输入的运行在启动前被拒绝。
- 运行时若 `content_hash` 与上次不同，运行记录两者并在界面提示「来源已变化」。

## Entity 3: TermMap（术语映射）

| 字段 | 类型 | 约束 |
|------|------|------|
| project_id | ULID | 联合主键 |
| kind | enum | `class` \| `relation` \| `field` |
| source_name | str | 联合主键；来源中的原文 |
| identifier | str | ASCII 安全标识，`[A-Za-z_][A-Za-z0-9_]*` |
| label | str | 默认等于 `source_name` |
| origin | enum | `human`（人工权威）\| `auto`（确定性占位或自动消歧） |
| updated_at | datetime(UTC) | |

**不变量**：
- 同一项目内 `identifier` 在同一 `kind` 下唯一；`relation` 与 `field` 之间也不得重名。
- `origin = human` 的条目不会被自动流程覆盖。
- `identifier` 形如 `Term_<8 位十六进制>` 的条目在质量报告中产生「待命名」告警。导出时以绝对 IRI 传递，内核导出器对下划线命名的改写不影响结果（由导出往返测试保证）。
- 快照记录它生成时所依据的术语映射版本哈希。

## Entity 4: Snapshot（快照）

| 字段 | 类型 | 约束 |
|------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| content_hash | str | 规范形态的 SHA-256，64 位十六进制 |
| parent_snapshot_id | ULID \| None | 外键 → Snapshot |
| created_by_run_id | ULID \| None | 外键 → Run |
| origin | enum | `generated` \| `imported` \| `edited` |
| kernel_version | str | 内核版本 |
| adapter_version | str | 适配层版本 |
| params | json | 生成或编辑参数，**不参与哈希** |
| source_fingerprints | json | `[{source_id, content_hash}]`，非空（空白项目除外） |
| term_map_hash | str | 术语映射的版本哈希 |
| source_artifact_hash | str \| None | 导入时的原件工件哈希 |
| created_at | datetime(UTC) | |

本体内容本身存在工件库，键为 `content_hash`。

**不变量**：
- 不可变；同一项目同一 `content_hash` 只有一行（重复保存返回既有行）。
- 哈希输入是规范形态（见 `contracts/kernel-adapter.md`），在序列化为规范 JSON（键排序、无空白、UTF-8）之后计算。
- 工件写入经临时文件加原子改名；按哈希命中已有工件时重算校验，不一致即视为损坏并报错，不静默复用。

## Entity 5: ImportCensus（导入对账，仅导入的快照）

| 字段 | 类型 | 约束 |
|------|------|------|
| snapshot_id | ULID | 主键、外键 |
| source_triples | int | 源文件解析出的三元组总数（去重空白节点标识后） |
| modeled_triples | int | 进入规范形态的三元组数 |
| unmodeled | json | `[{category, count}]`；`category` 取自封闭清单 |
| created_at | datetime(UTC) | |

**封闭类别清单**：`restriction`（空白节点表达式）、`external_reference`（引用了未在文件内声明的类或数据类型）、`annotation_other`（标签与注释之外的注解）、`axiom_other`（本地声明上的其他公理与声明）、`individual`（个体）。每个三元组按有序、命中即止的判定树恰好落入一类，规则见 `contracts/kernel-adapter.md` §导入对账的判定树；落不进判定树即判导入失败（清单里没有「其他」）。

**不变量**：`modeled_triples` 定义为由规范形态反推得到的三元组集合的大小；`modeled_triples + Σ unmodeled.count == source_triples`；对账不成立时导入判失败，而不是把差额写成「可解释」。

## Entity 6: QualityReport（质量报告）

| 字段 | 类型 | 约束 |
|------|------|------|
| id | ULID | 主键 |
| snapshot_id | ULID | 外键 |
| thresholds | json | 本次使用的全部阈值与开关 |
| passed | bool | 仅当全部「错误」级断言通过且内核质量门通过时为真 |
| checks | json | 列表：`{code, severity: error\|warning, message, count, details}` |
| kernel_report | json | 内核质量门的 `to_dict()` 原样保存（其中 `validator_valid` 字段不展示） |
| created_by_run_id | ULID | 外键 |
| created_at | datetime(UTC) | |

**不变量**：报告绑定快照；空本体（类数为 0）必然 `passed = false`；编辑产生的草稿与生成产生的草稿走同一份断言。

## Entity 7: Diff（差异）与 Entity 8: Proposal（提案）

| Diff 字段 | 类型 | 约束 |
|-----------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| base_snapshot_id | ULID \| None | 外键；为空表示首次发布（基线是空本体） |
| target_snapshot_id | ULID | 外键 |
| summary / detail | json | 计数与逐条变更 |
| created_at | datetime(UTC) | |

| Proposal 字段 | 类型 | 约束 |
|--------------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| title | str | 非空 |
| base_snapshot_id | ULID \| None | 外键；变更所依据的版本（通常为当前已发布版本对应的快照）；首次发布时为空 |
| target_snapshot_id | ULID | 外键；变更后的版本 |
| diff_id | ULID | 外键 → Diff |
| quality_report_id | ULID | 外键 → QualityReport（针对 target） |
| risk_level | enum | `L2` \| `L3`，取自策略文件 |
| required_approvals | int | 由风险级别决定（L2 为 1，L3 为 2） |
| impact | json | 后端计算：变更的类数与属性数、受影响实例数、下游引用 |
| state | enum | 持久化状态：`draft` \| `proposed` \| `approved` \| `rejected` \| `revised` \| `stopped` \| `published` \| `timed_out` |
| author_id | ULID | 外键 → Identity |
| submitted_at | datetime(UTC) \| None | |
| deadline_at | datetime(UTC) \| None | `submitted_at + 超时`（默认 15 分钟）；只约束 `proposed` 阶段的批准 |
| final_minutes_at | datetime(UTC) \| None | `deadline_at − 2 分钟`；前端只在此刻与 `deadline_at` 重新获取卡面状态 |
| decided_by | ULID \| None | 做出终局决定的身份 |
| decided_at | datetime(UTC) \| None | |
| decision_note | str \| None | |
| published_version_id | ULID \| None | 外键 → PublishedVersion |
| created_at / updated_at | datetime(UTC) | |

**依据是否变化（推导，不存储；只对 `proposed` 与 `approved` 求值）**：

| 判定 | 规则 | 失效范围 |
|------|------|----------|
| 目标已不是当前草稿 | `project.draft_head_snapshot_id != target_snapshot_id` | `proposed`、`approved` 均视为「数据已变化」 |
| 基线已不是当前已发布版本 | 已有已发布版本时，其对应快照 `!= base_snapshot_id`；或首次发布的提案在发布前项目已经有了已发布版本 | `approved` 的发布被拒绝，回到「数据已变化」 |

**持久化迁移**（守卫全部在写事务内求值）：

| 迁移 | 守卫 |
|------|------|
| `draft → proposed` | 角色为建模者且为作者；差异非空；目标快照质量门通过；当前草稿仍是目标快照；项目已有已发布版本时必须提供基线 |
| `proposed → approved` | 来自**互不相同**、且都不是作者的评审者的批准决定数达到 `required_approvals`；未超时；当前草稿仍是目标快照 |
| `proposed → rejected` | 角色为评审者且非作者；未超时 |
| `proposed → revised` | 角色为评审者且非作者；附修改说明 |
| `proposed → timed_out` | `now > deadline_at`（读写时惰性求值，后台任务兜底落盘） |
| `proposed → stopped` | 作者 |
| `approved → published` | 角色为发布者；两个指针未变（首次发布：项目仍无已发布版本）；质量报告仍针对目标快照且通过 |
| `revised → draft`、`rejected → draft`、`stopped → draft` | 任何时候 |

**卡面九态的推导**（服务端 `domain/display_state.py` 的单一函数；输入为提案、项目指针、当前时间、当前查看者；**按下面的顺序取首个命中**，任何组合都有定义）：

| 序 | 命中条件 | 卡面状态 |
|----|----------|----------|
| 1 | `state ∈ {proposed, approved}` 且任一指针已变 | 数据已变化 |
| 2 | `state = revised` | 已修改 |
| 3 | `state = timed_out` | 超时停止 |
| 4 | `state = stopped` | 用户停止 |
| 5 | `state = rejected` 且当前查看者是决定者 | 已拒绝 |
| 6 | `state ∈ {approved, published}` 且当前查看者是批准者之一 | 已批准（`published` 另附「已发布」） |
| 7 | `state ∈ {rejected, revised, approved, published}` 且当前查看者不是任何决定者 | 他人已处理 |
| 8 | `state = proposed` 且当前时间 ≥ `final_minutes_at` | 最后两分钟 |
| 9 | `state = proposed` | 等待 |

**项目生命周期的推导**：存在 `proposed` 的提案 → `review`；否则存在 `approved` 且依据未变的提案 → `approved`；否则 `published_head_version_id` 非空 → `published`；否则 `draft`。

## Entity 9: Decision（审批决定，只增不改）

| 字段 | 类型 | 约束 |
|------|------|------|
| id | ULID | 主键 |
| proposal_id | ULID | 外键 |
| actor_id | ULID | 外键 → Identity |
| action | enum | `approve` \| `reject` \| `request_changes` \| `stop` |
| note | str \| None | |
| evidence_base_snapshot_id | ULID \| None | 决定时的基线快照 |
| evidence_target_snapshot_id | ULID | 决定时的目标快照 |
| assurance | enum | 保证级别标记：`local`（本地模式） |
| policy_hash | str | 决定时风险策略文件的哈希 |
| created_at | datetime(UTC) | |

## Entity 10: PublishedVersion（已发布版本，不可变）

| 字段 | 类型 | 约束 |
|------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| version_label | str | 项目内唯一 |
| proposal_id | ULID | 外键 |
| snapshot_id | ULID | 外键；被发布的本体（即提案的目标快照） |
| published_by | ULID | 外键 → Identity |
| manifest_ref | str | 交付清单工件的哈希 |
| audit_chain_head | str | 发布时审计链的链头 |
| created_at | datetime(UTC) | |

**发布语义**：`project.published_head_version_id` 指向本行，即以 `snapshot_id` **整体替换**当前已发布版本；不把差异叠加到旧版本上。

## Entity 11: Run（运行）、Entity 12: RunStep（步骤）与 ToolCall（工具调用）

| Run 字段 | 类型 | 约束 |
|----------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| kind | enum | `generate` \| `import` \| `grow` \| `quality` \| `shacl_validate` \| `competency_check` \| `dual_model` \| `chat_turn` |
| trigger | enum | `ui` \| `api` \| `chat` |
| status | enum | `queued` \| `running` \| `completed` \| `partial` \| `failed` \| `stopped`——**没有「等待批准」** |
| current_step | int \| None | |
| params | json | 已脱敏的参数 |
| policy_hash | str | 本次执行所依据的风险策略文件哈希 |
| source_fingerprints | json | 本次运行读取的来源及其内容指纹 |
| conversation_id | ULID \| None | 由对话触发时非空 |
| error | json \| None | `{code, message, retryable}` |
| started_at / finished_at | datetime(UTC) \| None | |

| RunStep 字段 | 类型 | 约束 |
|-------------|------|------|
| id | ULID | 主键 |
| run_id | ULID | 外键 |
| seq | int | 运行内从 1 递增 |
| step | str | 9 步流水线的步骤名或工具步骤名 |
| status | enum | `not_started` \| `running` \| `completed` \| `partial` \| `failed` \| `skipped` \| `stopped` |
| conclusion | str \| None | 一行结论，不含符号前缀 |
| evidence_ref | str \| None | 工件哈希或记录引用 |
| proposal_id | ULID \| None | 该步骤创建的提案（如有） |
| started_at / finished_at | datetime(UTC) \| None | |

| ToolCall 字段 | 类型 | 约束 |
|--------------|------|------|
| id | ULID | 主键 |
| run_id | ULID | 外键 |
| step_seq | int | 外键 → RunStep |
| tool_name | str | 工具注册表中的名称 |
| risk_level | enum | `L0`–`L3`，执行时从策略文件解析 |
| policy_hash | str | |
| args | json | 已脱敏；只含标识符，不含路径 |
| result_ref | str \| None | 工件哈希 |
| status | enum | `completed` \| `failed` \| `denied` |
| duration_ms | int | |
| created_at | datetime(UTC) | |

**不变量**：
- 进程启动时把所有非终态运行标记为 `failed`（`error.code = "interrupted"`），覆盖强制终止后的残留。
- 步骤行 8 态中的「等待批准」是显示态：步骤关联着处于 `proposed` 的提案时显示为等待批准。
- L2/L3 动作不挂起运行：对应的工具调用以 `denied` 结束并记录创建的 `proposal_id`；发布恒为独立动作。
- 步骤的「部分完成」必须附带说明被跳过或失败的数量。
- 同一会话同时至多一个运行（数据库唯一约束）；失败的轮次也写一条助手消息，使事件水位前进。

## Entity 13: Conversation（会话）、Entity 14: Message（消息）、Entity 15: EventLog（事件日志）

| Conversation 字段 | 类型 | 约束 |
|-------------------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| title | str | 默认取首条用户消息的前 20 字 |
| created_by | ULID | 外键 |
| created_at | datetime(UTC) | |

| Message 字段 | 类型 | 约束 |
|---------------|------|------|
| id | ULID | 主键 |
| conversation_id | ULID | 外键 |
| seq | int | 会话内递增，**只用于排序，不作续传游标** |
| role | enum | `user` \| `assistant` |
| content | str | Markdown 文本；渲染时禁用原始 HTML、图片与可导航链接 |
| sources | json \| None | 助手消息：`{占位符: {artifact, path, value}}` |
| run_id | ULID \| None | 由本轮触发的运行 |
| a2ui_messages | json | 本轮下发的协议消息原样保存（重建界面的依据） |
| through_event_seq | int | 本条消息所覆盖到的事件编号；与 `a2ui_messages` 同一写事务 |
| created_at | datetime(UTC) | |

| EventLog 字段 | 类型 | 约束 |
|----------------|------|------|
| seq | INTEGER | 主键；**项目内**单调递增，来自每项目的持久计数器 |
| project_id | ULID | |
| conversation_id | ULID \| None | 会话流事件非空；项目流事件为空 |
| event_type | str | 见 `contracts/sse-events.md` |
| payload | json | 只含服务端事实，不含按查看者裁剪的数据 |
| created_at | datetime(UTC) | |

另有 `event_counters(project_id PRIMARY KEY, last_seq)` 表：分配编号只在其中递增，**清理旧事件不触碰它**。

**不变量**：
- 事件先落库再下发；SSE 的 `id` 就是 `seq`；编号永不回退。
- 保留窗口有界（默认每项目 5000 条或 7 天），是项目级的；缺口判据按流计算——会话流取该会话在窗口内的最早事件编号，项目流不做重放。客户端水位小于该起点减一时，服务端先发 `resync.required`；客户端以消息表与提案表为事实重建界面，并以 `max(新消息的水位, 起点编号 − 1)` 续接。
- 客户端重放历史后以 `through_event_seq` 的最大值作为续传起点，丢弃编号不大于它的全部事件——同一批协议消息既在历史里、又可能落在保留窗口内，不丢弃就会重复投喂。
- 提案与指针变化写入项目流（`conversation_id` 为空），各客户端据此重新获取按查看者计算的卡面状态。

## Entity 16: ExportBundle（交付包）、Entity 17: AuditEvent（审计事件）、Entity 18: Identity（身份）

| ExportBundle 字段 | 类型 | 约束 |
|-------------------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| snapshot_id | ULID | 外键 |
| kind | enum | `owl` \| `shacl` \| `docs` \| `bundle` |
| format | str | 如 `turtle`、`json-ld` |
| files | json | `[{path, sha256, bytes}]` |
| manifest_ref | str | 清单工件哈希：来源快照与来源指纹、质量报告、审批记录、审计链头、工具版本 |
| created_by_run_id | ULID | 外键 |
| created_at | datetime(UTC) | |

| AuditEvent 字段 | 类型 | 约束 |
|------------------|------|------|
| seq | INTEGER | 单调递增主键 |
| project_id | ULID \| None | |
| actor_id | ULID | 外键 → Identity；**只有已认证身份的操作能产生审计行**（系统事件如策略加载用系统身份） |
| assurance | enum \| None | 决定类事件的保证级别标记 |
| action | str | 如 `proposal.approve`、`policy.loaded`、`policy.changed_on_disk` |
| object_type / object_id | str / str | |
| outcome | enum | `allowed` \| `denied` \| `error` |
| detail | json | 原因、前后状态；不含密钥明文 |
| evidence_hash | str \| None | |
| policy_hash | str \| None | |
| prev_hash | str | 上一条的 `entry_hash`；链首为空串 |
| entry_hash | str | 本条全部前序字段的规范 JSON 的 SHA-256 |
| created_at | datetime(UTC) | |

| Identity 字段 | 类型 | 约束 |
|---------------|------|------|
| id | ULID | 主键 |
| display_name | str | |
| api_key_hash | str | 加盐哈希；**每个身份都必须有**，本地预置身份也不例外 |
| roles | json | 非空子集：`modeler` \| `reviewer` \| `publisher` \| `admin`（预置身份不含 admin；可经工作区的身份配置文件增设） |
| is_preset | bool | 是否为本地模式预置身份 |

**不变量**：
- AuditEvent 只增不改不删：仓储层不提供更新与删除方法，**且**数据库触发器拒绝 `UPDATE` 与 `DELETE`；哈希链使绕过触发器的改动可被校验发现。
- 未通过鉴权的请求（无效密钥、主机或来源不被允许）**不产生审计行**，只进有界的运行日志（带限流）；否则任意网页都能向一张只增不删的表刷写。
- 已认证身份被拒绝或失败的操作，在业务事务回滚之后以**独立事务**写入审计，因此不会随回滚丢失。
- 风险策略是人工编辑的文件，没有修改它的接口。服务启动时把它的哈希写入审计（`policy.loaded`）；运行期间检测到文件变化时写入 `policy.changed_on_disk`（含前后哈希）并重新加载。
- 身份只由请求出示的密钥确定；密钥明文只在首次生成时打印一次，不落库、不写日志、不进地址。
- 本地模式预置建模者、评审者、发布者三个身份；职责分离（批准人 ≠ 作者）照常生效，单人需换用另一把密钥才能走完审批。需要两名互不相同评审者的最高级动作在评审身份不足时被拒绝。

## 事务边界（原子性）

| 操作 | 事务外（可重入） | 事务内（显式「立即」事务，守卫在事务内复核） |
|------|------------------|------------------------------------------------|
| 保存快照 | 写工件：临时文件 → 计算哈希 → 原子改名；命中时重算校验 | 插入 Snapshot 行（唯一约束去重）；更新 `draft_head`；审计 |
| 提交/批准/拒绝 | — | 复核指针、角色、截止时间、批准人互异；写 Decision；更新 Proposal；写事件；审计 |
| 发布 | 先写全部交付工件并逐一校验 | 单次提交：写 PublishedVersion、更新 `published_head` 与 Proposal、写事件、更新运行终态、审计 |
| 运行结束 | 运行期间的中间步骤各自短事务提交 | 更新 Run/RunStep 终态；审计 |
| 一轮对话的消息 | — | 写 Message（含 `a2ui_messages` 与 `through_event_seq`）；事件日志的写入与消息行在同一事务 |
| 被拒或失败的操作 | 业务事务已回滚 | **独立事务**写审计（仅限已认证身份） |

SQLite 默认在第一条写语句时才隐式开启事务，纯读取不进事务。因此凡带守卫的写入都必须显式以「立即」模式开启事务，把校验与写入放进同一个事务，避免「先查后写」的竞态。

## 值对象：规范形态（CanonicalOntology）

快照哈希的输入。它是对内核字典形态的规范化版本（见 `contracts/kernel-adapter.md` 的完整 schema），要点：

- 顶层：`name`、`version`、`base_uri`、`classes[]`、`properties[]`、`imports[]`。
- 类：`name`、`identifier`、`label`（为空时取 `name`）、`comment`（缺失时取空串）、`parent`、`properties[]`（排序；派生字段，恒等于定义域包含该类的属性集合）。
- 属性：`name`、`type`（`object` \| `data`）、`label`、`comment`、`domain[]`（排序）、`range`（对象属性为排序列表，数据属性为标量）、`source_names[]`（映射到它的原文，排序）。
- **被剔除、不参与哈希的字段**：一切时间戳、内核的 `validation` 块、仅用于诊断的计数（`generated_at`、`inferred_count`、`occurrence_count`）。`entity_count` 随来源规模变化而与本体结构无关，默认不参与哈希，另存于快照的旁路信息。`source_names` 是溯源信息、不出现在文件里，也不参与哈希，由 `term_map_hash` 覆盖。
- **标识符来源分两种**：生成与编辑的草稿由适配层以 `base_uri` + 本地名铸造；导入的本体保留原有标识符。
