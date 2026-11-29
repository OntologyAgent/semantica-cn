---
work_package_id: WP21
title: 审批卡（九态、三问、改一下、从这里继续）
dependencies:
- WP04
- WP15
- WP16
- WP18
- WP19
requirement_refs:
- FR-052
- FR-053
- FR-056
- FR-104
- FR-105
- FR-106
- FR-081
- NFR-010
- NFR-011
- C-008
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T116
- T117
- T118
- T119
- T120
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: workbench/src/features/console/approval/
create_intent:
- workbench/e2e/approvals.spec.ts
- workbench/scripts/shoot_approvals.py
execution_mode: code_change
owned_files:
- workbench/src/features/console/approval/**
- workbench/tests/console/approval/**
- workbench/e2e/approvals.spec.ts
- workbench/scripts/shoot_approvals.py
priority: P1
role: implementer
tags:
- M2
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP21 – 审批卡（九态、三问、改一下、从这里继续）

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

本工作包交付任务台里**手写的审批卡**。三问（要做什么、影响什么、凭什么）的数量、依据版本与停止时刻全部由后端计算；九种卡面状态由服务端按当前查看者计算并下发，前端只渲染、不推导；动作是「批准并继续」「改一下」（卡内内联表单）「拒绝」「查看变化」「从这里继续」；按钮能否使用只取决于当前密钥的身份与服务端给出的 `eligible_approvers`、`author`、`required_role`，不可用时以文字说明原因。完成即满足：

- 九种卡面状态（等待、最后两分钟、数据已变化、已修改、他人已处理、超时停止、用户停止、已批准、已拒绝）各有**由回放夹具驱动**的可直达界面状态；组件测试逐态断言标题条文案、可见动作与不可用原因；`console/approval/**` 的源码里没有第二份状态推导。
- 审批卡出现时焦点落在标题、不在主按钮上，并用 assertive 级别播报；「最后两分钟」只把标题条加深一档，没有动画。
- 作者（发起运行的建模者）的密钥批准被拒并写入审计，卡面上按钮不可用并写明原因；持发布者角色的评审者密钥批准后，该步骤以其身份执行一次，后续步骤继续。
- 「改一下」把版本号从 v1.1 改成 v1.2 后按新参数重新计划、写明改了什么并回到等待，依据版本从 1 变成 2；超时停止后可「从这里继续」；数据已变化时主按钮变为「查看变化」，可采用新版本。
- L0/L1 步骤不出现任何审批卡。
- 1440/768/390 三档宽度的九态截图审查通过（人工门）；`npm run test:console`、`npm run test:a11y` 与 `npx playwright test e2e/approvals.spec.ts` 通过。

对应需求：FR-052、FR-053、FR-056、FR-104、FR-105、FR-106、FR-081、NFR-010、NFR-011、C-008、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 I-10、I-11、I-16、「提案状态机」「审批发生在一个步骤之前」「从批准到执行的授权链」、IC-18、R-21，以及 Test Strategy 里「暂停与恢复」「执行身份与授权」「回放」「人工门」四行；`spec.md` 的 FR-052、FR-053、FR-056、FR-104 至 FR-106、NFR-010、NFR-011，US3 的验收场景，以及边界情况「审批期间依据变化」「审批超时」「他人已处理」；`research.md` 的「人在环上返工」（H-01 执行身份的授权载体、H-13 界面技能的硬规则、H-16 定时器）；`contracts/rest-api.md` 的「提案与审批（不经模型）」一节与 `GET /proposals/{id}` 样例；`contracts/sse-events.md` 的 `approval.required`、`proposal.updated`、「典型序列」与「身份变化」一条；`data-model.md` 的 Entity 8（卡面九态的推导表）与 Entity 9；`quickstart.md` 的 M2 第 2 至 6 步。界面规则以 `workbench/DESIGN.md`（WP04）为准；`agent-interaction-design.md` 的 §3.4、§6.2、§8.2 是只读参考，不复制进仓库。

依赖的工作包已经交付了什么、本包如何接上：

- **规则与服务端（WP03、WP15、WP16）**：卡面九态只由 `domain/display_state.py` 推导，经 `GET /api/proposals/{id}` 的 `display_state` 下发；批准、改一下、拒绝、停止、采用新依据的端点与守卫在 `routes/proposals.py`；「从这里继续」只有 `POST /api/runs/{id}/resume` 一个入口。**本包只调用，不重写任何规则，不改任何后端文件。**
- **数据分两路**：三问的服务端字段（`what`、`impact`、`basis`、`timeout.stop_at`、`options`、`eligible_approvers`）来自 `approval.required` 与 `proposal.updated` 事件，由 WP18 的折叠函数 `workbench/src/features/console/fold.ts` 折进 WP11 `console/model.ts` 的视图模型；按查看者的部分（`display_state`、`final_minutes_at`、`deadline_at`、`evidence_version`、`approvals`、`author`）线上来自接口响应——`GET /api/proposals/{id}`，或运行快照 `GET /api/runs/{id}` 里按查看者计算的 `proposal`（`RunSnapshot`）；回放时来自夹具里按事件编号对齐的查看者快照。
- **回放（WP18）**：九个可达状态必须由 `tests/workbench/replays/**` 的夹具驱动（查看器在 `console/replays/**`），不得手写假状态。
- **不在声明依赖里的部分**：运行视图（WP22）、输入框（WP20）与创建运行的接口（WP19）可能尚未合并。所以本包自带一个最小的卡片宿主（T117），九态直达走回放查看器；实时流程怎样发起任务见 T119。
- **身份（WP03、WP04）**：当前身份取自 `GET /api/identity`（`workbench/src/api/identity.ts`）；预置的发布者同时具备评审者角色，所以「持发布者角色的评审者密钥」就是预置的发布者密钥。

硬性约束：

- **开闭原则（C-001）**：本包只新增归属文件；需要动既有文件时一律按「允许清单外的小改动」处理，在 Files 行写明文件与理由。
- **前端不得再写一份推导**：组件里不得出现由提案的 `state`、当前时间或项目指针推出卡面状态的表达式。允许做的只有两件事——按 `display_state` 选文案与动作；比对当前身份与 `eligible_approvers`、`author.id`、`required_role` 得出「这个人能不能处理」（这是 `contracts/sse-events.md` 明确交给客户端的唯一一件事）。
- **重取时机只有四处**：服务端给出的 `final_minutes_at`、`deadline_at`、收到该提案的 `proposal.updated`、身份变化。重取结果按 `as_of_seq` 丢弃编号不大于已应用编号的响应。没有轮询。
- **直达 REST，不经模型（FR-056）**：五个动作只调用提案与运行控制接口；`console/approval/**` 不得引入 WP19 的任何工具或模型调用。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；组件内只写语义 token（`--attention-*`、`--text`、`--muted`、`--faint`、`--border`、`--primary`），不写裸色值；「最后两分钟」的标题条上只用 `--attention-ink` 与 `--text`。尺寸：圆角 8、1px 边、无阴影，标题条高 36，正文内边距 16 至 20，三行用「标签列 64px 加内容」的栅格，影响数量 24px/600 用正文墨色，脚注 12px 加一条 1px 分隔线。
- **每屏一个实心主按钮**：审批卡在场时实心按钮是卡片的主按钮，输入框的「跟进」让位（WP20 已处理）；没有可执行动作的状态（已批准、已拒绝、他人已处理）不出现实心按钮。
- **文案**：按钮说结果（「批准并继续」「改一下」「拒绝」「查看变化」「从这里继续」），不用「确定」「取消」；脚注写停止时刻「将于 14:21 自动停止」，不写倒计时长；`impact.irreversible` 为真时不可逆的后果单独一行。文案走 `workbench/src/i18n/{zh,en}.json`，两种语言都加。
- 夹具、截图与演示数据一律虚构（C-004），不出现真实企业名与真实单号；端到端只针对「构建产物 + 真实应用 + 临时工作区」。

本工作包**不做**：提案状态机与守卫（WP03、WP15）、暂停与五种唤醒（WP16）、运行视图与四区布局（WP22 负责把审批卡组合进运行视图）、逐步放权的脚注「以后这类操作自动执行？」（WP28 在本包文件上加）、从页面对已批准提案点「发布」的页面入口（接口在 WP15，页面随治理页）、输入旁路里说怎么改（WP20、WP19）、终裁提案的三选一（`adjudicate` 动作类，WP31 在本包的卡上加）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP04、WP15、WP16、WP18，须等它们合并进 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP21 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T116 – 审批卡骨架与三问渲染

- **Purpose**: 先把「三问」这块每轮都一样的结构画对：全部字段来自服务端，数字不由前端算。
- **Steps**:
  1. 新建 `workbench/src/features/console/approval/ApprovalCard.tsx`：属性取当前提案的服务端字段（由 `approval.required` 与 `proposal.updated` 折出）与按查看者的接口字段；不接收任何由调用方算好的状态，`display_state` 必须原样来自接口响应或夹具快照。
  2. 三问三行，按「标签列 64px 加内容」的栅格。「要做什么」显示 `title` 与 `what`（说明文字，数量不写在文字里）；「影响什么」显示 `impact` 的数量（`classes_changed`、`properties_changed`、`instances_affected`：24px/600、正文墨色、右对齐且等宽）、`downstream` 列表，`irreversible` 为真时单独一行后果说明；「凭什么」显示 `basis.from_step`（「来自第 N 步」，可点）、`basis.excluded`（排除了什么）、`evidence_refs` 的工件链接与依据版本 `evidence_version`。
  3. 标题条（高 36）：等待态显示「这一步要你拍板」；脚注显示停止时刻（由 `timeout.stop_at` 或 `deadline_at` 按本地时区格式化成「将于 HH:MM 自动停止」）与所需批准数 `approvals`/`required_approvals`。
  4. 新建 `approval.css`：只用语义 token，尺寸按上文；不写任何 `transition`、`animation`、`@keyframes`。
  5. 在 `workbench/src/i18n/{zh,en}.json` 与类型声明里加全部文案键，键集对等检查（`scripts/check-i18n.mjs`）必须通过。
- **Files**: `workbench/src/features/console/approval/**`、`workbench/tests/console/approval/**`。允许清单外的小改动：`workbench/src/i18n/**`（新增文案键），理由：文案必须走国际化。
- **Parallel?**: 否——T117、T118、T119 依次以它为前提；只有 T120 的截图脚本可以同时搭。
- **Notes**: 文案以界面技能 §6.2 的九态表为底，名词按本体领域改（例如「草稿」而不是「名单」），最终文案由实现者定并写进两种语言。`impact` 的字段名以 `contracts/rest-api.md` 的 `GET /proposals/{id}` 样例为准；样例里没有的数量不要在前端算。
- **验证**: `cd workbench && npm run test:console` 里「等待审批」夹具的用例：三行标签、`impact` 的三个数量、依据版本与「将于 … 自动停止」都出现在 DOM 里，且每个数字都能在夹具对应事件里逐字找到；在组件里手工拼一个数量（变异）必须变红。

### Subtask T117 – 九态渲染与定时重取

- **Purpose**: 九种卡面状态长相一致、各可直达；重取只在服务端指定的时刻发生。
- **Steps**:
  1. 写 `useProposal(proposalId)`（或等价的小钩子）：挂载时 `GET /api/proposals/{id}`（调用方手里已有运行快照里按查看者计算的 `proposal` 时可以它作初值，但仍以接口刷新为准）；用 `setTimeout` 在 `final_minutes_at` 与 `deadline_at` 各安排一次重取（时刻已过则立即重取）；订阅项目流，收到该提案的 `proposal.updated` 时重取；身份变化时重取。每次响应带 `as_of_seq`，编号不大于已应用编号的丢弃。卸载时清定时器。
  2. 按 `display_state` 的九个取值（`waiting`、`final_minutes`、`stale`、`revised`、`handled_by_other`、`timed_out`、`stopped`、`approved`、`rejected`）写一张渲染表：标题条文案、是否加深一档、可见动作、是否折叠成一行。这张表是组件里唯一一处按状态分叉的地方。
  3. 各态表现：`stale` 的标题条提示「在你查看后有变化」，数量显示「旧 → 新」并列出 `change_note`（变了什么），主按钮改为「查看变化」；`revised` 写明改了什么后回到等待；`handled_by_other` 不显示批准按钮，写明谁、何时、依据哪个版本；`timed_out` 与 `stopped` 的标题条分别为「等待超时，任务已停止」「任务已停止」（后者写明是用户点的停止），可「从这里继续」；`approved` 与 `rejected` 折叠成一步，带时间、批准人、依据版本（`executed` 另附「已发布」；`rejected` 之后的步骤标「已跳过」）。
  4. `final_minutes`：只切换标题条的 token（底色用深一档的 `--attention` 底），不加动画，不加倒计时文字。
  5. 新建 `ApprovalCardHost.tsx`：最小宿主，从地址里取 `proposal_id`，用 `useProposal` 取数并渲染一张卡。它是回放查看器之外唯一挂载审批卡的地方，供实时演示与截图脚本使用；在 `workbench/src/router.tsx` 登记一条路由。WP22 交付运行视图后把 `ApprovalCard` 组合进去，宿主保留。
  6. 组件测试：对每个状态，用夹具里对应的查看者快照渲染一张卡，断言标题条文案与可见动作符合渲染表，且 `document.activeElement` 不是主按钮。
- **Files**: `workbench/src/features/console/approval/**`、`workbench/tests/console/approval/**`。允许清单外的小改动：`workbench/src/router.tsx`（宿主页的路由），理由：实时卡片需要一个可打开的地址；若六类夹具覆盖不全（见 Notes），在 `tests/workbench/run_engine/scenarios/**` 增补场景脚本并用 `semantica/workbench/tools/export_replay.py` 重新导出到 `tests/workbench/replays/**`，理由：九态必须由真实运行录制，而六类运行只直接产生「等待」与「超时停止」两态。
- **Parallel?**: 否——依赖 T116。
- **Notes**: 九态的推导顺序在 `data-model.md` 的 Entity 8（有序、取首个命中），本包不复述这张表，更不实现它。「旧 → 新」所需的依据版本列表来自 `GET /api/proposals/{id}/evidence-versions`。夹具里「最后两分钟」与「数据已变化」的快照必须是录制当时服务端算出的 `display_state`，不得手改。直达地址沿用 WP18 回放查看器的形式（夹具、事件编号与查看者），不要为切状态另造路由。重取乱序时旧盖新的防护是按 `as_of_seq` 丢弃，测试里要让后一次响应先到。
- **验证**: `cd workbench && npm run test:console`：把任一用例输入里的 `display_state` 换成别的值，对应用例必须变红（证明组件只认服务端下发的值）；用假定时器推进到 `final_minutes_at`，断言恰好重取一次，且两次定时之外没有别的定时器（`getTimerCount()` 为 0）。

### Subtask T118 – 动作、按钮可用性与焦点

- **Purpose**: 五个动作直达后端；谁能点由身份决定，不能点时说清楚为什么；卡片出现时不抢主按钮的焦点。
- **Steps**:
  1. 动作直达：「批准并继续」调 `POST /api/proposals/{id}/approve`；「拒绝」调 `/reject`；「改一下」调 `/edit`（请求体带 `params`）；「查看变化」调 `GET /api/proposals/{id}/evidence-versions`，「采用新版本」调 `POST /api/proposals/{id}/adopt-evidence`（请求体带 `version`）；「从这里继续」调 `POST /api/runs/{id}/resume`。全部经 `workbench/src/api/client.ts`（带 `X-API-Key`）；错误按统一形态显示在卡内（`SELF_APPROVAL`、`FORBIDDEN_ROLE`、`NOT_ELIGIBLE_APPROVER`、`INSUFFICIENT_APPROVALS`、`EVIDENCE_CHANGED`、`RUN_NOT_RESUMABLE`）。
  2. 「改一下」用卡内内联表单：点「改一下」在卡内展开一个非模态表单，字段取该步骤的可改参数（字段表由实现者按动作类定义，判定标准：每个字段的键必须是该步骤参数里已有的键，值只含标识符与枚举或数值；发布是 `version_label`，它在请求体里的位置以 `contracts/openapi.yaml` 里 `{action}` 的定义为准）；保存中按钮为 loading；保存后表单收起，卡片进入 `revised`（`proposal.updated`），等新的 `approval.required`（依据版本递增）到达后显示新的依据版本。`replan.started` 只在运行流上，宿主页不依赖它。任何情况下不弹窗。
  3. 可用性规则写成纯函数 `canAct(viewer, proposal)`：输入当前身份与接口字段，输出每个动作是否可用及原因文案键。作者是当前身份时批准、改一下、拒绝不可用（「你是作者，不能批准自己的提案」）；`eligible_approvers` 为空时不可用（「没有持有所需角色的评审者」）；当前身份不在其中时不可用（写明需要的 `required_role`）；`approvals` 小于 `required_approvals` 时显示「还需 k 票」；`stale` 时批准不可用（「依据已变化，先查看变化」）；`timed_out` 与 `stopped` 只有「从这里继续」。不可用的按钮保留在原位、置灰，原因文字紧挨着它。
  4. 焦点与播报：卡片首次出现时（同一 `proposal_id` 加 `evidence_version` 只一次）把焦点移到卡片标题（标题带 `tabIndex={-1}`）；重取与状态切换不移动焦点；卡片容器用原生 `aria-live="assertive"` 播报三问摘要。不发明 ARIA。
  5. 实心按钮：等待与最后两分钟是「批准并继续」；`stale` 是「查看变化」；超时停止与用户停止是「从这里继续」。「改一下」描边，「拒绝」是注意态墨色的文字按钮。
- **Files**: `workbench/src/features/console/approval/**`、`workbench/tests/console/approval/**`。
- **Parallel?**: 否——依赖 T117。
- **Notes**: 置灰的按钮点不到，所以「作者批准被拒并写审计」在界面上的表现是「按钮不可用加原因」，在接口上的表现由端到端测试直接调用验证（T119）。两票的提案（`required_approvals` 为 2）：当前查看者已投过一票时按钮应不可用——`GET /proposals/{id}` 是否带「我是否已批准」文档未写；若没有，在 WP15 的提案响应里加一个按查看者计算的字段属于允许清单外的小改动（记录理由），前端不得靠本地缓存推断。
- **验证**: `cd workbench && npm run test:console`：以作者身份渲染等待态，断言「批准并继续」带 `disabled` 且原因文字含「作者」；以合格批准者身份渲染，断言焦点在标题、容器是 `aria-live="assertive"`；把焦点代码改成聚焦主按钮，测试必须变红。

### Subtask T119 – 回放驱动的九态走查与端到端

- **Purpose**: 把九态、被拒与批准后执行、改一下、从这里继续、查看变化钉成会失败的检查。
- **Steps**:
  1. `workbench/tests/console/approval/**`：九态各一个用例，输入是夹具里对应的查看者快照与事件；断言标题条、动作、原因文字、焦点与播报；再加「L0/L1 不出卡」的用例（「顺利」夹具全程不渲染审批卡）。
  2. `workbench/e2e/approvals.spec.ts`（构建产物、真实应用、临时工作区；三个预置身份的密钥从首次启动的终端输出捕获，不写进仓库）：发起一个含发布步骤的任务——用 WP19 的创建运行接口（`POST /api/projects/{id}/runs`，带 `instruction` 与 `preview_plan`，再 `POST /api/runs/{id}/start`），任务台输入框已合并时也可以在界面输入「生成并发布」。运行停在发布之前，审批卡出现，焦点在标题（在 WP22 的运行视图里看，或打开宿主页的地址）。
  3. 用建模者密钥直接调 `POST /api/proposals/{id}/approve`：期望 403 `SELF_APPROVAL`，`GET /api/audit-events?object_id=<提案编号>` 里出现 `outcome` 为 `denied` 的一行；换发布者密钥点「批准并继续」：`GET /api/runs/{id}/steps` 里该步的 `executed_by` 等于发布者的身份标识，后续步骤完成，轨迹里该步折叠成带时间、批准人、依据版本的一行。
  4. 再发起一次，等待时「改一下」把版本号从 v1.1 改为 v1.2：断言 `proposal.updated` 之后 `GET /api/proposals/{id}` 的 `evidence_version` 从 1 变 2、写明改动、卡片回到等待。
  5. 超时与数据已变化：超时用「超时停止」夹具，或把临时工作区策略文件里的超时调短；等待期间在另一个会话用建模者密钥保存一次草稿编辑，使当前草稿指针移动，卡片转 `stale`，「查看变化」后「采用新版本」，依据版本递增并回到等待。
  6. 可访问性：把九个直达状态登记进 WP04 的可访问性扫描清单，四档宽度无严重问题；断言吸顶时焦点元素不被遮挡、页面不横向滚动；卡片出现后直接按回车不得发出 approve 请求。
  7. 时延（NFR-010）：端到端里记录运行流收到 `approval.required` 的时刻与审批卡出现在 DOM 的时刻，断言差值 ≤ 1 秒（轮询间隔不大于 100 毫秒）；回放用例用夹具事件的时间戳与渲染完成时刻做同一断言。
- **Files**: `workbench/tests/console/approval/**`、`workbench/e2e/approvals.spec.ts`。允许清单外的小改动：可访问性扫描的状态清单（WP04 的 `scripts/a11y-scan.mjs` 或其配置），理由：九态是本包新增的可达状态。
- **Parallel?**: 是——组件测试部分与 T118 并行，端到端部分等 T118。
- **Notes**: 真实运行在无模型的脚本化模式下进行（`quickstart.md` 的 M2），不需要决策服务。创建运行的接口属于 WP19，而 WP19 不在本包的声明依赖里：开工时若它尚未合并，先完成不依赖它的部分（九态、可用性、焦点、回放走查）并记入活动日志，实时用例在 WP19 合并后补跑，补跑通过前不得标记完成。截止时刻按原值生效、重启后仍可批准并继续属于 WP16 的测试，本包不重复。
- **验证**: `cd workbench && npx playwright test e2e/approvals.spec.ts` 全绿；临时把 `canAct` 改成不看 `author`，作者用例必须变红；把定时重取去掉，「最后两分钟」用例必须变红。

### Subtask T120 – 三档宽度截图审查与演示留档

- **Purpose**: 九态在宽屏、平板、手机三档下都看得清、点得到，并且用户亲眼看过。
- **Steps**:
  1. 新建 `workbench/scripts/shoot_approvals.py`：用临时工作区启动带构建产物的真实应用，依次打开九个直达状态，对 1440、768、390 三档宽度各出一张图，输出到演示目录。出图与窄屏裁切复用 WP04 的 `workbench/scripts/shoot.py`（导入它的函数或以子进程调用），不自己拼 Chrome 命令（窄于 500px 会得到假图）。
  2. 窄屏规则：窄于 640 时三个动作纵向堆叠、批准按钮高 44；审批卡吸顶时下方内容留出等高的内边距，焦点元素不被遮挡；触控目标不小于 24×24。
  3. 人工审查截图：对照 `DESIGN.md` 与界面技能的验收清单，修最差的三处再看，最多三轮；把结论（哪些通过、修了什么）写进活动日志。
  4. 按「演示清单」向用户演示，写 `kitty-specs/ontology-workbench-01M8K940/demos/WP21/README.md`（清单、每行实际结果、证据文件名、演示日期、用户结论），截图放 `demos/WP21/`。
- **Files**: `workbench/scripts/shoot_approvals.py`、`kitty-specs/ontology-workbench-01M8K940/demos/WP21/**`。
- **Parallel?**: 否——最后做。
- **Notes**: `quickstart.md` 写的 `python3 scripts/shoot.py approvals --widths 1440,768,390` 若需要在 `shoot.py` 里登记「approvals」这个页面目标，属于 WP04 文件的小改动（记录理由）。截图里的运行编号与项目名都是虚构数据。
- **验证**: `cd workbench && python3 scripts/shoot_approvals.py` 产出 27 张图（9 态乘 3 档）且 390 宽的图宽度确实是 390；任一状态缺图，或 390 宽的图实际不是 390 宽时，脚本必须以非零状态退出（变红）。

## Test Strategy

按模块运行；任务台组件测试与走查全部由回放夹具驱动（`tests/workbench/replays/**`，前后端共用同一份文件），不手写假状态；端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器里运行，不用开发服务器、不用伪造接口：

```bash
pytest tests/workbench/test_replays.py -q                 # 夹具仍有效（事件结构哈希一致）
cd workbench && npm ci && npm run build
cd workbench && npm run test:console                      # 审批卡九态、焦点与播报、重取时机、可用性
cd workbench && npx playwright test e2e/approvals.spec.ts
cd workbench && npm run test:a11y                         # 九个直达状态乘四档宽度
cd workbench && python3 scripts/shoot_approvals.py        # 1440/768/390 乘九态，随后人工审查
```

夹具与数据：虚构的小样本数据集，项目基础 IRI 为 `https://example.org/demo/`；三个预置身份的密钥由端到端夹具从首次启动的终端输出捕获。只跑本包用例的办法按 `workbench/package.json` 里脚本的定义。

既有测试不受影响：`pytest tests/workbench/routes/test_proposals.py tests/workbench/services/test_approval_service.py -q` 与 `cd workbench && npx playwright test e2e/trace.spec.ts e2e/composer.spec.ts` 仍然通过（本包不改后端，也不改 WP11、WP20 组件的行为）。

## Risks & Mitigations

- **六类夹具只直接产生「等待」与「超时停止」两态** → 为其余七态增补场景脚本并重新导出（真实运行录制），不手写快照；若发现 WP18 的夹具已覆盖，以夹具为准。
- **前端悄悄长出第二份推导（例如为了显示剩余时间自己比较时间）** → 组件源码里 `Date.now()` 只允许用来算定时器延迟；T117 的变异用例与 Review Guidance 第 1 条兜住。
- **创建运行的接口（WP19）不在声明依赖里** → 开工时若 WP19 未合并，先完成不依赖它的部分并记入活动日志；实时用例在 WP19 合并后补跑，通过前不得标记完成（T119）。
- **两票提案里「我已批准」无字段** → 见 T118 的 Notes；不在前端推断。
- **回车误触批准** → 焦点落在标题；端到端里有「卡片出现后按回车不发请求」的断言。
- **截图审查流于形式** → 写入完成定义；没看过渲染结果不得报告完成。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `npm run test:console`、`npx playwright test e2e/approvals.spec.ts`、`npm run test:a11y` 全绿；`pytest tests/workbench/test_replays.py -q` 仍通过。
- [ ] 九态乘三档宽度的截图已人工审查，结论在活动日志。
- [ ] 组件源码里没有卡面状态的第二份推导（T117 的验证成立）。
- [ ] 已按演示清单向用户演示，`demos/WP21/README.md` 留档并有用户结论（C-010）；没有留档不得标记完成。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；允许清单外的改动都在活动日志里有理由。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物加真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再以 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M2 第 2 至 6 步为底。

**演示前准备**

```bash
cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && uv pip install -e ".[workbench]"
cd workbench && npm ci && npm run build && cd ..
SEMANTICA_WORKBENCH_ROOT="$(mktemp -d)/demo" semantica-workbench --port 8765 --no-browser
```

- 密钥：首次启动在终端打印建模者、评审者、发布者三个预置身份的密钥（只打印一次），三把都记下。审批卡本身用**建模者**（作者）与**发布者**（持发布者角色的评审者）两把。
- 数据：按 `quickstart.md` 的 M1 建一个虚构项目（基础 IRI `https://example.org/demo/`），登记虚构小样本数据集并运行一次生成，使项目有一份草稿。
- 模型与服务：全程是无模型的脚本化模式，**不需要对话模型，也不需要本地决策服务**（审批卡与它们无关）。
- 超时：演示「超时停止」需要短的审批超时——把临时工作区里 `policy/risk_policy.yaml` 的超时分钟数调小（服务会检测到变更、写审计并重新加载），或用回放查看器打开「超时停止」夹具。
- 发起任务与看卡的位置：任务台（WP22）已交付时，在任务台输入「生成并发布」并在运行视图里看卡；尚未交付时，用创建运行的接口发起（`POST /api/projects/{id}/runs` 后 `POST /api/runs/{id}/start`，带建模者密钥），并打开本包卡片宿主页的地址。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|----------------------------|----------|
| 1 | 以建模者密钥发起一个「生成并发布」的任务并开始执行（入口按上面的说明） | 运行停在「发布」之前；审批卡出现，标题条「这一步要你拍板」，「要做什么」「影响什么」「凭什么」三行齐全，影响行的类数与属性数与质量报告一致，脚注写「将于 HH:MM 自动停止」；键盘焦点在卡片标题上（再按 Tab 才到按钮）；读屏播报卡片内容 | FR-052 |
| 2 | 逐个打开九态的直达地址（回放查看器） | 每张卡的标题条与动作和九态表一致：等待；最后两分钟（标题条更深一档、没有动画）；数据已变化（主按钮是「查看变化」，数量显示「旧 → 新」）；已修改（写明改了什么）；他人已处理（没有批准按钮，写明谁、何时、依据哪个版本）；超时停止；用户停止；已批准与已拒绝（折叠成一步） | FR-053 |
| 3 | 同上九态，窗口依次调到 1440、768、390 宽 | 三档下三问都完整可读；窄屏三个动作纵向堆叠、批准按钮更高；没有横向滚动条；吸顶的卡片不盖住正在操作的控件 | FR-053、NFR-006 |
| 4 | 在等待态看「批准并继续」（当前是建模者密钥） | 按钮置灰点不动，旁边写着「你是作者，不能批准自己的提案」 | FR-054、FR-056 |
| 5 | 换发布者密钥，点「批准并继续」 | 卡片折叠成一行，带批准时间、「发布者」与依据版本；发布这一步执行了一次，后续步骤继续；`GET /api/audit-events?object_id=<提案编号>` 里能查到这次批准（审计检索页要到 WP28 才有，此时用接口核对） | FR-104、FR-054 |
| 6 | 再发起一次，等待时点「改一下」，把版本号 v1.1 改成 v1.2 并保存 | 卡内展开表单（没有弹窗）；保存后卡片写明「版本号 v1.1 → v1.2」，依据版本从 1 变成 2，卡片回到等待并给出新的停止时刻 | FR-104、FR-121 |
| 7 | 等到超时（或打开「超时停止」夹具） | 标题条「等待超时，任务已停止」，发布那一步没有执行；点「从这里继续」后卡片回到等待、依据重新校验、脚注是新的停止时刻 | FR-105 |
| 8 | 等待期间在另一个标签页以建模者密钥改一个类的标签并保存，回到审批卡 | 标题条提示「在你查看后有变化」，主按钮变成「查看变化」；点开看到旧版本到新版本与变了什么；点「采用新版本」后依据版本递增、卡片回到等待 | FR-106 |
| 9 | 发起一个只有生成与质量检查的任务（不含发布） | 全程没有审批卡，L0/L1 步骤直接执行 | FR-051 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP21/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论（「通过」或「需返工」）；截图或录屏放 `demos/WP21/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：任务台整体布局、队列「需要你」计数与运行条徽标（WP22）；输入旁路里说怎么改（WP20）；逐步放权脚注（WP28）；从页面对已批准提案点「发布」（WP15 的接口，页面入口随治理页）；两票的计划类提案（只在策略里有 L3 动作类时出现，本包只保证显示「还需 k 票」）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `workbench/src/features/console/approval/**` 里有没有第二份推导：搜 `Date.now()`、对 `state` 的比较、对 `deadline_at` 的比较；只应出现「按 `display_state` 查渲染表」与定时器延迟的计算。
2. 重取时机是否只有 `final_minutes_at`、`deadline_at`、`proposal.updated`、身份变化四处；有没有轮询。
3. 焦点与播报：卡片出现时焦点在标题；`aria-live` 是 assertive；重取与状态切换不移动焦点。
4. 九个直达状态的输入是否都来自夹具的查看者快照；若有新增夹具，确认由真实运行导出（夹具的 `manifest.json` 记了引擎版本与参数），不是手写。
5. 「最后两分钟」确实没有动画（`approval.css` 里没有 `transition`、`animation`）。
6. `demos/WP21/README.md` 是否齐全，用户结论是否为「通过」。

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
