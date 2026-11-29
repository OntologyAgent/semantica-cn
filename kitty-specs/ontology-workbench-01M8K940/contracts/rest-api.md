# Contract: REST API

**Mission**: ontology-workbench-01M8K940 | **Version**: 草案 3（按两轮对抗性挑战返工） | 机器可读版本：[openapi.yaml](./openapi.yaml)

## 约定

- 基址：`http://127.0.0.1:<port>/api`。默认只监听回环地址。
- 鉴权：请求头 `X-API-Key`。**身份只由这把密钥确定**，服务端没有「代为切换身份」的入口。密钥无效返回 401；服务端尚未配置任何身份时返回 503（fail-closed，与 Explorer 的做法一致）。本地模式首次启动时为预置的建模者、评审者、发布者三个身份各生成一把密钥并打印一次；更多身份（如管理员）经工作区的身份配置文件增设。
- 主机校验：`Host` 不是本机的回环地址或 `localhost`（带端口）时返回 403，用于防御 DNS 重绑定；跨源请求的 `Origin` 不是自身来源时拒绝。
- 内容安全策略：所有页面响应带 `Content-Security-Policy`，默认只允许同源的脚本、样式与连接，禁止加载任何远程资源。
- 内容类型：请求与响应均为 `application/json; charset=utf-8`；SSE 端点与序列化下载除外。
- 时间：一律 UTC，ISO 8601。标识符：ULID。
- 错误响应统一形态：

```json
{ "error": { "code": "INVALID_TRANSITION", "message": "提案当前状态不允许该操作", "details": { "state": "published" } } }
```

| HTTP | 含义 |
|------|------|
| 400 | 请求不合法（含状态机拒绝、路径不合法、来源缺失、非法编辑） |
| 401 | 密钥无效 |
| 403 | 身份缺少所需角色、违反职责分离、主机或来源不被允许 |
| 404 | 对象不存在 |
| 409 | 并发冲突（依据已变化） |
| 422 | 请求体不符合 schema |
| 503 | 所需能力不可用（校验引擎未安装、未配置大模型）、尚未配置身份，或前端产物缺失 |

- **风险级别**由服务端按策略文件判定，客户端与模型都不得声明。下表「级别」列为默认策略下的取值。
- **审批类端点不经模型**：它们只被前端直接调用，不出现在模型的工具目录里。
- **留痕**：已认证身份被拒绝的请求（403 与状态机拒绝）在业务事务回滚之后写一条审计事件。**未通过鉴权的请求**（401、主机或来源校验失败的 403）不进审计链，只进有界且限流的运行日志。

## 端点

### 元信息

| 方法 | 路径 | 用途 | 级别 | 里程碑 |
|------|------|------|------|--------|
| GET | `/health`（无鉴权） | 存活与能力探测：SHACL 引擎、三元组库、大模型是否可用；是否已配置身份；是否有前端产物 | — | M0 |
| GET | `/a2ui/catalog` | 领域目录与基础目录的合并结果、目录哈希、两种语言的领域文案 | L0 | M0 |
| GET | `/identity` | 当前密钥对应的身份、角色与保证级别标记 | L0 | M0 |
| GET | `/policy/risk` | 当前风险策略及其哈希（策略是人工编辑的文件，没有修改它的接口；加载与变更由服务写入审计） | L0 | M2 |
| GET | `/audit-events?project_id&actor_id&object_id&from&to` | 审计检索 | L0 | M2 |
| GET | `/audit-events/verify` | 校验哈希链，返回首个断点位置或「完整」 | L0 | M2 |

### 项目

| 方法 | 路径 | 用途 | 级别 | 角色 | 里程碑 |
|------|------|------|------|------|--------|
| GET | `/projects` | 项目列表（分页） | L0 | 任意 | M0 |
| POST | `/projects` | 新建项目；`base_uri` 须以 `http://` 或 `https://` 开头、以 `/` 结尾且不含 `#` | L1 | modeler, admin | M0 |
| GET | `/projects/{id}` | 项目详情（含两个指针与推导的生命周期） | L0 | 任意 | M0 |
| PATCH | `/projects/{id}` | 改名称、描述、默认阈值；改 `base_uri` 且已有快照时按 L2 处理 | L1 | modeler, admin | M0 |
| POST | `/projects/{id}/archive` | 归档（软删除） | L3 | admin（经身份配置文件增设） | M1 |
| GET | `/projects/{id}/events` | 项目事件流（SSE） | L0 | 任意 | M2 |

### 来源

| 方法 | 路径 | 用途 | 级别 | 角色 | 里程碑 |
|------|------|------|------|------|--------|
| GET | `/projects/{id}/sources` | 来源列表（含内容指纹） | L0 | 任意 | M0 |
| POST | `/projects/{id}/sources` | 登记来源 `{kind, allowed_root: repo\|uploads, location, declared_format?}` | L1 | modeler, admin | M0 |
| GET | `/projects/{id}/sources/{sid}` | 来源详情与探测结果 | L0 | 任意 | M0 |
| POST | `/projects/{id}/sources/{sid}/probe` | 重新探测（重新校验路径、重算指纹） | L0 | 任意 | M0 |
| GET | `/projects/{id}/sources/{sid}/preview?offset&limit` | 脱敏预览，单页上限 100 行 | L0 | 任意 | M1 |
| POST | `/projects/{id}/sources/uploads` | 上传文件到 `<工作区根>/sources/` 并登记；服务端生成落盘文件名（ULID + 清洗后的扩展名），限制大小，不采用客户端文件名 | L1 | modeler, admin | M3 |
| DELETE | `/projects/{id}/sources/{sid}` | 取消登记（不删除文件） | L1 | modeler, admin | M1 |

来源路径在每次探测、预览与运行时都重新校验：解析真实路径后必须位于允许根之下、是常规文件、不超过大小上限。模型可调用的任何工具都不接受路径参数，只接受来源标识符。

### 术语映射

| 方法 | 路径 | 用途 | 级别 | 角色 | 里程碑 |
|------|------|------|------|------|--------|
| GET | `/projects/{id}/terms?kind=` | 映射表 | L0 | 任意 | M1 |
| PUT | `/projects/{id}/terms/{kind}/{source_name}` | 人工命名 `{identifier, label?}`；记为 `origin = human` | L1 | modeler, admin | M1 |

### 运行、快照与草稿

| 方法 | 路径 | 用途 | 级别 | 角色 | 里程碑 |
|------|------|------|------|------|--------|
| POST | `/projects/{id}/runs` | 创建运行，返回 `202 {run_id}`。体：`{kind, params}`；`params` 只含标识符 | 取决于 `kind` | 见下 | M1 |
| GET | `/projects/{id}/runs`、`/runs/{id}` | 运行与详情 | L0 | 任意 | M1 |
| GET | `/runs/{id}/steps`、`/runs/{id}/tool-calls` | 步骤与工具调用留痕 | L0 | 任意 | M1 |
| POST | `/runs/{id}/stop` | 停止运行 | L1 | modeler, admin | M2 |
| GET | `/projects/{id}/snapshots` | 快照时间线 | L0 | 任意 | M1 |
| GET | `/snapshots/{id}` | 规范形态（含来源指纹与术语映射版本） | L0 | 任意 | M1 |
| GET | `/snapshots/{id}/serialization?format=` | 序列化下载（响应体返回文本，不落交付目录；响应头 `X-Snapshot-Hash` 带来源快照哈希） | L0 | 任意 | M1 |
| GET | `/snapshots/{id}/import-census` | 导入对账（仅导入的快照） | L0 | 任意 | M3 |
| GET | `/projects/{id}/draft` | 当前草稿 | L0 | 任意 | M1 |
| PATCH | `/projects/{id}/draft` | 可逆编辑 `{ops: [...]}`：改标签、改注释、指定父类、重命名、排除一次性字段 | L1 | modeler, admin | M1 |
| POST | `/projects/{id}/snapshots` | 把当前草稿保存为快照（更新「当前草稿」指针） | L1 | modeler, admin | M1 |

`POST /runs` 的 `kind`：`generate`、`import`、`grow` 为 L1（产出新草稿，可撤销）；`quality`、`shacl_validate`、`competency_check` 为 L0；`dual_model` 与 `chat_turn` 需要大模型时为 L1。`export` 与 `publish` 不经此端点。运行不会因等待审批而挂起。

`PATCH /draft` 的每一次编辑都经规范化与质量断言；非法编辑返回 400（`ILLEGAL_EDIT`），并说明违反的断言。

### 质量与差异

| 方法 | 路径 | 用途 | 级别 | 角色 | 里程碑 |
|------|------|------|------|------|--------|
| POST | `/projects/{id}/quality-reports` | `{snapshot_id, thresholds?}` → 质量报告 | L0 | 任意 | M1 |
| GET | `/snapshots/{id}/quality-reports`、`/quality-reports/{id}` | 报告 | L0 | 任意 | M1 |
| POST | `/projects/{id}/diffs` | `{base_snapshot_id?, target_snapshot_id}` → 差异（基线省略表示首次发布） | L0 | 任意 | M1 |
| POST | `/projects/{id}/shacl-validations` | `{snapshot_id, data_source_id}` → 违反清单；引擎缺失返回 503 | L0 | 任意 | M3 |
| GET / PUT | `/projects/{id}/competency-questions` | 能力题登记（PUT 为 L1） | L0 / L1 | 任意 / modeler | M3 |
| POST | `/projects/{id}/competency-checks` | `{snapshot_id}` → 能答/不能答 | L0 | 任意 | M3 |

### 提案与发布（不经模型）

| 方法 | 路径 | 用途 | 级别 | 角色 | 里程碑 |
|------|------|------|------|------|--------|
| POST | `/projects/{id}/proposals` | 由差异创建提案草稿 `{title, base_snapshot_id?, target_snapshot_id}` | L1 | modeler, admin | M2 |
| GET | `/projects/{id}/proposals`、`/proposals/{id}` | 提案列表与详情，均带按当前密钥身份计算的卡面状态、`final_minutes_at` 与 `deadline_at`；前端只在这两个时刻与收到 `proposal.updated` 时重新获取 | L0 | 任意 | M2 |
| POST | `/proposals/{id}/submit` | 提交；项目已有已发布版本时必须提供基线 | L2 | modeler（须为作者） | M2 |
| POST | `/proposals/{id}/approve` | 批准 `{note?}`；来自互不相同、非作者的评审者的批准数达到所需人数才转入 `approved` | L2 | reviewer，且 ≠ 作者 | M2 |
| POST | `/proposals/{id}/reject` | 拒绝 `{note?}` | L2 | reviewer，且 ≠ 作者 | M2 |
| POST | `/proposals/{id}/request-changes` | 要求修改 `{note}` → `revised` | L2 | reviewer，且 ≠ 作者 | M2 |
| POST | `/proposals/{id}/stop` | 主动停止 → `stopped` | L1 | 作者 | M2 |
| POST | `/proposals/{id}/publish` | 发布 `{version_label}`：以目标快照**整体替换**当前已发布版本；项目尚无已发布版本时以空本体为基线 | L2；覆盖或批量时 L3 | publisher | M2 |

守卫全部在写事务内求值。截止时间只约束 `proposed` 阶段的批准，已批准的提案不因截止时间过去而失效。状态机拒绝返回 400，`code` 为 `INVALID_TRANSITION` 或 `PROPOSAL_TIMED_OUT`；依据已变化返回 409（`EVIDENCE_CHANGED`）；批准人数不足返回 403（`INSUFFICIENT_APPROVALS`）；越权返回 403（`FORBIDDEN_ROLE` 或 `SELF_APPROVAL`）。

### 导出与交付

| 方法 | 路径 | 用途 | 级别 | 角色 | 里程碑 |
|------|------|------|------|------|--------|
| POST | `/projects/{id}/exports` | 导出交付 `{snapshot_id, kind, format, proposal_id}`；`proposal_id` 须为已批准且依据未变 | L2 | publisher | M3 |
| GET | `/projects/{id}/exports`、`/exports/{id}`、`/exports/{id}/manifest` | 导出记录与清单 | L0 | 任意 | M3 |

M1 的「导出」指上面的序列化下载（L0）；受治理的交付包从 M3 起提供。导入的快照可随交付包附带原件。

### 对话与事件

| 方法 | 路径 | 用途 | 级别 | 角色 | 里程碑 |
|------|------|------|------|------|--------|
| POST | `/projects/{id}/conversations` | 新建会话 | L1 | 任意 | M2 |
| GET | `/conversations/{id}/messages` | 历史消息（含已下发的协议消息）与事件水位 `last_event_seq`，同一读事务返回 | L0 | 任意 | M2 |
| POST | `/conversations/{id}/turns` | 发起一轮 `{text?, action?, a2uiRendererCapabilities, a2uiRendererDataModel?}` → `202 {run_id}`；同一会话同时至多一个运行，否则 409 | 由所调工具逐个判定 | 任意 | M2 |
| POST | `/conversations/{id}/renderer-errors` | 渲染端拒收回传 `{version: "1.0", error}` | L0 | 任意 | M2 |
| GET | `/conversations/{id}/events` | 会话事件流（SSE），见 [sse-events.md](./sse-events.md) | L0 | 任意 | M2 |

一轮对话中，模型调用的每个工具按策略判定级别：L0/L1 直接执行；L2/L3 不直接执行——该工具调用以 `denied` 结束并创建提案，项目流发出 `approval.required`。运行不挂起。助手文本不逐字流式：服务端完成占位符填充与校验后，随一条 `message.completed` 事件整段下发。失败的轮次也写入一条固定的失败说明作为助手消息，使事件水位前进。

### 缺少前端产物时

入口启动时检测 `semantica/workbench/static/index.html`。缺失时：以仅接口模式启动，终端打印构建说明（`cd workbench && npm ci && npm run build`），`/api/*` 正常工作，页面路径返回 503 与一段说明。

## 关键请求/响应形态

`POST /projects` →

```json
{ "id": "01J…", "name": "供应商本体", "base_uri": "https://example.org/supplier/",
  "version_label": "1.0", "default_min_occurrences": 2,
  "default_thresholds": {"min_coverage": 0.8, "max_errors": 0},
  "pipeline_stage": 0, "draft_head_snapshot_id": null, "published_head_version_id": null,
  "lifecycle": "draft" }
```

`GET /proposals/{id}` →

```json
{ "id": "01J…", "title": "新增供应商类与 3 个属性", "state": "proposed",
  "display_state": "waiting", "evidence_current": true,
  "deadline_at": "2026-11-29T09:30:00Z", "final_minutes_at": "2026-11-29T09:28:00Z",
  "risk_level": "L2", "required_approvals": 1, "approvals": 0,
  "impact": { "classes_changed": 1, "properties_changed": 3, "instances_affected": 42,
              "downstream": ["v1.0"] },
  "evidence": { "base_snapshot_id": null, "target_snapshot_id": "01J…",
                "quality_report_id": "01J…", "diff_id": "01J…" },
  "author": {"id": "01J…", "display_name": "建模者"}, "decided_by": null, "assurance": "local" }
```

`GET /conversations/{id}/messages` →

```json
{ "last_event_seq": 42,
  "messages": [ { "id": "01J…", "seq": 1, "role": "user", "content": "看看客户类有哪些属性",
                  "a2ui_messages": [], "through_event_seq": 7 },
                { "id": "01J…", "seq": 2, "role": "assistant", "content": "客户类有 5 个属性。",
                  "sources": { "{{property.count}}": { "artifact": "…", "path": "/snapshot/…/propertyCount", "value": 5 } },
                  "a2ui_messages": [ … ], "through_event_seq": 42 } ] }
```

`GET /identity` →

```json
{ "id": "01J…", "display_name": "评审者", "roles": ["reviewer"], "assurance": "local" }
```

`POST /conversations/{id}/turns`（体）→ `202 { "run_id": "01J…" }`；随后所有内容经 SSE 下发。
