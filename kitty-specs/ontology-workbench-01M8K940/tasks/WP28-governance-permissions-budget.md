---
work_package_id: WP28
title: 治理页：权限清单、预算条、逐步放权与审计检索
dependencies:
- WP17
- WP21
- WP22
requirement_refs:
- FR-051
- FR-109
- FR-110
- FR-115
- FR-064
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T155
- T156
- T157
- T158
- T159
- T160
phase: Phase 3 - 现成本体与演化（M3）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: semantica/workbench/services/delegation.py
create_intent:
- semantica/workbench/services/delegation.py
- semantica/workbench/services/permissions.py
- semantica/workbench/repositories/delegations.py
- semantica/workbench/routes/governance.py
- workbench/e2e/governance.spec.ts
- tests/workbench/services/test_delegation_service.py
- tests/workbench/services/test_permissions_service.py
- tests/workbench/routes/test_governance.py
execution_mode: code_change
owned_files:
- semantica/workbench/services/delegation.py
- semantica/workbench/services/permissions.py
- semantica/workbench/repositories/delegations.py
- semantica/workbench/routes/governance.py
- workbench/src/features/governance/**
- workbench/src/features/console/credentials/**
- workbench/tests/governance/**
- workbench/tests/console/credentials/**
- workbench/e2e/governance.spec.ts
- tests/workbench/services/test_delegation_service.py
- tests/workbench/services/test_permissions_service.py
- tests/workbench/routes/test_governance.py
priority: P2
role: implementer
tags:
- M3
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP28 – 治理页：权限清单、预算条、逐步放权与审计检索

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

本工作包交付「能力、代价与边界可见」的界面：凭据栏里的两张清单（「它能看到什么」「它能动什么」）与预算条；治理页——本期预算与用量、提额、逐步放权的开启与关闭、风险策略查看、审计事件检索与哈希链校验。服务核心（用量记录、预算检查、预算暂停）在 WP17，本包交付治理相关的服务、路由与界面。完成即满足：

- 只有策略标为可委托的动作类、且同一发起者连续批准达到阈值，才出现开启入口；L3 与不可逆动作类不可委托（接口返回 400，界面不提供入口）。
- 开启后仍生成提案并走同一执行入口（`services/execution.py`）、无需批准；执行身份为发起者且必须持有所需角色（缺角色照旧出卡）；每次运行有次数上限。
- 在途运行中关闭授权后，下一步立即恢复审批；开启与关闭都写入审计；授权只能由人显式开启，敌意模型调用开启接口被拒。
- 预算调到很小再发起任务：预算用满时在下一步开始前暂停、已批准的单步执行完、预算条变红并给出提额或缩小范围的出路；用量缺失时成本条显示缺失、预算状态为「未知」；提额写审计且不得超过工作区总上限。
- 两张清单与风险策略一致，默认折叠成标题加计数，这里只读；治理页只读展示策略内容与哈希。
- 审计事件可按项目、人、提案与时间检索，能回答「谁在何时基于哪个版本批准了什么、由谁执行」；链校验报告是否完整与首个被改动的位置。
- `pytest tests/workbench/services/test_delegation_service.py tests/workbench/services/test_permissions_service.py tests/workbench/routes/test_governance.py -q` 与 `npx playwright test e2e/governance.spec.ts` 通过。

对应需求：FR-051、FR-109、FR-110、FR-115、FR-064、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 I-5、I-19、I-23、IC-20，以及 Test Strategy 的「逐步放权与预算」「审计完整性」「端到端」三行；`spec.md` 的 US13 与 US9 的验收场景，FR-051、FR-109、FR-110、FR-115、FR-064，D-14、D-15，Q-04 与 Q-06；`data-model.md` 的 Entity 17（审计事件）、Entity 19 至 21（用量、预算、放权授权）及其不变量；`contracts/rest-api.md` 的「元信息与治理」一节；`contracts/openapi.yaml` 里 `/projects/{project_id}/budget`、`/delegations`、`/permissions`、`/policy/risk`、`/audit-events`、`/audit-events/verify` 与 `DelegationGrant`；`contracts/sse-events.md` 的 `run.paused`（原因 `budget_exhausted` 与 `budget_unknown`）；`research.md` 的「人在环上返工」H-05、H-10 与 D-T25、D-T40；`quickstart.md` 的 M3 第 3、4、5、7、8 步与「陷阱速查」的最后一条。`agent-interaction-design.md` 的 §3.5 是只读参考（它的 §4.5 与规格有差别，见 Risks）。

依赖的工作包已经交付了什么、本包如何接上：

- **预算与用量核心（WP17）**：`services/budget.py`（工作区总上限、项目本期预算、本期用量；预算状态为已知、用满或未知）、`services/usage.py`、`routes/usage.py`（`GET /api/runs/{id}/usage`）、`services/run_engine/budget_gate.py`（用满或未知时在安全点暂停，已批准的单步执行完）。本包只做读写接口与界面，不改它们。
- **审批卡与任务台（WP21、WP22）**：`workbench/src/features/console/approval/**` 是审批卡（脚注由本包加）；凭据栏容器在 WP22，本包把两张清单与预算条挂进去。
- **提案、执行与引擎（WP03、WP09、WP15、WP16）**：风险策略在 `policy/risk_policy.yaml`（人工编辑，含「是否可委托」），由 `domain/risk_policy.py` 加载；唯一的执行函数是 `services/execution.py`；运行引擎的 `StepGate` 协议与组装根 `compose.py` 在 WP09；审批门在 WP16 的 `suspension.py`。
- **审计（WP02、WP03）**：审计表只增不改，带哈希链与拒绝改写的触发器；仓储在 `repositories/audit_events.py`；只有已认证身份的操作进审计链。

硬性约束：

- **逐步放权是人的授权（I-19）**：只对策略文件里标为可委托的 L2 动作类生效；不可逆的动作类不可委托，L3 永不适用；只能由人在界面上显式开启，模型不能开关，模型的工具目录里也没有对应的工具；开启与关闭写入审计。
- **放权只免除批准人数**：开启后该发起者的这类操作仍走同一个提案与执行入口；执行身份为发起者且必须持有 `required_role`，否则照旧出卡；每次运行有次数上限；动作类由服务端按工具名从策略解析，模型给的级别与动作类一律忽略。
- **有效级别在每一步开始的同一事务里求值**：关闭对在途运行的下一步立即生效。
- **不改 WP09、WP16 的引擎文件**：放权门以 `StepGate` 协议接入，在组装根 `compose.py` 里注入（一行，属于允许清单外的小改动）。
- **费用只取提供商返回的用量记录**（I-23）：缺失时显示缺失而不是估算；任何一次调用的用量缺失时预算状态为「未知」，不把缺失当零；提额不得超过工作区总上限（`workspace.yaml` 里的 `budget_cap`）。
- **风险策略是文件**：没有修改它的接口；治理页只读展示内容与哈希。
- **开闭原则（C-001）**：后端只新增 `services/delegation.py`、`services/permissions.py`、`repositories/delegations.py`、`routes/governance.py`（暴露 `router`，不改 `app.py`）；前端只新增 `workbench/src/features/governance/**` 与 `workbench/src/features/console/credentials/**`。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；成本条与预算条是裸文字行，不是卡片；预算用到 80% 转警告色，用满转错误色；需要批准的工具用注意态墨色；表格遵循后台界面规则。
- 夹具与演示数据一律虚构（C-004）；端到端只针对「构建产物 + 真实应用 + 临时工作区」。

本工作包**不做**：用量记录、预算检查与预算暂停（WP17）；审批卡本体（WP21）与凭据栏容器（WP22）；风险策略文件的格式与加载（WP03）；审计表的链、触发器与审计的写入（WP02、WP03 及各写审计的服务）；运行结束小结（WP30）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP17、WP21、WP22，须等它们合并进 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP28 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T155 – 权限清单

- **Purpose**: 「它能看到什么」「它能动什么」摆在眼前；数据来自风险策略与项目的来源，不经过模型。
- **Steps**:
  1. `semantica/workbench/services/permissions.py`：`permissions_view(conn, identity, project_id)` 返回两张清单。「它能看到什么」来自项目的来源（数据源，标只读或读写；来源只被引用不搬迁，所以默认只读）；「它能动什么」来自风险策略（`domain/risk_policy.py` 加载的结果）：每个动作类一行，带级别、是自动执行还是需你批准、是否可委托。
  2. `semantica/workbench/routes/governance.py` 暴露 `router`：`GET /projects/{project_id}/permissions`（L0，经 `current_identity`）。
  3. `workbench/src/features/console/credentials/PermissionList.tsx`：两张清单默认折叠成「标题加计数」，展开看明细；只读；需要批准的条目用注意态墨色（`--attention-ink`）；可委托的条目标「可委托」。
  4. `tests/workbench/services/test_permissions_service.py`：清单与策略文件逐项一致；策略文件改动并重载后清单随之变化；清单里没有任何模型输出。
- **Files**: `semantica/workbench/services/permissions.py`、`semantica/workbench/routes/governance.py`、`workbench/src/features/console/credentials/**`、`workbench/tests/console/credentials/**`、`tests/workbench/services/test_permissions_service.py`、`tests/workbench/routes/test_governance.py`。
- **Parallel?**: 是——与 T156 并行。
- **Notes**: 把清单挂进凭据栏是 WP22 文件的小改动（记录理由）；凭据栏在 WP22 里已按「凭据在上、两张清单与预算条在下」留了位。这里只读：修改风险策略只能人工编辑文件，页面上写明这一点。
- **验证**: `pytest tests/workbench/services/test_permissions_service.py -q`；在临时策略文件里把一个动作类从 L1 改成 L2，清单仍显示「自动」则必须变红。

### Subtask T156 – 预算条与提额

- **Purpose**: 花了多少、还剩多少一眼可见；用满或有未知时给人出路，并且提额留痕。
- **Steps**:
  1. `routes/governance.py`：`GET /projects/{project_id}/budget`（本期 `period`、`limit_amount`、`used_amount`、`currency`、`missing_usage`，数据取 WP17 的 `services/budget.py`）与 `PUT /projects/{project_id}/budget`（请求体 `{limit_amount}`，L1；写审计；超过工作区总上限——`workspace.yaml` 里的 `budget_cap`——返回 400）。
  2. `workbench/src/features/console/credentials/BudgetBar.tsx`：裸文字行加一条进度条，两端标数值（已用与上限）；用到 80% 转警告色，用满转错误色并写明「新任务会暂停」；`limit_amount` 为空显示「未设预算」；`missing_usage` 为真时状态显示「未知」，已用金额显示灰短横（不显示 0）。不做成卡片。
  3. 用量缺失时的成本条：WP11 的成本条读取 `GET /api/runs/{id}/usage`；`missing_usage` 为真时费用显示「缺失」。若 WP11 尚未处理这一分支，在成本条组件里补上（小改动，记录理由）。
  4. 出路：预算条与治理页的预算区在用满或未知时给出两个动作。「提额」打开提额表单，提交后写审计，再回到暂停的运行点「继续」（调 `POST /api/runs/{id}/resume`）；「缩小范围」停止当前运行（调 `POST /api/runs/{id}/stop`）后以更小的范围重新发起。
  5. 治理页的预算区：同样的数字、提额表单（上限与校验信息）与本期用量；预算状态三种（已知、用满、未知）各有文案。
- **Files**: `semantica/workbench/routes/governance.py`、`workbench/src/features/console/credentials/**`、`workbench/tests/console/credentials/**`、`workbench/src/features/governance/**`、`workbench/tests/governance/**`、`tests/workbench/routes/test_governance.py`。允许清单外的小改动：`workbench/src/features/console/trace/**`（成本条的「缺失」分支，若 WP11 未处理）；在运行视图「已暂停 · 预算用完」那一行加指向治理页的链接（WP22 的文件），理由：出路要出现在用户看到暂停的地方。
- **Parallel?**: 是——与 T155 并行。
- **Notes**: 费用只取提供商返回的用量记录（WP17），缺失不估算。「已批准的单步执行完、不中途截断」是运行引擎的行为（WP17 的 `budget_gate.py`），本包不改。
- **验证**: `pytest tests/workbench/routes/test_governance.py -q`：把上限提到超过工作区总上限必须返回 400 且不产生变更；成功的提额必须有一条审计行；组件测试里 `missing_usage` 为真时显示的不是 0；去掉上限校验，第一个用例必须变红。

### Subtask T157 – 逐步放权的服务

- **Purpose**: 回应审批疲劳，同时不绕开「批准要有对象、执行要凭授权、角色要校验」三条既有不变量。
- **Steps**:
  1. `semantica/workbench/repositories/delegations.py`：放权授权的仓储（表由 WP02 建好）；联合主键是项目、动作类、发起者；只由下面的服务写入。
  2. `semantica/workbench/services/delegation.py`：`consecutive_approvals(conn, project_id, initiator_id, action_class)`（由决定记录派生：同一发起者、同一动作类、无撤销；任何一次拒绝即清零）；`offer_available(...)`（策略标为可委托、达到阈值且当前是 L2 才为真）；`grant(...)` 与 `revoke(...)`（写审计；`granted_by` 只能是请求里的已认证身份）；`delegation_applies(conn, project_id, initiator_id, action_class, run_id)`（授权未撤销、发起者持有 `required_role`、本次运行的自动执行次数未超 `per_run_cap`）。
  3. 接入运行引擎：提供一个实现 WP09 `StepGate` 协议的放权门（类名由实现者定）。某一步开始时在同一个「开始立即事务」里求值 `delegation_applies`：适用时仍然创建提案，随即按授权免批准、产生一枚执行身份为发起者的一次性执行授权，该步骤经 WP15 的 `services/execution.py` 执行，轨迹标「自动」；不适用时交给 WP16 的审批门照旧出卡。每一步都重新求值，所以关闭授权对在途运行的下一步立即生效。
  4. `routes/governance.py`：`GET /projects/{project_id}/delegations`（授权清单，`DelegationGrant` 结构）、`POST /projects/{project_id}/delegations`（请求体 `{action_class}`，L1，成功 201；未达阈值 400；L3 或不可逆动作类 400）、`DELETE /projects/{project_id}/delegations/{action_class}`（L1，立即生效，写审计）。
  5. `tests/workbench/services/test_delegation_service.py`：表驱动——可委托与否、是否达阈值、发起者是否持角色、本次运行已自动执行的次数，到是否自动执行；在途运行中关闭后下一步恢复审批；敌意假模型（WP19 的 `tests/workbench/agent/fakes/**`）请求开启授权 → 被拒（未知工具）；AST 检查：除 `services/delegation.py` 外没有模块调用授权的写入函数。
- **Files**: `semantica/workbench/services/delegation.py`、`semantica/workbench/repositories/delegations.py`、`semantica/workbench/routes/governance.py`、`tests/workbench/services/test_delegation_service.py`、`tests/workbench/routes/test_governance.py`。允许清单外的小改动：`semantica/workbench/services/run_engine/compose.py` 里注入放权门的一行，理由：WP09 的组装根就是为「不改 `engine.py` 就能接入」设计的；不改 `engine.py`、`hooks.py`、`suspension.py`。
- **Parallel?**: 否——T158 依赖它。
- **Notes**: 阈值（连续批准多少次）、每次运行的次数上限与可委托的动作类清单在策略或配置里（规格 Q-04 待校准），本包只读取、不写死数字。「执行一次」的约束不变：提案、执行授权、唯一执行函数、角色复核全部沿用；放权只免除批准人数。AST 检查要有变异验证：在 `agent/orchestrator.py` 里临时加一行调用授权写入函数，测试必须变红（改完撤回）。
- **验证**: `pytest tests/workbench/services/test_delegation_service.py -q`；把「发起者须持有所需角色」的检查去掉，「缺角色照旧出卡」的用例必须变红；`pytest tests/workbench/guard/test_execution_gate.py -q` 仍通过。

### Subtask T158 – 逐步放权的界面

- **Purpose**: 开启的入口只在人看得到的地方出现，并且把后果说清楚。
- **Steps**:
  1. 审批卡脚注：动作类可委托、同一发起者连续批准达到阈值且无撤销时，脚注出现「以后这类操作自动执行？」与一个开启动作（调 `POST /api/projects/{id}/delegations`）；开启后脚注写明「已开启，可在治理页关闭」。不可逆动作类与 L3 不出现这一行。
  2. 治理页的逐步放权区（`workbench/src/features/governance/**`）：每个可委托动作类一行——连续批准次数与阈值、是否已开启、每次运行的次数上限、开启人与时间；开启与关闭两个动作。开启前写明后果（这类操作将不再需要你批准）；关闭立即生效，直接执行并提示结果。
  3. 轨迹里被放权执行的步骤标「自动」，展开能看到它走的仍是提案与执行入口（提案编号、执行身份为发起者）。
  4. 组件测试：未达阈值不出现开启入口；已开启时显示关闭；L3 与不可逆动作类没有入口。
- **Files**: `workbench/src/features/governance/**`、`workbench/tests/governance/**`。允许清单外的小改动：`workbench/src/features/console/approval/**`（脚注），理由：卡片明确把它列为 WP21 文件的小改动；`workbench/src/i18n/**`。
- **Parallel?**: 是——与 T159 并行（都依赖 T157 的接口）。
- **Notes**: 开启是「人显式开启」：入口只在审批卡脚注与治理页，模型的工具目录里没有对应的工具；`granted_by` 是当前密钥的身份。
- **验证**: `cd workbench && npm run test:console`：把脚注的出现条件改成「可委托即可」，未达阈值也出现的用例必须变红。

### Subtask T159 – 治理页：策略查看与审计检索

- **Purpose**: 治理页集中回答四个问题：花了多少、放开了什么、规则是什么、谁在何时做过什么。
- **Steps**:
  1. `workbench/src/features/governance/**` 下建治理页：分区为本期预算与用量（T156）、逐步放权（T158）、风险策略、审计事件；每个分区写一行「它回答的问题」，与 `DESIGN.md` 的约定一致。
  2. 风险策略只读：`GET /policy/risk` → 表格（动作类、级别、所需角色、批准人数、是否可委托、超时）与策略哈希（等宽截短，可复制）；页面上写明「策略是人工编辑的文件，没有修改接口」。
  3. 审计检索：`GET /audit-events`，筛选项是项目、操作者、对象（例如提案编号）与时间范围（`from`、`to`）；表格列出序号、时间、操作者、动作、对象、结果（允许、拒绝、错误）；展开一行看明细（原因、依据版本、发起者、批准者、执行身份、触发执行者——以审计行的 `detail` 为准）。被拒绝的操作（如作者批准）要能查到。
  4. 链校验：一个动作触发 `GET /audit-events/verify`，显示「链完整」或「第 N 条起被改动」（`valid` 与 `first_broken_seq`）。
  5. 组件测试：筛选写进地址；空结果与错误分开显示；`valid` 为假时显示位置。
- **Files**: `workbench/src/features/governance/**`、`workbench/tests/governance/**`。允许清单外的小改动：`workbench/src/router.tsx` 与壳的导航（WP04），理由：新页面要在路由与导航里登记；`workbench/src/i18n/**`。
- **Parallel?**: 是——与 T158 并行。
- **Notes**: 表格遵循后台界面规则（行高、表头、行内操作；分页只在装不下时出现）；时间一律 UTC 或明确标注时区；审计内容不含密钥明文。
- **验证**: `cd workbench && npm run test`（用例在 `tests/governance/**`）：用一条被拒绝的审计行做筛选，筛不到必须变红。

### Subtask T160 – 端到端、回放与演示

- **Purpose**: 把「开启后真的自动、关闭后真的恢复、预算用满真的暂停」钉成会失败的检查，并且用户亲眼看过。
- **Steps**:
  1. `workbench/e2e/governance.spec.ts`（构建产物、真实应用、临时工作区；建模者、评审者、发布者三把密钥从首次启动的终端输出捕获）：凭据栏的两张清单与预算条；把预算设为很小（无模型时可为 0）再发起任务 → 在下一步开始前暂停、预算条变红、出现「提额」与「缩小范围」；提额后「继续」。
  2. 逐步放权：同类 L2 连续批准达到阈值 → 脚注出现 → 开启 → 下一次同类操作自动执行并标「自动」→ 在治理页关闭 → 下一步恢复审批。
  3. 缺角色：以只有建模者角色的身份为发起者开启后，需要发布者角色的动作照旧出卡。
  4. 审计：检索这几次决定与开启、关闭；链校验显示完整。
  5. 可访问性：治理页四档宽度无严重问题；凭据栏的两张清单在抽屉里可键盘操作。
  6. 按「演示清单」向用户演示，写 `kitty-specs/ontology-workbench-01M8K940/demos/WP28/README.md`。
- **Files**: `workbench/e2e/governance.spec.ts`、`kitty-specs/ontology-workbench-01M8K940/demos/WP28/**`。
- **Parallel?**: 否——最后做。
- **Notes**: 预算用满在无模型模式下费用恒为 0——把预算设为 0 即可在下一步开始前触发用满暂停；若 WP17 的实现把 0 当作「不设预算」，改用 WP17 测试里会报告用量的假模型，并如实说明。「用量缺失」在真实应用上需要一个不返回用量的模型提供方：演示时用自动化测试的输出，或在配置了假模型端点的临时环境里跑，并如实标注是哪一种；不得手工改库伪造。
- **验证**: `cd workbench && npx playwright test e2e/governance.spec.ts`；把「关闭对在途运行的下一步生效」改成只在下一次运行生效，对应用例必须变红。

## Test Strategy

按模块运行；大模型调用全部模拟（预算用满与用量缺失的用例沿用 WP17 测试里会报告用量或不报告用量的假模型；敌意模型用 WP19 的 `tests/workbench/agent/fakes/**`）；端到端只针对「构建产物 + 真实应用 + 临时工作区」，不用开发服务器、不用伪造接口：

```bash
pytest tests/workbench/services/test_delegation_service.py tests/workbench/services/test_permissions_service.py tests/workbench/routes/test_governance.py -q
pytest tests/workbench/services/test_budget_service.py tests/workbench/run_engine/test_budget_pause.py tests/workbench/guard -q   # WP17 与守卫不受影响
cd workbench && npm ci && npm run build
cd workbench && npm run test:console                 # 凭据栏的两张清单、预算条、审批卡脚注
cd workbench && npm run test                         # tests/governance/**；脚本名以 package.json 为准
cd workbench && npx playwright test e2e/governance.spec.ts
cd workbench && npm run test:a11y
```

夹具与数据：临时工作区与三个预置身份；可委托的动作类与阈值取自临时工作区的策略文件，不写死在测试里。

既有测试不受影响：`pytest tests/workbench/guard/test_execution_gate.py tests/workbench/guard/test_audit_tamper.py -q` 与 `cd workbench && npx playwright test e2e/approvals.spec.ts e2e/console.spec.ts` 仍然通过。

## Risks & Mitigations

- **阈值、次数上限与可委托动作类的清单未定（Q-04）** → 本包只读取策略与配置，不写死数字；默认策略里若没有可委托的类，演示前在工作区的策略文件里把一个可逆的 L2 动作类标为可委托（服务会写审计并重新加载），不为演示改代码。
- **放权被模型利用** → 授权只能由人开启；模型工具目录里没有对应工具；AST 守卫加敌意用例；有效级别的求值有表驱动测试。
- **界面技能 §4.5 写的是「这类操作降为 L1」** → 规格 D-15、FR-115 与 I-19 已收紧为「只免除批准人数，提案与执行入口不变」；以规格为准，不要按「降为 L1、不再产生提案」实现（那样角色校验无处可做，见 H-05）。
- **预算用满在无模型模式下触发不了** → 把预算设为 0；若被当作「不设预算」，改用假模型并如实说明（T160 的 Notes）。
- **「用量缺失」在真实应用上难以复现** → 用自动化测试的输出或在配置了假模型端点的临时环境里演示，并标注是哪一种；不得手工改库。
- **提额绕过接口直接改库** → 不防御拥有数据库写权限的人（规格的非目标）；接口层面写审计并校验上限。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 独立测试里的 `pytest` 命令、`npx playwright test e2e/governance.spec.ts`、`npm run test:a11y` 全绿；`pytest tests/workbench/guard -q` 与 WP17 的预算测试仍通过。
- [ ] 没有任何模型可调用的工具能开启或关闭授权；`granted_by` 永远是请求里的已认证身份。
- [ ] 提额写审计且不超过工作区总上限；用量缺失时显示的是「缺失」与「未知」，不是 0。
- [ ] 已按演示清单向用户演示，`demos/WP28/README.md` 留档并有用户结论（C-010）；没有留档不得标记完成。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；允许清单外的改动都有理由记录。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物加真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再以 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M3 第 3、4、7、8 步为底。

**演示前准备**

```bash
cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && uv pip install -e ".[workbench]"
cd workbench && npm ci && npm run build && cd ..
SEMANTICA_WORKBENCH_ROOT="$(mktemp -d)/demo" semantica-workbench --port 8765 --no-browser
```

- 密钥：首次启动在终端打印建模者、评审者、发布者三个预置身份的密钥（只打印一次），三把都要用：发起与开启授权、批准、缺角色时的对照各用到不同的身份。
- 数据：一个已有草稿的虚构项目（按 `quickstart.md` 的 M1 生成），以及至少一个可委托的 L2 动作类。可委托与否、连续批准的阈值与每次运行的次数上限都在临时工作区的 `policy/risk_policy.yaml` 里（规格 Q-04 待校准，文档没有给默认值）——演示前确认其中有一类可委托的 L2 动作，没有就把一个可逆的 L2 动作类标为可委托，服务会写审计并重新加载。
- 对话模型：只有第 2 行（预算用到 80%）需要真实的用量与费用。不在时的降级演示：无模型模式下费用恒为 0，80% 这一档以自动化测试的截图代替并如实标注；「用满」用第 3 行（把预算设为 0）演示。
- 本地决策服务：**不需要**。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|----------------------------|----------|
| 1 | 打开一个运行，看右侧凭据栏 | 「它能看到什么」「它能动什么」两张清单折叠成标题加计数；展开后工具逐项标「自动」或「需你批准」，需批准的用注意态墨色；预算条显示已用与上限 | FR-110、FR-109 |
| 2 | 让本期用量达到上限的 80% 以上（需对话模型） | 预算条转警告色；继续用到上限后转错误色，并写明「新任务会暂停」 | FR-109 |
| 3 | 治理页把预算改成很小（无模型时填 0），回任务台发起任务 | 运行在下一步开始前暂停，轨迹写「已暂停 · 预算用完」；已批准的那一步执行完；预算条变红，出现「提额」「缩小范围」 | FR-109 |
| 4 | 点「提额」，把上限调高，再回到运行点「继续」 | 提交后审计里多一条提额记录；运行从暂停处继续 | FR-109 |
| 5 | 以建模者身份把同一类可委托的 L2 操作连续批准到阈值 | 达到阈值后，下一张审批卡的脚注出现「以后这类操作自动执行？」；之前不出现 | FR-115 |
| 6 | 点开启，再发起一次同类任务 | 该步不再出卡，轨迹标「自动」；展开能看到提案编号与执行身份（发起者） | FR-115 |
| 7 | 对「发布」这类不可逆动作看审批卡脚注 | 没有开启自动执行的入口，无论已连续批准多少次 | FR-115 |
| 8 | 运行途中在治理页关闭该授权 | 下一步开始时立即恢复审批，出审批卡 | FR-115 |
| 9 | 看治理页的风险策略区 | 只读表格（动作类、级别、所需角色、批准人数、是否可委托、超时）与策略哈希；页面写明只能人工编辑文件 | FR-051 |
| 10 | 审计检索：按提案编号筛出一次发布，再点链校验 | 看到「谁在何时基于哪个版本批准了什么、由谁执行」，包括之前被拒绝的尝试（如作者批准）；链校验显示「链完整」 | FR-064 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP28/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论（「通过」或「需返工」）；截图或录屏放 `demos/WP28/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：审批卡九态（WP21）；任务台布局与凭据面板（WP22）；预算暂停与用量记录的后端行为（WP17，本包只演示它在界面上的结果）；运行结束小结（WP30）；「用量缺失 → 预算未知 → 暂停」的完整链路以自动化测试代替，不在真实应用上演示（需要不返回用量的模型提供方）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 逐步放权的全部条件（可委托、级别为 L2、达到阈值、授权未撤销、发起者持角色、次数未超）都在同一个求值函数里，表驱动测试逐格覆盖。
2. 放权后的执行仍经 `services/execution.py`（`pytest tests/workbench/guard/test_execution_gate.py -q` 通过，AST 守卫的变异验证自己跑一次）；授权的写入只出现在 `services/delegation.py`，敌意模型的用例确实会红。
3. 提额写审计、不超过工作区总上限；用量缺失不被当成零。
4. 治理页只读展示策略，没有出现修改策略的接口或表单。
5. 审计检索能查到被拒绝的操作；链校验在被改动时报告位置。
6. `demos/WP28/README.md` 齐全，用户结论是否为「通过」。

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
