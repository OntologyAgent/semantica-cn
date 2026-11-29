# Contract: SSE 事件流

**Mission**: ontology-workbench-01M8K940 | **Version**: 草案 5（草案 4 + 分析后对齐流归属表、「需要你」计数与运行快照形态） | 关联：[rest-api.md](./rest-api.md)、[a2ui-catalog.md](./a2ui-catalog.md)

## 连接

- 端点：
  - `GET /api/runs/{id}/events` —— **运行流**：该运行的计划、步骤、审批、用量与线程消息。
  - `GET /api/threads/{id}/events` —— **线程流**：页内问答的一问一答。
  - `GET /api/projects/{id}/events` —— **项目流**：提案、项目指针与运行状态的变化，驱动任务队列与「需要你」计数，跨会话广播。
- 客户端用**带鉴权头的流式读取**（`fetch` + `ReadableStream`）订阅，不用原生 `EventSource`——后者不能带请求头，容易诱导把密钥放进地址。也可改用一次性短期票据（有效期 60 秒，只能用于一次订阅）作为备选。
- 续传：请求头 `Last-Event-ID: <seq>`，或查询参数 `?last_event_id=<seq>`。
## 快照与折叠函数

线上视图与回放视图由**同一个折叠函数**产出：输入是「一份快照 + 快照之后的事件」。快照本身就是「从头折叠到某个事件编号」的结果，并带着那个编号（`as_of_seq`）。因此：

- **线上**：打开运行时取快照（运行、步骤、当前提案、线程消息与其水位，全部带同一个 `as_of_seq`），再把之后的事件喂给折叠函数。重取的响应都带 `as_of_seq`，客户端丢弃编号不大于已应用编号的响应，避免乱序时旧盖新。
- **回放**：夹具 = 从 `run.started` 起的完整事件流（含录到的协议消息）+ 按事件编号对齐的查看者快照；折叠结果必须与这些快照逐项一致。
- **只靠事件就能算出运行级事实**：队列分组与排序、每一步的状态与结论、当前审批卡的服务端字段（三问、停止时刻、`eligible_approvers`）、成本条、结束小结。「需要你」是运行级事实；按查看者不同的只有「这个人能不能处理」，它由事件里的 `eligible_approvers` 在客户端算出。
- **每一批产物卡片都挂在一条线程消息上**：`a2ui` 事件与携带同一批协议消息的消息行在同一事务写入（没有助手说明时也写一条空说明的消息）。不存在只留在事件日志里的卡片——否则历史重放会漏掉它，而从运行流补喂又会重复创建界面区域。
- 步骤事件携带结构化 `result`；审批事件携带三问的全部服务端字段；运行状态迁移各有事件；所有事件带时间戳 `at`。

## 帧格式

```text
id: 42
event: step.finished
data: {"run_id":"01J…","step":3,"status":"partial","duration_ms":2660,"result":{"found":33,"skipped":4},"artifacts":["sha256:…"]}

```

- `id` 是**项目内**单调递增的整数，来自持久化事件日志（`event_log.seq`）。编号由每项目的持久计数器分配；服务重启、保留窗口清理旧事件，编号都**不回退**。
- `data` 是单行 JSON。
- 心跳为注释帧 `: ping`，每 15 秒一条。

## 水位、重连与重同步

事件**先落库再下发**。同一批协议消息会存两份：消息行里的 `a2ui_messages`（历史）与 `a2ui` 事件（日志）。渲染库对重复的创建消息会抛完整性错误并丢掉同批后续消息，对仅含数据更新的重复则不报错、静默用旧值覆盖新值。所以必须以**水位**衔接：

1. **写入侧**：一个步骤的全部产物消息事件与携带它们的消息行（含 `a2ui_messages`、`through_event_seq`）在同一事务提交——没有助手说明时也写一条空说明的消息。线程里一条输入处理完之前不受理下一条（否则 409）。失败的输入同样写一条固定的失败说明，使水位前进。
2. **读取侧**：`GET /api/threads/{id}/messages` 在同一个读事务里返回消息行与 `last_event_seq`；运行快照（`GET /api/runs/{id}`）带 `as_of_seq`。客户端按唯一的顺序水合：取快照 → 把历史协议消息从创建消息起全量重放 → 以水位订阅 → 丢弃编号不大于水位的事件与响应。
3. **去重规则**：客户端丢弃编号不大于已应用水位的全部事件；`Message.seq` 只用于排序，不作游标。
4. **窗口与重同步**：保留窗口有界（默认每项目 5000 条或 7 天，取先到者）。窗口是项目级的，而多条流共用项目内编号，所以缺口判据必须**按流**计算：运行流与线程流各取「保留窗口内该运行或线程最早的事件编号」；项目流不做重放（订阅时从当前最新编号开始，状态经队列与提案接口获取）。若客户端水位小于该起点减一，服务端先发一条 `resync.required`（带该起点编号）；客户端丢弃本地处理器状态，按运行、步骤与消息接口重建界面，并以 `max(新拿到的 last_event_seq, 起点编号 − 1)` 作为续接点。
5. **身份变化**：当前使用的密钥（身份）变化时，客户端关闭并重建事件流，并重新获取按查看者计算的卡面状态。
6. **项目流**：提案状态、项目指针或运行状态变化时发 `proposal.updated` 或 `run.updated`；客户端收到后重新获取队列、运行状态与按查看者计算的卡面状态。事件只带服务端事实与 `eligible_approvers`，**不带按查看者裁剪的数据**。

**顺序保证**：同一运行的事件按编号顺序送达；一条 `a2ui` 事件内的消息按序排列。客户端必须顺序处理。

## 资源上限

| 项 | 取值 | 超出时 |
|----|------|--------|
| 每进程并发连接 | 64 | 503 |
| 每项目并发连接 | 16 | 429 |
| 单条连接寿命 | 30 分钟，到期前 60 秒发 `stream.closing` | 客户端自动重连并按水位续传 |
| 空闲超时 | 300 秒无订阅者 | 释放订阅；运行本身继续 |
| 单事件体积 | 1 MB | 超出的数据改走工件引用（`artifacts`），事件只带引用 |
| 每事件消息数 | 32 条协议消息 | 拆成多条 `a2ui` 事件 |

上限有测试：第 65 个进程级连接、第 17 个项目级连接必须被拒。

## 事件类型

| `event` | 流 | `data` 字段 | 何时发出 |
|---------|----|-------------|----------|
| `run.started` | 运行、项目 | `run_id, title, kind, trigger, total_steps?` | 运行受理（`queued`） |
| `plan.proposed` | 运行 | `run_id, plan{goal, steps[], tools[], impact, estimates}` | 计划预览出现（`planning`）；`estimates` 全部是估计值 |
| `run.resumed` | 运行、项目 | `run_id, from_step, reason` | 开始执行、批准后继续、从这里继续、预算恢复 |
| `step.started` | 运行 | `run_id, step, title` | 某一步开始 |
| `tool.called` | 运行 | `run_id, step, tool_name, risk_level, args` | 工具被调用；`args` 已脱敏且只含标识符 |
| `tool.completed` | 运行 | `run_id, step, tool_name, status, duration_ms, result_ref?` | 工具返回；`status` 为 `completed`/`failed`/`denied` |
| `step.finished` | 运行 | `run_id, step, status, duration_ms, conclusion, result{}, artifacts[], attempts, skip_reason?, at` | 某一步结束（完成、部分完成、失败、已跳过、已停止）；`conclusion` 里的数字来自 `result` |
| `a2ui` | 运行 | `run_id, step, messages: [协议消息…]` | 某一步的产物卡片（A2UI v1.0 的 agent → 渲染端消息） |
| `thread.message` | 运行、线程 | `thread_id, message_id, seq, role, kind, text, sources, through_event_seq` | 输入旁路的一问一答，**整段**下发（服务端已完成占位符填充与校验） |
| `approval.required` | 运行、项目 | `run_id, step, proposal_id, kind, risk, what, impact{}, basis{from_step, excluded, evidence_refs, evidence_version}, timeout{stop_at}, options[], eligible_approvers[], at` | 运行在 L2/L3 步骤之前暂停；三问的服务端字段齐全 |
| `run.suspended` | 运行、项目 | `run_id, reason: awaiting_approval, step, proposal_id, stop_at` | 进入 `waiting_approval` |
| `run.paused` | 运行、项目 | `run_id, reason: budget_exhausted、budget_unknown 或 no_progress, step, at` | 预算用满、用量未知或长时间无进展，在安全点暂停 |
| `run.handed_off` | 运行、项目 | `run_id, step, required_role, at` | 转人工；进入 `handed_off`，出现在「需要你」 |
| `replan.started` | 运行 | `run_id, from_step, change_note` | 「改一下」之后按新参数重新计划 |
| `proposal.updated` | 运行、项目 | `proposal_id, state, evidence_version, decided_by?, eligible_approvers[], at` | 提案状态或依据版本变化；各客户端据此重新获取卡面状态 |
| `run.updated` | 运行、项目 | `run_id, status, cursor, needs_you: bool, at` | 运行状态变化；驱动任务队列与「需要你」计数。`needs_you` 是运行级事实（取值见下） |
| `usage.updated` | 运行 | `run_id, steps_done, steps_skipped, duration_ms, prompt_tokens, completion_tokens, cost, missing_usage` | 每一步结束；成本条据此更新 |
| `judgment.made` | 运行 | `run_id, step, purpose, question, answer, probability, applied, at` | 决策模型完成一次判断；`applied` 为真表示自动生效（可撤销） |
| `run.finished` | 运行、项目 | `run_id, status: completed, partial, failed, stopped, stop_reason?, summary{}, at` | 运行结束；`summary` 为结束小结的数据 |
| `resync.required` | 全部 | `first_available_seq` | 客户端水位早于保留窗口 |
| `stream.closing` | 全部 | `reason` | 连接即将到期 |
| `error` | 全部 | `code, message, details?` | 协议或处理错误 |

超过配置时长没有任何事件即触发无进展暂停（`run.paused`，原因 `no_progress`）。

## 典型序列（一次需要审批的运行）

```text
run.started
run.resumed (from_step=1, reason=start)
step.started (3)
tool.called
step.finished (completed, result={found:33, skipped:0}, artifacts=[…])
a2ui            ← 产物卡片：ClassTable、QualityReport，数据由服务端写入
usage.updated
approval.required (step=5, risk=L2, stop_at=14:21)
run.suspended   (awaiting_approval)
… 用户「批准并继续」 …
proposal.updated (approved)
run.resumed (from_step=5, reason=approved)
step.started (5)  ← 以批准者身份执行该步骤一次
step.finished (completed)
run.finished (completed, summary={…})
```

「改一下」时：`proposal.updated (revised)` → `replan.started` → 新的 `step.finished`（重算的差异与质量）→ `approval.required`（`evidence_version` 递增）→ `run.suspended`。「拒绝」「超时」「用户停止」时：`run.finished (stopped)`，后续步骤各有 `step.finished (skipped)`。从这里继续：`run.resumed (from_step=5, reason=continue)` → 重新校验依据 → `approval.required` → `run.suspended`。


## 流的归属

每个事件只写一次；它属于哪些流由事件类型决定，而不是分别投递：

| 事件类型 | 运行流 | 项目流 |
|----------|--------|--------|
| `run.started`、`run.suspended`、`run.paused`、`run.resumed`、`run.finished`、`run.handed_off`、`run.updated`、`approval.required` | 是 | 是 |
| `plan.*`、`step.*`、`tool.*`、`a2ui`、`replan.*`、`usage.updated`、`judgment.made`，以及不属于上一行的其余 `run.*` | 是 | 否 |
| `proposal.updated` | 提案挂在某次运行上时是 | 是 |
| `thread.message` | 该线程所属的运行 | 否 |

项目流不重放；运行流与线程流按「保留窗口内该流最早的事件」判断缺口。回放夹具取的是运行流。

## 「需要你」的取值

| 运行状态 | `needs_you` |
|----------|-------------|
| `queued`、`running`、`replanning` | 否 |
| `planning` | 是（等你开始执行或先改计划） |
| `waiting_approval` | 是（等你拍板） |
| `paused` | 是（等你继续或处理预算） |
| `handed_off` | 是（等你接手或放弃） |
| `stopped`（超时、用户停止）、`failed` | 是（等你从这里继续、重试或放弃） |
| `stopped`（被拒绝、被取消）、`completed`、`partial` | 否 |

「需要你」计数（侧栏入口与运行条上的徽标数）= `needs_you` 为真的运行数；队列里「已暂停」单列一组，但计入该计数。

## 追加要求按运行状态的处理

见 [plan.md](../plan.md) §输入旁路按运行状态的处理；那张表并入运行状态机的表驱动测试。