---
work_package_id: WP19
title: 计划预览、编排器、工具注册表与卡片计划（后端）
dependencies:
- WP11
- WP16
requirement_refs:
- FR-074
- FR-075
- FR-076
- FR-077
- FR-079
- FR-104
- FR-107
- NFR-005
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T103
- T104
- T105
- T106
- T107
- T108
- T109
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/agent/
create_intent:
- semantica/workbench/agent/__init__.py
- semantica/workbench/agent/tools.py
- semantica/workbench/agent/planner.py
- semantica/workbench/agent/orchestrator.py
- semantica/workbench/agent/grounding.py
- semantica/workbench/agent/card_plan.py
- semantica/workbench/agent/scripted.py
- semantica/workbench/kernel/llm.py
- semantica/workbench/routes/plans.py
- tests/workbench/agent/__init__.py
- tests/workbench/agent/conftest.py
- tests/workbench/agent/test_planner.py
- tests/workbench/agent/test_orchestrator.py
- tests/workbench/agent/test_tools.py
- tests/workbench/agent/test_card_plan.py
- tests/workbench/agent/test_hostile_model.py
- tests/workbench/agent/test_grounding.py
- tests/workbench/agent/test_scripted.py
- tests/workbench/kernel/test_llm.py
- tests/workbench/routes/test_plans.py
execution_mode: code_change
owned_files:
- semantica/workbench/agent/__init__.py
- semantica/workbench/agent/tools.py
- semantica/workbench/agent/planner.py
- semantica/workbench/agent/orchestrator.py
- semantica/workbench/agent/grounding.py
- semantica/workbench/agent/card_plan.py
- semantica/workbench/agent/scripted.py
- semantica/workbench/kernel/llm.py
- semantica/workbench/routes/plans.py
- tests/workbench/agent/__init__.py
- tests/workbench/agent/conftest.py
- tests/workbench/agent/fakes/**
- tests/workbench/agent/test_planner.py
- tests/workbench/agent/test_orchestrator.py
- tests/workbench/agent/test_tools.py
- tests/workbench/agent/test_card_plan.py
- tests/workbench/agent/test_hostile_model.py
- tests/workbench/agent/test_grounding.py
- tests/workbench/agent/test_scripted.py
- tests/workbench/kernel/test_llm.py
- tests/workbench/routes/test_plans.py
priority: P1
role: implementer
tags:
- M2
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP19 – 计划预览、编排器、工具注册表与卡片计划（后端）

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

本工作包让模型在可信工具之上工作：工具注册表（只引用动作名、只接受标识符）、计划预览（目标、预计步骤、工具标出需批准、影响范围、标注为估计的耗时与费用）、编排循环（逐步执行，遇 L2/L3 交给运行引擎暂停，恢复后从游标继续，改一下则重新计划）、对话接地、受校验的「卡片计划」（M2 起模型按上下文自由组合）、无模型脚本化助手与对话模型封装。纯后端，**没有界面**（不需要演示）。完成即满足：

- 敌意假模型的四类输出——文本与数据里直接塞数字、请求审批动作、引用不存在的组件与工具产物、输出含原始 HTML——每一条都被拒，且被拒后没有副作用（不建提案、不改状态、不下发半成品卡片）。
- 配合型假模型给出两轮不同上下文的卡片计划（不同种类、数量、顺序），经校验、编译，并由应用自己的真实消息处理器渲染。
- 审批工具不在模型的工具目录里；模型给出的风险级别一律被忽略，级别只来自策略文件。
- L3 与多步骤任务先出计划预览；L0/L1 直接开始；`estimates` 全部带 `is_estimate`。
- 含 L3 步骤的开始创建计划类提案、进入 `waiting_approval`，两名互不相同的评审者批准后才开始；计划指纹变化后需重批。
- 大模型调用在测试中全部模拟；除配置的模型端点外没有出站请求。

对应需求：FR-074、FR-075、FR-076、FR-077、FR-079、FR-104、FR-107、NFR-005。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：

- `plan.md`：IC-10（决策模型部分除外，它在 WP23）；不变量 I-4、I-5、I-8、I-17、I-19、I-22；Key Tradeoffs 的「协议消息书写者」「助手文本」「审批路径」；Risks 的 R-7、R-14、R-21、R-22；Test Strategy 的「数字来源」「灵活组合」「计划预览」「协议与目录」「安全基线」「逐步放权与预算」。
- `contracts/a2ui-catalog.md` 全文：定位、渲染安全策略、数字纪律、动作（上行动作与直达动作）、卡片计划、目录契约的验证。
- `contracts/rest-api.md`：「运行（任务）」一节与 `GET /runs/{id}/plan` 的样例。
- `contracts/sse-events.md`：`run.started`、`plan.proposed`、`run.resumed`、`tool.called`/`tool.completed`、`step.finished`、`a2ui`、`thread.message`。
- `contracts/kernel-adapter.md`：`make_llm` 的签名与「适配层是唯一边界」。
- `data-model.md`：Entity 11–12（Plan、Run、RunStep、ToolCall——`args` 已脱敏且只含标识符）。
- `research.md`：R9（大模型层事实）；§对抗性证据的 F-13、F-17、F-23、R-14 与 D-T11；R11 的 X-9、X-17、X-18；§人在环上返工的 H-04、H-06。
- `spec.md`：FR-074–FR-079、FR-104、FR-107、NFR-005；产品原则 1 与 3；US4 的验收场景 6 与 8；Edge Cases 的「估计数字」「大模型不可用或输出非法结构」。
- `quickstart.md`：M2 的步骤 1、7。

**依赖的工作包已交付什么、本包如何接上**：

- WP05：`a2ui/catalog.json` 与 `loader.py`（目录合并）、`core.py`；`workbench/tests/a2ui/**`（用应用自己的处理器工厂跑金标样本的做法）。
- WP11：`a2ui/builder.py`、`a2ui/compile.py`（卡片计划 → 协议消息）、`a2ui/cards/*.json`、`services/run_events.py`（`a2ui` 事件的形态）。
- WP16：`services/run_engine/suspension.py`（`StepGate`——编排器把 L2/L3 交给它暂停）、`wake.py`、`replan.py`（`plan_fingerprint`；`replan(run_id, change, *, plan_fn)`——本包提供 `plan_fn`）。
- WP15：`services/proposal.py` 的 `create_plan_proposal`（`/start` 含 L3 步骤时创建计划类提案）。
- WP09（引擎与组装根）、WP10（`eventbus.py`）、WP03（`domain/risk_policy.py`、`domain/roles.py`）、WP08（虚构小样本数据集与 `tests/workbench/{services,routes}/conftest.py`）。
- 下游怎么用本包：WP20 的线程服务调用 `suggest_param_change` 与接地、校验；WP22 的计划预览界面读 `GET /api/runs/{id}/plan`；WP23 把决策模型接进 `agent/`。

正文里的函数名是本包内部的约定，实现者可以改名；跨工作包的名字以被调方工作包文件里写的为准，对不上时以交付的代码为准，不要各写一份。

硬性约束：

- **大模型调用全部模拟**（配合型与敌意型假模型）；测试不触网、不配置密钥。`kernel/llm.py` 放在 `kernel/` 是为了让 I-8 的导入门没有例外——`agent/` 下不得出现任何对 `semantica.*` 内部模块的导入。
- **工具只接受标识符**（来源、快照、提案的编号），不接受路径；**风险级别与动作类只来自策略文件**（按工具名解析，模型给的一律忽略）；**审批类动作不注册**。
- **模型不直接书写协议消息**：输出是受 schema 约束的卡片计划，服务端校验后经 WP11 的 `a2ui/compile.py` 编译；界面数据只由服务端从工件写入。
- **数字纪律（I-4）**：模型文本里的数字只能以占位符出现、由服务端填充，整段文本校验通过后才下发；步骤结论里的数字来自同事件的结构化结果。
- **审批不经模型**：等待审批时用户用自然语言说怎么改，模型只把它转成参数修改的**建议**，经用户确认后才生效。
- **开闭原则（C-001）**：只新增文件，全部落在路径白名单内；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`——本包预期不需要动它们。不新增依赖：结构化输出靠自带的校验与修复循环，不引入 `llm-instructor` 之类的依赖组（C-005）。
- 仓库工程规范：惰性导入（`agent/__init__.py` 顶层不导入重量级依赖）、测试按模块运行、Conventional Commits、环境用 `uv`；不写真实企业名、真实单号（C-004）。

本工作包**不做**：

- 决策模型：`kernel/decision.py`、`agent/judgment.py`、`agent/intent.py`（WP23）。
- 线程与输入旁路的服务和路由（WP20）；本包只提供「把一句话转成参数修改建议」的函数与卡片批次的出口。
- 任务台界面、计划预览组件、审批卡（WP22、WP21）；运行控制接口（WP16）；回放夹具（WP18）。
- 逐步放权的开启与关闭（WP28）——模型不能开关，本包只是不把它注册成工具。
- 双模型协同与文本驱动生成（WP31）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

本工作包依赖 WP11、WP16，两者合入 `feature/ontology-workbench` 之后再开始：

```bash
spec-kitty agent action implement WP19 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T103 – 工具注册表：`agent/tools.py`

- **Purpose**: 模型只能经由一张白名单目录动作；目录只引用动作名、只接受标识符，级别与审批都不在它手里。
- **Steps**:
  1. `register(name, *, description, params)` 登记动作，名字取自 `contracts/a2ui-catalog.md` 的上行动作：`open_source`、`run_generation`、`run_quality`、`open_snapshot`、`propose_change`、`publish`、`export`。每个参数都有类型与「是否标识符」的标记。
  2. `validate_args(name, args)`：未登记的动作拒绝；不在 schema 里的参数名拒绝；标识符参数的值必须是本项目里存在的编号；任何形似路径的值（含 `/` 或 `\`，或以 `.`、`~` 开头）与任何名为 `path`、`file`、`url` 的参数一律拒绝；模型夹带的 `risk_level`、`required_role`、`requires_approval` 字段直接丢弃，永不读取。
  3. `for_model()`：给模型的目录视图——名称、说明、参数 schema；**不含**风险级别、所需角色、所需人数（那些由 `domain/risk_policy.py` 在执行时按工具名解析）。
  4. 审批类动作不注册：`approve`、`edit`、`reject`、`stop`、`continue`、`adopt_evidence`，以及「执行一个已批准的提案」。目录里的 `publish`、`export`、`propose_change` 是「发起」——只会产生提案并让运行在该步骤之前暂停。逐步放权的开启与关闭也不是工具。
  5. `resolve_risk(name, context)`：薄封装，调 WP03 的 `domain/risk_policy.py`，返回级别、所需角色、所需人数；编排器与计划器只经由它取级别。
  6. `tests/workbench/agent/test_tools.py`：`for_model()` 的名称集合里没有任何审批类动作、输出里没有 `risk_level` 字段；每个已登记工具传入路径形的值都被拒；模型夹带的级别字段不出现在校验结果里；未登记动作被拒；`for_model()` 里每个名字经 `resolve_risk` 得到的级别等于策略文件对同一动作的取值。
- **Files**: `semantica/workbench/agent/__init__.py`、`semantica/workbench/agent/tools.py`、`tests/workbench/agent/test_tools.py`
- **Parallel?**: 否——T105–T108 都用它。
- **Notes**: 上行动作只携带标识符，不携带文件路径；目录本身不携带风险级别（`contracts/a2ui-catalog.md`）。`agent/__init__.py` 保持惰性：不要在包的顶层导入 `kernel/` 或重量级依赖。
- **验证**: `pytest tests/workbench/agent/test_tools.py -q`；往注册表里加一个 `approve`，「审批工具不在目录里」的用例必须变红；给 `for_model()` 加上 `risk_level` 字段，同一文件里的用例必须变红。

### Subtask T104 – 对话模型封装与假模型：`kernel/llm.py`、`tests/workbench/agent/fakes/**`

- **Purpose**: 模型接入只此一处、可注入、可测试；测试里永远不触网。
- **Steps**:
  1. `semantica/workbench/kernel/llm.py`：`make_llm(provider, model, *, api_key=None, base_url=None) -> LlmClient`（签名取自 `contracts/kernel-adapter.md`）；每次调用都要带出提供商返回的用量（输入/输出 token；提供商没有返回时显式给出 `None`，不得填 0——WP17 据此判定预算是否「未知」）；`provider` 与 `model` 必须显式给出（内核的文本生成路径没有默认模型，Explorer 最终以 `model=None` 调用——本包不允许出现这种情况）。对 `semantica.llms` 的导入只出现在这个文件里。
  2. `LlmClient` 协议：`generate_structured(prompt, schema)`；实现自带校验与有限次修复循环（不依赖提供商的 JSON 模式——自定义接口地址下它不生效），修复次数有上限，超限抛 `LlmInvalidOutput`；提供商不可用或超时抛 `LlmUnavailable`。密钥不进日志、不进异常文本。
  3. `tests/workbench/agent/conftest.py`：临时工作区、三个预置身份、目录加载器，以及三个假模型的夹具。
  4. `tests/workbench/agent/fakes/`：配合型（按上下文返回合法的卡片计划，两个不同上下文返回不同种类、数量、顺序）、敌意型（按脚本依次返回四类敌意输出）、固定应答的脚本化模型。三者都实现 `LlmClient` 协议。
  5. `tests/workbench/kernel/test_llm.py`：注入一个假的提供商工厂——第一次返回非法 JSON、第二次返回合法 → 修复后成功且共调用两次；一直非法 → `LlmInvalidOutput` 且调用次数不超过上限；提供商抛连接错误 → `LlmUnavailable`，异常文本里没有密钥；`model=None` 被拒；`pytest tests/workbench/guard/test_layering.py -q` 仍然通过。
- **Files**: `semantica/workbench/kernel/llm.py`、`tests/workbench/agent/__init__.py`、`tests/workbench/agent/conftest.py`、`tests/workbench/agent/fakes/**`、`tests/workbench/kernel/test_llm.py`
- **Parallel?**: 与 T103 并行。
- **Notes**: 默认的提供商与模型（对话模型默认 DeepSeek、可配置更换）来自 `settings.py`；密钥由用户在本机配置，仓库不保存任何密钥。`tests/workbench/kernel/__init__.py` 由 WP06 交付，只复用。
- **验证**: `pytest tests/workbench/kernel/test_llm.py tests/workbench/guard/test_layering.py -q`；把修复循环的上限去掉（无限重试），「一直非法 → `LlmInvalidOutput` 且调用次数不超过上限」的用例必须变红；在 `agent/tools.py` 里临时加一行 `from semantica.llms import create_provider`，分层导入门必须变红（改完撤回并记入活动日志）。

### Subtask T105 – 对话接地与卡片计划：`agent/grounding.py`、`agent/card_plan.py`

- **Purpose**: 模型的回答要以本项目本体为准，输出必须是受校验的中间形态——数字、组件、数据引用、动作，任何一项越界就整轮拒绝。
- **Steps**:
  1. `grounding.build_context(snapshot, *, budget)`：当前快照的类与属性摘要（名称、标签、父类、计数），全部取自快照工件；按规模截断并**标注**（只列了前 N 个、共 M 个）；顺序确定。
  2. `card_plan.py` 定义卡片计划的 schema（pydantic，核心依赖已有）：`{step, text, cards[{component, id, data}], actions[{component, id, label, action}]}`，与 `contracts/a2ui-catalog.md` 的样例一致。
  3. `card_plan.validate(plan, *, step_outputs, catalog, config)`，规则逐条实现：`text` 里的数字只能以占位符 `{{工具.字段}}` 出现，出现占位符以外的数字则整段拒绝；占位符必须全部能在本步工具产物里解析，解析结果生成 `sources`（占位符 → `{artifact, path, value}`）；`cards[].data` 的值只能是对工具产物的引用 `tool:<名称>.<字段>`（且存在于本步）或枚举、分页参数；`component` 必须在目录内（领域卡片与基础目录的通用组件）；`actions[].action` 必须在上行动作清单内，**出现审批类动作即违规、整轮输出被拒**；一步的卡片数量不超过上限（默认 4，可配置）；`text` 含原始 HTML、脚本、远程图片或可导航链接即拒绝。
  4. 任一不满足：整张卡（或整轮）被拒并记录原因，回复降级为固定说明；不留半成品。校验通过的计划交 WP11 的 `a2ui/compile.py` 编译成协议消息，数据由服务端从工件写入。
  5. `tests/workbench/agent/test_grounding.py` 与 `tests/workbench/agent/test_card_plan.py`：每条规则各有「通过」与「拒绝并给出原因」的用例；上限可配置；占位符解析出的 `sources` 与工件同值。
  6. `tests/workbench/agent/test_hostile_model.py`：用敌意假模型走完整路径（接地 → 计划 → 编排 → 卡片计划校验 → 编译），四类敌意输出各至少一例，断言被拒、没有 `a2ui` 批次下发、没有提案被创建、运行状态没有因此改变、被拒原因有留痕且断言里带上拒它的规则名。另含：模型调用未登记的审批动作 → `ToolCall` 记为 `denied`、无副作用；模型给出的级别被忽略。
  7. 灵活组合：用配合型假模型给出两轮不同上下文的卡片计划（不同种类、数量、顺序），断言都通过校验并经 `a2ui/compile.py` 编译；把编译结果导出为金标样本，交给 Node 侧用应用自己的处理器工厂渲染。
- **Files**: `semantica/workbench/agent/grounding.py`、`semantica/workbench/agent/card_plan.py`、`tests/workbench/agent/test_grounding.py`、`tests/workbench/agent/test_card_plan.py`、`tests/workbench/agent/test_hostile_model.py`；允许清单外的小改动：`tests/workbench/a2ui/golden/` 下新增卡片计划的样本目录与 `workbench/tests/a2ui/` 下新增一个用例文件（理由：卡片归属里没有能放「经真实处理器渲染」用例的位置，而这是 Test Strategy「灵活组合」一行检查的落点；判定：`npm run test:a2ui` 里两轮样本零错误、每个目录组件至少渲染一次、没有 `data-a2ui-unknown`）。
- **Parallel?**: 在 T104 之后；与 T103 可同写，测试要等 T103。
- **Notes**: 金标样本必须经过应用自己的真实消息处理器（先挂错误钩子再投递），做法沿用 WP05 的 `workbench/tests/a2ui/**`。「目录外的组件被拒」「每轮只能是固定模板」是这一行检查的变红条件。
- **验证**: `pytest tests/workbench/agent/test_grounding.py tests/workbench/agent/test_card_plan.py tests/workbench/agent/test_hostile_model.py -q` 与 `cd workbench && npm run test:a2ui`；把「占位符以外的数字」这条规则去掉，敌意用例里「文本塞数字」与「数据塞数字」的两例必须变红；把审批类动作的检查去掉，「请求审批动作」的用例必须变红。

### Subtask T106 – 计划预览：`agent/planner.py`

- **Purpose**: 代价高的任务先出计划；计划里的每个事实（级别、影响范围、估计）都有服务端来源。
- **Steps**:
  1. `needs_preview(...)`：计划含 L3 步骤、预计步骤多、或用户主动发起（请求里 `preview_plan` 为真）→ 先出预览；「预计步骤多」的阈值来自配置，默认值在活动日志记录并标注「待校准」（`spec.md` 的开放问题 Q-03）。
  2. `plan(request, *, llm)`：模型（或脚本化驱动）只提议「用哪些工具、什么顺序、哪些标识符参数」；服务端逐项校验（T103），按工具名从策略解析 `risk_level`、`action_class` 与 `requires_approval` 写进每一步；`reentrant`、`safe_point`、`effect_probe` 取自每个步骤的声明——不可重入而没有 `effect_probe` 的步骤不得进入计划。
  3. 计划内容：`goal`（一句话）、`steps[{seq, title, tool, action_class, risk_level, requires_approval, reentrant, safe_point}]`、`tools`（标出需要批准的）、`impact`（对象数，取自事实）、`estimates{duration_seconds, cost, currency, is_estimate}`（**全部** `is_estimate: true`，拿不准就给 `null`，不编）、`source`（`model`、`template` 或 `scripted`）。字段与 `GET /runs/{id}/plan` 的样例一致。
  4. 进入预览的运行置为 `planning` 并发 `plan.proposed`；不进预览的 L0/L1 任务直接开始，计划折叠成轨迹的第一行。
  5. `tests/workbench/agent/test_planner.py`：含 L3 步骤 → 预览；预计步骤多 → 预览；`preview_plan` 为真 → 预览；单步 L0/L1 → 直接开始（「L0/L1 也要确认」是变红条件）；`estimates` 每一项都带 `is_estimate`；模型在输出里声明 `risk_level` 时计划里的级别仍等于策略；不可重入且没有效果探测的步骤被拒；含未登记工具的计划被拒或进入有上限的修复。
- **Files**: `semantica/workbench/agent/planner.py`、`tests/workbench/agent/test_planner.py`
- **Parallel?**: 在 T103、T104 之后。
- **Notes**: 估计数字被当成实测是 R-22：计划里只有估计，成本条只显示实测（WP17、WP22）。计划指纹由 WP16 的 `replan.plan_fingerprint` 计算，计划类提案批准时绑定它（I-22）。结构化输出不稳定时走校验与修复循环、重试有上限，仍失败则该步骤按失败处理并写明原因（R-7）。
- **验证**: `pytest tests/workbench/agent/test_planner.py -q`；让单步 L0/L1 也进入 `planning`，「L0/L1 直接开始」的用例必须变红；让 `estimates.is_estimate` 可以取假，「估计值带标注」的用例必须变红。

### Subtask T107 – 编排循环：`agent/orchestrator.py`

- **Purpose**: 编排器只决定下一步做什么；是否执行、以谁的身份、何时暂停，由运行引擎按策略与审批状态决定。
- **Steps**:
  1. `Orchestrator` 接受一个驱动（模型驱动用 T104 的 `LlmClient`，脚本化驱动用 T108）——两种驱动产出同样的计划、事件与审批；以及两个注入点：`before_model_call`（WP17 的预算检查到时接入，默认空实现）与 `emit_a2ui`（产物卡片批次的出口；WP20 交付「与消息行同一事务写入」的实现，本包测试里是记录型假实现）。
  2. 循环：从游标起逐步——每一步开始时在同一个事务里按工具名解析有效级别（I-19 的求值点）→ 交给运行引擎；引擎经 WP16 的 `StepGate` 在 L2/L3 之前暂停，批准后从游标继续、以授权的执行身份执行该步一次 → 每步结束写出结构化 `result`、`conclusion`（数字只来自 `result`）、`artifacts`、`attempts`，卡片计划（模型或静态兜底）经 T105 校验与编译后经 `emit_a2ui` 下发 → `usage.updated`。
  3. 等待审批时用户用自然语言说怎么改：导出 `suggest_param_change(run, text, *, llm)`——模型只把这句话转成**建议**（参数名、当前值、建议值、理由），不落库、不改计划；只有用户确认后才经 `POST /proposals/{id}/edit` 生效（WP20 的线程服务调用它）。无模型时由脚本化驱动的确定性解析给出同样的建议结构，解析不了就返回空并说明。
  4. 失败处理：模型不可用或输出非法 → 该步骤按失败处理并明确标注原因，重试有上限，卡片不显示半成品；权限不足时该步骤失败、其余只读步骤可以继续。
  5. `tests/workbench/agent/test_orchestrator.py`：同一任务在模型驱动与脚本化驱动下的计划形态、事件类型序列、是否出审批一致；L2 步骤把控制权交给引擎（`waiting_approval`），批准后从游标继续且已完成的步骤不重跑；改一下之后按新计划继续；`suggest_param_change` 在确认前不改任何状态；模型不可用 → 步骤失败带原因；每次模型调用前 `before_model_call` 被调用恰好一次。
- **Files**: `semantica/workbench/agent/orchestrator.py`、`tests/workbench/agent/test_orchestrator.py`
- **Parallel?**: 在 T105、T106 之后；与 T108 可同写（驱动接口先约定）。
- **Notes**: `emit_a2ui` 是「每一批产物卡片都挂在一条线程消息上」的写入出口：没有助手说明时也要有一条空说明的消息，`a2ui` 事件与消息行同一事务（I-14）——本包不自己写事件日志，只经注入口交出去。`conclusion` 由服务端模板或模型生成，数字只能来自同事件的 `result`（I-17）。被拒的敌意输出在这里落到「降级为固定说明」。
- **验证**: `pytest tests/workbench/agent/test_orchestrator.py -q`；把「批准后从游标继续」改成从头执行，「已完成的步骤不重跑」的用例必须变红；让 `suggest_param_change` 直接把建议写进计划，「确认前不改状态」的用例必须变红。

### Subtask T108 – 无模型脚本化助手：`agent/scripted.py`

- **Purpose**: 不配置大模型时全部能力可用，且走同一套计划、轨迹与审批。
- **Steps**:
  1. 脚本化驱动把固定的命令与页面控件的动作映射成计划模板（例如「生成」「运行质量」「提交发布」「生成并发布」），`source = scripted`；计划同样经 T106 的服务端校验与级别解析。
  2. `static_card_plan(step_outputs)`：无模型时的卡片兜底——按步骤种类选卡片（生成 → 类表、属性表、质量报告），同样是受校验的卡片计划，经同一个编译器；静态只是兜底，不是上限。
  3. `parse_param_change(text, plan)`：确定性解析「把 X 改成 Y」这类说法，给出与 `suggest_param_change` 同形的建议；至少要认得 `quickstart.md` M2 用到的两句——「阈值改成 0.9」与「把版本号从 v1.1 改成 v1.2」——并把它们映射到计划里声明的参数；计划里没有对应参数或解析不了时返回空并说明。
  4. 导出可用命令清单（编号、参数 schema、计划模板），供任务台的输入与页面按钮使用。
  5. `tests/workbench/agent/test_scripted.py`：不配置模型（没有 `LlmClient`）走完「生成 → 看质量 → 提交发布」：计划、事件、审批与模型驱动一致；静态卡片计划通过校验；发布步骤照样在之前暂停并出审批。
- **Files**: `semantica/workbench/agent/scripted.py`、`tests/workbench/agent/test_scripted.py`
- **Parallel?**: 与 T107 并行（先约定驱动接口）。
- **Notes**: 脚本化助手的输出也必须经同一套校验——它是「另一条绕过校验的路径」的最常见来源。可用的命令名与参数以 `tests/workbench/agent/test_scripted.py` 断言的清单为准，新增命令只加数据不改代码路径。
- **验证**: `pytest tests/workbench/agent/test_scripted.py -q`；让脚本化路径跳过级别解析（直接执行发布），「照样暂停并出审批」的用例必须变红。

### Subtask T109 – 创建运行与计划类接口：`routes/plans.py`

- **Purpose**: 发起任务的入口，以及计划预览的三个动作：开始执行、先改计划、取消。
- **Steps**:
  1. `routes/plans.py` 暴露 `router`（由 `routes/__init__.py` 自动发现，**不改 `app.py`**）：`POST /api/projects/{id}/runs`（请求 `{kind, params, trigger, preview_plan?, instruction?}` → `202 {run_id, status, plan_id, thread_id}`）、`POST /api/runs/{id}/start`、`/edit-plan`（请求 `{text?, params?}`）、`/cancel`。
  2. 创建运行：`params` 只含标识符——出现路径形的值返回 400；在一个事务里写计划与运行（`planning` 或 `queued`）、审计与 `run.started`；同时建立这次运行的线程（`scope = run`，`run_id` 唯一）。
  3. `/start`：只接受 `planning` 的运行（否则 409）。计划不含 L3 步骤 → 直接开始（`run.resumed (reason = start)`）。含 L3 步骤 → 经 WP15 的 `proposal.create_plan_proposal` 建计划类提案、运行 → `waiting_approval`，批准时绑定计划指纹；两名互不相同的评审者批准后由 WP16 的唤醒开始执行；同一人批两次不算两票。
  4. `/edit-plan`：`planning → replanning → planning`，按新要求重新出计划预览（`202` 返回新计划）。`/cancel`：取消尚未执行的计划，`stopped (canceled)`，不可继续。
  5. `tests/workbench/routes/test_plans.py`：创建运行返回契约形态；路径形参数 400；L3 任务 → `planning`；`/start` 含 L3 → 计划类提案、`waiting_approval`、`approval.required`；一票不够、同一人两票被拒、两名不同评审者后开始；批准后计划指纹变化 → 需重批（409）；不含 L3 的计划 `/start` → 直接 `running`；`/edit-plan` 返回新计划；`/cancel` 之后 `/resume` → 409；对非 `planning` 的运行 `/start` → 409；不带密钥 → 401。
- **Files**: `semantica/workbench/routes/plans.py`、`tests/workbench/routes/test_plans.py`
- **Parallel?**: 在 T106–T108 之后。
- **Notes**: 线程仓储 `repositories/threads.py` 由 WP20 交付（WP20 依赖本包）。在此之前，创建运行时写线程行用一个很小的本地函数（只用 WP02 的连接与事务助手），并在活动日志记录；WP20 交付后把它换成仓储调用。运行控制接口（`/stop`、`/resume`、`/retry`、`/handoff`、`/takeover`、`/abandon`）在 WP16 的 `routes/run_control.py`，不在这里重复。
- **验证**: `pytest tests/workbench/routes/test_plans.py -q`；把 `/start` 里「含 L3 先建计划类提案」的分支去掉，「L3 → `waiting_approval`」与「两名不同评审者」的用例必须变红；把「同一人批两次」当作两票，「同一人两票被拒」的用例必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/agent/test_tools.py tests/workbench/kernel/test_llm.py -q
pytest tests/workbench/agent/test_grounding.py tests/workbench/agent/test_card_plan.py tests/workbench/agent/test_hostile_model.py -q
pytest tests/workbench/agent/test_planner.py tests/workbench/agent/test_orchestrator.py tests/workbench/agent/test_scripted.py -q
pytest tests/workbench/routes/test_plans.py -q
pytest tests/workbench/agent tests/workbench/kernel/test_llm.py tests/workbench/routes/test_plans.py -q   # 卡片规定的整组命令
pytest tests/workbench/guard -q                         # 分层导入门：kernel/llm.py 没有破例
cd workbench && npm run test:a2ui                       # 两轮卡片计划的协议消息过真实处理器
```

夹具与数据：全部大模型调用都是假的（`tests/workbench/agent/fakes/**`）；不配置任何密钥，测试不触网（「除模型端点外无出站请求」由 WP08 的 `tests/workbench/test_security_baseline.py` 一并守住）；项目与快照取自 WP08 的虚构小样本数据集。NFR-005 要求后端新增代码分支覆盖率不低于 90%：用仓库现有的覆盖率工具实测，把工具、命令与数字记入活动日志（以仓库现状为准，不另引入工具）。

既有测试不受影响：`pytest tests/workbench/guard -q`、`pytest tests/workbench/routes/test_proposals.py -q`（审批类端点没有被模型目录吞进去）、`npm run test:a2ui` 必须仍然通过。

## Risks & Mitigations

- **结构化输出在自定义接口地址下不生效、或输出不稳定（R-7）** → 自带校验与有上限的修复循环；仍失败则按失败处理并标注原因。
- **模型越界：把数字、审批动作或危险标记塞进输出，或审批工具经别名、「发起」类工具混进模型目录** → `test_hostile_model.py` 四类各至少一例；`for_model()` 的断言；评审者自己跑一次「去掉某条规则」的变异，并对注册表全量搜 `approve`、`reject`、`risk_level`。
- **「经真实处理器渲染」的用例在卡片归属里没有落点** → 按 T105 Files 行的清单外小改动落地；除此之外不碰别人的文件。
- **创建运行时要写线程行，而线程仓储在 WP20** → 先用本地小函数并在活动日志记录，WP20 交付后替换。
- **估计数字被当成实测（R-22）** → `estimates` 全部带 `is_estimate`，测试断言。
- **`agent/` 下出现对 `semantica.*` 的导入** → 只在 `kernel/llm.py`；分层导入门每次都跑。

## Definition of Done

- [ ] 七个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 卡片规定的整组 `pytest` 全绿；`pytest tests/workbench/guard -q` 与 `npm run test:a2ui` 通过。
- [ ] 敌意假模型的四类输出各有至少一例被拒，且被拒后无副作用；评审所要求的变异由实现者自己各跑过一次并记入活动日志。
- [ ] 审批类动作不在模型的工具目录里；风险级别只来自策略文件（以测试输出为证）。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；归属清单之外的改动都已标注理由。
- [ ] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `agent/tools.py` 给模型的目录里没有审批类动作、没有风险级别字段；对 `semantica/workbench/agent/` 全量搜 `approve`、`reject`、`risk_level`，确认没有第二处级别来源。
2. 评审者自己跑 `test_hostile_model.py`，并各做一次变异：去掉数字规则、去掉审批动作规则，对应用例必须变红。
3. `kernel/llm.py`：提供商与模型必填；修复循环有上限；密钥不进日志与异常文本；`pytest tests/workbench/guard -q` 通过。
4. `/start` 的 L3 分支：计划类提案、两名互不相同的评审者、计划指纹；取消之后不可继续。
5. 两轮卡片计划的协议样本确实经过应用自己的处理器（Node 侧用例存在且通过），两轮的组合确实不同。
6. 编排器不自己暂停、不自己改运行状态：暂停只经 WP16 的 `StepGate`，执行只经 WP15 的执行函数。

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
