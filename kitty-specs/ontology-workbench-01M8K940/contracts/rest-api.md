# Contract: REST API

**Mission**: ontology-workbench-01M8K940 | **Version**: 草案 4（按 `ai-admin-ui` 任务台模型返工） | 机器可读版本：[openapi.yaml](./openapi.yaml)

## 约定

- 基址：`http://127.0.0.1:<port>/api`。默认只监听回环地址。
- 鉴权：请求头 `X-API-Key`。**身份只由这把密钥确定**，服务端没有「代为切换身份」的入口。密钥无效返回 401；服务端尚未配置任何身份时返回 503（fail-closed）。本地模式首次启动时为预置的建模者、评审者、发布者三个身份各生成一把密钥并打印一次；更多身份（如管理员）经工作区的身份配置文件增设。
- 主机校验：`Host` 不是本机的回环地址或 `localhost`（带端口）时返回 403；跨源请求的 `Origin` 不是自身来源时拒绝。
- 内容安全策略：所有页面响应带 `Content-Security-Policy`，只允许同源的脚本、样式与连接，禁止加载任何远程资源。
- 内容类型：`application/json; charset=utf-8`；SSE 端点与序列化下载除外。
- 时间：一律 UTC，ISO 8601。标识符：ULID。
- 错误响应统一形态：`{ "error": { "code": "…", "message": "…", "details": {…} } }`

| HTTP | 含义 |
|------|------|
| 400 | 请求不合法（含状态机拒绝、路径不合法、来源缺失、非法编辑、依据版本无效） |
| 401 | 密钥无效（不进审计链） |
| 403 | 身份缺少所需角色、违反职责分离、没有合格的批准者、主机或来源不被允许 |
| 404 | 对象不存在 |
| 409 | 并发冲突（依据已变化、运行不在可恢复的状态、线程正忙） |
| 422 | 请求体不符合 schema |
| 503 | 所需能力不可用、尚未配置身份，或前端产物缺失 |

- **风险级别**由服务端按策略文件与放权授权判定，客户端与模型都不得声明。下表「级别」列为默认策略下的取值。
- **审批类端点不经模型**：它们只被前端手写的审批卡直接调用，不出现在模型的工具目录里。
- **留痕**：已认证身份被拒绝的请求在业务事务回滚之后写一条审计事件。未通过鉴权的请求只进有界且限流的运行日志。

## 端点

### 元信息与治理

| 方法 | 路径 | 用途 | 级别 | 里程碑 |
|------|------|------|------|--------|
| GET | `/health`（无鉴权） | 存活与能力探测；是否已配置身份、是否有前端产物、本地决策模型是否可用（探测其 `/health`） | — | M0 |
| POST | `/decisions/probe` | 调试与校准：对给定的状态与问题调用本地决策模型并返回概率（默认关闭长思考），结果留痕为一条判断记录 | L0 | M2 |
| GET | `/a2ui/catalog` | 产物卡片目录与基础目录的合并结果、目录哈希、两种语言的领域文案 | L0 | M0 |
| GET | `/identity` | 当前密钥对应的身份、角色与保证级别标记 | L0 | M0 |
| GET | `/policy/risk` | 当前风险策略及其哈希（策略是人工编辑的文件，没有修改它的接口） | L0 | M2 |
| GET | `/audit-events`、`/audit-events/verify` | 审计检索与哈希链校验 | L0 | M2 |
| GET / PUT | `/projects/{id}/budget` | 本期预算与用量；任何一次调用的用量缺失时状态为「未知」；调整上限（提额，写入审计；不得超过工作区总上限） | L0 / L1 |
| GET / POST / DELETE | `/projects/{id}/delegations`、`/projects/{id}/delegations/{action_class}` | 逐步放权：只对策略里标为可委托的动作类；绑定发起者；开启与关闭写入审计；关闭对在途运行的下一步立即生效；L3 与不可逆的动作类返回 400 | L1 |
| GET | `/projects/{id}/permissions` | 「它能看到什么」「它能动什么」（只读，来自风险策略） | L0 | M3 |

### 项目、来源、术语、快照与草稿、质量

与上一版相同：项目 CRUD、来源登记与探测、术语映射、快照与草稿编辑、质量报告、差异、SHACL 校验、能力题、导入对账、序列化下载。要点不变：`base_uri` 须以 `http://` 或 `https://` 开头、以 `/` 结尾且不含 `#`；来源路径每次打开时重新校验；模型可调用的任何工具都不接受路径参数。

### 运行（任务）

| 方法 | 路径 | 用途 | 级别 |
|------|------|------|------|
| POST | `/projects/{id}/runs` | 创建运行 `{kind, params, trigger, preview_plan?, instruction?}` → `202 {run_id, status, plan_id, thread_id}`；`preview_plan` 为真、动作类为 L3、预计步骤多或用户主动发起的复杂任务进入 `planning`，其余直接开始 | L0/L1；L2/L3 步骤各自停下审批 |
| GET | `/runs/{id}`、`/runs/{id}/plan`、`/runs/{id}/steps`、`/runs/{id}/tool-calls`、`/runs/{id}/usage`、`/runs/{id}/summary` | 运行、计划、步骤、工具调用、用量与成本、结束小结 | L0 |
| POST | `/runs/{id}/start` | 计划预览通过后开始执行。计划不含 L3 步骤时直接开始；含 L3 步骤时创建一张计划类提案并进入 `waiting_approval`，两名互不相同的评审者批准后由运行引擎开始执行；计划指纹变化后需重批 | L0/L1（L3 的开始本身是一次审批） |
| POST | `/runs/{id}/edit-plan` | 先改计划 `{text?, params?}`：按新要求重新计划后回到预览 | L0/L1 |
| POST | `/runs/{id}/cancel` | 取消尚未执行的计划 | L0 |
| POST | `/runs/{id}/stop` | 在当前步骤的安全点停止；等待审批时提案转为「用户停止」 | L0 |
| POST | `/runs/{id}/resume` | 「从这里继续」的**唯一入口**：按恢复表决定回到等待还是继续执行；继续前重新校验依据与执行授权，等待审批的运行重新给出停止时刻；被拒绝或取消的运行返回 409 | L0 |
| POST | `/runs/{id}/steps/{seq}/retry` | 重试失败的那一步，可带改过的参数 | 取决于该步 |
| POST | `/runs/{id}/steps/{seq}/handoff` | 转人工：标记为需要人工处理并停止，保留现场 | L0 |
| POST | `/runs/{id}/takeover` | 接手完成：持所需角色的人把转人工的步骤标记为已完成，运行从下一步继续 | L1 |
| POST | `/runs/{id}/abandon` | 放弃：作者把转人工或失败的运行置为停止 | L0 |
| GET | `/runs/{id}/events` | 运行事件流（SSE），见 [sse-events.md](./sse-events.md) | L0 |
| GET | `/runs/{id}/replay` | 导出回放夹具：完整事件流、录到的协议消息、按事件编号对齐的查看者快照、事件结构哈希 | L0 |
| GET | `/artifacts/{hash}` | 按哈希取工件的脱敏预览（最多 6 行，注明「另外 N 条」），供凭据面板与审批卡的「凭什么」使用 | L0 |

### 线程（输入旁路）

| 方法 | 路径 | 用途 | 级别 |
|------|------|------|------|
| GET | `/threads/{id}/messages` | 历史消息（含已下发的协议消息）与事件水位 `last_event_seq`，同一读事务返回 | L0 |
| POST | `/threads/{id}/messages` | 输入旁路 `{kind: append\|question\|edit_request, text, a2uiRendererCapabilities, a2uiRendererDataModel?}` → `202 {message_id, run_id?}`。同一线程同时只处理一条输入，否则 409。`edit_request` 由模型转成参数修改建议，经用户确认后才生效。追加要求按运行状态处置（见 [plan.md](../plan.md) §输入旁路按运行状态的处理） | 取决于内容 |
| GET | `/threads/{id}/events` | 线程事件流（SSE） | L0 |

### 页内 AI

| 方法 | 路径 | 用途 | 级别 |
|------|------|------|------|
| POST | `/projects/{id}/delegate` | 「交给 AI…」`{selection, instruction, page_key}`：以选中对象为第 0 步凭据生成计划预览 → `202 {run_id, status: planning}` | L0/L1 |
| POST | `/projects/{id}/ask` | 「问这份数据」`{page_key, view_context, text}`：带当前视图上下文的一问一答，回答带依据链接 | L0 |
| GET | `/projects/{id}/run-strip` | 运行条数据：正在跑的任务摘要、「需要你」计数（含计划预览、等待审批、已暂停、已转人工、可继续的已停止与失败）与徽标 | L0 |
| GET | `/projects/{id}/queue` | 任务队列（需要你、正在跑、排队、已暂停、今天跑完的），每项带状态摘要、时刻与 `as_of_seq` | L0 |

页内 AI 默认只读：任何要改动业务对象的请求都不直接执行，而是生成一个任务进入风险分级流程。

### 提案与审批（不经模型）

| 方法 | 路径 | 用途 | 级别 | 角色 |
|------|------|------|------|------|
| POST | `/projects/{id}/proposals` | 从页面创建提案草稿 `{kind, title, base_snapshot_id?, target_snapshot_id}` | L1 | modeler |
| GET | `/projects/{id}/proposals`、`/proposals/{id}` | 列表与详情：按当前密钥的身份计算的卡面状态、`eligible_approvers`（持有 `required_role` 且非作者；为空时批准不可用） | L0 | 任意 |
| GET | `/proposals/{id}/evidence-versions` | 依据版本列表（每个版本的差异摘要、质量结论、改动说明） | L0 | 任意 |
| POST | `/proposals/{id}/adopt-evidence` | 「查看变化」后采用新的依据版本 `{version}`：重新计算差异与质量，回到等待 | L0 | 评审者 |
| POST | `/proposals/{id}/submit` | 提交；项目已有已发布版本时变更集必须提供基线 | L2 | modeler（须为作者） |
| POST | `/proposals/{id}/approve` | 「批准并继续」：批准人互不相同、非作者、持有 `required_role` 并达到所需人数；运行在该步骤前暂停时，批准后运行引擎以该批准者身份执行该步骤一次并继续 | L2 | reviewer |
| POST | `/proposals/{id}/edit` | 「改一下」`{params}`：按新参数重新计划、写明改了什么、回到等待；依据版本递增，旧批准失效 | L2 | reviewer（非作者） |
| POST | `/proposals/{id}/reject` | 「拒绝」：该步与后续步骤标为已跳过，运行停止 | L2 | reviewer（非作者） |
| POST | `/proposals/{id}/stop` | 停止等待 | L0 | 作者 |
| POST | `/proposals/{id}/publish` | 从页面对已批准的变更集执行发布：与运行内的执行走**同一个执行函数**；点按钮的人是触发执行者，执行身份取自该提案的一次性执行授权；点按钮的人不是任何有效授权的执行身份时只能查看 | L2；覆盖或批量时 L3 | 持有所需角色 |

守卫全部在写事务内求值。状态机拒绝返回 400；依据已变化返回 409（`EVIDENCE_CHANGED`）；批准人数不足或没有合格批准者返回 403（`INSUFFICIENT_APPROVALS`、`NOT_ELIGIBLE_APPROVER`）；越权返回 403（`FORBIDDEN_ROLE` 或 `SELF_APPROVAL`）；运行不在可恢复的状态返回 409（`RUN_NOT_RESUMABLE`）。截止时间只约束 `proposed` 阶段的批准，已批准的提案不因截止时间过去而失效。「从这里继续」只有 `/runs/{id}/resume` 一个入口（提案接口不再提供继续）。

### 导出与交付、缺少前端产物时

与上一版相同：受治理的交付包需要已批准且依据未变的提案（L2）；缺少前端产物时入口以仅接口模式启动并给出构建说明，页面路径返回 503。

## 关键请求/响应形态

`POST /projects/{id}/runs` → `202 { "run_id": "01J…", "status": "planning", "plan_id": "01J…", "thread_id": "01J…" }`

`GET /runs/{id}/plan` →

```json
{ "id": "01J…", "run_id": "01J…", "goal": "把当前草稿发布为 v1.1",
  "steps": [ { "seq": 1, "title": "校验当前草稿", "tool": "run_quality", "risk_level": "L0", "requires_approval": false, "reentrant": true, "safe_point": true },
             { "seq": 2, "title": "发布 v1.1", "tool": "publish", "risk_level": "L2", "requires_approval": true, "reentrant": false, "safe_point": true } ],
  "tools": ["run_quality", "publish"], "impact": { "classes": 3, "properties": 7 },
  "estimates": { "duration_seconds": 4, "cost": null, "currency": "CNY", "is_estimate": true },
  "source": "model" }
```

`GET /proposals/{id}` →

```json
{ "id": "01J…", "kind": "change_set", "title": "发布 v1.1", "state": "proposed",
  "display_state": "waiting", "evidence_current": true, "evidence_version": 1,
  "deadline_at": "2026-11-29T09:30:00Z", "final_minutes_at": "2026-11-29T09:28:00Z",
  "risk_level": "L2", "required_role": "publisher", "required_approvals": 1, "approvals": 0,
  "eligible_approvers": ["01J…"], "run_id": "01J…", "step_seq": 2,
  "what": "把当前草稿发布为 v1.1",
  "impact": { "classes_changed": 1, "properties_changed": 3, "instances_affected": 42, "irreversible": true, "downstream": ["v1.0"] },
  "basis": { "from_step": 1, "excluded": null, "evidence_refs": ["sha256:…"] },
  "evidence": { "base_snapshot_id": "01J…", "target_snapshot_id": "01J…", "quality_report_id": "01J…", "diff_id": "01J…" },
  "author": {"id": "01J…", "display_name": "建模者"}, "decided_by": null, "assurance": "local" }
```

`GET /threads/{id}/messages` →

```json
{ "thread_id": "01J…", "last_event_seq": 42,
  "messages": [ { "id": "01J…", "seq": 1, "role": "user", "kind": "question", "content": "为什么跳过了那 4 个字段",
                  "a2ui_messages": [], "through_event_seq": 7 },
                { "id": "01J…", "seq": 2, "role": "assistant", "kind": "answer", "content": "有 4 个字段只在一条记录里出现。",
                  "sources": { "{{quality.skipped}}": { "artifact": "…", "path": "/quality/…/skipped", "value": 4 } },
                  "a2ui_messages": [ … ], "through_event_seq": 42 } ] }
```
