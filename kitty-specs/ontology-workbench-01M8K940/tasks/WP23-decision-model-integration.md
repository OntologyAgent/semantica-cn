---
work_package_id: WP23
title: 决策模型接入：判断纪律、输入分流、术语映射建议与判断留痕
dependencies:
- WP13
- WP14
- WP18
- WP19
- WP20
requirement_refs:
- C-009
- FR-010
- FR-112
- FR-122
- FR-124
- NFR-012
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T128
- T129
- T130
- T131
- T132
- T133
phase: Phase 2 - 任务台与人在环上（M2）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/kernel/decision.py
create_intent:
- semantica/workbench/kernel/decision.py
- semantica/workbench/agent/judgment.py
- semantica/workbench/agent/intent.py
- semantica/workbench/agent/term_suggest.py
- semantica/workbench/services/judgment.py
- semantica/workbench/repositories/judgments.py
- semantica/workbench/routes/decisions.py
- workbench/e2e/term-suggest.spec.ts
- tests/workbench/agent/test_judgment.py
- tests/workbench/agent/test_intent.py
- tests/workbench/agent/test_term_suggest.py
- tests/workbench/kernel/test_decision_client.py
- tests/workbench/agent/test_decision_eval.py
- tests/workbench/routes/test_decisions.py
execution_mode: code_change
owned_files:
- semantica/workbench/kernel/decision.py
- semantica/workbench/agent/judgment.py
- semantica/workbench/agent/intent.py
- semantica/workbench/agent/term_suggest.py
- semantica/workbench/services/judgment.py
- semantica/workbench/repositories/judgments.py
- semantica/workbench/routes/decisions.py
- workbench/src/features/suggestions/**
- workbench/src/features/console/judgment/**
- workbench/tests/suggestions/**
- workbench/tests/console/judgment/**
- workbench/e2e/term-suggest.spec.ts
- tests/workbench/agent/test_judgment.py
- tests/workbench/agent/test_intent.py
- tests/workbench/agent/test_term_suggest.py
- tests/workbench/kernel/test_decision_client.py
- tests/workbench/agent/test_decision_eval.py
- tests/workbench/routes/test_decisions.py
priority: P1
role: implementer
tags:
- M2
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP23 – 决策模型接入：判断纪律、输入分流、术语映射建议与判断留痕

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

本工作包把**判断类**的工作交给本地决策模型（与 JEV 同类，经 `POST /v1/systemone`）：客户端封装（三题型、默认关闭长思考、超时与降级）；使用纪律（候选短名单、阈值与自动生效的可撤销、留痕、不可用时交给人）；输入旁路的意图分流；术语映射建议；判断留痕的展示与调试接口。它不生成文本，也不判定风险级别与动作类。完成即满足：

- 用固定概率的假决策服务：分流、阈值、自动生效的可撤销性、留痕与不可用时的降级全部有用例；概率低于阈值的判断不被自动生效；服务不可用时判断交给人而运行不失败；模型给出的风险级别被拒绝采信。
- 发给决策服务的状态不超过 300 个 token；请求默认 `think_mode: "never"`；题目只由代码里的固定模板生成，没有让模型给自己的把握打分的题。
- 每次判断留痕为只增不改的判断记录（概率、阈值、耗时、评测集版本、是否生效）；`applied` 为真的记录必带 `threshold_used` 与 `eval_set_version`。
- 术语映射页对样本里的中文名给出带概率的建议：高于阈值的自动采用并可一键撤销，低于阈值的进入待确认；人工条目始终优先。
- 步骤展开里能看到判断留痕；`POST /api/decisions/probe` 现场调试一次判断并留痕；真实服务只做可选冒烟与评测集校准，不进常规回归。
- `pytest tests/workbench/agent/test_judgment.py tests/workbench/agent/test_intent.py tests/workbench/agent/test_term_suggest.py tests/workbench/kernel/test_decision_client.py tests/workbench/routes/test_decisions.py -q` 与 `npx playwright test e2e/term-suggest.spec.ts` 通过。

对应需求：FR-122、FR-010、FR-112、NFR-012、C-009、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 I-24、IC-10 的决策模型部分、R-24、R-25、「工作区布局与配置」，以及 Test Strategy 的「决策模型接入」一行；`spec.md` 的 D-17、FR-122、FR-010 与 FR-112 的末句、NFR-012、C-009、Q-08；`research.md` 的「本地决策模型（StartLux-Decision）实测」与 D-T44；`data-model.md` 的 Entity 24（判断记录）与 Entity 3（TermMap 的 `suggested_by`、`confidence`、`judgment_id`、`origin`）；`contracts/openapi.yaml` 的 `Judgment`、`/decisions/probe` 与术语接口；`contracts/rest-api.md` 的「元信息与治理」里 `/decisions/probe` 一条，以及术语一节里 `term-suggestions` 的说明；`contracts/sse-events.md` 的 `judgment.made` 与「流的归属」；`quickstart.md` 的 M2 里关于决策服务的两处说明。

依赖的工作包已经交付了什么、本包如何接上：

- **线程服务（WP20）**：预留了可注入的 `classify_intent`，默认实现是「按追问处理并提示用户可以改」——这正是低于阈值与不可用时的降级行为。本包提供决策模型的实现并在注入点换上。
- **工具注册表与编排（WP19）**：风险级别与动作类只来自策略文件、由服务端按工具名解析；本包不注册任何工具，也不改工具目录。
- **术语映射（WP13、WP14）**：`repositories/terms.py` 记录条目来源（人工或自动），`services/draft.py` 是草稿编辑的写路径；`routes/terms.py` 预留了 `GET /api/projects/{id}/term-suggestions` 的位置（未接入时返回空列表）；术语映射页在 WP14 的 `workbench/src/features/ontology/**`——WP14 不在本包的声明依赖里，见 T132。
- **健康探测与设置（WP01）**：`/api/health` 的 `decision_model` 已探测本机服务的 `/health`；服务地址与超时是工作区配置（`workspace.yaml`），环境变量 `SEMANTICA_WORKBENCH_DECISION_URL` 可覆盖——取值顺序是环境变量 > `workspace.yaml` > 内置默认，默认地址 `http://127.0.0.1:8090`。
- **存储与事件（WP02、WP10）**：判断记录的表由 `001_init.sql` 一次建好；事件经 `eventbus.py` 先落库再下发。

硬性约束：

- **决策模型只回答有选项的判断题并给出概率（I-24）**。它不生成文本；不判定风险级别与动作类——判断结果与判断记录的答案里不允许出现这两样，服务返回里夹带的也一律丢弃。
- **默认 `think_mode: "never"`**。`auto` 与 `always` 只允许出现在调试接口的显式参数里（单题、限时），并记录 `thought_tokens`。
- **状态只放短名单与摘要**：候选先由确定性检索取出；状态不超过 300 个 token；不把整个本体塞进去。实测事实：状态约 130 至 160 个 token 时每题 2.5 至 4.4 秒；四题请求在 `auto` 模式下分别超过 90 秒与 150 秒未返回；元问题的概率几乎均匀（0.34、0.32、0.34）。
- **不问元问题**：没有让调用方自由出题的入口，题目只能来自代码里的固定模板。
- **只有概率不低于阈值、且可撤销的判断才自动生效**；其余交给人；每次判断都留痕。
- **权重不分发（C-009）**：权重许可为非商业（CC BY-NC 4.0）。本包不写任何下载、分发或加载权重的代码，只接入用户自行部署的本地服务；除配置的端点外不发起网络请求。
- **导入门（I-8）**：`kernel/decision.py` 是本包里唯一允许出现 HTTP 客户端依赖的地方（用核心已有的 `requests`，不新增依赖）；`agent/` 下的三个模块不得导入 `requests`，也不得导入 `semantica.*` 的内部模块。
- **开闭原则（C-001）**：后端只新增归属的七个文件（`routes/decisions.py` 暴露 `router`，由 WP01 的自动发现注册，不改 `app.py`）；前端只新增 `features/suggestions/**` 与 `console/judgment/**`。跨包的接线（线程服务的注入点、术语路由、折叠函数、设置）都是小改动，在 Files 行写明。
- **测试纪律**：常规回归只用固定概率的假服务；真实服务只做可选冒烟与评测集校准，默认跳过。
- **界面（C-008）**：建议面板与判断留痕用既有控件（表格、列表、标签），不加「AI 专属」视觉；概率用固定小数位、右对齐、等宽。
- 夹具与评测集一律虚构（C-004）；端到端只针对「构建产物 + 真实应用 + 临时工作区」。

本工作包**不做**：对话模型的封装（WP19 的 `kernel/llm.py`）；生长建议与重复判断（WP27，复用本包的 `agent/judgment.py`）；审计判断与质量分诊（后续）；线程服务与「输入旁路按运行状态的处理」（WP20）；术语映射的读写规则与页面本身（WP13、WP14）；`/api/health` 的探测（WP01）；决策模型的推理引擎与权重（规格的非目标）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP13、WP19、WP20，须等它们合并进 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP23 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T128 – 决策模型客户端 `kernel/decision.py`

- **Purpose**: 把本地决策服务的 HTTP 细节收在一个可替换的客户端后面：线上的真实客户端与测试里的固定概率假服务是同一个接口。
- **Steps**:
  1. `semantica/workbench/kernel/decision.py`：定义协议 `DecisionClient`，方法 `ask(state, questions, *, think_mode="never", timeout_s=None)`，返回 `DecisionResult`。放在 `kernel/` 是因为 I-8 的导入门没有例外。
  2. 三种题型 `Question`：`choice`（选择题，带选项列表，可带「都不是」）、`noul`（是否题，返回「是」的概率）、`score`（打分题）。请求体是 `state`、`questions`、`return_details` 与 `think_mode`；发往 `POST {base}/v1/systemone`，`base` 取自配置（环境变量 > `workspace.yaml` > 内置默认；默认 `http://127.0.0.1:8090`）。
  3. 结果 `DecisionResult`：按题取返回的 `answers`，带 `probabilities`、`confidence`、`none_probability`，并记录 `latency_ms`、`mode`、`thought_tokens` 与服务报告的模型名。
  4. 降级：连接失败、超时、非 2xx、响应缺字段、概率不是数——一律返回「不可用」的结果（或抛一个调用方必须处理的专用异常，二选一由实现者定，全包一致），不得把运行拖垮。超时值走同一条配置顺序：在 `workspace.yaml` 增加一项，由 `settings.py` 读取。
  5. 状态长度护栏：`ask` 之前测量 `state` 的长度，超过上限直接按「交给人」处理而不发请求（度量方式见 Notes）。
  6. `tests/workbench/kernel/test_decision_client.py`：假服务（进程内起一个按题目返回写死概率的 HTTP 桩）覆盖三题型、`think_mode` 默认值、超时、连接拒绝、畸形响应、状态超长；断言请求体里 `think_mode` 为 `never`。
- **Files**: `semantica/workbench/kernel/decision.py`、`tests/workbench/kernel/test_decision_client.py`。允许清单外的小改动：`semantica/workbench/settings.py`（读取 `workspace.yaml` 里的超时项），理由：配置集中在 WP01 的设置模块。
- **Parallel?**: 是——接口先约定，T129 起依赖它。
- **Notes**: 请求与响应的精确字段（题目的键名、答案数组的顺序、`confidence` 是否按题返回）文档只给到本卡的粒度，出处是服务的 README 与规划者的一次实测——实现者对着本机 8090 的真实服务实测后定，把一次真实往返（虚构状态）写进 `test_decision_client.py` 作为假服务的应答依据，并在活动日志记录实测日期与服务 `/health` 报告的 `kind`。状态长度的度量由实现者定，判定标准：用实测样本的服务端输入 token 数校准一个保守的字符数上界，使放行的状态不超过 300 个 token。
- **验证**: `pytest tests/workbench/kernel/test_decision_client.py -q`；把默认 `think_mode` 改成 `auto`，断言请求体的用例必须变红；让桩服务超时不返回，用例必须在超时值内以「不可用」结束而不是挂起。

### Subtask T129 – 判断纪律 `agent/judgment.py`

- **Purpose**: 规定什么题可以问、什么时候信它、什么时候交给人——纪律写在代码里，不靠调用方自觉。
- **Steps**:
  1. 定义 `Purpose`（与判断记录一致：`term_mapping`、`input_routing`、`growth`、`duplicate`、`audit`、`triage`）与每个用途的题目模板。题目只能由模板生成，没有让调用方自由出题的入口——「不问元问题」靠这一点强制。
  2. `judge(purpose, state, candidates, *, reversible)` 返回 `Verdict`：调用 T128 的客户端；`probability` 不低于该用途的阈值、且 `reversible` 为真（对应的变更是可撤销的 L1）才 `applied`，否则交给人；阈值按用途配置，并带 `eval_set_version`。
  3. 状态构造器：输入永远是「短名单加摘要」（先由确定性检索取候选），不接收整份本体；短名单长度有上限。
  4. `judge_batch(purpose, items, *, should_stop)`：批量判断在每题之间调用 `should_stop()`，为真即停并返回已完成的部分（怎样成为一个可见的步骤见 Notes）。
  5. 不可用即交给人：客户端返回不可用、状态超长、概率缺失——三种情况都产出「交给人」的 `Verdict` 并写明原因，运行不失败。
  6. 硬边界：`Verdict` 里没有风险级别与动作类的字段；答案只允许是选项键、是否或分值。服务返回里夹带 `risk_level`、`action_class` 之类的键时直接丢弃。
  7. `tests/workbench/agent/test_judgment.py`：表驱动——概率（低于、等于、高于阈值）乘可撤销（是、否）乘服务状态（可用、不可用、超时、畸形）到是否 `applied`；敌意用例：假服务返回带风险级别的答案，断言判断结果里没有它。
- **Files**: `semantica/workbench/agent/judgment.py`、`tests/workbench/agent/test_judgment.py`。
- **Parallel?**: 否——依赖 T128 的接口。
- **Notes**: 阈值数值未定（规格 Q-08）：在工作台自己的评测集上校准；评测集建立前用保守的占位值，并在界面与判断记录上如实标注「未校准」。服务 README 自述「准确度要求高时门槛宜取 0.9」，审计类用途阈值更高（R-25）——这些是校准的起点，不是结论。「等于阈值」算自动生效（规格写的是「不低于」）。批量判断作为运行里一个可见的步骤：步骤标题写明条数，结论行写「建议 N 条，自动采用 M 条」，每题之间检查停止请求；怎样在不改 WP09、WP19 文件的前提下挂成步骤（经 `compose.py` 的关键字注入，或一次 `page_task` 运行）由实现者实测后定，判定标准：界面上看得到进度与条数；点「停止」后不再发出新的题目；已完成的判断都有留痕。
- **验证**: `pytest tests/workbench/agent/test_judgment.py -q`；把比较从「不低于」改成「高于」，等于阈值的用例必须变红；让假服务返回带 `risk_level` 的答案，断言它没有出现在任何判断结果里的用例必须通过（去掉丢弃逻辑即变红）。

### Subtask T130 – 判断记录与留痕 `services/judgment.py`、`repositories/judgments.py`

- **Purpose**: 凭什么自动采用、为什么交给人，事后都能回看；记录只增不改。
- **Steps**:
  1. `semantica/workbench/repositories/judgments.py`：按 `data-model.md` 的 Entity 24 写入判断记录表（表由 WP02 建好）；只提供插入与查询，没有更新与删除；遵循 `repositories/base.py` 的约定（连接注入、不自行提交）。
  2. `semantica/workbench/services/judgment.py`：`record(verdict, *, project_id, run_id=None, step_seq=None)` 把状态 JSON 写成工件（`state_ref` 记哈希，不直接存大段状态），写一行记录，发 `judgment.made` 事件（运行流，字段为 `run_id, step, purpose, question, answer, probability, applied, at`）。`applied` 为真而缺 `threshold_used` 或 `eval_set_version` 时拒绝写入。
  3. 提供查询：按运行与步骤取判断记录（给步骤展开用），按用途与时间范围取（给评测与调试用）。
  4. 测试：`applied` 为真必带阈值与评测集版本；记录与事件在同一事务；`judgment.made` 只含契约字段。
- **Files**: `semantica/workbench/services/judgment.py`、`semantica/workbench/repositories/judgments.py`、`tests/workbench/agent/test_judgment.py`（留痕用例）。
- **Parallel?**: 是——与 T131、T132 并行（都依赖 T129）。
- **Notes**: 撤销一次已自动生效的判断不改写判断记录，而是在业务对象上留下撤销痕迹——判断记录本身永远不改。
- **验证**: `pytest tests/workbench/agent/test_judgment.py -q`：构造一条 `applied` 为真但没有阈值的判断，断言写入被拒；把这道检查去掉，用例必须变红。

### Subtask T131 – 输入旁路的意图分流 `agent/intent.py`

- **Purpose**: 输入框里的一句话是追加要求、追问还是修改，由决策模型按概率分流；拿不准就按追问处理，并告诉用户可以改。
- **Steps**:
  1. `semantica/workbench/agent/intent.py`：`classify_intent(text, run_context)` 返回 `IntentResult`（`kind`、`probability`、`applied`，以及提示用的 `notice`），`kind` 取 `append`、`question`、`edit_request`。这是 WP20 线程服务预留的可注入接口的决策模型实现。
  2. 状态只放运行状态与最近几步的摘要（不放整条轨迹）；题目用 `choice` 模板，选项即三种意图。
  3. 低于阈值、服务不可用、状态超长：一律返回 `question` 并带 `notice`（已按追问处理，可以改）——与 WP20 的默认实现一致，所以换上本实现之后，低概率路径的行为不变。
  4. 接线：在 WP20 线程服务的注入点传入本实现。等待审批时追加要求转成修改建议、重新计划期间不受理等处置仍由 WP20 按 `plan.md`「输入旁路按运行状态的处理」执行，本包不改那张表。
  5. `tests/workbench/agent/test_intent.py`：三种意图各一例；低于阈值时得到 `question` 加提示；服务不可用时得到 `question`；敌意用例：假服务把意图答成未知键，拒绝采信并按追问处理。
- **Files**: `semantica/workbench/agent/intent.py`、`tests/workbench/agent/test_intent.py`。允许清单外的小改动：WP20 线程服务的接线（`semantica/workbench/services/thread.py` 或它的组装处一行），理由：`classify_intent` 是 WP20 预留给本包的注入点。
- **Parallel?**: 是——与 T132、T133 并行。
- **Notes**: 每次分流都是一次判断，照样留痕（`purpose` 为 `input_routing`）。输入框对「已按追问处理」的提示在 WP20，本包不改编排，只保证 `notice` 传到。
- **验证**: `pytest tests/workbench/agent/test_intent.py -q`；把阈值改成 0（全部自动生效），「低于阈值按追问处理」的用例必须变红。

### Subtask T132 – 术语映射建议 `agent/term_suggest.py`

- **Purpose**: 中文名该归到哪个既有术语，先由确定性规则筛候选，再由决策模型给概率；人定过的永远优先。
- **Steps**:
  1. `semantica/workbench/agent/term_suggest.py`：`suggest(project_terms, source_names)` 返回建议列表。第一步确定性筛候选（规则由实现者定，判定标准：确定性——同一输入得到同一候选；短名单有上限；已有人工条目的名字直接跳过）；第二步对每个名字出 `choice` 题（选项是候选标识符，允许「都不是」）与必要的 `noul` 题（例如是否新概念），状态只放短名单与摘要。
  2. 按阈值分两路：`applied` 为真的写成自动条目（`origin` 为 `auto`，`suggested_by` 为 `decision_model`，带 `confidence` 与对应的 `judgment_id`；可被人工覆盖）并可撤销；其余进入待确认列表，由人采纳或忽略。
  3. 接入 WP13 预留的 `GET /api/projects/{id}/term-suggestions`；采纳、自动采用与撤销都走 WP13 的草稿服务与术语仓储写术语映射，不另开写路径；人工条目始终优先——人工命名之后，同一名字不再出建议。
  4. `workbench/src/features/suggestions/**`：通用建议面板（表格或列表），每行是中文名、建议的标识符与标签、概率（固定小数位、右对齐、等宽）、状态——「自动采用」带「撤销」，「待确认」带「采纳」「忽略」；概率旁边显示本次阈值。挂到术语映射页（WP14 的文件，属于它的小改动；WP14 未合并时先不挂，见 Notes）。
  5. `tests/workbench/agent/test_term_suggest.py`：人工条目优先；自动条目可被人工覆盖；低于阈值进待确认；服务不可用时不报错（只返回不带概率的确定性候选，或空列表——二选一，全包一致）；撤销后术语映射回到采用前的状态并产生新快照。
- **Files**: `semantica/workbench/agent/term_suggest.py`、`workbench/src/features/suggestions/**`、`workbench/tests/suggestions/**`、`tests/workbench/agent/test_term_suggest.py`。允许清单外的小改动：`semantica/workbench/routes/terms.py`（把预留位置接到本模块，并增加采纳与撤销的路由），理由：WP13 明确把建议接口留给本包；`workbench/src/features/ontology/**`（挂载面板），理由：术语映射页是 WP14 的文件；`workbench/src/i18n/**`，理由：文案必须走国际化；`contracts/rest-api.md` 与 `contracts/openapi.yaml`（补上采纳与撤销的接口），理由：契约里只有读取建议的端点，实现与契约必须一致。
- **Parallel?**: 是——与 T131、T133 并行。
- **Notes**: 契约只定义了读取建议的端点，采纳、自动采用与撤销的写接口未定义——路由命名由实现者定并补进 `contracts/rest-api.md`，判定标准：自动条目永远能被人工条目覆盖；撤销后回到采用前并产生新快照；每次采用或撤销都能回看对应的判断记录。术语来源的取值在两份契约里不一致：`contracts/rest-api.md`（草案 5）写作 `manual` 或 `auto`，而 `data-model.md` 的 Entity 3 与 `contracts/openapi.yaml` 的 `TermMap` 是 `human` 或 `auto`——以 WP13 的实际实现为准，并把不一致记入活动日志。建议面板里的「自动」标记先用文字标签、不靠颜色区分；WP24 交付统一的「AI」来源标记后再替换（本包不依赖 WP24）。WP14 不在本包的声明依赖里：开工时若它的术语映射页尚未合并，建议面板先用组件测试驱动（传入建议列表与回调），挂载那一步与 `e2e/term-suggest.spec.ts` 等 WP14 合并后再做，并记入活动日志；补齐之前不得标记完成。
- **验证**: `pytest tests/workbench/agent/test_term_suggest.py -q`；先给一个名字做人工命名再跑建议，若它仍出现在建议里，用例必须变红。

### Subtask T133 – 调试接口、判断留痕界面、评测集与端到端

- **Purpose**: 让判断看得见、调得动：步骤展开里能看到概率与阈值，调试接口能现场出一次判断，评测集把「阈值校准」变成可重复的检查。
- **Steps**:
  1. `semantica/workbench/routes/decisions.py` 暴露 `router`：`POST /decisions/probe`，请求体 `{state, questions, think_mode?}`（默认 `never`），返回 `contracts/openapi.yaml` 定义的 `Judgment`；结果经 `services/judgment.py` 留痕为一条判断记录；服务不可用时返回 503 与统一错误形态；L0。
  2. `workbench/src/features/console/judgment/**`：在步骤展开里列出该步的判断记录——用途、问题摘要、答案、概率、所用阈值、耗时、是否自动生效（「自动生效，可撤销」或「交给人」）、模式与评测集版本（未校准时如实写「未校准」）。数据是把 `judgment.made` 事件折进视图模型（见 Notes）。
  3. `tests/workbench/agent/test_decision_eval.py`：工作台自己的评测集——术语映射与输入分流两组（生长建议、重复判断由 WP27 补，审计判断另议）；每条是「状态、题目、期望答案」，带版本号。用假服务时验证评测流程本身；用真实服务时算各阈值下自动生效的准确率，这类用例打标记、默认跳过。
  4. `tests/workbench/routes/test_decisions.py`：probe 的鉴权、默认 `think_mode`、503、留痕。
  5. `workbench/e2e/term-suggest.spec.ts`（构建产物、真实应用、临时工作区）：术语映射页出现带概率的建议；自动采用的条目带「撤销」，点撤销后恢复；待确认的条目可采纳；步骤展开里能看到判断留痕。
  6. 按「演示清单」向用户演示，写 `kitty-specs/ontology-workbench-01M8K940/demos/WP23/README.md`。
- **Files**: `semantica/workbench/routes/decisions.py`、`workbench/src/features/console/judgment/**`、`workbench/tests/console/judgment/**`、`workbench/e2e/term-suggest.spec.ts`、`tests/workbench/agent/test_decision_eval.py`、`tests/workbench/routes/test_decisions.py`、`kitty-specs/ontology-workbench-01M8K940/demos/WP23/**`。允许清单外的小改动：`workbench/src/features/console/model.ts` 与 `fold.ts`（视图模型增加判断记录，由折叠函数从 `judgment.made` 折出），理由：折叠函数是线上与回放共用的唯一一处，不能绕开它另取数据；WP11 的步骤行展开处挂插槽（`workbench/src/features/console/trace/**`），理由：判断留痕是步骤的展开内容；`workbench/src/i18n/**`，理由：文案必须走国际化；`contracts/openapi.yaml`（probe 请求体的 `purpose`），理由：判断记录必填用途，而契约的请求体里没有；`tests/workbench/replays/**` 与 `tests/workbench/run_engine/scenarios/**`（为判断留痕新增一类回放夹具），理由：任务台组件测试必须由真实运行录制的夹具驱动。
- **Parallel?**: 否——依赖 T130、T132。
- **Notes**: 真实服务的冒烟与评测集校准不进常规回归：标记名与仓库既有标记风格一致，本机 8090 不在时自动跳过。契约的 probe 请求体没有 `purpose`，而判断记录必填——请求体加一个可选的 `purpose`（默认值由实现者定）并补进 `contracts/openapi.yaml`。端到端怎样得到固定概率由实现者定，判定标准：端到端只针对「构建产物 + 真实应用 + 临时工作区」，所以要么让应用指向一个本地假服务（地址可配），要么该用例只在真实服务在场时运行并打标记；不得为了测试在生产代码里开后门。判断留痕的回放数据：WP18 的六类夹具录制时还没有判断事件，需要用假服务跑一次真实运行，经 `GET /api/runs/{id}/replay`（返回 `ReplayFixture`，与 `tests/workbench/replays` 下的夹具同构）或 WP18 的导出脚本录成一类新夹具（见 Files 行，属于允许清单外的小改动），不得手写事件。折叠函数、回放夹具与 `npm run test:console` 都来自 WP18，而 WP18 不在本包的声明依赖里：开工时若它尚未合并，先完成不依赖它的部分（客户端、纪律、留痕、分流、建议的后端与组件测试），判断留痕的回放用例等 WP18 合并后补，并记入活动日志。
- **验证**: `pytest tests/workbench/agent/test_decision_eval.py tests/workbench/routes/test_decisions.py -q`；把 probe 改成不留痕，留痕用例必须变红；`cd workbench && npx playwright test e2e/term-suggest.spec.ts` 通过。

## Test Strategy

按模块运行；**大模型与决策模型的调用全部模拟**——决策模型用固定概率的假服务，对话模型用 WP19 的假实现。真实本地服务只做可选冒烟与评测集校准：打标记、默认跳过，不进常规回归。端到端只针对「构建产物 + 真实应用 + 临时工作区」，不用开发服务器、不用伪造接口：

```bash
pytest tests/workbench/kernel/test_decision_client.py -q        # 三题型、默认 think_mode、超时与降级
pytest tests/workbench/agent/test_judgment.py tests/workbench/agent/test_intent.py tests/workbench/agent/test_term_suggest.py -q
pytest tests/workbench/agent/test_decision_eval.py -q            # 评测流程（假服务）；真实服务的校准用例默认跳过
pytest tests/workbench/routes/test_decisions.py -q
pytest tests/workbench/guard -q                                   # agent/ 下没有越界导入
cd workbench && npm ci && npm run build
cd workbench && npm run test:console                              # 判断留痕
cd workbench && npm run test                                      # 建议面板（tests/suggestions/**）；脚本名以 package.json 为准
cd workbench && npx playwright test e2e/term-suggest.spec.ts
```

可选冒烟（本机 8090 的决策服务在运行时才跑）：`pytest tests/workbench/agent/test_decision_eval.py -q -m <真实服务的标记>`。

夹具与数据：虚构的术语归一场景（中文名与既有类名，取自虚构的小样本数据集）；评测集每条是「状态、题目、期望答案」，带版本号，随测试放在一起。

既有测试不受影响：`pytest tests/workbench/services/test_thread_service.py tests/workbench/routes/test_terms.py -q`（换上本实现后 WP20、WP13 的用例仍通过）与 `pytest tests/workbench/guard -q`。

## Risks & Mitigations

- **服务的请求与响应格式只核实到规划者实测的粒度** → 实现者对真实服务实测后定，样本写进 `test_decision_client.py`；若发现与卡片不符，以实测为准并在活动日志记录。
- **阈值未校准就自动生效（Q-08）** → 评测集建立前用保守的占位值并标注「未校准」；在评测集上被自动生效的部分零错误之前，不把占位值当作已校准的阈值。
- **时延拖住请求（R-24）** → 默认 `think_mode: "never"`、状态不超过 300 个 token、批量判断作为可见可停止的步骤，不在同步请求里做。
- **本机 8090 经常不在** → 不可用一律交给人；「不在」是默认路径，必须和「在」一样被测试（见完成定义）。
- **敌意或畸形输出** → 答案只允许选项键、是否、分值；夹带的风险级别与动作类丢弃，敌意用例钉住。
- **接线点跨包（线程服务、术语路由、折叠函数、WP14 的页面）** → 都是小改动，逐条记录理由；不改 WP09、WP19 的引擎与编排文件；WP14 未合并时先做不依赖挂载的部分。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 独立测试里的 `pytest` 命令与 `npx playwright test e2e/term-suggest.spec.ts` 全绿；`pytest tests/workbench/guard -q` 仍通过。
- [ ] 关掉本机 8090 的决策服务后，常规回归全套仍然通过。
- [ ] 仓库里没有任何下载、分发或加载权重的代码，也没有权重文件（C-009）。
- [ ] 已按演示清单向用户演示，`demos/WP23/README.md` 留档并有用户结论（C-010）；没有留档不得标记完成。
- [ ] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；允许清单外的改动都有理由记录。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物加真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再以 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M2 里「若本机 8090 的决策服务在运行」一段为底。

**演示前准备**

```bash
cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && uv pip install -e ".[workbench]"
cd workbench && npm ci && npm run build && cd ..
SEMANTICA_WORKBENCH_ROOT="$(mktemp -d)/demo" semantica-workbench --port 8765 --no-browser
```

- 密钥：首次启动在终端打印建模者、评审者、发布者三个预置身份的密钥（只打印一次）。本包只用**建模者**那把（改术语映射、发起运行）。
- 数据：按 `quickstart.md` 的 M1 建一个虚构项目（基础 IRI `https://example.org/demo/`），登记含中文名关系类型与字段的虚构小样本数据集并运行一次生成，使项目里有待命名的术语；再给项目准备几个既有类，供建议归并。
- **本地决策服务：需要。** 这是唯一依赖它的演示——第 2 至 7 行要看到概率。它不在时的降级演示见第 8、9 行。
- 对话模型：**不需要**（全程无模型的脚本化模式）；决策模型与对话模型是两回事，本包不碰后者。
- 调试接口的调用用 `curl`，把建模者密钥放进 `X-API-Key` 请求头（不要放进地址）。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|----------------------------|----------|
| 1 | `curl -s localhost:8765/api/health` | JSON 里 `decision_model` 为 `true`（服务不在时为 `false`，此时后面各行按第 8、9 行的降级表现核对） | FR-122 |
| 2 | 打开术语映射页 | 对样本里的中文名列出建议：每行有建议的标识符与标签、0 到 1 之间固定小数位的概率、本次阈值；高于阈值的标「自动采用」并带「撤销」，低于阈值的标「待确认」并带「采纳」「忽略」 | FR-010 |
| 3 | 点一条「自动采用」的「撤销」 | 该行回到「待确认」；术语映射表里那条自动条目消失；快照时间线多了一个新快照 | FR-010、FR-122 |
| 4 | 给同一个中文名做人工命名，再刷新建议 | 这个名字不再出现在建议里；人工条目没有被任何自动建议覆盖 | FR-010 |
| 5 | 打开任务台，展开带判断的一步 | 判断留痕：问题、答案、概率、阈值、耗时（毫秒）、「自动生效，可撤销」或「交给人」、模式 `never` | FR-122 |
| 6 | `curl -s -X POST localhost:8765/api/decisions/probe`，请求体放一段虚构状态与一道是否题 | 返回一条判断记录：概率、置信度、耗时、`mode` 为 `never`；这次判断已留痕（能在判断记录里查到） | FR-122 |
| 7 | 在一次等待审批的运行里，于输入框输入一句追加要求 | 输入框显示这句话被识别为哪一类（追加要求、追问或修改）。被识别为修改之后的「参数修改建议与确认」由对话模型生成，属于 WP19、WP20，不在本包的预期里 | FR-112 |
| 8 | 关掉决策服务，刷新术语映射页 | 页面照常打开：不显示概率、不自动采用，候选全部进入待确认（或不出现建议——按本包选定的降级形态，演示时说明是哪一种），页面没有任何报错；`/api/health` 的 `decision_model` 变为 `false` | FR-122 |
| 9 | 服务仍关着，在输入框里追问一句 | 仍按追问处理并提示「已按追问处理，可以改」；运行不失败 | FR-112、FR-122 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP23/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论（「通过」或「需返工」）；截图或录屏放 `demos/WP23/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：生长建议与概念重复判断（WP27，它们复用本包的判断纪律）；审计判断与质量分诊（后续）；对话模型写出的回答（WP19、WP20）；统一的「AI」来源标记（WP24）；输入旁路按运行状态的完整处置表（WP20）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `grep -rn "think_mode" semantica/workbench`：默认值处处是 `never`，只有调试接口接受显式覆盖。
2. `agent/judgment.py` 里题目只来自模板，没有自由出题的函数签名；模板里没有让模型给自己把握打分的题。
3. 判断结果与判断记录里找不到风险级别与动作类；敌意用例去掉丢弃逻辑后确实会红。
4. 阈值比较是「不低于」；`applied` 为真的记录都带 `threshold_used` 与 `eval_set_version`。
5. `kernel/decision.py` 之外没有 `requests`；`pytest tests/workbench/guard -q` 通过。
6. 关掉 8090 后常规回归仍绿；`demos/WP23/README.md` 齐全，用户结论是否为「通过」。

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
