# Contract: SSE 事件流

**Mission**: ontology-workbench-01M8K940 | **Version**: 草案 3（按两轮对抗性挑战返工） | 关联：[rest-api.md](./rest-api.md)、[a2ui-catalog.md](./a2ui-catalog.md)

## 连接

- 端点：
  - `GET /api/conversations/{id}/events` —— **会话流**：该会话的对话内容与运行进度。
  - `GET /api/projects/{id}/events` —— **项目流**：提案状态与项目指针的变化，跨会话广播。
- 客户端用**带鉴权头的流式读取**（`fetch` + `ReadableStream`）订阅，不用原生 `EventSource`——后者不能带请求头，容易诱导把密钥放进地址。也可改用一次性短期票据（有效期 60 秒，只能用于一次订阅）作为备选。
- 续传：请求头 `Last-Event-ID: <seq>`，或查询参数 `?last_event_id=<seq>`。

## 帧格式

```text
id: 42
event: step.updated
data: {"run_id":"01J…","seq":3,"step":"本体建模","status":"running"}

```

- `id` 是**项目内**单调递增的整数，来自持久化事件日志（`event_log.seq`）。编号由每项目的持久计数器分配；服务重启、保留窗口清理旧事件，编号都**不回退**。
- `data` 是单行 JSON。
- 心跳为注释帧 `: ping`，每 15 秒一条。

## 水位、重连与重同步

事件**先落库再下发**。同一批协议消息会存两份：消息行里的 `a2ui_messages`（历史）与 `a2ui` 事件（日志）。渲染库对重复的创建消息会抛完整性错误并丢掉同批后续消息，对仅含数据更新的重复则不报错、静默用旧值覆盖新值。所以必须以**水位**衔接：

1. **写入侧**：本轮全部界面消息事件先落库；随后消息行（含 `a2ui_messages`）、`message.completed` 事件与它的 `through_event_seq`（本轮最后一条界面消息事件的编号）在同一事务提交。消息提交之后本轮不得再产生界面消息事件（只允许 `run.completed`/`run.failed` 这类不含协议消息的事件）。失败的轮次同样写一条助手消息（固定的失败说明），使水位前进。**同一会话同时至多一个运行**：上一轮未结束时受理新轮次返回 409——两轮交错会让另一轮里不大于水位的界面消息被丢弃。
2. **读取侧**：`GET /api/conversations/{id}/messages` 在同一个读事务里返回消息行与 `last_event_seq`（所有消息的 `through_event_seq` 的最大值）。客户端先把历史协议消息从创建消息起全量重放给处理器，再以 `last_event_seq` 作为 `Last-Event-ID` 订阅。
3. **去重规则**：客户端丢弃编号不大于已应用水位的全部事件；`Message.seq` 只用于排序，不作游标。
4. **窗口与重同步**：保留窗口有界（默认每项目 5000 条或 7 天，取先到者）。窗口是项目级的，而两条流共用项目内编号，所以缺口判据必须**按流**计算：会话流取「保留窗口内**该会话**最早的事件编号」；项目流不做重放（订阅时从当前最新编号开始，状态经列表接口获取）。若客户端水位小于该起点减一，说明该会话在窗口内的事件有缺口，服务端先发一条 `resync.required`（带该起点编号）；客户端丢弃本地处理器状态，按消息表与提案表重建界面，并以 `max(新拿到的 last_event_seq, 起点编号 − 1)` 作为续接点（否则在没有新消息时每次重连都会被迫重建）。
5. **身份变化**：当前使用的密钥（身份）变化时，客户端关闭并重建事件流，并重新获取按查看者计算的卡面状态。
6. **项目流**：提案状态或项目指针变化时发 `proposal.updated`；客户端收到后重新 `GET /proposals/{id}` 取服务端按当前查看者算出的卡面状态。事件本身只带服务端事实（提案状态、决定者、依据是否仍有效），**不带按查看者裁剪的数据**。

**顺序保证**：同一运行的事件按编号顺序送达；一条 `a2ui` 事件内的消息按序排列。客户端必须顺序处理。

## 资源上限

| 项 | 取值 | 超出时 |
|----|------|--------|
| 每进程并发连接 | 64 | 503 |
| 每项目并发连接 | 16 | 429 |
| 单条连接寿命 | 30 分钟，到期前 60 秒发 `stream.closing` | 客户端自动重连并按水位续传 |
| 空闲超时 | 300 秒无订阅者 | 释放订阅；运行本身继续 |
| 单事件体积 | 1 MB | 超出的数据改走工件引用（`result_ref`），事件只带引用 |
| 每事件消息数 | 32 条协议消息 | 拆成多条 `a2ui` 事件 |

上限有测试：第 65 个进程级连接、第 17 个项目级连接必须被拒。

## 事件类型

| `event` | 流 | `data` 字段 | 何时发出 |
|---------|----|-------------|----------|
| `run.started` | 会话 | `run_id, kind, trigger` | 运行开始 |
| `step.updated` | 会话 | `run_id, seq, step, status, conclusion?, evidence_ref?` | 某步骤状态变化（8 态之一） |
| `tool.called` | 会话 | `run_id, step_seq, tool_name, risk_level, args` | 工具被调用；`args` 已脱敏且只含标识符 |
| `tool.completed` | 会话 | `run_id, step_seq, tool_name, status, duration_ms, result_ref?, proposal_id?` | 工具返回；`status` 为 `completed`/`failed`/`denied` |
| `a2ui` | 会话 | `messages: [协议消息…]` | 一批 A2UI v1.0 的 agent → 渲染端消息 |
| `message.completed` | 会话 | `message_id, seq, text, sources, through_event_seq` | 一轮的助手文本**整段**下发（服务端已完成占位符填充与校验）；不逐字流式 |
| `approval.required` | 项目 | `proposal_id, state, deadline_at` | 创建或提交了需要审批的提案 |
| `proposal.updated` | 项目 | `proposal_id, state, decided_by?, evidence_current` | 提案状态或项目指针变化；各客户端据此重新获取卡面状态 |
| `run.completed` | 会话 | `run_id, status, summary` | 正常结束（`completed` 或 `partial`） |
| `run.failed` | 会话 | `run_id, error{code, message, retryable}` | 失败 |
| `run.stopped` | 会话 | `run_id` | 被停止 |
| `resync.required` | 两者 | `first_available_seq` | 客户端水位早于保留窗口 |
| `stream.closing` | 两者 | `reason` | 连接即将到期 |
| `error` | 两者 | `code, message, details?` | 协议或处理错误 |

## 典型序列（一轮对话）

```text
run.started
step.updated (running)
tool.called
a2ui            ← updateDataModel：写入工具返回的事实数据
tool.completed
step.updated (completed, conclusion="识别出 3 个类、7 个属性")
…
a2ui            ← createSurface：类表卡片，绑定到 /snapshot/…/classes
message.completed（through_event_seq = 当前最大编号）
run.completed
```

需要审批时，在 `tool.called` 之后该工具调用以 `denied` 结束并带上创建的 `proposal_id`，**运行照常收尾、不挂起**；项目流发出 `approval.required`。用户在卡片上操作触发独立的 REST 请求，随后 `proposal.updated` 通知所有会话。
