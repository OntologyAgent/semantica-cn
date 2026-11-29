# Data Model: 本体建模工作台

**Mission**: ontology-workbench-01M8K940 | **Date**: 2026-11-29（同日经三轮对抗性挑战与按 `ai-admin-ui` 任务台模型的人在环上返工） | **Spec**: [spec.md](./spec.md) §Key Entities | **Plan**: [plan.md](./plan.md) §Engineering Alignment

## 关系总览

```mermaid
erDiagram
  PROJECT ||--o{ SOURCE : has
  PROJECT ||--o{ TERM_MAP : has
  PROJECT ||--o{ SNAPSHOT : has
  PROJECT ||--o{ PROPOSAL : has
  PROJECT ||--o{ RUN : has
  PROJECT ||--o{ THREAD : has
  PROJECT ||--o{ DELEGATION_GRANT : has
  PROJECT ||--o{ JUDGMENT : records
  RUN ||--|| THREAD : has
  RUN ||--|| PLAN : follows
  RUN ||--o{ USAGE : records
  PROJECT ||--o{ EVENT_LOG : has
  SNAPSHOT ||--o{ QUALITY_REPORT : evaluated_by
  SNAPSHOT ||--o| IMPORT_CENSUS : accounted_by
  SNAPSHOT ||--o{ DIFF : base_or_target
  PROPOSAL }o--|| SNAPSHOT : base
  PROPOSAL }o--|| SNAPSHOT : target
  PROPOSAL ||--o{ DECISION : has
  PROPOSAL ||--o| PUBLISHED_VERSION : produces
  PROPOSAL }o--o| RUN : suspends
  PROPOSAL ||--o| EXECUTION_GRANT : authorized_by
  PROPOSAL ||--o{ EVIDENCE_VERSION : has
  RUN ||--o{ RUN_STEP : has
  RUN ||--o{ TOOL_CALL : has
  THREAD ||--o{ MESSAGE : has
  MESSAGE }o--o| RUN : triggers
```

存储分工：**SQLite** 存下面全部实体行的元数据与状态；**内容寻址工件库**存大体量、不可变的内容（本体的规范形态、导入原件、导出文件、报告全文）。行里只放工件的哈希引用。

五个设计约定（对应计划的 I-2、I-6、I-10、I-14、I-11）：

1. **会变的是指针，不是快照。** 项目只有「当前草稿」与「当前已发布版本」两个指针；提案的依据是否变化，看这两个指针是否仍指向提案绑定的快照。
2. **审计靠约束与哈希链，不靠约定。** 首个迁移就带上拒绝改写的触发器；只有已认证身份的操作进审计链。
3. **显示态不持久化，且只在服务端推导。** 项目生命周期、审批卡的「数据已变化/最后两分钟/他人已处理」、步骤的「等待批准」都由服务端的单一函数按当前查看者算出并下发。
4. **历史与事件以水位衔接。** 每条消息记录它覆盖到的事件编号，重连时以它为续传起点。
5. **暂停是一种状态，不是一个结束。** 运行在需要人拍板的步骤之前停下，计划与游标都持久化；批准后以批准者身份执行该步骤一次并继续。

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
| suggested_by | enum | `rule`（确定性规则）\| `decision_model`（决策模型的建议）\| `human`（人工确认或修改）；人工条目为权威 |
| confidence | float \| None | 决策模型建议的概率 |
| judgment_id | ULID \| None | 外键 → Judgment |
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
| kind | enum | `change_set`（变更集：本体差异，如发布）\| `action`（单个不可逆或对外的动作）\| `plan`（L3 的整体计划） |
| action | json \| None | `kind = action` 时非空：`{tool, args}`（工具注册表中的名称与只含标识符的参数）；与 `run_id`、`step_seq` 一起定位被批准的那个动作 |
| run_id | ULID \| None | 外键 → Run；由任务的 L2/L3 步骤产生时有值 |
| step_seq | int \| None | 暂停在运行的哪一步之前 |
| evidence_version | int | 依据版本，从 1 起；重新计划或采用新依据时递增 |
| required_role | enum | 执行该动作所需的角色（如 `publisher`）；批准者必须持有它 |
| what | str | 「要做什么」的说明文字（模板或模型写）；数量不写在文字里 |
| impact | json | 「影响什么」的结构化数据：数量、是否可撤回、下游 |
| basis | json | 「凭什么」：来自哪一步、排除了什么、依据工件的引用；计划类提案另含 `plan_fingerprint`（批准绑定它） |
| base_snapshot_id | ULID \| None | 外键；变更所依据的版本（通常为当前已发布版本对应的快照）；首次发布时为空 |
| target_snapshot_id | ULID | 外键；变更后的版本 |
| diff_id | ULID | 外键 → Diff |
| quality_report_id | ULID | 外键 → QualityReport（针对 target） |
| risk_level | enum | `L2` \| `L3`，取自策略文件 |
| required_approvals | int | 由风险级别决定（L2 为 1，L3 为 2） |
| state | enum | 持久化状态：`draft` \| `proposed` \| `approved` \| `rejected` \| `revised` \| `stopped` \| `executed` \| `timed_out`。`executed` 表示已被执行一次（变更集类即已发布） |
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

**持久化迁移**（守卫全部在写事务内求值）

| 迁移 | 守卫 |
|------|------|
| `draft → proposed` | 角色为建模者且为作者（任务内的步骤以发起者为作者）；差异或动作非空；目标快照质量门通过；当前草稿仍是目标快照；项目已有已发布版本时变更集必须提供基线 |
| `proposed → approved` | 来自互不相同、且都不是作者的评审者的批准决定数达到 `required_approvals`，且**每一名**批准者都持有 `required_role`（与 `contracts/rest-api.md` 一致）；未超时；当前草稿仍是目标快照（或已采用新依据版本） |
| `proposed → rejected` | 角色为评审者且非作者；未超时；运行停止且不可继续 |
| `proposed → revised` | 「改一下」：附参数修改；所属运行进入重新计划 |
| `revised → proposed` | 重新计划完成：依据版本递增，写明改了什么 |
| `proposed → timed_out` | `now > deadline_at`（读写时惰性求值，后台任务兜底落盘） |
| `proposed → stopped` | 用户停止运行 |
| `timed_out → proposed`、`stopped → proposed` | 「从这里继续」：重新校验依据（指针未变、质量报告仍有效），给出新的停止时刻 |
| `approved → proposed`（采用新依据版本） | 等待或已批准期间依据有了新版本且用户采用：目标更新、依据版本递增、此前的批准作废（旧决定保留为记录并标记为已被取代） |
| `approved → stopped` | 执行前用户停止所属运行；授权作废 |
| `approved → executed` | 凭一次性执行授权执行一次（达到所需人数的批准在同一事务里产生，绑定提案、依据版本与执行身份）；两个指针仍指向依据快照；执行身份仍持有 `required_role`；同一提案只执行一次（唯一约束） |
| `revised → draft`、`rejected → draft` | 任何时候 |

**数据已变化**：等待期间若项目指针不再指向依据快照，运行引擎重算当前草稿相对当前已发布版本的差异与质量报告，作为新的依据版本（`evidence_version + 1`）附在提案上并保留旧版本。用户「查看变化」后可以「采用新版本」——提案的目标更新为新草稿、基线同步为当前已发布版本、回到等待并作废此前的批准——或维持原状（批准不可用并写明原因）。批准绑定具体的依据版本。


**卡面九态的推导**（服务端 `domain/display_state.py` 的单一函数；输入为提案、项目指针、当前时间、当前查看者；**按下面的顺序取首个命中**，任何组合都有定义）：

| 序 | 命中条件 | 卡面状态 |
|----|----------|----------|
| 1 | `state ∈ {proposed, approved}` 且任一指针已变且用户尚未采用新依据版本 | 数据已变化 |
| 2 | `state = revised` | 已修改 |
| 3 | `state = timed_out` | 超时停止 |
| 4 | `state = stopped` | 用户停止 |
| 5 | `state = rejected` 且当前查看者是决定者 | 已拒绝 |
| 6 | `state ∈ {approved, executed}` 且当前查看者是批准者之一 | 已批准（`executed` 另附「已发布」） |
| 7 | `state ∈ {rejected, revised, approved, executed}` 且当前查看者不是任何决定者 | 他人已处理 |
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
| params | json \| None | `action = request_changes` 时非空：改过的参数（只含标识符与枚举/数值）；重新计划据此重算，不改写原决定 |
| evidence_base_snapshot_id | ULID \| None | 决定时的基线快照 |
| evidence_target_snapshot_id | ULID | 决定时的目标快照 |
| evidence_version | int | 决定所针对的依据版本 |
| superseded | bool | 采用新依据版本后，旧决定被标记为已被取代（只作记录，不再计数） |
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

## Entity 11: Plan（计划）、Entity 12: Run（运行）与 RunStep（步骤）、ToolCall（工具调用）

| Plan 字段 | 类型 | 约束 |
|-----------|------|------|
| id | ULID | 主键 |
| run_id | ULID | 外键 → Run |
| goal | str | 一句话目标 |
| steps | json | `[{seq, title, tool, action_class, risk_level, requires_approval, reentrant, effect_probe, safe_point}]`，按序；不可重入的步骤必须声明 `effect_probe`（如何探测其效果是否已发生），否则不得进入计划。页内「交给 AI…」发起的计划以**第 0 步**携带选中对象：`{seq: 0, title: "选中的对象", tool: null, risk_level: "L0", evidence: [{type, identifier, snapshot_id}]}`，它不是可执行步骤，只作为后续步骤的凭据并纳入依据校验 |
| tools | json | 计划用到的工具清单（标出需要批准的） |
| impact | json | 影响范围：对象数 |
| estimates | json | 预计耗时与费用；`is_estimate` 恒为真 |
| source | enum | `model`（模型拟定）\| `template`（任务模板）\| `scripted`（脚本化助手） |
| approved_by | ULID \| None | L3 计划批准所对应的提案 |
| fingerprint | str | 计划指纹：`steps`（含参数）的规范 JSON 的 SHA-256；计划类提案的批准绑定它，步骤或参数一变批准即失效 |
| created_at | datetime(UTC) | |

| Run 字段 | 类型 | 约束 |
|----------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| kind | enum | `generate` \| `import` \| `grow` \| `quality` \| `shacl_validate` \| `competency_check` \| `dual_model` \| `chat_turn` \| `page_task`（页内 AI 发起的任务）\| `export`（超过配置阈值的大导出，在后台执行） |
| trigger | enum | `console`（任务台）\| `inpage`（页内 AI）\| `page`（项目页面的按钮）\| `api` |
| status | enum | `queued` \| `planning` \| `running` \| `waiting_approval` \| `replanning` \| `paused` \| `stopped` \| `failed` \| `completed` \| `partial` \| `handed_off` |
| plan_id | ULID \| None | 外键 → Plan |
| cursor | int | 下一个要执行的步骤序号；序号小于它的步骤都已完成 |
| suspended_step | int \| None | 暂停在哪一步之前 |
| proposal_id | ULID \| None | 正在等待的提案 |
| pause_reason | enum \| None | `awaiting_approval` \| `budget_exhausted` \| `budget_unknown` \| `no_progress` |
| stop_reason | enum \| None | `rejected` \| `approval_timeout` \| `by_user` \| `canceled` |
| title | str | 运行标题（任务台、队列与运行头显示；计划预览之前就有，不依赖计划） |
| created_at | datetime(UTC) | 受理时刻；运行尚未开始时队列显示的就是它 |
| initiated_by | ULID | 外键 → Identity（发起者） |
| policy_hash | str | 本次执行所依据的风险策略文件哈希 |
| source_fingerprints | json | 本次运行读取的来源及其内容指纹 |
| thread_id | ULID \| None | 外键 → Thread |
| summary | json \| None | 结束小结：做了多少、跳过多少、耗时、费用、影响的对象、建议的后续 |
| error | json \| None | `{code, message, retryable}` |
| started_at / finished_at | datetime(UTC) \| None | |

| RunStep 字段 | 类型 | 约束 |
|-------------|------|------|
| id | ULID | 主键 |
| run_id | ULID | 外键 |
| seq | int | 运行内从 1 递增 |
| title | str | 步骤标题（名词短语） |
| tool_name | str \| None | 工具注册表中的名称 |
| status | enum | `not_started` \| `running` \| `completed` \| `partial` \| `failed` \| `skipped` \| `stopped`——「等待批准」是推导态：`run.suspended_step == seq` |
| conclusion | str \| None | 一行结论；其中的数字来自 `result` |
| result | json \| None | 结构化结果：`{found, skipped, reason, …}` |
| artifacts | json | 这一步产生的产物引用 `[{artifact_hash, kind}]` |
| duration_ms | int \| None | |
| attempts | int | 执行尝试的总次数，首次计 1（首次即成功则为 1；重试上限 3 次即最大为 4） |
| executed_by | ULID \| None | 外键 → Identity；L0/L1 步骤为发起者，被批准的步骤为持有 `required_role` 的批准者 |
| proposal_id | ULID \| None | 该步骤等待的提案 |
| skip_reason | str \| None | |
| started_at / finished_at | datetime(UTC) \| None | |

| ToolCall 字段 | 类型 | 约束 |
|--------------|------|------|
| id | ULID | 主键 |
| run_id | ULID | 外键 |
| step_seq | int | 外键 → RunStep |
| tool_name | str | 工具注册表中的名称 |
| risk_level | enum | `L0`–`L3`，执行时从策略文件与放权授权解析 |
| policy_hash | str | |
| args | json | 已脱敏；只含标识符，不含路径 |
| result_ref | str \| None | 工件哈希 |
| status | enum | `in_progress` \| `completed` \| `failed` \| `denied` |
| duration_ms | int | |
| created_at | datetime(UTC) | |

**不变量**：
- 运行的状态只由运行引擎改变；进入 `waiting_approval` 的同一事务里创建提案并写入停止时刻；离开它只能因为对应提案的决定、超时或停止（计划 I-11）；`planning` 进入 `waiting_approval` 只因 L3 的计划批准。
- 暂停的运行不执行任何步骤。进程重启：`queued`、`running`、`replanning` 标记为 `failed(interrupted)`；`planning`、`waiting_approval`、`paused`、`stopped`、`failed`、`handed_off` 原样保留；之后按计划的恢复表处理被中断的步骤——先探测不可重入步骤的效果是否已经发生，再补记、重做或标记失败。截止时刻按原值生效（停机期间已过期的转为超时停止），无进展计时从最后一个事件起算。
- 续跑以 `cursor` 为准：序号小于游标的步骤不重跑；不可重入步骤必须声明效果探测，没有声明的不得进入计划；无法判定效果时标记为失败并交给人工。
- 同一提案至多执行一次（`executed` 的唯一约束，且每枚执行授权只能用一次）；被批准的步骤凭一次性执行授权执行，执行身份取投出最后一票合格批准、持有 `required_role` 的人；审计记录发起者、批准者、执行身份、触发执行者与依据版本。
- 重试策略：首次立即重试，之后 2/4/8 秒退避，最多 3 次；用尽则运行 `failed` 并保留现场。**口径**：重试计划为 `(0, 2, 4, 8)` 秒，上限 `max_retries = 3` **不含首次执行**——即最多 4 次尝试，实际用到的退避是 0、2、4 秒；8 秒一档只在上限被配置调高时启用。`attempts` 记尝试总次数（最大为 4）。
- 用户停止在步骤的安全点生效（`safe_point`）；等待审批时停止，提案转为 `stopped`。
- 预算用满在下一步开始前暂停（`paused`，原因 `budget_exhausted`），每次模型调用之前也检查预算，已批准的单步执行完；任何一次调用的用量缺失时预算状态为「未知」，同样暂停（原因 `budget_unknown`），由人决定是否按已知部分继续并写审计；超过配置时长没有新事件暂停（原因 `no_progress`）。
- 步骤的「部分完成」必须附带说明被跳过或失败的数量，并在后面的步骤或审批卡里交代。
- 同一线程同时只处理一条输入（`active_input_id` 的唯一约束）；追加要求按运行状态处置（见计划 §输入旁路按运行状态的处理）；失败的输入也写一条助手消息，使事件水位前进。


## Entity 13: Thread（线程）、Entity 14: Message（消息）、Entity 15: EventLog（事件日志）

任务台没有聊天记录流：线程挂在一次运行（输入旁路）或一个页面上（页内问答），保存用户说的话与助手的回答。

| Thread 字段 | 类型 | 约束 |
|-------------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| scope | enum | `run`（运行的输入旁路）\| `page`（页内问答） |
| run_id | ULID \| None | `scope = run` 时非空且唯一 |
| page_key | str \| None | `scope = page` 时非空：页面与视图的标识；`(project_id, page_key)` 唯一 |
| created_by | ULID | 外键 |
| active_input_id | ULID \| None | 正在处理的输入；唯一约束保证同一线程同时只处理一条 |
| created_at | datetime(UTC) | |

| Message 字段 | 类型 | 约束 |
|---------------|------|------|
| id | ULID | 主键 |
| thread_id | ULID | 外键 |
| seq | int | 线程内递增，**只用于排序，不作续传游标** |
| role | enum | `user` \| `assistant` \| `system` |
| kind | enum | `append`（追加要求）\| `question`（追问）\| `edit_request`（等待审批时说怎么改）\| `answer` \| `failure`（固定的失败说明）\| `notice` |
| content | str | Markdown 文本；渲染时禁用原始 HTML、图片与可导航链接 |
| sources | json \| None | 助手消息：`{占位符: {artifact, path, value}}` |
| context | json \| None | 页内问答的视图上下文（`page_key`、筛选、排序、选中）与回答附带的筛选建议（如有） |
| run_id | ULID \| None | 由本条消息触发的运行或步骤 |
| a2ui_messages | json | 本条消息下发的协议消息原样保存（重建界面的依据） |
| through_event_seq | int | 本条消息所覆盖到的事件编号；与 `a2ui_messages` 同一写事务 |
| created_at | datetime(UTC) | |


| EventLog 字段 | 类型 | 约束 |
|----------------|------|------|
| seq | INTEGER | 主键；**项目内**单调递增，来自每项目的持久计数器 |
| project_id | ULID | |
| stream_id | ULID \| None | 运行流或线程流事件为对应的运行或线程标识；项目流事件为空 |
| event_type | str | 见 `contracts/sse-events.md` |
| payload | json | 只含服务端事实，不含按查看者裁剪的数据 |
| created_at | datetime(UTC) | |

另有 `event_counters(project_id PRIMARY KEY, last_seq)` 表：分配编号只在其中递增，**清理旧事件不触碰它**。

**不变量**：
- 事件先落库再下发；SSE 的 `id` 就是 `seq`；编号永不回退。步骤事件（`step.started`、`step.finished`）携带结构化结果与产物引用，结论文字在服务端由模板或模型生成。
- 保留窗口有界（默认每项目 5000 条或 7 天），是项目级的；缺口判据按流计算——会话流取该会话在窗口内的最早事件编号，项目流不做重放。客户端水位小于该起点减一时，服务端先发 `resync.required`；客户端以消息表与提案表为事实重建界面，并以 `max(新消息的水位, 起点编号 − 1)` 续接。
- 客户端重放历史后以 `through_event_seq` 的最大值作为续传起点，丢弃编号不大于它的全部事件——同一批协议消息既在历史里、又可能落在保留窗口内，不丢弃就会重复投喂。
- 提案、指针与运行状态的变化写入项目流（`stream_id` 为空），各客户端据此重新获取按查看者计算的卡面状态、运行状态与队列。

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
| actor_id | ULID \| None | 外键 → Identity；**只有已认证身份的操作能产生审计行**。系统触发的行（策略加载与变更、截止扫描、运行引擎的执行）没有身份：`actor_id` 为空，`detail.actor` 写 `{kind: system}` 或 `{kind: run_engine, run_id, wake}`，且只限白名单内的动作 |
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
- 批准与执行类事件同时记录发起者、批准者、执行者与依据版本；没有合格执行者的批准请求被拒绝并留痕。
- 风险策略是人工编辑的文件，没有修改它的接口。服务启动时把它的哈希写入审计（`policy.loaded`）；运行期间检测到文件变化时写入 `policy.changed_on_disk`（含前后哈希）并重新加载。
- 身份只由请求出示的密钥确定；密钥明文只在首次生成时打印一次，不落库、不写日志、不进地址。
- 本地模式预置建模者、评审者、发布者三个身份，其中发布者同时具备评审者角色（否则本地无人能批准发布）；职责分离（批准人 ≠ 作者）照常生效，单人需换用另一把密钥才能走完审批。需要两名互不相同评审者的最高级动作在评审身份不足时被拒绝。

## Entity 19–21: Usage（用量）、Budget（预算）、DelegationGrant（放权授权）

| Usage 字段 | 类型 | 约束 |
|------------|------|------|
| run_id | ULID | 联合主键、外键 |
| step_seq | int | 联合主键 |
| attempt | int | 联合主键；每次重试各记一行 |
| prompt_tokens / completion_tokens | int \| None | 取自提供商返回的用量记录；缺失为空 |
| cost | decimal \| None | 按配置单价折算 |
| currency | str | 币种 |
| duration_ms | int \| None | 这一次尝试的耗时；非模型步骤也记一行（token 与费用为空），成本条的步数与耗时由此汇总 |
| missing_usage | bool | 提供商没有返回用量时为真；任何一行为真则本期预算状态为「未知」 |
| recorded_at | datetime(UTC) | |

| Budget 字段 | 类型 | 约束 |
|------------|------|------|
| project_id | ULID | 联合主键、外键 |
| period | str | 联合主键，`YYYY-MM` |
| limit_amount | decimal \| None | 本期上限；**为空**表示不设预算；**0 表示预算为零**（任何一笔已知费用都会用满；演示与测试用它触发预算暂停） |
| currency | str | |
| updated_by / updated_at | ULID / datetime(UTC) | |

| DelegationGrant 字段 | 类型 | 约束 |
|-----------------------|------|------|
| project_id | ULID | 联合主键、外键 |
| action_class | str | 联合主键；策略文件里标为可委托的同一类 L2 动作 |
| initiator_id | ULID | 联合主键、外键 → Identity；授权只对这一个发起者生效 |
| per_run_cap | int | 每次运行里自动执行的次数上限，超过即恢复出卡 |
| granted_by | ULID | 外键 → Identity；只能是人 |
| granted_at | datetime(UTC) | |
| revoked_by / revoked_at | ULID \| None / datetime(UTC) \| None | |

**不变量**：
- 费用只取提供商返回的用量记录；每次重试各记一行；缺失时界面显示缺失，不估算。成本条显示的是实测，计划预览里的才是估计。
- 本期已用金额由用量记录求和得到（派生，不存储）；任何一次调用的用量缺失时预算状态为「未知」，不把缺失当零；有上限生效、但有模型调用因没配单价而算不出费用时同样为「未知」。达到上限时运行在下一步开始前或下一次模型调用之前暂停。工作区总上限在工作区配置文件里，项目预算不得超过它。预算跨期**不结转**（新一期从零起算）。
- 耗时只有一个口径：成本条与结束小结显示的都是运行的起止时刻之差；各尝试行的 `duration_ms` 之和只用于重试分析，不显示为耗时（有重试时两者不等）。
- 同一线程同时至多一个未处理完的输入（`active_input_id` 的唯一约束）。
- 可委托与否由策略文件按动作类标明；不可逆的动作类与 L3 不可委托。连续批准的计数由决定记录派生（同一发起者、同一动作类、无撤销），任何一次拒绝即清零。授权只免除批准人数：提案与执行入口不变，执行身份为发起者且必须持有 `required_role`，否则照旧出卡；每次运行有次数上限。有效级别在每一步开始的同一事务里求值；动作类由服务端按工具名从策略解析；模型不能开关也不能影响。
- 授权只能由人在审批卡脚注或治理页显式开启；开启与关闭都写入审计；关闭立即生效。

## Entity 22–23: ExecutionGrant（执行授权）、EvidenceVersion（依据版本）

身份只由请求出示的密钥确定，而后台引擎执行被批准的步骤时没有批准者的密钥。执行授权就是让「以批准者身份执行」有据可依的那个对象。

| ExecutionGrant 字段 | 类型 | 约束 |
|---------------------|------|------|
| id | ULID | 主键 |
| proposal_id | ULID | 外键 → Proposal；每个提案每个依据版本至多一枚未作废的授权 |
| evidence_version | int | 授权所针对的依据版本；依据版本变化即作废 |
| executed_as | ULID | 外键 → Identity：执行身份，取投出最后一票合格批准、持有 `required_role` 的人 |
| granted_by | ULID | 外键 → Identity：投出最后一票合格批准的人 |
| created_at | datetime(UTC) | 与达到所需人数的批准同一事务 |
| used_at | datetime(UTC) \| None | 被唯一的执行函数取用的时刻；非空即不可再用 |
| voided_reason | str \| None | 作废原因（依据变化、提案被拒绝或停止、执行身份失去角色） |

| EvidenceVersion 字段 | 类型 | 约束 |
|----------------------|------|------|
| proposal_id | ULID | 联合主键、外键 |
| version | int | 联合主键，从 1 起 |
| base_snapshot_id | ULID \| None | 该版本所指的基线 |
| target_snapshot_id | ULID | 该版本所指的目标 |
| diff_id | ULID | 外键 → Diff |
| quality_report_id | ULID | 外键 → QualityReport |
| change_note | str \| None | 相对上一版本改了什么 |
| created_at | datetime(UTC) | |

**不变量**：
- 执行授权与「达到所需人数」的那条决定在同一事务里产生；只有唯一的执行函数能取用它；取用时复核授权未用、依据版本仍是提案的当前版本、执行身份仍持有 `required_role`，任一不满足即作废并写审计。
- 从页面点「发布」的人是触发执行者（记录在审计里），执行身份仍取自授权；页面上的人若不是任何一枚有效授权的执行身份，只能看到状态，不能触发执行。
- 触发执行者有两种形态，审计里分列记录：运行内执行是运行引擎（`triggered_by = {kind: run_engine, run_id, wake}`，`wake` 为唤醒事件），页面执行是点击按钮的身份（必然就是某枚有效授权的执行身份）。两者都不是执行身份。
- 采用新的依据版本会让提案回到 `proposed`、作废既有授权，并把此前的决定标记为已被取代。

## Entity 24: Judgment（判断记录，只增不改）

决策模型的每一次判断都留痕：凭什么自动采用、为什么交给人，都能回看。

| 字段 | 类型 | 约束 |
|------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| run_id | ULID \| None | 外键 → Run |
| step_seq | int \| None | |
| purpose | enum | `term_mapping` \| `growth` \| `duplicate` \| `input_routing` \| `audit` \| `triage` |
| state_ref | str | 状态 JSON 的工件哈希（不直接存大段状态） |
| question | json | `{type: choice\|noul\|score, instructions, criteria}` |
| mode | enum | `never`（默认）\| `auto` \| `always` |
| gate | float \| None | 服务端门槛（仅 `auto` 时有意义） |
| answer | json | 选中项 / 是否 / 分值 |
| probability | float | 首选项的概率（是否题为「是」的概率） |
| confidence | float | 服务返回的置信度 |
| probabilities | json | 各选项的概率分布 |
| none_probability | float \| None | 「都不是」的概率（选择题） |
| thought_tokens | int | 长思考消耗的 token 数；关闭时为 0 |
| latency_ms | int | |
| model | str | 服务报告的模型 |
| threshold_used | float \| None | 本次比较所用的自动生效阈值 |
| applied | bool | 为真表示自动生效（必然可撤销）；为假表示交给人 |
| eval_set_version | str \| None | 阈值所依据的评测集版本 |
| created_at | datetime(UTC) | |

**不变量**：
- 只增不改；`applied` 为真的记录必须同时有 `threshold_used` 与 `eval_set_version`，且对应的变更必须是可撤销的 L1。
- 风险级别与动作类不出现在任何判断记录的答案里——它们永不由模型判定。
- `mode` 默认为 `never`；`auto`/`always` 只能在用户显式触发、单题、限时的场合使用，并记录 `thought_tokens`。
## Entity 25–30: 能力题、需求、对齐、建模治理、运行反馈、终裁记录

这六个实体在拆分工作包时补入（撰写 M3/M4 的工作包时发现数据模型缺项）；它们与其余实体一样进入首个模式。

| CapabilityQuestion 字段（能力题） | 类型 | 约束 |
|------------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| question | str | 业务问题的自然语言描述 |
| answerable | enum | `yes` \| `no` \| `partial` \| `unchecked` |
| basis | json \| None | 可回答时列出支撑的类与属性标识；不可回答时说明缺什么 |
| checked_snapshot_id | ULID \| None | 结论针对哪个快照；草稿指针离开它之后回到 `unchecked` |
| created_at / updated_at | datetime(UTC) | |

| Requirement 字段（建模需求） | 类型 | 约束 |
|------------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| title / detail | str | 需求的标题与说明 |
| capability_question_ids | json | 关联的能力题（排序去重） |
| status | enum | `open` \| `met` \| `dropped` |
| created_at / updated_at | datetime(UTC) | |

| Alignment 字段（对齐） | 类型 | 约束 |
|------------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| local_identifier | str | 工作台里的类或属性标识 |
| vocabulary | str | 外部词汇的名称 |
| external_iri | str | 外部概念的 IRI |
| external_label | str | 按标签检索用的外部标签 |
| relation | enum | `exact` \| `broader` \| `narrower` \| `related` |
| created_by | ULID | 外键 → Identity |
| created_at | datetime(UTC) | |

| ModelingGovernance 字段（命名与模块治理，每项目一行） | 类型 | 约束 |
|------------|------|------|
| project_id | ULID | 主键、外键 |
| namespace_policy | json | 命名空间与命名规范（大小写、分隔符、禁用词） |
| modules | json | 模块划分：`[{module, description, members[]}]`（成员为标识，排序） |
| import_relations | json | 模块之间的导入关系 |
| updated_at | datetime(UTC) | |

| Feedback 字段（运行反馈，只增不改） | 类型 | 约束 |
|------------|------|------|
| id | ULID | 主键 |
| run_id | ULID | 外键 → Run |
| submitted_by | ULID | 外键 → Identity |
| rating | enum | `helpful` \| `not_helpful` |
| comment | str \| None | |
| created_at | datetime(UTC) | |

| Adjudication 字段（终裁记录，只增不改） | 类型 | 约束 |
|------------|------|------|
| id | ULID | 主键 |
| project_id / run_id | ULID | 外键 |
| proposal_id | ULID | 外键 → Proposal（`kind = action`，动作类 `adjudicate`） |
| item | json | 有分歧的那一条：维度、对象、生成者结论、审计者结论与各自的概率 |
| decision | enum | `accept_generator` \| `accept_auditor` \| `reject_both` |
| rationale | str | 人的终裁理由 |
| decided_by | ULID | 外键 → Identity（持评审者角色、非发起者） |
| decided_at | datetime(UTC) | |

**不变量**：
- 能力题的结论针对具体快照；草稿变化后旧结论不再被当作当前结论。
- **分歧的裁决机制**：`adjudicate` 是内置动作类，默认风险策略定为 L2、所需角色评审者、不可委托。确定性质量门不通过时不进入交叉复核；两模型在**核心规则**上不一致即构成分歧——运行在「应用生成结果」这一步之前照常暂停并出一张 `kind = action` 的提案，人在审批卡上三选一（接受生成者 / 接受审计者 / 都不接受）；选择写在决定记录的 `params.choice` 里，并写入一条终裁记录。二者一致则自动通过并留痕。
- 「核心规则」= 质量门里严重级别为错误的断言集合（标识符合法唯一、值域指向存在的类、无兜底残留、非空、数值类型正确）。
- 运行反馈只增不改；反馈不改变任何运行结论。

## Entity 31: ViewState（视图状态）

agent 对**视图状态**（筛选、排序、选中）的改动由服务端记下原状并可一键撤销；对业务对象的改动不走这条路。

| ViewState 字段 | 类型 | 约束 |
|------------|------|------|
| id | ULID | 主键 |
| project_id | ULID | 外键 |
| view_key | str | 页面与视图的标识；`(project_id, view_key)` 唯一 |
| state | json | 当前状态：筛选、排序、选中 |
| previous_state | json \| None | 由 AI 应用之前的原状；人自己改动时为空 |
| applied_by | ULID \| None | 外键 → Identity；由 AI 应用时为发起页内问答的人，并带 `applied_by_ai = true` |
| applied_by_ai | bool | 是否带「AI」来源标记；标记与筛选条件一起写在地址里 |
| updated_at | datetime(UTC) | |

**不变量**：撤销只针对最近一次由 AI 应用的记录（`previous_state` 非空），恢复原状后该记录标记为已撤销；没有可撤销记录时返回 409。

## 事务边界（原子性）

| 操作 | 事务外（可重入） | 事务内（显式「立即」事务，守卫在事务内复核） |
|------|------------------|------------------------------------------------|
| 保存快照 | 写工件：临时文件 → 计算哈希 → 原子改名；命中时重算校验 | 插入 Snapshot 行（唯一约束去重）；更新 `draft_head`；审计 |
| 发起运行 | — | 写 Plan 与 Run（`queued` 或 `planning`）；事件；审计 |
| 进入暂停 | — | 复核该步骤的风险级别来自策略；写 Proposal（`proposed`）与停止时刻；Run → `waiting_approval` 并写 `suspended_step`；事件；审计 |
| 批准 / 改一下 / 拒绝 | — | 复核指针、角色、批准人互异、`required_role`、截止时间、依据版本；写 Decision；更新 Proposal；达到所需人数时在同一事务里产生一次性执行授权；改 Run 状态或进入 `replanning`；写事件；审计 |
| 执行被批准的步骤 | 先落盘并校验该步骤的工件 | 凭一次性执行授权执行一次（唯一的执行函数；执行前复核授权未用、依据未变、执行身份仍持有角色）：Run → `running` 并推进游标；授权标记已用；Proposal → `executed`（唯一约束）；变更集类同时写 PublishedVersion、更新 `published_head`；审计记录执行身份与触发执行者 |
| 发布（从页面） | 先写全部交付工件并逐一校验 | 单次提交：与上一行同一个执行入口与同一套守卫 |
| 运行结束 | 运行期间的中间步骤各自短事务提交 | 更新 Run 终态与 `summary`；写事件；审计 |
| 一条线程消息 | — | 写 Message（含 `a2ui_messages` 与 `through_event_seq`）；事件日志的写入与消息行在同一事务 |
| 被拒或失败的操作 | 业务事务已回滚 | **独立事务**写审计（仅限已认证身份） |

SQLite 默认在第一条写语句时才隐式开启事务，纯读取不进事务。因此凡带守卫的写入都必须显式以「立即」模式开启事务，把校验与写入放进同一个事务，避免「先查后写」的竞态。


## 值对象：规范形态（CanonicalOntology）

快照哈希的输入。它是对内核字典形态的规范化版本（见 `contracts/kernel-adapter.md` 的完整 schema），要点：

- 顶层：`name`、`version`、`base_uri`、`classes[]`、`properties[]`、`imports[]`。
- 类：`name`、`identifier`、`label`（为空时取 `name`）、`comment`（缺失时取空串）、`parent`、`properties[]`（排序；派生字段，恒等于定义域包含该类的属性集合）。
- 属性：`name`、`type`（`object` \| `data`）、`label`、`comment`、`domain[]`（排序）、`range`（对象属性为排序列表，数据属性为标量）、`source_names[]`（映射到它的原文，排序）。
- **被剔除、不参与哈希的字段**：一切时间戳、内核的 `validation` 块、仅用于诊断的计数（`generated_at`、`inferred_count`、`occurrence_count`）。`entity_count` 随来源规模变化而与本体结构无关，默认不参与哈希，另存于快照的旁路信息。`source_names` 是溯源信息、不出现在文件里，也不参与哈希，由 `term_map_hash` 覆盖。
- **标识符来源分两种**：生成与编辑的草稿由适配层以 `base_uri` + 本地名铸造；导入的本体保留原有标识符。
- **来源依据 `evidence[]`**（可选，排序去重，**参与哈希**）：`[{source_id, locator}]`，`locator` 是来源文档内的段落定位。文本驱动生成的类与属性必须带它；数据驱动生成与导入的条目没有它（缺失与空列表在规范化时视为相同）。
