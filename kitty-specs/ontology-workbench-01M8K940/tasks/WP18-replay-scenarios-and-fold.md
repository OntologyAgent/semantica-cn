---
work_package_id: WP18
title: 回放：场景脚本、夹具导出、折叠函数与回放查看器
dependencies:
- WP11
- WP16
- WP17
requirement_refs:
- FR-081
- FR-117
- FR-120
- FR-124
- NFR-010
- NFR-011
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T097
- T098
- T099
- T100
- T101
- T102
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: tests/workbench/replays/
create_intent:
- tests/workbench/test_replays.py
- tests/workbench/services/test_replay_export.py
- tests/workbench/routes/test_replay.py
- semantica/workbench/tools/export_replay.py
- semantica/workbench/services/replay.py
- semantica/workbench/routes/replay.py
- workbench/src/features/console/fold.ts
- workbench/e2e/replays.spec.ts
execution_mode: code_change
owned_files:
- tests/workbench/run_engine/scenarios/**
- tests/workbench/replays/**
- tests/workbench/test_replays.py
- tests/workbench/services/test_replay_export.py
- tests/workbench/routes/test_replay.py
- semantica/workbench/tools/export_replay.py
- semantica/workbench/services/replay.py
- semantica/workbench/routes/replay.py
- workbench/src/features/console/fold.ts
- workbench/src/features/console/replays/**
- workbench/tests/console/replays/**
- workbench/tests/console/fold/**
- workbench/e2e/replays.spec.ts
priority: P1
role: implementer
tags:
- M2
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP18 – 回放：场景脚本、夹具导出、折叠函数与回放查看器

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

本工作包用**真实运行录制**回放夹具，而不是手写假状态：六类运行（顺利、部分失败、等待审批、超时停止、失败、预算用完）各有一份场景脚本驱动运行引擎；导出完整事件流、录到的协议消息、按事件编号对齐的查看者快照与事件结构哈希；实现唯一的折叠函数（线上与回放共用）；提供回放查看器。**有界面，开发完成后向用户演示并留档。** 完成即满足：

- 六类夹具全部由真实运行导出（`manifest.json` 记录录制的场景、引擎版本与参数），不是手写文件；重跑场景脚本得到的事件结构哈希与已提交夹具的 `schema_hash.txt` 一致。
- 后端回放：用夹具里的事件流重建运行状态，与每个 `as_of_seq` 上的查看者快照逐项一致。
- 线上视图与回放视图由同一个折叠函数 `workbench/src/features/console/fold.ts` 产出：「一份快照 + 之后的事件」与「从 `run.started` 折叠整条流」在同一个事件编号上结果一致。
- 事件结构变更而夹具未重录时，`pytest tests/workbench/test_replays.py -q` 变红。
- 没有消息行的产物卡片批次在导出时被拒：每个 `a2ui` 事件都能在 `a2ui_messages.json` 里找到携带同一批消息的消息行。
- 回放查看器逐事件步进六类运行时，队列、轨迹、审批卡、凭据、预算五处随同一个事件编号同步变化。

对应需求：FR-117、FR-120、FR-081、NFR-011、NFR-010、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：

- `plan.md`：IC-21；不变量 I-14、I-20、I-21；Key Tradeoffs 的「事件续传」；Risks 的 R-17、R-23；Test Strategy 的「回放」「恢复表与折叠函数」「断线续传」；Rollout 第 3 条里关于顺序的一句话。
- `contracts/sse-events.md` 全文：连接、「快照、折叠与事件自足」、帧格式、「水位、重连与重同步」、事件类型表、典型序列、流的归属、「需要你」的取值。
- `contracts/rest-api.md`：「运行（任务）」里的 `GET /runs/{id}/replay`。
- `contracts/a2ui-catalog.md`：「卡片挂在某一步的产物上：每条 `a2ui` 事件带 `step`」与「数字纪律」。
- `data-model.md`：Entity 11–12（Plan、Run、RunStep）、Entity 13–15（Thread、Message、EventLog）。
- `research.md`：§人在环上返工的 H-06、H-07、H-08、H-13；D-T43；R11 的 X-9、X-17、X-18（重复投喂与错误钩子）。
- `spec.md`：FR-117、FR-120、FR-081、NFR-011、NFR-010、FR-124、C-010；US4 的独立测试与验收场景 9；SC-012。
- `quickstart.md`：M2 开头「先跑回放，再碰真实运行」的两条命令，以及「陷阱速查」里关于回放夹具的条目。
- 只读参考（不复制进仓库）：`/Users/luofisher/ToolsChain/UI Design/skill/ai-admin-ui/references/agent-interaction-design.md` 的 §3.2–3.3（队列、轨迹、成本条）、§10.2 第 9 步、§10.3（六类运行各自必须出现的状态）。

**依赖的工作包已交付什么、本包如何接上**：

- WP09（运行引擎：`engine.py`、`hooks.py` 的 `EventSink`/`Clock`、`compose.py` 的关键字注入）、WP16（`suspension.py`、`wake.py`——「等待审批」「超时停止」两类的来源）、WP17（`budget_gate.py`——「预算用完」一类的来源；R-23 明确预算暂停的最小实现是它的前提）、WP10（`eventbus.py`：事件先落库再下发、按编号查询）、WP11（`services/run_events.py` 的事件形态、`console/model.ts` 的视图模型类型、`console/trace/**` 的轨迹组件、`routes/runs.py` 的 `GET /api/runs/{id}`（带 `as_of_seq`））、WP08（`tests/workbench/fixtures/` 的虚构小样本数据集）、WP03（三个预置身份）。
- `tests/workbench/run_engine/{conftest.py,helpers/**}`（WP09）与 `tests/workbench/conftest.py`（WP01）的辅助只复用、不修改；新的辅助放在本包的 `scenarios/**` 里。
- 下游怎么用本包：WP21（审批卡）、WP22（任务台）、WP20（输入框）的组件测试与走查都读 `tests/workbench/replays/**`；WP22 的运行视图在线上接线时调用 `fold.ts`。

正文里的函数名是本包内部的约定，实现者可以改名；路径 `workbench/src/features/console/fold.ts`、`tests/workbench/replays/**`、`tests/workbench/run_engine/scenarios/**` 与端点 `GET /api/runs/{id}/replay` 不得改。

硬性约束：

- **顺序（R-23）**：先写驱动运行引擎的场景脚本 → 再导出夹具 → 再用夹具做折叠函数与回放查看器。不要先手写任何状态。
- **唯一的折叠函数**：`fold.ts` 是线上与回放共用的唯一一份；`replays/**` 里不得再写一份「状态 → 文案」的推导，只渲染 `fold` 的输出。领域规则（卡面九态、`needs_you` 的取值）只在服务端 `domain/`，前端不重算：`needs_you` 取自事件里服务端给的值。
- **夹具由真实运行导出、前后端共用同一份**：`tests/workbench/replays/**` 由 `semantica/workbench/tools/export_replay.py` 生成，前端测试与查看器直接读它，不复制。
- **开闭原则（C-001）**：只新增文件，全部落在路径白名单内；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包预期不需要动）。归属清单之外确需改动的地方只有 `workbench/src/router.tsx`（登记路由）等几处，每处在 Files 行按「允许清单外的小改动」写明理由。
- 仓库工程规范：惰性导入、测试按模块运行、Conventional Commits、环境用 `uv`；不写真实企业名、真实单号（C-004）。
- **界面规则（C-008）**：不使用渐变、模糊、表情符号图标；复用 WP04 的语义 token 与状态原语；文案走 WP04 的国际化（中英两种语言的键集对等）；键盘可达、焦点不被遮挡；「最后两分钟」不做动画。
- 端到端只针对「构建产物 + 真实应用 + 临时工作区」，不用开发服务器、伪造接口或静态截图。

本工作包**不做**：

- 任务台的四区布局、队列、运行视图、凭据面板（WP22）；审批卡本体与三个动作（WP21）——本包的查看器只做只读的五处同步呈现。
- 输入框与线程水合（WP20）；预算条与提额界面（WP28）。
- 事件流的传输、水位续传与去重规则本身（WP10 的 `sse.ts`）；`a2ui` 事件与消息行的同事务写入（WP11、WP20）。
- 回放评测集的固化与整体走查（M4，WP33）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

本工作包依赖 WP16、WP17，两者合入 `feature/ontology-workbench` 之后再开始：

```bash
spec-kitty agent action implement WP18 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T097 – 场景脚本：六类运行驱动运行引擎

- **Purpose**: 夹具必须是「真实运行」的产物；场景脚本是让同一类运行可重复产生的唯一办法。
- **Steps**:
  1. `tests/workbench/run_engine/scenarios/` 里放一个共用的 harness：在临时工作区里组装真实的应用与运行引擎（经 WP09 的 `compose.py` 注入）——三个预置身份的密钥、WP08 的虚构小样本数据集、注入的固定 `Clock`、默认风险策略、一个记录型 `EventSink`（每条事件落库后可以暂停引擎）、可注入的假工具。假工具只替换工具本身（让某一步返回固定的 `{found, skipped}`、抛可重试错误或直接失败），引擎、暂停、唤醒、预算门都是真的。
  2. 六个场景各一个模块，导出「参数、要登记的假工具、驱动动作」：`clean`（顺利：全部步骤完成，有结束小结）、`partial_failure`（部分失败：某步 `partial`，被跳过的数量在后面的步骤或审批卡里交代；假工具固定返回 `found: 33, skipped: 4`）、`waiting_approval`（等待审批：走到 L2 发布步骤之前停下）、`timeout_stopped`（超时停止：时钟越过 `stop_at`）、`failed`（失败：重试用尽后停下并保留现场）、`budget_paused`（预算用完：在安全点暂停）。
  3. 「等待审批」用预置的建模者密钥发起，评审者与发布者两把密钥作为两名互不相同的评审者；查看者快照以能处理该卡的查看者身份录制，身份记进 `manifest.json`。
  4. 每个场景跑到静止（没有待执行的步骤、没有未触发的定时器）后结束；重试退避与截止时刻靠注入的时钟推进，不 `sleep`。
  5. 场景脚本的测试入口：六个场景各跑一遍并断言到达预期的最终状态，供 T099 的回放测试调用。
- **Files**: `tests/workbench/run_engine/scenarios/**`
- **Parallel?**: 否——是 T098 与 T099 的前提。
- **Notes**: 具体的注入点以 WP09 的 `compose.py` 与 `hooks.py` 为准；若重试等待用的是真实休眠，`failed` 场景约需 6 秒（重试口径：首次立即、之后 2 秒、4 秒，最多 3 次重试，见 `data-model.md` 运行不变量）；场景脚本应注入 WP09 的假时钟让它接近零。预算场景依赖 WP17 的 `services/budget.py` 与 `budget_gate.py`，把本期预算设得很小。「被跳过的对象要在后面交代」是回放断言的一项（H-13），场景要造得出这个交代。夹具录制于临时工作区，工件本体不入库。
- **验证**: `pytest tests/workbench/run_engine/scenarios -q`；把 `waiting_approval` 场景用的策略改成把发布降为 L1，场景到不了等待状态，该用例必须变红。

### Subtask T098 – 夹具导出

- **Purpose**: 把一次真实运行完整地录下来：事件、录到的协议消息、对齐的快照、结构哈希、清单。
- **Steps**:
  1. `services/replay.py` 的导出部分：`export_bundle(run_id, *, viewer)`——从 `event_log` 取该运行的完整运行流（从 `run.started` 起，按编号），取该运行线程里带 `a2ui_messages` 的消息行；`structure_hash(events)` 对「每个事件的类型 → `data` 的字段路径与类型标记的集合」的规范 JSON 取 SHA-256。
  2. `tools/export_replay.py`：测试中可调用的 `export(run_id, out_dir)`，也可命令行 `python -m semantica.workbench.tools.export_replay <类型> [--all]`；对每个场景：驱动引擎，记录型 `EventSink` 在**每条事件落库后暂停**，导出器以同一个查看者身份取一次快照（与 `GET /api/runs/{id}` 同一个构建路径，带 `as_of_seq`），再放行——快照因此与事件编号严格对齐。
  3. 写入 `tests/workbench/replays/<类型>/`：`events.jsonl`（每行一条：`seq`、`event`、`data`、`at`）、`a2ui_messages.json`（每条：`message_id`、`seq`、`through_event_seq`、`a2ui_messages[]`）、`viewer_snapshots.json`（`[{as_of_seq, snapshot}]`）、`schema_hash.txt`、`manifest.json`（场景名与参数、引擎与适配层版本、策略哈希、录制用的查看者身份、`origin` 为引擎录制）。
  4. 导出时的拒绝规则：任何 `a2ui` 事件在 `a2ui_messages.json` 里找不到「携带同一批消息、且 `through_event_seq` 不小于该事件编号」的消息行，导出失败并列出事件编号——没有消息行的产物卡片批次被拒。
  5. `tests/workbench/services/test_replay_export.py`：把六个场景导出到临时目录，断言五个文件齐全、`schema_hash.txt` 等于对 `events.jsonl` 重算的结构哈希、每个快照的 `as_of_seq` 单调递增且都能在 `events.jsonl` 里找到、拒绝规则在人为造一个孤儿 `a2ui` 事件时生效。
- **Files**: `semantica/workbench/tools/export_replay.py`、`semantica/workbench/services/replay.py`、`tests/workbench/services/test_replay_export.py`、`tests/workbench/replays/**`
- **Parallel?**: 否——在 T097 之后；T099–T102 都读它的产物。
- **Notes**: 快照的构建若在 WP11 的路由函数体内、没有可复用的函数，就在进程内用 TestClient 调真实的 `GET /api/runs/{id}`，不要改 WP11 的文件。快照里按查看者不同的只有卡面状态与「能不能处理」；比对范围见 T099。已提交的夹具数据文件体积要小（六类各几十 KB 量级）；某个场景的事件数异常多时，在活动日志记录并检查是否重复发事件。
- **验证**: `pytest tests/workbench/services/test_replay_export.py -q`；把第 4 步的拒绝规则去掉，「孤儿 `a2ui` 事件被拒」的用例必须变红。

### Subtask T099 – 后端回放与事件结构哈希

- **Purpose**: 回放不能只测前端：同一份夹具在后端要能重建运行状态，并与录制时的快照对上；结构变了而没人重录时要变红。
- **Steps**:
  1. `services/replay.py` 的回放部分：`load_fixture(dir)`、`rebuild_state(events)`——只凭事件重建运行状态（状态、游标、暂停在哪一步、停止或暂停的原因、每一步的状态/结果/重试次数/执行身份/跳过原因、当前审批卡的服务端字段、`needs_you`、用量合计）、`compare(rebuilt, snapshot)` 逐项列出差异。
  2. 比对范围是快照里运行级的全部字段；不含按查看者计算的 `display_state` 与「这个人能不能处理」。
  3. `routes/replay.py`：`GET /api/runs/{id}/replay`（L0）返回同一个夹具形态（事件流、录到的协议消息、查看者快照、结构哈希、清单）——真实运行没有历史快照时，`viewer_snapshots` 只含导出当时的那一份。
  4. `tests/workbench/test_replays.py` 对六类夹具各做五件事：(a) 五个文件齐全、可解析，`manifest.json` 的 `origin` 是引擎录制；(b) `schema_hash.txt` 等于对夹具事件重算的哈希，**并且**等于在临时工作区里重跑同一场景后导出的哈希——结构变更而未重录即变红；(c) `rebuild_state` 与每个 `as_of_seq` 的快照逐项一致；(d) 每个 `a2ui` 事件都有消息行；(e) 各类必须出现的状态：`clean` 全部步骤完成且有结束小结；`partial_failure` 有一步 `partial` 且下游有交代；`waiting_approval` 有字段齐全的 `approval.required`（含 `stop_at` 与非空的 `eligible_approvers`）与 `run.suspended`，被暂停的那步没有 `step.started`；`timeout_stopped` 有 `run.finished (stopped, approval_timeout)`、后续步骤已跳过；`failed` 有 `step.finished (failed)`、`attempts` 等于重试用尽后的约定值（首次加最多 3 次重试；`attempts` 是否计入首次以 WP09 的 `test_retry_policy.py` 为准，测试里与它对齐而不是写死数字）、带三问的错误字段、`run.finished (failed)`；`budget_paused` 有 `run.paused (budget_exhausted)` 与 `usage.updated`，暂停之后没有任何步骤开始。
  5. `tests/workbench/routes/test_replay.py`：对一个真实（临时）运行调 `/replay` 得到夹具形态；不带密钥 401；不存在的运行 404；返回的结构哈希等于对其事件重算的值。
- **Files**: `semantica/workbench/services/replay.py`、`semantica/workbench/routes/replay.py`、`tests/workbench/test_replays.py`、`tests/workbench/routes/test_replay.py`
- **Parallel?**: 与 T100 并行（都只读夹具）。
- **Notes**: `rebuild_state` 是后端的检验用重放，不是第二份折叠函数：它重建的是持久化的运行状态，用来证明「只靠事件就能算出运行级事实」；视图模型只有 `fold.ts` 一份。`contracts/openapi.yaml` 把 `/replay` 的响应写成一个数组，`contracts/rest-api.md` 写的是完整夹具——按后者；机器可读版本的出入写进活动日志。
- **验证**: `pytest tests/workbench/test_replays.py tests/workbench/routes/test_replay.py -q`；改夹具里一个事件类型的字段名（不重录），或改一处事件字段的结构，用例 (b) 必须变红；撤回后恢复。

### Subtask T100 – 唯一的折叠函数：`fold.ts`

- **Purpose**: 线上与回放必须是同一条计算路径，否则「回放通过」说明不了线上的样子。
- **Steps**:
  1. `workbench/src/features/console/fold.ts` 导出纯函数 `fold(base, events)`：`base` 是带 `as_of_seq` 的快照——`GET /api/runs/{id}` 的响应，或上一次折叠的结果（它同样是「从头折叠到某个编号」的结果），也可以为空（回放从 `run.started` 起）；输出 WP11 `console/model.ts` 定义的视图模型。不依赖 React、DOM 或网络；按编号顺序处理；编号不大于已应用水位的输入一律丢弃。
  2. 只聚合服务端事实：运行头取自 `run.started`；状态、游标与 `needs_you` 取自最近一条 `run.updated`（**不**按状态在前端重算）；每一步的状态与结论取自 `step.started`/`step.finished`，「等待批准」取自 `run.suspended` 指向的那一步；当前审批卡的服务端字段取自最近一条 `approval.required` 与其后的 `proposal.updated`；成本条取自 `usage.updated`（用量缺失显示缺失，不显示 0）；结束小结取自 `run.finished`；队列分组由运行状态与停止原因得出。
  3. 按查看者不同的只有一件事，单独导出 `canHandle(card, viewerId)`：查看者是否在 `eligible_approvers` 里。
  4. 表外的事件类型原样保留供查看器显示，不参与视图模型。
  5. `workbench/tests/console/fold/**`（Node 内置 test runner，直接读 `tests/workbench/replays/**`）：对六类夹具的每一个快照点，经测试里的一个投影函数把快照折成与视图模型同形的字段，断言 `fold(null, 编号 ≤ as_of_seq 的事件)` 与它逐项一致；对每一个 k 断言「回放」`fold(null, 全部事件)` 与「线上」`fold(第 k 个快照, 编号 > k 的事件)` 的最终结果相同；乱序与重复编号被丢弃；一个手工构造的用例：`stopped` 且 `stop_reason = rejected` 时 `needs_you` 为假、超时停止时为真——任何按状态在前端重算的实现至少错一个。
- **Files**: `workbench/src/features/console/fold.ts`、`workbench/tests/console/fold/**`；允许清单外的小改动（仅当该脚本尚未登记时）：`workbench/package.json`（在 `scripts` 里加一行 `test:console`，理由：WP18–WP22 的卡片都引用这个脚本却没有工作包负责登记；判定：`npm run test:console` 能跑到 `fold/**` 与 `replays/**` 的用例）。
- **Parallel?**: 与 T099 并行；在 T098 之后。
- **Notes**: 类型以 `console/model.ts`（WP11）为准，本包不改它；若它的类型缺字段，写进活动日志并在评审时与 WP22 协调，不要在 `fold.ts` 里另立一套类型。线上的接线（WP11 的轨迹与 WP22 的运行视图改用 `fold`）属于 WP22，本包只保证函数可用且两种输入一致。
- **验证**: `cd workbench && npm run test:console`；把第 2 步的 `needs_you` 改成按状态在前端重算，手工构造的用例必须变红；把「丢弃不大于水位的事件」去掉，重复编号的用例必须变红。

### Subtask T101 – 回放查看器

- **Purpose**: 让人逐事件看清六类运行里五处怎么一起变；它也是后续任务台组件的走查台。
- **Steps**:
  1. `workbench/src/features/console/replays/**`：六类夹具的清单；步进控件（上一个事件、下一个事件、跳到某个编号、跳到最后）；事件日志面板（编号、类型、时间、可展开的 JSON）；五处只读区域直接渲染 `fold` 的输出——队列（分组、状态摘要、「需要你」计数）、轨迹（复用 WP11 的 `console/trace/**`，不修改）、审批卡（当前审批卡的服务端字段：三问、停止时刻、`eligible_approvers`；不做动作按钮）、凭据（焦点步骤的产物引用与审批卡的 `evidence_refs`）、预算与成本条（`usage.updated` 的数字）。
  2. 产物卡片区按线程水合的顺序重放：每次跳转都重建处理器，只重放 `through_event_seq` 不大于当前编号的消息行，不再从 `a2ui` 事件补喂（同一批消息喂两遍会触发完整性错误或旧值覆盖新值）。
  3. 夹具加载方式由实现者实测后决定，判定标准三条：不复制夹具（与前端测试读同一份 `tests/workbench/replays/**`）；不新增读取测试目录的运行时接口；不用开发服务器或伪造接口。可先试构建期经 `import.meta.glob` 直接导入。
  4. 路由登记在任务台路由之下（`console/replays/**`，任务台基路径以 `router.tsx` 里已登记的为准）：WP04 的 `workbench/src/router.tsx` 的小改动。
  5. 步进到 `approval.required` 时焦点落在审批卡标题、不在任何按钮上，并用 assertive 播报一次；步进快捷键挂在查看器容器上，焦点在标题时仍可继续步进。
  6. 界面遵守 C-008 与 WP04 的 `DESIGN.md`：不使用渐变、模糊、表情符号图标；语义 token；所有文案经国际化（新增键在 `workbench/src/i18n/{en,zh}.json` 同时加，保持键集对等）。
  7. `workbench/tests/console/replays/**`：对六类夹具在**每一个**事件编号上断言 DOM 的五处与 `fold` 在该编号的输出一致（数字逐一同值）；焦点与播报；键盘步进；终态各显示预期文案（超时停止、失败三问、预算用完的原因）。
- **Files**: `workbench/src/features/console/replays/**`、`workbench/tests/console/replays/**`；允许清单外的小改动：`workbench/src/router.tsx`（登记回放路由，理由：卡片指定回放查看器在任务台路由下）、`workbench/src/i18n/{en,zh}.json`（新增查看器的文案键，理由：文案必须走国际化且键集对等）；仅当确需时另有 `workbench/vite.config.ts` 或 `workbench/tsconfig.json`（允许从 `workbench/` 之外导入夹具）与 `workbench/scripts/a11y-scan.mjs`（把本页登记进扫描清单），每处都在活动日志写明理由。
- **Parallel?**: 在 T100 之后。
- **Notes**: 夹具录制于临时工作区，工件本体不入库——凭据区显示工件引用（哈希与类型），并写明回放模式不提供 `GET /artifacts/{hash}` 预览，不要伪造预览。若 Vite 或 TypeScript 的配置不允许从 `workbench/` 之外导入夹具，才按 Files 行所列处理，并先确认是配置限制而不是路径写错。
- **验证**: `cd workbench && npm run test:console`；在查看器里另写一份「状态 → 需要你文案」的推导替换 `fold` 的输出，五处同步的用例必须变红；把焦点从审批卡标题改到步进按钮，焦点用例必须变红。

### Subtask T102 – 端到端走查与演示留档

- **Purpose**: 在真实浏览器、真实构建产物上把六类运行各回放一遍（参考文档 §10.2 第 9 步），并把演示留档。
- **Steps**:
  1. `workbench/e2e/replays.spec.ts`：启动真实应用（构建产物 + 临时工作区），打开回放查看器，对六类夹具各步进一遍，在关键编号上断言五处的内容；页面无控制台错误、没有 `data-a2ui-unknown`。
  2. 同一 spec 里对一次真实运行做一致性检查：经接口发起一次脚本化运行，打开它的 `GET /api/runs/{id}/replay` 结果走到最后一步，查看器显示的步数、状态与成本和 `GET /api/runs/{id}`、`/runs/{id}/steps` 同值。
  3. 可访问性扫描（WP04 的 `scripts/a11y-scan.mjs`，四档宽度）覆盖本页且无严重问题；脚本断言无横向滚动、焦点不被遮挡。
  4. 按「演示清单」向用户演示，把清单、每行的实际结果、证据文件名、演示日期与用户结论写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP18/README.md`；截图或录屏放 `demos/WP18/`。
- **Files**: `workbench/e2e/replays.spec.ts`、`kitty-specs/ontology-workbench-01M8K940/demos/WP18/**`
- **Parallel?**: 在 T101 之后。
- **Notes**: 端到端只针对构建产物，不用开发服务器、不用伪造接口、不用静态截图代替。浏览器二进制不可用时，在活动日志如实记录并说明未跑的部分，不要用单元测试冒充。
- **验证**: `cd workbench && npm run build && npx playwright test e2e/replays.spec.ts`；把查看器改成渲染手写的假状态，真实运行一致性检查那一段必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/run_engine/scenarios -q
pytest tests/workbench/test_replays.py tests/workbench/services/test_replay_export.py tests/workbench/routes/test_replay.py -q
cd workbench && npm ci
npm run test:console                         # fold/** 与 replays/**：由六类夹具驱动
npm run build && npx playwright test e2e/replays.spec.ts   # 只针对构建产物 + 真实应用 + 临时工作区
```

重录夹具（事件结构变更后）：`python -m semantica.workbench.tools.export_replay --all`，然后在活动日志写明改了什么结构、为什么重录；重录后 `pytest tests/workbench/test_replays.py -q` 必须重新通过。

夹具与数据：六类夹具在 `tests/workbench/replays/{clean,partial_failure,waiting_approval,timeout_stopped,failed,budget_paused}/`，由场景脚本在临时工作区用虚构小样本数据集录制；前端测试与查看器读同一份文件，不复制。

既有测试不受影响：`pytest tests/workbench/run_engine -q`（WP09、WP16、WP17 的用例）与 `npm run test:a2ui`、`npm run test:shell` 必须仍然通过。

## Risks & Mitigations

- **「夹具由真实运行录制」与「任务台从夹具开始搭」互相等待（R-23）** → 顺序写死：场景脚本 → 导出 → 折叠函数与查看器；场景脚本只依赖引擎，不依赖任何界面。
- **夹具与真实事件漂移** → 夹具记录事件结构哈希，回放测试在临时工作区重跑场景比对哈希；结构变更而未重录即变红。
- **线上与回放成了两条构建路径** → 只有一份 `fold.ts`；Node 测试对每一个快照点同时验证两种输入；评审时在前端全局搜第二份状态推导。
- **历史消息与事件日志重复投喂（R-17）** → 夹具里 `a2ui` 事件都有消息行；查看器重放协议消息时只喂消息行、不补喂 `a2ui` 事件。
- **夹具录制于临时工作区，回放里没有工件本体** → 凭据区只显示引用并如实说明；不伪造预览。
- **不得不碰到归属之外的文件** → WP11 的快照构建逻辑若不可复用，就经进程内 TestClient 调真实的 `GET /api/runs/{id}`，不改 WP11 的文件；清单外的文件（路由、文案、测试脚本、Vite 或 TypeScript 配置、可访问性扫描清单）确需改动时，每处按「允许清单外的小改动」在 Files 行写明理由。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/test_replays.py -q` 与 `npm run test:console`（回放驱动）全绿；`npx playwright test e2e/replays.spec.ts` 通过。
- [ ] 六类夹具全部由真实运行导出（`manifest.json` 可证），前后端共用同一份文件，没有复制。
- [ ] `fold.ts` 是唯一的折叠函数；线上输入与回放输入在六类夹具的每个快照点上一致。
- [ ] 已按演示清单向用户演示并留档：`kitty-specs/ontology-workbench-01M8K940/demos/WP18/README.md` 含清单、实际结果、证据文件名、演示日期与用户结论；**没有这份留档不得标记完成**。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；归属清单之外的改动都已标注理由。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再由 `semantica-workbench` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` M2 开头「先跑回放，再碰真实运行」为底。

**演示前准备**：

- 构建与安装：`cd workbench && npm ci && npm run build && cd ..`，然后 `uv pip install -e ".[workbench]"`。
- 启动：`semantica-workbench --workspace <临时目录> --port 8765 --no-browser`（工作区根也可用环境变量 `SEMANTICA_WORKBENCH_ROOT` 指向临时目录）。首次启动会在终端打印建模者、评审者、发布者三个预置身份的密钥，**只打印一次**，先记下来。
- 密钥：浏览器里粘贴任意一把预置身份的密钥即可进入；回放查看器是只读的，不挑角色。
- 数据：六类夹具已随仓库提交在 `tests/workbench/replays/**`（由真实运行录制），演示工作区里不需要另建数据。第 10 行的真实运行一致性检查需要在演示工作区里用脚本化模式发起一次「生成」：把虚构小样本数据集登记为来源即可。
- 模型与服务：**不需要**本地决策服务，也**不需要**对话模型——回放与脚本化运行都不调用模型；`/api/health` 里 `decision_model` 为假不影响本演示。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|--------------------------|----------|
| 1 | 打开回放查看器 | 列出六类运行：顺利、部分失败、等待审批、超时停止、失败、预算用完；每项带最终状态（已完成、部分完成、等待审批、已停止、失败、已暂停）与事件数 | FR-117 |
| 2 | 选「顺利」，连按「下一个事件」 | 事件编号每次加一；轨迹逐行出现，每步一行、带状态与一行结论；成本条的步数与 `usage.updated` 的 `steps_done` 同步增加；最后出现结束小结，做了多少步、耗时多少与 `run.finished` 的 `summary` 一致 | FR-117、FR-120 |
| 3 | 选「部分失败」走到最后 | 一步标「部分完成」，结论行里的数字是 33 与 4（命中与跳过），与该事件 `result` 的 `found`、`skipped` 同值；后面的步骤或审批卡里有一句交代这 4 个被跳过的对象 | FR-117、FR-074 |
| 4 | 选「等待审批」，步进到 `approval.required` | 审批卡出现，三问齐全：要做什么、影响什么（数量由服务端给出）、凭什么（来自第几步、依据版本 1）；卡上写「将于 HH:MM 自动停止」，HH:MM 等于事件里的 `timeout.stop_at`；队列分组跳到「需要你」，计数 1 | FR-117、FR-052、FR-101 |
| 5 | 同一夹具再步进到 `run.suspended` | 运行状态为「等待审批」；被暂停的那一步显示「等待批准」，事件日志里没有它的 `step.started` | FR-103、FR-120 |
| 6 | 选「超时停止」走到最后 | 审批卡转「超时停止」；运行状态「已停止」，原因写明等待超时，并标明可继续；被暂停的那一步与其后步骤都是「已跳过」 | FR-105 |
| 7 | 选「失败」走到最后 | 失败的那一步显示三问（发生了什么、为什么、能做什么）与重试用尽（首次加最多 3 次重试）；运行状态「失败」；之前的步骤与产物仍在（现场保留） | FR-108 |
| 8 | 选「预算用完」走到最后 | 预算区显示已用与上限两个数值并转错误色；运行状态「已暂停」，原因写明预算用满；暂停之后没有任何步骤开始 | FR-109 |
| 9 | 点事件日志里的任意一条，或把编号跳到中间 | 事件面板显示该条的编号、类型与 JSON；五处同时变到该编号的状态，与 `viewer_snapshots.json` 里同一 `as_of_seq` 的快照一致 | FR-120 |
| 10 | 同一夹具在「回放」与「线上」两种输入之间切换，走到最后 | 「回放」从 `run.started` 折叠整条流，「线上」取第 k 个快照再加之后的事件；两者的五处内容完全相同。对演示工作区里那次真实运行，查看器走到最后一步时的步数、状态与成本和接口返回同值 | FR-117、FR-120 |
| 11 | （终端，演示者操作）改夹具里一个事件字段名而不重录，跑 `pytest tests/workbench/test_replays.py -q` | 测试变红并指出结构变更未重录；撤回后恢复通过——夹具不是手写的，也不是永远通过的 | FR-117 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP18/README.md`——本清单、每行的实际结果、证据文件名、演示日期、用户结论（「通过 / 需返工」）；截图或录屏放 `demos/WP18/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**（留给后面的工作包，避免被问到还没做的功能）：

- 审批卡的九态与三个动作、真实点「批准并继续」（WP21）；查看器里的审批卡是只读的。
- 任务台的四区布局、任务队列、凭据面板与真实运行的运行视图（WP22）。
- 输入框与一问一答（WP20）；预算条、提额与权限清单界面（WP28）。
- 真实运行里的暂停、改一下、从这里继续——后端在 WP16，界面在 WP21、WP22；回放评测集的固化（WP33）。
- 凭据的工件预览：夹具录制于临时工作区，回放里只显示工件引用。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 六个夹具目录的 `manifest.json` 都写明由引擎录制；评审者重跑 `export_replay --all` 后 `schema_hash.txt` 不变。
2. 前端只有一份折叠函数：在 `workbench/src` 里搜不到第二份「状态 → 需要你或文案」的推导；`fold.ts` 不依赖 React 或 DOM。
3. 评审者自己跑一次变异：改一个事件字段名而不重录，`test_replays.py` 变红。
4. 五处同步的用例覆盖每一个事件编号，而不只是关键帧。
5. 端到端 spec 启动的是构建产物与真实应用，没有开发服务器或伪造接口。
6. `demos/WP18/README.md` 存在，含清单、实际结果、证据与用户结论。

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
