---
work_package_id: WP20
title: 线程、输入旁路与消息水位（后端 + 输入框组件）
dependencies:
- WP10
- WP19
requirement_refs:
- FR-070
- FR-071
- FR-072
- FR-078
- FR-082
- FR-112
- FR-120
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T110
- T111
- T112
- T113
- T114
- T115
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: semantica/workbench/services/thread.py
create_intent:
- semantica/workbench/services/thread.py
- semantica/workbench/repositories/threads.py
- semantica/workbench/routes/threads.py
- workbench/e2e/composer.spec.ts
- tests/workbench/services/test_thread_service.py
- tests/workbench/routes/test_threads.py
- tests/workbench/test_message_watermark.py
execution_mode: code_change
owned_files:
- semantica/workbench/services/thread.py
- semantica/workbench/repositories/threads.py
- semantica/workbench/routes/threads.py
- workbench/src/features/console/composer/**
- workbench/src/features/console/thread/**
- workbench/tests/console/composer/**
- workbench/tests/console/thread/**
- workbench/e2e/composer.spec.ts
- tests/workbench/services/test_thread_service.py
- tests/workbench/routes/test_threads.py
- tests/workbench/test_message_watermark.py
priority: P1
role: implementer
tags:
- M2
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP20 – 线程、输入旁路与消息水位（后端 + 输入框组件）

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `frontend-freddy`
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

本工作包让每个运行有一条线程：保存用户在输入旁路里说的话与助手的回答；消息、下发的协议消息与事件水位持久化；同一线程同时只处理一条输入；输入按运行状态处置；输入框组件按状态变化。**有界面，开发完成后向用户演示并留档。** 完成即满足：

- 同一线程并发两条输入，一条 202、一条 409；处理期间不丢也不重复。
- `a2ui` 事件与携带同一批协议消息的消息行在同一事务写入（没有助手说明时也写一条空说明的消息）；没有消息行的产物卡片批次被拒。
- 历史消息与保留窗口重叠时重放零错误、卡片与数据一致；去掉「丢弃编号不大于水位」的去重规则必须变红。
- 失败的输入也写一条固定的失败说明，使水位前进，之后仍可继续输入。
- 「输入旁路按运行状态的处理」一表逐行有用例；`classify_intent` 可注入，默认实现为「按追问处理并提示用户可以改」。
- 输入框：Enter 发送、Shift+Enter 换行；「跟进」是这一屏的实心按钮，审批卡出现时让给「批准并继续」；任务台没有聊天记录流。

对应需求：FR-070、FR-071、FR-072、FR-078、FR-082、FR-112、FR-120、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：

- `plan.md`：Architecture 的「输入旁路按运行状态的处理」与「事件流与重连」；IC-09 的线程部分；不变量 I-14、I-15；Key Tradeoffs 的「事件续传」「对话形态」；Risks 的 R-17；Test Strategy 的「断线续传」。
- `contracts/rest-api.md`：「线程（输入旁路）」一节，以及「关键请求/响应形态」里 `GET /threads/{id}/messages` 的样例。
- `contracts/sse-events.md` 全文：「水位、重连与重同步」的写入侧、读取侧、去重规则与窗口重同步；`thread.message` 的字段。
- `contracts/a2ui-catalog.md`：「数字纪律」（助手文本整段下发与 `sources`）与「渲染安全策略」。
- `data-model.md`：Entity 13–15（Thread、Message、EventLog）。
- `research.md`：§对抗性证据的 F-11、R-13、R-28；§人在环上返工的 H-08、H-09；R11 的 X-17；D-T21、D-T23、D-T33、D-T37。
- `spec.md`：FR-070–FR-072、FR-078、FR-082、FR-112、FR-120、FR-124、C-010；US4 的验收场景 9。
- `quickstart.md`：M2 的步骤 7，以及「陷阱速查」里关于续传游标与事件源的两条。
- 只读参考（不复制进仓库）：`/Users/luofisher/ToolsChain/UI Design/skill/ai-admin-ui/references/agent-interaction-design.md` 的 §3.3「成本条与输入旁路」、§4.1、§11 里关于焦点与播报的两条。

**依赖的工作包已交付什么、本包如何接上**：

- WP10：`eventbus.py`；`workbench/src/api/sse.ts`（带鉴权头的流式读取、按水位续传、丢弃编号不大于已应用编号的事件、`resync.required` 的回调、身份变化时重建流）；`routes/events.py` 的 `GET /api/threads/{id}/events`。
- WP19：`agent/grounding.py`（系统上下文）、`agent/card_plan.py`（占位符解析与 `sources`、整段校验）、`agent/orchestrator.py` 的 `suggest_param_change`、`agent/scripted.py`、`kernel/llm.py` 与假模型；`routes/plans.py` 在创建运行时写下线程行。
- WP16：`replan.schedule_append`（运行中或已暂停时追加要求的挂起点）；WP15：`services/approval.py` 的 `request_changes`（「改一下」）。
- WP05：`workbench/src/features/a2ui/**` 的处理器工厂与宿主；WP11：`services/run_events.py` 的 `a2ui` 事件、`console/trace/**`；WP04：`workbench/src/api/client.ts`、`workbench/src/security/keys.ts`、国际化与壳的状态原语。

正文里的函数名是本包内部的约定，实现者可以改名；`classify_intent` 这个注入点、端点与字段名、`workbench/src/features/console/composer/**` 与 `console/thread/**` 两个路径不得改；跨工作包的名字以被调方工作包文件里写的为准。

硬性约束：

- **每一批产物卡片都挂在一条线程消息上**：`a2ui` 事件与携带同一批协议消息的消息行在同一事务写入；不存在只留在事件日志里的卡片。
- **续传游标是消息的事件水位 `through_event_seq`**，不是消息自身的序号（`Message.seq` 只用于排序）。客户端按唯一的顺序水合：取快照 → 把历史协议消息从创建消息起全量重放 → 以水位订阅 → 丢弃编号不大于水位的事件。
- **同一线程同时只处理一条输入**，否则 409；失败的输入也写一条助手消息，使事件水位前进。
- **对话是旁路**：任务台没有聊天记录流；回答以「一问一答」紧凑呈现。
- **审批不经模型**：输入旁路里「说怎么改」只产生建议，用户确认后前端直接调 `POST /api/proposals/{id}/edit`。
- **`classify_intent` 可注入**：本包只定义接口与默认实现，决策模型的分流（WP23）到时接入；它不判定风险级别与动作类。
- **开闭原则（C-001）**：只新增文件，全部落在路径白名单内；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包预期不需要动）。归属清单之外确需改动的地方按「允许清单外的小改动」在 Files 行写明理由。
- 仓库工程规范：惰性导入、测试按模块运行、Conventional Commits、环境用 `uv`；不写真实企业名、真实单号（C-004）。
- **界面规则（C-008）**：不使用渐变、模糊、表情符号图标；复用 WP04 的语义 token；文案走国际化（中英两种语言的键集对等）；键盘全程可达、焦点不被遮挡。
- 端到端只针对「构建产物 + 真实应用 + 临时工作区」，不用开发服务器、伪造接口或静态截图。

本工作包**不做**：

- 决策模型的意图分流（`agent/intent.py`，WP23）；术语映射建议与判断留痕（WP23）。
- 页内问答面板与 `scope = page` 线程的界面（WP24）——仓储支持两种 scope，问答的服务路径共用，本包只用 `run`。
- 任务台运行视图如何安放输入框（WP22）；审批卡本体与「改一下」的内联表单（WP21）——本包的「参数修改建议」只到确认为止。
- 运行结束小结（WP30）；事件流的传输与连接上限（WP10）；`a2ui` 事件在生成运行里的写入（WP11 的 `services/run_events.py`）。

**开工先核对两件事，并把结论写进活动日志**：(1) WP19 在 `routes/plans.py` 里写线程行的本地函数长什么样（T110 要把它换成仓储调用）；(2) WP11 的 `services/run_events.py` 在 M1 是怎么写 `a2ui` 事件与消息行的——本包的写入出口必须与它同事务、同一出口，见 Risks 第二条。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

本工作包依赖 WP10、WP19，两者合入 `feature/ontology-workbench` 之后再开始：

```bash
spec-kitty agent action implement WP20 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T110 – 线程仓储与「每个运行一条线程」

- **Purpose**: 线程是输入旁路的持久载体；「同时只处理一条输入」要由事务内的条件更新保证，而不是靠前端禁用按钮。
- **Steps**:
  1. `repositories/threads.py` 按 `repositories/base.py` 的约定（连接注入、不自行提交）：线程的 `create`、`get`、`get_by_run`；`claim_input(thread_id, input_id)`——一条条件更新 `UPDATE threads SET active_input_id = ? WHERE id = ? AND active_input_id IS NULL`，受影响行数为 1 才算受理；`release_input(thread_id, input_id)`（只释放自己那一条）。消息的 `append`、`list(thread_id)`、`latest_through_event_seq(thread_id)`；`seq` 在线程内递增，只用于排序。
  2. 两种 scope 都支持：`run`（`run_id` 非空且唯一）与 `page`（`(project_id, page_key)` 唯一）；本包只用 `run`，`page` 留给 WP24。
  3. 把 WP19 在 `routes/plans.py` 里写线程行的本地函数换成这里的 `create`。
  4. `tests/workbench/services/test_thread_service.py` 的仓储部分：同一运行不会有第二条线程；`claim_input` 并发两次只有一次为真；`release_input` 释放别人的输入不生效。
- **Files**: `semantica/workbench/repositories/threads.py`、`tests/workbench/services/test_thread_service.py`；允许清单外的小改动：`semantica/workbench/routes/plans.py`（把写线程行的本地函数换成仓储调用，理由：线程行只应有一个写入口；判定：`pytest tests/workbench/routes/test_plans.py -q` 仍通过且返回的 `thread_id` 非空）。
- **Parallel?**: 否——是其余子任务的前提。
- **Notes**: 表由 WP02 的 `001_init.sql` 建好，本包不写迁移。若发现 `active_input_id` 的唯一约束没有建，不要改 `001`：在活动日志记录并交评审；受理与否以条件更新的受影响行数为准，不依赖约束。
- **验证**: `pytest tests/workbench/services/test_thread_service.py tests/workbench/routes/test_plans.py -q`；把 `claim_input` 的条件更新改成无条件更新，「并发只有一次为真」的用例必须变红。

### Subtask T111 – 输入受理与按运行状态处置：`services/thread.py`

- **Purpose**: 输入旁路不是聊天：每一句话按运行状态有确定的去处，并且绝不绕开审批。
- **Steps**:
  1. 定义可注入的意图接口 `classify_intent(text, context)`，返回意图种类（`append`、`question`、`edit_request`）与概率。本包的默认实现恒返回 `question`，并附一句提示「已按追问处理；要追加要求或修改，请用审批卡上的动作」——这也是决策模型不可用或概率低于阈值时的降级行为；WP23 的 `agent/intent.py` 到时经组装根注入。
  2. `accept_input(thread_id, body, identity)`：开始立即事务 → 取线程与运行状态 → `claim_input`（失败即 409）→ 写用户的 Message（`role = user`、`kind` 为生效的意图、`content` 为原文）→ 提交 → 在事务之外处理 → 最后一个事务写回答、发事件、释放 `active_input_id`（失败也走这一步）。返回 `{message_id, run_id?}`。
  3. 处置表逐行实现（`plan.md`「输入旁路按运行状态的处理」），每格一个分支。`queued`、`planning`：追加要求并入计划并重新出计划预览；追问受理；修改转为「先改计划」。`running`：追加要求先挂起、在下一个安全点并入计划（经 WP16 的 `replan.schedule_append`；L3 计划批准随之失效）；追问受理；修改挂起到下一个安全点。`waiting_approval`：追加要求转成修改建议；追问受理；修改受理并转为「改一下」。`replanning`：追加要求与修改都不受理（409）；追问受理。`paused`：追加要求先挂起、继续后并入；追问与修改受理。`stopped`、`failed` 与终态：追加要求发起一个新的运行（同项目同类型，带上这句话；返回新的 `run_id`）；追问受理；修改不受理。
  4. 追问的回答：接地（WP19 的 `grounding.build_context`）+ 对话模型（WP19 的 `kernel/llm.py`）→ 文本里的数字只以占位符出现 → 经 WP19 的 `card_plan.py` 解析占位符、生成 `sources` 并校验整段 → 助手 Message（`kind = answer`，带 `sources`）与可选的产物卡片批次，经 T112 的写入出口下发；被拒或没有模型时回退为固定说明或脚本化的确定性回答（从结构化结果取数），不显示半成品。
  5. 修改建议：`edit_request`（或等待审批时的追加要求）→ WP19 的 `orchestrator.suggest_param_change`（没有模型时用 `scripted.parse_param_change`）→ 只产生一条「参数修改建议」消息（参数名、当前值、建议值、理由）；用户确认后由前端直接调 `POST /proposals/{id}/edit`，模型不在生效路径上。
  6. 请求里的 `a2uiRendererCapabilities.locale` 决定领域文案取哪种语言；`a2uiRendererDataModel` 原样保存供处理器核对。
  7. `tests/workbench/services/test_thread_service.py` 的处置表部分：注入一个固定返回某种意图的 `classify_intent`，对表中**每一格**各写一例，断言返回值、消息行与运行的变化；默认实现把任何输入都当追问并带提示；同一线程并发两条输入只有一个 202；模型不可用或输出非法时写固定的失败说明。
- **Files**: `semantica/workbench/services/thread.py`、`tests/workbench/services/test_thread_service.py`
- **Parallel?**: 在 T110 之后；与 T112 同写（写入出口的接口先约定）。
- **Notes**: 处置表里「不受理」的两格在 `replanning` 是 409；`stopped`/`failed` 上修改「不受理」文档没有给状态码——默认 400（状态机拒绝，带 `error.code` 与原因），判定标准是客户端能据状态码区分「稍后重试」（409）与「不会被受理」（400）；写进活动日志。等待审批时追加要求「转成修改建议」：它不直接改计划，与 `edit_request` 走同一个建议流程。
- **验证**: `pytest tests/workbench/services/test_thread_service.py -q`；把 `replanning` 那一行改成受理，「重新计划期间不受理」的用例必须变红；把「等待审批时的追加要求」改成直接并入计划，「转成修改建议」的用例必须变红。

### Subtask T112 – 消息水位与产物卡片挂靠

- **Purpose**: 同一批协议消息会存两份（消息行里与事件日志里）；不以水位衔接，重连时就会重复投喂——渲染库对重复的创建消息会抛完整性错误，对重复的数据更新则静默用旧值覆盖新值。
- **Steps**:
  1. `services/thread.py` 里唯一的写入出口 `emit(thread_id, *, role, kind, content, sources, a2ui_batches, run_id)`：在**同一个**开始立即事务里写消息行（含 `a2ui_messages` 与 `through_event_seq`）、经 WP10 的 `eventbus.py` 写 `a2ui` 事件（每事件最多 32 条协议消息，超出拆成多条，全部挂在同一条消息行上，`through_event_seq` 取其中最大的编号）与 `thread.message` 事件；任何一步失败整体回滚。没有助手说明时也写一条空说明的消息。
  2. 失败的输入：写一条 `kind = failure` 的固定说明（文案不来自模型），使水位前进，并释放 `active_input_id`。
  3. 读取侧：`list_messages(thread_id)` 在同一个读事务里返回消息行与 `last_event_seq`（读项目事件计数器的当前值）。
  4. `find_orphan_card_batches(connection)`：列出没有对应消息行的 `a2ui` 事件（消息行须携带同一批消息，且 `through_event_seq` 不小于该事件编号）——供测试与自检。
  5. `tests/workbench/test_message_watermark.py`：写入后每个 `a2ui` 事件都能找到消息行；人为只写 `a2ui` 事件不写消息行 → `find_orphan_card_batches` 报告它；重叠用例——保留窗口内仍有编号不大于水位的事件时，带 `Last-Event-ID` 为水位订阅，收到的第一条事件编号是水位 + 1，消息接口返回的 `last_event_seq` 与事件日志一致；失败的输入之后水位前进、下一条输入被受理；重启之后（子进程 + `SIGKILL`）消息行与事件要么都在、要么都不在。
- **Files**: `semantica/workbench/services/thread.py`、`tests/workbench/test_message_watermark.py`
- **Parallel?**: 与 T111 同写。
- **Notes**: 消息提交之后本步不再产生界面消息事件。WP11 的 `services/run_events.py` 在 M1 已经按这条规则写 `a2ui` 事件；本包的出口要与它一致——若两处各写各的，写进活动日志并交评审统一到一个出口，不要在 `run_events.py` 里改（不在归属清单内）。
- **验证**: `pytest tests/workbench/test_message_watermark.py -q`；把 `emit` 拆成两个事务（先写事件、后写消息行）并在中间注入失败，「孤儿批次被拒」与「重启后要么都在要么都不在」的用例必须变红。

### Subtask T113 – 线程路由：`routes/threads.py`

- **Purpose**: 输入旁路的两个端点，契约形态不能走样。
- **Steps**:
  1. `routes/threads.py` 暴露 `router`（由 `routes/__init__.py` 自动发现，**不改 `app.py`**）：`GET /api/threads/{id}/messages` → `{thread_id, last_event_seq, messages[]}`（每条含 `id, seq, role, kind, content, sources, a2ui_messages, through_event_seq`）；`POST /api/threads/{id}/messages`（请求 `{kind, text, a2uiRendererCapabilities, a2uiRendererDataModel?}`）→ `202 {message_id, run_id?}`。
  2. 状态码：线程正忙或不受理 409（带 `error.code`）；状态机拒绝 400；请求体不符 422（`text` 长度 1–4000）；尚未配置身份 503；不带密钥 401。
  3. 线程事件流 `GET /api/threads/{id}/events` 已由 WP10 的 `routes/events.py` 提供，本包不重复。
  4. `tests/workbench/routes/test_threads.py`：GET 的形态与样例一致，`last_event_seq` 与消息的 `through_event_seq` 自洽；POST 的 202 形态；并发两条输入一条 202 一条 409；`replanning` 期间追加要求 409；终态上修改 400；超长文本 422；不带密钥 401 且审计行数不变。
- **Files**: `semantica/workbench/routes/threads.py`、`tests/workbench/routes/test_threads.py`
- **Parallel?**: 在 T111 之后。
- **Notes**: 202 只表示已受理：回答经事件流整段到达（`thread.message`），不靠轮询。被拒的已认证请求在服务层回滚后写审计，路由层不再写。
- **验证**: `pytest tests/workbench/routes/test_threads.py -q`；把 POST 改成同步等回答再返回（或把 409 改成 202），「并发一条 202 一条 409」的用例必须变红。

### Subtask T114 – 线程水合：`console/thread/**`

- **Purpose**: 刷新或新开标签页之后界面要能原样重建，且不把同一批协议消息喂两遍。
- **Steps**:
  1. `workbench/src/features/console/thread/` 导出水合函数，顺序唯一：取快照（`GET /api/threads/{id}/messages` 与 `GET /api/runs/{id}`）→ 把历史协议消息从创建消息起**全量**按序经应用自己的处理器（WP05 的处理器工厂，协议版本 1.0，先挂错误钩子再投递）重放 → 以水位订阅（WP10 的 `sse.ts`，`last_event_id` 取 `through_event_seq` 的最大值，即 `last_event_seq`）→ 丢弃编号不大于已应用水位的事件，以及 `as_of_seq` 不大于已应用编号的重取响应。
  2. 每条线程只有一个处理器；界面区域随消息创建与销毁；被拒收的消息以错误形式回传，不吞掉。
  3. 收到 `resync.required`：丢弃本地处理器状态，按运行、步骤与消息接口重建界面，以 `max(新拿到的 last_event_seq, first_available_seq − 1)` 续接；身份变化时重建流，并重新获取按查看者计算的卡面状态。
  4. 同时导出给输入框用的状态：当前运行状态、最近的一问一答、是否有输入在处理。
  5. `workbench/tests/console/thread/**`：历史与保留窗口重叠时重放零错误（错误钩子计数为 0）、卡片与数据一致；变异验证——去掉「丢弃编号不大于水位」的规则，同一用例必须变红（重复的创建消息触发完整性错误）；乱序到达的旧重取响应不覆盖新状态；`resync.required` 之后界面重建；`Message.seq` 不被当作游标（构造 `seq` 与事件编号不同的数据验证）。
- **Files**: `workbench/src/features/console/thread/**`、`workbench/tests/console/thread/**`
- **Parallel?**: 与 T115 同写（对输入框导出的接口先约定）；后端部分在 T113 之后。
- **Notes**: 去重规则已在 WP10 的 `sse.ts` 里实现过一次（传输层）；水合层的职责是给出正确的水位、把历史与流的交界对齐，不要在 `thread/**` 里再写一套流解析。若发现 `sse.ts` 的去重不足以覆盖「重取响应乱序」，写进活动日志（那是 WP10 的文件）。
- **验证**: `cd workbench && npm run test:console`；把水位改成消息自身的 `seq`（小于事件编号），重叠用例必须变红；去掉丢弃规则，同一用例必须变红。

### Subtask T115 – 输入框组件、端到端与演示留档：`console/composer/**`

- **Purpose**: 「再说一件事」的入口：按运行状态变化，永远不变成聊天记录流。
- **Steps**:
  1. `workbench/src/features/console/composer/`：文本域（占位文字「再说一件事」）、「跟进」按钮、一行状态提示、输入框上方最多 N 条「一问一答」（其余折叠；N 按 WP04 的 `DESIGN.md` 定）。Enter 发送、Shift+Enter 换行；输入法组字过程中的 Enter 不发送。
  2. 按运行状态：`queued`、`planning` 与 `paused` 可用，提示追加的要求会并入计划；`running` 可用，发送追加要求后立即显示「将在下一个安全点并入」；`waiting_approval` 可用，提示可以说怎么改，「跟进」改为描边——实心按钮让给「批准并继续」（由折叠结果里是否存在当前审批卡驱动；审批卡本体属于 WP21）；`replanning` 不受理：禁用并**用文字写明原因**，不只是置灰；`stopped`、`failed` 与终态：追加要求提示「已发起新的运行」并给出链接，修改提示不被受理及原因；有输入在处理时禁用并显示处理中；409 时显示「上一条还在处理」；失败说明原样显示。
  3. 参数修改建议：一张紧凑的建议（参数名、当前值 → 建议值、理由）与「确认」「放弃」；确认后直接调 `POST /api/proposals/{id}/edit`（不经模型）；当前密钥的身份不是「非作者的评审者」时「确认」不可用，并以文字写明原因。
  4. 可访问性与界面规则：文本域有可访问名称；状态提示区用 polite 播报；键盘全程可达、焦点不被遮挡；不使用渐变、模糊、表情符号图标；文案走国际化。
  5. 宿主：`console/thread/**` 里导出一个最小的线程视图（最近的一问一答 + 输入框 + 当前运行状态；轨迹复用 WP11 的 `console/trace/**`），登记在任务台路由之下；WP22 把它并进运行视图后可以移除这条独立路由。
  6. `workbench/tests/console/composer/**`：由六类回放夹具（WP18）驱动，逐状态断言可用性、提示文案与按钮变体；Enter、Shift+Enter 与输入法组字；409；建议确认时发出的请求体只含确认过的参数、身份不符时确认不可用；终态上追加要求给出新运行的链接；一问一答超过 N 条被折叠。
  7. `workbench/e2e/composer.spec.ts`：构建产物 + 真实应用 + 临时工作区，脚本化模式发起「生成并发布」→ 走到等待审批 → 追问得到带依据链接的回答（`data-source` 与接口同值）→ 说「阈值改成 0.9」出现建议，确认后依据版本从 1 变 2 → 重新计划期间输入框不受理并写明原因 → 运行中追加要求出现「将在下一个安全点并入」→ 刷新后一问一答与卡片重建、无控制台错误。
  8. 按「演示清单」向用户演示并留档到 `kitty-specs/ontology-workbench-01M8K940/demos/WP20/README.md`。
- **Files**: `workbench/src/features/console/composer/**`、`workbench/tests/console/composer/**`、`workbench/e2e/composer.spec.ts`、`kitty-specs/ontology-workbench-01M8K940/demos/WP20/**`；允许清单外的小改动：`workbench/src/router.tsx`（登记线程宿主页，理由：演示与端到端需要一个可见的宿主，卡片没有把页面路由归给本包）、`workbench/src/i18n/{en,zh}.json`（新增文案键，理由：文案必须走国际化且键集对等）；仅当 `test:console` 脚本尚未登记时另有 `workbench/package.json`（加一行，理由同 WP18）。
- **Parallel?**: 前端部分与 T114 并行；端到端在全部之后。
- **Notes**: 回答里的数字带来源标注（`data-source="<工件哈希>:<指针路径>"`），依据链接指向工件预览或产生它的步骤。`classify_intent` 在本包恒为追问，所以端到端里的「阈值改成 0.9」要经「说怎么改」的入口（显式的 `edit_request`）或等待审批时追加要求的建议流程触发——两条路径都断言。「改一下」只对非作者的评审者开放，所以确认建议要换用评审者或发布者的密钥。浏览器二进制不可用时在活动日志如实记录。
- **验证**: `cd workbench && npm run test:console && npm run build && npx playwright test e2e/composer.spec.ts`；把 `replanning` 状态下的禁用去掉（或去掉原因文字），「不受理并说明原因」的用例必须变红；让建议在出现时就自动生效，「确认后才生效」的端到端步骤必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/services/test_thread_service.py tests/workbench/routes/test_threads.py -q
pytest tests/workbench/test_message_watermark.py -q          # 含子进程重启用例
pytest tests/workbench/services/test_thread_service.py tests/workbench/routes/test_threads.py tests/workbench/test_message_watermark.py -q   # 卡片规定的整组命令
cd workbench && npm ci
npm run test:console                                         # 输入框（composer/**）与线程水合（thread/**）用例
npm run build && npx playwright test e2e/composer.spec.ts    # 只针对构建产物 + 真实应用 + 临时工作区
```

夹具与数据：临时工作区与三个预置身份；对话模型用 WP19 的假模型（`tests/workbench/agent/fakes/**`），不配置密钥；决策模型不需要（`classify_intent` 用默认实现，用例里注入固定意图）；前端用例读 WP18 的六类夹具 `tests/workbench/replays/**` 驱动输入框的状态；重叠用例把保留窗口与事件编号构造成重叠。

既有测试不受影响：`pytest tests/workbench/routes/test_plans.py -q`（线程行改经仓储）、`pytest tests/workbench/test_stream_limits.py tests/workbench/test_resync.py -q`（WP10）、`npm run test` 里 `sse.ts` 的用例必须仍然通过。

## Risks & Mitigations

- **重复投喂（R-17）** → 消息带水位；以水位为续传起点；重叠用例与去重的变异验证；`a2ui` 事件与消息行同一事务。
- **两处各写各的 `a2ui` 事件**（WP11 的 `services/run_events.py` 与本包的出口）→ 开工先核对 M1 的写法；不一致时交评审统一到一个出口，不擅改 WP11 的文件。
- **处置表有两个格子没给状态码** → 默认 400 并带 `error.code`；判定标准见 T111 的 Notes；写进活动日志。
- **意图分流要到 WP23 才接入** → 本包所有输入按追问处理并提示可以改；演示与端到端走显式的修改入口；WP23 接入后只替换注入的实现。
- **输入框变成聊天记录流** → 一问一答有上限并折叠；评审清单固定一项。
- **清单外的文件（路由、文案、测试脚本）确需改动** → 每处按「允许清单外的小改动」在 Files 行写明理由；除此之外不碰任何归属之外的文件。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 卡片规定的整组 `pytest` 全绿；`npm run test:console` 中输入框与线程水合的用例、`npx playwright test e2e/composer.spec.ts` 通过。
- [ ] `a2ui` 事件与消息行同一事务，没有消息行的产物卡片批次被拒；去掉去重规则会变红（由实现者跑过一次并记入活动日志）。
- [ ] 已按演示清单向用户演示并留档：`kitty-specs/ontology-workbench-01M8K940/demos/WP20/README.md` 含清单、实际结果、证据文件名、演示日期与用户结论；**没有这份留档不得标记完成**。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；归属清单之外的改动都已标注理由。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再由 `semantica-workbench` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` M2 的步骤 7 为底，在一次处于等待审批的运行上用输入框。

**演示前准备**：

- 构建与安装：`cd workbench && npm ci && npm run build && cd ..`，然后 `uv pip install -e ".[workbench]"`。
- 启动：`semantica-workbench --workspace <临时目录> --port 8765 --no-browser`。首次启动会在终端打印建模者、评审者、发布者三个预置身份的密钥，**只打印一次**，三把都记下来。
- 密钥：用**建模者**密钥发起运行（作者是建模者）；在输入框里确认参数修改建议要换用**评审者或发布者**密钥——「改一下」只对非作者的评审者开放。
- 数据：在演示工作区里把虚构小样本数据集（`tests/workbench/fixtures/`）登记为来源，以脚本化模式发起「生成并发布」，走到发布步骤之前停下（等待审批）。另需一次运行中的运行与一次已停止的运行（发起后点「停止」即可）。
- 模型与服务：**不需要**本地决策服务——`classify_intent` 用默认实现（按追问处理并提示可以改），`/api/health` 里 `decision_model` 为假不影响演示。对话模型可选：不配置时回答与参数解析来自脚本化助手的确定性实现；为了可复现，演示时**不配置**对话模型密钥。降级行为见第 11 行。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|--------------------------|----------|
| 1 | 打开这次等待审批运行的线程页 | 输入框可用，占位文字「再说一件事」，提示可以说怎么改；「跟进」是描边按钮——实心按钮位让给了「批准并继续」（审批卡本体在 WP21；届时若未合入，只看到输入框一侧的让位） | FR-112、FR-082 |
| 2 | 在输入框里按 Enter 与 Shift+Enter，再用中文输入法组字时按 Enter | Enter 发送；Shift+Enter 只换行；组字时的 Enter 不发送 | FR-112 |
| 3 | 追问一个关于这次运行的问题（例如质量门过没过） | 输入框上方出现一条回答：一句结论加依据链接；回答里的数字带来源标注，与 `GET /api/runs/{id}/steps` 里对应步骤的 `result` 同值；点依据链接打开工件的脱敏预览（最多 6 行） | FR-070、FR-074、FR-112 |
| 4 | 用「说怎么改」的入口说「阈值改成 0.9」 | 出现「参数修改建议」：参数名、当前值 → 建议值、理由，以及「确认」「放弃」；此时 `GET /api/proposals/{id}` 的 `evidence_version` 仍是 1（未经确认不生效） | FR-104、FR-112 |
| 5 | 用作者（建模者）密钥点「确认」 | 「确认」不可用，并以文字写明原因（「改一下」只对非作者的评审者开放） | FR-054、FR-056 |
| 6 | 会话内换用发布者密钥后点「确认」 | 提案进入重新计划；`GET /api/proposals/{id}` 的 `evidence_version` 从 1 变 2、状态回到等待；审计里多一条带依据版本的决定；重新计划期间输入框不受理并写明原因 | FR-104、FR-112、FR-121 |
| 7 | 等重新计划完成 | 输入框恢复可用；运行回到等待审批，卡上有新的停止时刻（晚于原来那个） | FR-104、FR-105 |
| 8 | 在另一次运行中的运行里追加一句要求 | 立即出现「将在下一个安全点并入」；到下一个安全点后计划里出现这条要求（若计划是 L3，会显示需要重批） | FR-112、FR-107 |
| 9 | 在已停止的运行上追加一句要求 | 提示「已发起新的运行」并给出链接；链接指向的运行编号是一个新的 `run_id` | FR-112 |
| 10 | 快速连发两条 | 第二条得到「上一条还在处理」（接口返回 409）；不丢也不重复处理 | FR-071、FR-112 |
| 11 | 把对话模型配置成不可达的地址（环境变量，键名以 `settings.py` 为准）后追问 | 出现一条固定的失败说明；随后仍可继续输入（水位已前进） | FR-070、FR-120 |
| 12 | 刷新页面 | 历史的一问一答与卡片全部重建，没有重复的卡片，浏览器控制台零错误 | FR-070、FR-072、FR-120 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP20/README.md`——本清单、每行的实际结果、证据文件名、演示日期、用户结论（「通过 / 需返工」）；截图或录屏放 `demos/WP20/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**（留给后面的工作包，避免被问到还没做的功能）：

- 审批卡本体、九态与「批准并继续」（WP21）；输入框在任务台运行视图里的最终安放与任务台全貌（WP22）。
- 决策模型按概率分流追加要求、追问与修改（WP23）——本包一律按追问处理并提示可以改。
- 页内的「问这份数据」面板（WP24）；运行结束小结（WP30）。
- 「改一下」的内联表单（WP21）——本包只到「建议 → 确认」为止。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 评审者自己跑一次变异：去掉水合层的去重规则，重叠用例必须变红。
2. 写入出口是线程里唯一写 `a2ui` 事件的地方，且与消息行同一事务；`find_orphan_card_batches` 在六类夹具上为空。
3. 处置表逐行对 `plan.md` 的表核一遍；不受理的格子有状态码与原因。
4. 输入框在各状态下的可用性、提示与按钮变体由夹具驱动的测试覆盖；没有聊天记录流。
5. 审批不经模型：建议到确认为止，确认后直接调提案接口。
6. 端到端针对构建产物与真实应用；`demos/WP20/README.md` 存在且含用户结论。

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
