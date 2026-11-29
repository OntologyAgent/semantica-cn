---
work_package_id: WP10
title: 持久化事件日志与事件流传输
dependencies:
- WP02
- WP03
- WP04
requirement_refs:
- FR-071
- FR-072
- FR-120
- NFR-003
- NFR-004
- NFR-010
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T052
- T053
- T054
- T055
- T056
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/eventbus.py
create_intent:
- semantica/workbench/eventbus.py
- semantica/workbench/services/stream.py
- semantica/workbench/routes/events.py
- workbench/src/api/sse.ts
- tests/workbench/test_event_log.py
- tests/workbench/test_stream_limits.py
- tests/workbench/test_resync.py
execution_mode: code_change
owned_files:
- semantica/workbench/eventbus.py
- semantica/workbench/services/stream.py
- semantica/workbench/routes/events.py
- workbench/src/api/sse.ts
- workbench/tests/api/**
- tests/workbench/test_event_log.py
- tests/workbench/test_stream_limits.py
- tests/workbench/test_resync.py
priority: P1
role: implementer
tags:
- M1
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP10 – 持久化事件日志与事件流传输

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `python-pedro`
- **Role**: `implementer`
- **Agent/tool**: `zcode`

If no profile is specified, run `spec-kitty agent profile list` and select the best match for this work package's `task_type` and `authoritative_surface`.

---

## ⚠️ IMPORTANT: Review Feedback

**Read this first if you are implementing this task!**

- **Has review feedback?**: Check the `review_ref` field in the event log (via `spec-kitty agent tasks status` or the Activity Log below).
- **You must address all feedback** before your work is complete. Feedback items are your implementation TODO list.
- **Report progress**: As you address each feedback item, update the Activity Log explaining what you changed.

---

## Review Feedback

*[If this WP was returned from review, the reviewer feedback reference appears in the Activity Log below or in the status event log.]*

---

## Markdown Formatting

Wrap HTML/XML tags in backticks: `` `<div>` ``, `` `<script>` ``
Use language identifiers in code blocks: ````python`,````bash`

---

## Objectives & Success Criteria

本工作包让「运行的过程」能被持续看见，自身**没有可见界面**（只交付一个前端传输模块 `sse.ts`，不需要演示）：事件先落库再下发、编号永不回退；三个流（运行流、线程流、项目流）按 `contracts/sse-events.md` 的归属表分发；断线、重启与保留窗口清理之后可以按水位续传或显式重同步；连接经鉴权并有上限；前端用带鉴权头的流式读取客户端订阅。

完成即满足：

- 第 65 个进程级连接被拒（503）、第 17 个项目级连接被拒（429）；连接到期前 60 秒收到 `stream.closing`；心跳每 15 秒一条；不带密钥订阅被拒（401），密钥不进地址。
- 事件只写一次、先落库再下发：回滚的事务里写的事件不会被任何订阅者收到；编号来自每项目的持久计数器，重启与清理旧事件之后都不回退。
- 三个流按归属表分发，归属由事件类型决定而不是分别投递（表驱动测试对照 `contracts/sse-events.md` §流的归属）；项目流不重放，订阅时从当前最新编号开始。
- 客户端水位早于该流在保留窗口内的起点时，先收到带起点编号的 `resync.required` 再续传；别的会话把项目级窗口推过本流的水位时不误触发重同步。
- `workbench/src/api/sse.ts` 用 `fetch` 加 `ReadableStream`（不用原生 `EventSource`）：按水位续传、丢弃编号不大于已应用编号的事件、收到 `resync.required` 时回调、身份变化时重建流；去掉水位去重规则必须变红。
- `pytest tests/workbench/test_event_log.py tests/workbench/test_stream_limits.py tests/workbench/test_resync.py -q` 通过，`npm run test` 中 `sse.ts` 的去重与续传用例通过。

对应需求：FR-071、FR-072、FR-120、NFR-003、NFR-004、NFR-010。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-09、Engineering Alignment 的 I-14、I-15、「事件流与重连」序列图、Technical Context 的 Performance Goals（事件流首事件不超过 1 秒）、Risks 的 R-6、R-17、R-18；`data-model.md` 的 Entity 13（EventLog 的字段与三条不变量）与 Entity 12 的 `Thread`；`contracts/sse-events.md` 全文（连接、帧格式、水位与重同步、资源上限、事件类型表、流的归属、「需要你」取值表）；`contracts/rest-api.md`（草案 5）的「约定」；`research.md` 的 R11 之 X-10、X-17、X-24，D-T15、D-T23、D-T33，以及对抗性证据的 R-08；`quickstart.md` 的「陷阱速查」；`tasks/WP09-run-engine-core.md` 的 `hooks.py` 一节（`EventSink.emit(conn, event)` 就是交给本包落库的入口）。

WP02 已交付 `repositories/event_log.py`（`append` 在同一事务里分配编号并写入、`since`、`earliest_seq`、`latest_seq`、`prune`——只删事件行）与 `001_init.sql` 的 `event_counters`、`event_log` 两张表；WP03 已交付 `auth.current_identity`；WP04 已交付 `workbench/src/security/keys.ts`（`getActiveKey()`、`subscribe(listener)`）、`workbench/src/api/client.ts`（`ApiError`）与前端测试基座（Node 内置 test runner：`node --import tsx --import ./tests/setup/dom.mjs --test`）。本包这样接上：各业务包在自己的立即事务里调用本包的 `EventBus.publish(conn, …)` 写事件；WP09 的引擎经 WP11 的 `EventSink` 实现走到这里；本包不自己建表、不改 WP02 的仓储。

硬性约束：

- **事件只写一次**：它属于哪些流由事件类型决定（归属表），不是分别投递。载荷只含服务端事实，不带按查看者裁剪的数据。
- **编号来自每项目的持久计数器**：由 WP02 的 `append` 分配；保留窗口清理旧事件时不触碰 `event_counters`。
- **先落库再下发**：`publish` 一定在调用方的立即事务内执行；分发只读已提交的行。
- **缺口判据按流计算**（窗口是项目级的）：运行流与线程流各取「保留窗口内该流最早的事件编号」；客户端水位小于它减一时先发 `resync.required`；续接点取水位与起点减一中的较大者。项目流不重放。
- **资源上限**（`contracts/sse-events.md`）：每进程并发连接 64（超出 503）、每项目 16（超出 429）、单连接寿命 30 分钟（到期前 60 秒发 `stream.closing`）、空闲 300 秒释放订阅（运行本身继续）、单事件 1 MB（超出改走工件引用）、每事件 32 条协议消息（超出拆成多条 `a2ui` 事件）。关闭缓冲。
- **密钥只走请求头**：不用原生 `EventSource`（它不能带请求头，容易诱导把密钥放进地址）；一次性短期票据只是备选，本包不实现。
- 转发帧（`resync.required`、`stream.closing`、`error`）由传输层产生，不落库、不带 `id:`，不推动客户端的水位。
- 开闭原则：新增文件落在归属清单内；不改 `app.py`（路由自动发现）、不改 WP02 的仓储与 WP09 的文件；前端只新增 `src/api/sse.ts` 与 `tests/api/**`。仓库工程规范：惰性导入、测试按模块运行、Conventional Commits、环境用 `uv`。夹具与文档不使用真实企业名、真实单号（C-004）。

本工作包**不做**：事件的内容与业务语义（谁产生谁负责）；引擎事件到契约事件的翻译（WP11 的 `services/run_events.py`）；线程与消息的读写接口及界面水合顺序（WP20）；运行快照接口（WP11）；回放夹具的导出（WP18）；票据方案；任何界面。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP02、WP03、WP04（须已合并），随后即可开始：

```bash
spec-kitty agent action implement WP10 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T052 – `eventbus.py`：先落库再下发、归属表与有界保留

- **Purpose**: 事件日志是任务台、队列与回放的共同事实源；写入口只有一个，编号与归属都在这里定。
- **Steps**:
  1. `semantica/workbench/eventbus.py` 的归属表 `STREAMS`：把 `contracts/sse-events.md` §流的归属 表达为数据（事件类型 → 进运行流、进项目流），`thread.message` 单列规则（见 T053 第 3 步）；`streams_for(event_type, stream_id) -> StreamMembership`。
  2. `EventBus.publish(conn, *, project_id, event_type, payload, stream_id=None, at) -> int`：在调用方的立即事务内执行——事件类型必须在契约的事件类型表里（未登记的类型抛错，防止拼错的事件名悄悄进库）；载荷序列化成单行 JSON 后不超过 1 MB（超出抛 `EventTooLarge`，由调用方改成只带工件引用）；`a2ui` 事件的 `messages` 不超过 32 条（超出抛错，并提供 `chunk_messages(messages, size=32)` 供调用方拆成多条事件）；随后经 WP02 的 `EventLogRepository.append` 分配编号并写入，返回编号。`publish_all(conn, *, project_id, events, at) -> list[int]` 在同一事务里写多条，编号连续。
  3. 提交后的分发：每个有订阅者的（项目, 流键）一条「尾随」任务，每 `poll_interval`（默认 100 毫秒，可配置）用一条独立的读连接取编号大于已发编号的事件，按序推给订阅者。写入方不需要在提交之后通知，所以不存在「提交前分发」（WAL 下别的连接看不到未提交的行）。
  4. `subscribe(project_id, *, kind, stream_id, last_event_id=None, clock=None) -> Subscription`：打开时确定起点（规则在 T053），之后按编号顺序产出已提交的事件；`run_stream(project_id, run_id) -> list[EventRow]` 导出某个运行流的全部保留事件（WP18 的回放夹具取运行流）。
  5. 有界保留 `prune(conn, project_id, *, now) -> int`：每项目默认 5000 条或 7 天，取先到者——删除编号不大于「最新编号减 5000」的事件，以及 `created_at` 早于 7 天的事件。只调用 WP02 的 `prune`，**不触碰 `event_counters`**；在启动时与每写入若干条（如 100 条）之后触发。
  6. `tests/workbench/test_event_log.py`：(a) 同一事务写 N 条，编号连续且等于计数器的值；回滚的事务里写的事件不存在，订阅者收不到；(b) 关闭后重新打开（模拟重启），下一条编号继续递增；(c) 写入超过 5000 条并清理后，窗口内恰好是最新 5000 条，`event_counters.last_seq` 不变，下一条编号是原最大值加 1；(d) 归属表与契约逐类型对照（金标表抄自 `contracts/sse-events.md`，多一类少一类都变红）；(e) 未登记的事件类型、超过 1 MB 的载荷、超过 32 条消息的 `a2ui` 事件都被拒；(f) 从提交到订阅者收到不超过 1 秒。
- **Files**: `semantica/workbench/eventbus.py`、`tests/workbench/test_event_log.py`
- **Parallel?**: 本包其余子任务都依赖它。
- **Notes**: `poll_interval` 的默认值由实现者实测后定，判定标准是「从提交到首个订阅者收到不超过 1 秒」。清理参数（5000 与 7 天）是可配置的保留策略对象，默认值照契约。归属表更新时金标测试会变红，这是有意的：契约变了，代码必须跟着变。
- **验证**: `pytest tests/workbench/test_event_log.py -q` 通过；把 `prune` 改成同时重置 `event_counters` 后「清理后编号不回退」用例必须变红；把「在调用方事务内写入」改成自己开事务提交后「回滚的事务里写的事件收不到」用例必须变红；从归属表删掉 `run.updated` 后金标对照用例必须变红。

### Subtask T053 – `services/stream.py`：订阅、续传、按流的缺口判据与资源上限

- **Purpose**: 长连接的三件事——从哪里开始、发什么、什么时候关——集中在一个进程级的枢纽里，接口层只做鉴权与转写。
- **Steps**:
  1. `semantica/workbench/services/stream.py` 的 `StreamLimits`（上文的六个数字）与 `StreamHub`（进程级）：`open(project_id, kind, stream_id, *, last_event_id, now) -> Subscription`，超限抛 `StreamRefused(status, code)`；`frames(subscription, *, clock) -> Iterator[bytes]`；`close(subscription)`。计数在 `open` 里原子地判定并占用，连接结束或超时时释放。
  2. 起点判定（`kind` 为 `run` 或 `thread`）：`start` 是保留窗口内该流最早的事件编号。给了水位且 `last_event_id < start − 1` → 先发一条 `resync.required`（`first_available_seq = start`），从 `max(last_event_id, start − 1)` 续接；该流在窗口内没有任何事件时不触发重同步，从 `max(last_event_id, 项目窗口起点 − 1)` 续接；没给水位则从当前最新编号开始，不重放。`kind` 为 `project`：不重放，打开时把游标定在当前最新编号。
  3. 流的筛选条件：`thread.message` 的 `stream_id` 写线程标识；运行流是 `stream_id IN (运行标识, 该运行的线程标识)`（线程标识取自 `runs.thread_id`，订阅时解析一次）；线程流是 `stream_id = 线程标识`；项目流是事件类型属于归属表的项目流集合。运行、线程与项目的定位用只读查询（表由 WP02 建好）；WP20 交付线程仓储之后可以改成调用它，属可选重构。
  4. 帧格式：`id: <编号>`、`event: <类型>`、`data: <单行 JSON>`、空行；所有事件带 `at`。转发帧 `resync.required`、`stream.closing`、`error` 不落库也不带 `id:`。
  5. 心跳与寿命：每 15 秒一条注释帧 `: ping`（该间隔内发过事件则顺延）；连接寿命 30 分钟，到期前 60 秒发 `stream.closing`（`reason` 为寿命到期），到期即结束生成器；300 秒没有读取者的订阅被释放，运行本身继续。
  6. 所有的计时与等待经注入的时钟（`now()`、`sleep()`）；测试用「一调用就推进指定秒数」的假时钟，不需要真的等待。
  7. `tests/workbench/test_stream_limits.py`：在 `StreamHub` 上直接开第 65 个连接被拒、同项目第 17 个被拒而另一项目仍可打开；假时钟推进 29 分钟后下一帧是 `stream.closing`，推进到 30 分钟生成器结束；每 15 秒恰有一条心跳；300 秒无读取者后订阅被释放。
- **Files**: `semantica/workbench/services/stream.py`、`tests/workbench/test_stream_limits.py`
- **Parallel?**: 依赖 T052。
- **Notes**: 「别的会话把项目级窗口推过本流水位时不误触发」是 X-24 的教训：判据只看本流在窗口内的事件，不看项目级窗口起点；这一条的用例放在 T056。该流在窗口内没有事件时不触发重同步，依据是契约的「按流计算」——它分不清「没有新事件」与「新事件已被全部清理」，后者的影响见 Risks。
- **验证**: `pytest tests/workbench/test_stream_limits.py -q` 通过；把进程上限从 64 改成不检查后「第 65 个被拒」用例必须变红；把到期通知的提前量去掉后「到期前 60 秒收到 `stream.closing`」用例必须变红。

### Subtask T054 – `routes/events.py`：三个 SSE 端点

- **Purpose**: 把枢纽接到 HTTP 上：鉴权、水位、错误形态与响应头都在这一层定下来。
- **Steps**:
  1. `semantica/workbench/routes/events.py`：`router` 带 `dependencies=[Depends(current_identity)]`，暴露 `GET /api/runs/{run_id}/events`、`GET /api/threads/{thread_id}/events`、`GET /api/projects/{project_id}/events`；运行或线程不存在返回 404。
  2. 水位：请求头 `Last-Event-ID` 优先，其次是查询参数 `last_event_id`；不是非负整数返回 400。路由只声明 `last_event_id` 这一个查询参数，不接受任何形式的密钥参数——带了也不认，没有请求头就是 401。
  3. 流开始之前的拒绝返回 JSON 的统一错误形态（401、403、404、429、503）；流开始之后的错误用 `error` 事件帧（`code`、`message`、`details`）然后关闭。
  4. 响应：`StreamingResponse`，`Content-Type: text/event-stream; charset=utf-8`，`Cache-Control: no-cache, no-store`，`X-Accel-Buffering: no`；每帧写出后立即刷新。生成器在 `finally` 里释放订阅与连接计数——客户端断开也必须释放。
  5. `tests/workbench/test_resync.py` 的接口部分：未带密钥 401、带错密钥 401、不存在 404、水位不是整数 400；带了密钥查询参数而没有请求头仍然 401，且访问日志与请求路径里没有密钥明文；三个端点的响应头齐全。
- **Files**: `semantica/workbench/routes/events.py`、`tests/workbench/test_resync.py`
- **Parallel?**: 依赖 T053。
- **Notes**: 上限的 HTTP 层验证（第 65 个 503、第 17 个 429）放在 T056：需要同时保持多条连接，用真实端口上的服务器线程加保持打开的流式请求来做；若 `TestClient` 实测能保持多条并发流，也可以用它——判定标准只看两个数字都在 HTTP 层被验证。两个端点的路径参数名与 `contracts/openapi.yaml` 一致（`run_id`、`thread_id`、`project_id`）。
- **验证**: `pytest tests/workbench/test_resync.py -q -k "route or auth"` 通过；把 `Depends(current_identity)` 去掉后「未带密钥 401」用例必须变红；把 `finally` 里的释放去掉后连接计数用例必须变红。

### Subtask T055 – `workbench/src/api/sse.ts`：带鉴权头的流式读取客户端

- **Purpose**: 浏览器一侧只有一个地方碰事件流；水位、去重、重同步与身份变化都在这里处理一次，界面不再各写一套。
- **Steps**:
  1. `workbench/src/api/sse.ts` 导出 `openEventStream(options) -> { close(), setWatermark(n) }`。请求：`fetch(url, { headers: { "X-API-Key": getActiveKey(), Accept: "text/event-stream", "Last-Event-ID": String(水位) }, signal })`——水位大于 0 才带 `Last-Event-ID`；密钥经 WP04 的 `getActiveKey()` 在内存里取，**绝不拼进地址**。
  2. 读取与解析：`response.body.getReader()` 加 `TextDecoder` 增量解码；帧解析器处理跨块的半帧、LF 与 CRLF、多行 `data`（以换行拼接）、注释行（`: ping`，忽略）。禁止使用原生 `EventSource`。
  3. 去重与回调：维护已应用的水位，丢弃 `id` 不大于水位的事件；`onEvent({ id, type, data, at })` 严格按编号顺序**同步**回调（FR-072 的线程处理器依赖顺序处理）。`resync.required` → `onResync(first_available_seq)`；`stream.closing` → `onClosing(reason)`；`error` → `onError({ code, message, details })`。
  4. 续传：服务端关闭连接或网络断开时按退避自动重连，并用当前水位作 `Last-Event-ID`；`setWatermark(n)` 只升不降（界面重建后把新的快照水位交给它）。
  5. 身份变化：订阅 WP04 `security/keys.ts` 的 `subscribe`；当前生效的密钥与本条连接使用的密钥不同时，关闭连接、回调 `onIdentityChanged()`，不自动重连——由界面重建流并重新获取按查看者计算的数据。
  6. `workbench/tests/api/sse.test.ts`：用假的 `fetch`（返回由编码好的块拼成的 `ReadableStream`，不发网络请求）覆盖：跨块半帧被正确拼回；去重（喂入编号 5、6、6、7，`onEvent` 只收到 5、6、7）；`resync.required` 触发回调且不推进水位；断开后带着水位重连；密钥变化后不自动重连；请求头里有密钥而请求地址里没有；源码里不出现 `EventSource`。
- **Files**: `workbench/src/api/sse.ts`、`workbench/tests/api/sse.test.ts`
- **Parallel?**: 是——只依赖 WP04 的 `keys.ts` 与测试基座，可同后端并行起草；联调在 T056。
- **Notes**: 测试运行器与写法照 WP04（Node 内置 test runner，`node --import tsx --import ./tests/setup/dom.mjs --test`）；若 WP04 最终启用了别的运行器，以它的单文件运行方式为准，并在活动日志写明。类型上导出事件与选项的接口，供 WP11、WP20、WP22 直接复用。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/api/` 通过；把 `sse.ts` 里的去重判断删掉后「喂入 5、6、6、7 只收到 5、6、7」用例必须变红（改完撤回）；把 `fetch` 换成原生 `EventSource` 后「源码里不出现 `EventSource`」用例必须变红。

### Subtask T056 – 跨进程与多会话场景、既有测试

- **Purpose**: 「断线、重启、清理之后不重复不缺失」只能靠端到端的场景来证明：真的强杀、真的多条连接、真的越过保留窗口。
- **Steps**:
  1. 事件中途重启：子进程在临时工作区里写事件并在提交若干条之后对自己发 `SIGKILL`（复用 WP01 `conftest.py` 的重启辅助，接口不够时在测试文件内自带最小的启动函数）；父进程重新打开工作区、以已收到的最大编号为水位订阅，收到的恰好是其后的全部已提交事件——不重复、不缺失。
  2. 第二个标签页：两个订阅带着不同的水位打开同一个运行流，各自收到的都是完整、有序、按水位续上的序列。
  3. 水位早于保留窗口：给运行流写入超过保留上限的事件后，带旧水位订阅，第一帧是 `resync.required` 且 `first_available_seq` 等于该流在窗口内的起点；随后的续接点不小于「起点减一」。
  4. 别的会话推过本流水位：同一项目里另一个运行写入大量事件，把项目级窗口推过本流的客户端水位；本流在窗口内的事件与客户端水位连续，重连时**不**收到 `resync.required`，也没有事件缺失。
  5. 上限的 HTTP 层验证：用真实端口上的服务器线程（或经实测可行的 `TestClient`）保持连接——同项目第 17 个请求得到 429 的 JSON 错误，进程内第 65 个得到 503；关闭其中一条后下一条可以成功。
  6. 既有测试不受影响：`pytest tests/workbench/guard -q`；`cd workbench && npm run test`（WP04 的用例仍然通过）；前端联调——起真实应用后用 `sse.ts` 订阅一个运行流，在 Node 测试里只做假 `fetch` 的单元验证，真实联调留给 WP11 的端到端用例。
- **Files**: `tests/workbench/test_resync.py`、`tests/workbench/test_event_log.py`、`tests/workbench/test_stream_limits.py`
- **Parallel?**: 依赖 T052 至 T055。
- **Notes**: 第 4 步的构造要小心：本流必须在客户端水位之后有新事件，才能证明「没有缺失」。三个场景里用的事件类型取契约里已有的名字，载荷用虚构数据。
- **验证**: `pytest tests/workbench/test_resync.py tests/workbench/test_stream_limits.py -q` 通过；把缺口判据改成项目级窗口起点后「别的会话推过水位不误触发」用例必须变红；把续接点改成只用水位后「越过保留窗口后从起点续接」用例必须变红；把连接计数改成非原子之后上限用例必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/test_event_log.py tests/workbench/test_stream_limits.py tests/workbench/test_resync.py -q
pytest tests/workbench/guard -q
cd workbench && npm ci && npm run test
cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/api/
```

夹具与数据：后端全部用 `tmp_path` 下的临时工作区与三个预置身份；事件类型取契约里已有的名字，载荷是虚构数据；时间经假时钟推进，不 `sleep`；子进程用例的子脚本只导入工作台的公开入口。前端用假的 `fetch` 与 `ReadableStream`，不发网络请求。不含真实企业名、真实单号。

既有测试不受影响：`tests/workbench/guard` 的两道守卫必须仍然通过——`eventbus.py`、`services/stream.py`、`routes/events.py` 不导入任何 `semantica.*` 内部模块；`npm run test` 里 WP04 的用例仍然通过。真实浏览器里的流式读取由 WP11 的端到端用例覆盖，本包不启动浏览器。

## Risks & Mitigations

- **同一批协议消息既在历史里又在事件日志里，重复投喂会让渲染库抛完整性错误或静默覆盖旧值**（R-17）→ 水位衔接：`sse.ts` 丢弃编号不大于水位的全部事件；去重规则有用例，去掉即变红；消息行的水位由 WP20 落实。
- **重同步判据取项目级窗口起点时，别的会话一活跃就恒满足**（X-24）→ 判据按流计算，续接点取水位与起点的较大者；有「不误触发」的用例。
- **残留缺口：某流在客户端离线期间的事件被全部清理、此后再无新事件** → 契约的按流判据分不清「没有新事件」与「新事件已被清理」，此时客户端收不到重同步信号。缓解：界面水合一律以接口快照的 `as_of_seq` 为准，项目流事件会触发重取；若实测复现，登记为后续决策（给每个流保留一个不清理的「流头」）。
- **SSE 被中间层缓冲或连接失控**（R-6）→ 关闭缓冲的响应头与逐帧刷新、心跳、连接数与寿命上限；上限在 HTTP 层验证。
- **原生事件源不能带请求头，诱导把密钥放进地址**（X-10）→ 用 `fetch` 加 `ReadableStream`；源码检查与「地址里没有密钥」的用例。
- **前端测试运行器与计划不一致**（WP04 归属清单里有 `vitest.config.ts`，计划写的是 Node 内置 test runner）→ 照 WP04 的实际配置运行单文件，并在活动日志写明用的是哪一个。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/test_event_log.py tests/workbench/test_stream_limits.py tests/workbench/test_resync.py -q` 全绿；`cd workbench && npm run test` 全绿。
- [ ] `pytest tests/workbench/guard -q` 通过；归属清单之外没有被改动的文件。
- [ ] 归属表、资源上限、帧格式与 `contracts/sse-events.md` 逐项一致（由金标对照测试证明）；`sse.ts` 不使用 `EventSource`，密钥不出现在地址里。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号。
- [ ] 本工作包没有可见界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 先自己跑一遍变异验证：去掉 `sse.ts` 的去重、把缺口判据改成项目级、让 `prune` 重置计数器、去掉路由上的鉴权依赖——每一个都必须让对应用例变红。
2. `EventBus.publish` 是否只能在调用方的事务内工作；有没有任何路径在提交之前分发。
3. 上限的六个数字是否都落在 `StreamLimits` 一处，并且第 65 与第 17 两个数字是在 HTTP 层验证的。
4. 转发帧是否不落库、不带 `id:`；`thread.message` 的流筛选是否与契约一致。
5. `git diff 5795ba505800a65343704a1c8daeb8a7125a7f03 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench' ':!workbench'` 没有输出。

## Activity Log

> **CRITICAL**: Activity log entries MUST be in chronological order (oldest first, newest last).

### How to Add Activity Log Entries

**When adding an entry**:

1. Scroll to the bottom of this Activity Log section
2. **APPEND the new entry at the END** (do NOT prepend or insert in middle)
3. Use exact format: `- YYYY-MM-DDTHH:MM:SSZ – agent_id – <action>`
4. Timestamp MUST be current time in UTC (check with `date -u "+%Y-%m-%dT%H:%M:%SZ"`)
5. Agent ID should identify who made the change (claude-sonnet-4-5, codex, zcode, etc.)

- 2026-11-29T13:20:12Z – system – Prompt created.

---

### Updating Status

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task <WPID> --to <status>` to change WP status.
