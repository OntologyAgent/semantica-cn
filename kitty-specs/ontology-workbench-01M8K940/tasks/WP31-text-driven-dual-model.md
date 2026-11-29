---
work_package_id: WP31
title: 文本驱动生成与双模型协同
dependencies:
- WP19
- WP21
- WP26
requirement_refs:
- FR-023
- FR-024
- FR-079
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T172
- T173
- T174
- T175
- T176
- T177
phase: Phase 4 - 文档驱动与衔接（M4）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/agent/dual_model.py
create_intent:
- semantica/workbench/db/migrations/031_dual_model.sql
- semantica/workbench/agent/dual_model.py
- semantica/workbench/kernel/text_generate.py
- semantica/workbench/services/text_generation.py
- semantica/workbench/routes/text_generation.py
- semantica/workbench/a2ui/cards/AuditReport.json
- workbench/e2e/text-driven.spec.ts
- tests/workbench/agent/test_dual_model.py
- tests/workbench/kernel/test_text_generate.py
- tests/workbench/services/test_text_generation_service.py
- tests/workbench/routes/test_text_generation.py
execution_mode: code_change
owned_files:
- semantica/workbench/db/migrations/031_dual_model.sql
- semantica/workbench/agent/dual_model.py
- semantica/workbench/kernel/text_generate.py
- semantica/workbench/services/text_generation.py
- semantica/workbench/routes/text_generation.py
- semantica/workbench/a2ui/cards/AuditReport.json
- workbench/src/features/generation/text/**
- workbench/src/features/generation/audit/**
- workbench/tests/generation/**
- workbench/e2e/text-driven.spec.ts
- tests/workbench/agent/test_dual_model.py
- tests/workbench/kernel/test_text_generate.py
- tests/workbench/services/test_text_generation_service.py
- tests/workbench/routes/test_text_generation.py
priority: P3
role: implementer
tags:
- M4
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP31 – 文本驱动生成与双模型协同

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

本工作包是最贴近「聊天建模」的形态：从需求文档或业务描述生成草稿（每条类与属性带来源依据）；生成者模型与审计者模型交叉复核——**确定性质量门优先**，二者一致则自动通过并留痕，核心规则上的分歧交人终裁并留痕；审计报告覆盖语法、一致性、规范性、业务接地四个维度（审计方用决策模型给概率，说明文字由对话模型撰写）。内核的文本生成路径没有默认模型且未经核实可靠，所以显式传入提供商与模型并在适配层兜底。完成即满足：

- 确定性质量门不通过时，无论两个模型是否一致，都不自动通过：结论只能是「不通过」或「需返工」，并写明是被质量门拦下的。
- 两个模型一致（且质量门通过）→ 自动通过并留痕：判断记录、审计事件与运行事件齐全。
- 核心规则上的分歧 → 进入人工终裁并留痕：终裁请求附双方证据，终裁人、时刻、结论可追溯；终裁前不产生任何自动结果。
- 草稿里每条类与属性都带来源依据，且依据能在来源文档里定位到；定位不到的条目被拒。
- 审计报告四个维度齐全，每条可逐项核对的判断带决策模型给出的概率与所用阈值；结论是 通过 / 需返工 / 不通过 三者之一；中文文档模板编号以 A–G 为准（代码、配置、界面与日志里不出现 H、I；审计者用的是 E）。
- `AuditReport` 卡片在渲染端有实现，目录一致性检查保持绿色。
- `pytest tests/workbench/agent/test_dual_model.py tests/workbench/kernel/test_text_generate.py tests/workbench/services/test_text_generation_service.py tests/workbench/routes/test_text_generation.py -q` 通过（全部用假模型）。

对应需求：FR-023、FR-024、FR-079、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`contracts/kernel-adapter.md` 的 `make_llm`（`generate_structured` 自带校验与有限次修复循环）、「规范形态」与「失败形态」；`contracts/a2ui-catalog.md` 的「卡片计划」「数字纪律」「目录契约的验证」；`contracts/sse-events.md` 的 `judgment.made`；`data-model.md` 的 Entity 24（Judgment，`purpose` 取 `audit`）与 Entity 11–12（`Run.kind` 含 `dual_model`）；`plan.md` 的 IC-13、IC-10、I-4、I-24 与风险 R-7、R-11、R-24、R-25；`spec.md` 的 US7、FR-023、FR-024、FR-079、D-06、D-17；`research.md` 的 R2（`from_text` 的签名）、R7（双模型协同：模板只有 A–G，H、I 从未定义，审计者是 E）、R9（自定义接口地址下 JSON 模式不生效）、D-T11、D-T44；仓库内 `docs_zh/best-practices/本体建模-03-提示词与双模型协同.md` 的「七个模板（A–G）」与「三步闭环」（提示词以原文为准）。

**依赖与本包的接法**：

- WP19 交付 `kernel/llm.py`（`make_llm(provider, model, …)`，返回可注入假实现的客户端）、`agent/orchestrator.py`、`agent/card_plan.py`、`routes/plans.py`（`POST /api/projects/{id}/runs`）与 `tests/workbench/agent/fakes/**`（敌意假模型、配合型假模型、固定应答的脚本化模型）；WP11 交付 `a2ui/compile.py`。
- WP26 交付现成本体审计的页面与 `services/audit.py`。本包的审计报告是双模型协同的产物，是另一张卡片 `AuditReport`——两者不要混为一谈。
- 间接依赖：WP23 的 `kernel/decision.py` 与 `agent/judgment.py`（审计判断的概率与留痕）；WP07 的 `kernel/quality.py`（确定性质量门 `run_quality`）；WP05 的目录加载与一致性检查；WP08 的来源登记与探测（文档作为「文本」类来源）；WP15、WP16 的暂停与人工决定机制。

硬性约束：

- **开闭原则（C-001）**：只新增文件；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包不需要动它们；提供商依赖按需加装到已有的可选组，如 `llm-deepseek`，不进核心依赖）。路径白名单（计划 I-7）：`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`。
- 对 `semantica.*` 内部模块的导入只能出现在 `semantica/workbench/kernel/` 之下（AST 导入门）——所以文本生成的内核调用放在 `kernel/text_generate.py`。
- 仓库工程规范：惰性导入；测试按模块运行、不全量 `pytest`；提交信息用 Conventional Commits；环境用 `uv`。
- **测试纪律**：大模型与决策模型的调用在测试里全部模拟，并含「敌意假模型」；真实模型只用于演示。
- **模型分工（D-17）**：写东西用对话模型，做判断用本地决策模型；决策模型默认关闭长思考、状态不超过 300 个 token、不问元问题；权重不随包分发（C-009）。
- **数字纪律（I-4）**：说明文字里的数字只能以占位符出现，由服务端按结构化结果填充；协议消息只由服务端构建，模型不书写数据。
- 所有夹具、截图与文档不使用真实企业名、真实单号（C-004）；演示用的业务描述文档一律虚构。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；表格数字右对齐、等宽；概率显示固定小数位；「假模型」的标注要可见但不做成横幅；终裁请求出现时焦点落在标题；文案两种语言同时加。

**本包不做**：决策模型客户端与判断纪律（WP23）；确定性质量门的断言（WP07）；现成本体审计（WP26）；运行引擎的暂停机制（WP09、WP16）——本包只选用既有机制；发布（WP15，自动通过的结果只是草稿快照）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP19 与 WP26，待二者合并回 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP31 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T172 – `kernel/text_generate.py`：文本 → 带来源依据的草稿

- **Purpose**: 让「从一段业务描述生成草稿」这条路在工作台里可靠：显式指定模型、输出经过校验、每条内容都能回到原文。
- **Steps**:
  1. 先做一次可重放的探针（入库为回归测试）：对内核的文本生成路径 `OntologyEngine.from_text(text, provider, model, …)` 显式传入提供商与模型，记录它在假客户端下的输出形态。`research.md` 的未解决问题 Q-07 要求把这类探针入库。
  2. `generate_from_text(resolved: ResolvedSource, llm: LlmClient, options: TextGenerateOptions) -> KernelResult`：提供商与模型由调用方**显式传入**，不得留空走内核默认（R9：Explorer 的文本路径最终以 `model=None` 调用）；结构化输出经 `generate_structured` 的校验与有限次修复循环，不依赖提供商的 JSON 模式（D-T11）。
  3. 生成提示词用中文文档的模板 D（本体生成器）；要求输出里每条类与属性都带 `evidence`（指向来源文本的定位：段落序号或字符区间）。适配层逐条核对定位是否落在来源文本内且非空；定位不到的条目被拒并计数，全部被拒则本次生成失败并说明原因。
  4. 探针若表明内核的 `from_text` 在自定义接口地址下不可靠或输出形态不合用，就由适配层直接用 `kernel/llm.py` 走模板 D 生成草稿——两条路都必须过同一套后处理：`canonicalize` → `run_quality` → 快照。走哪条路写进活动日志。
  5. 来源依据的存放：作为快照的旁路信息保存（与 `source_names`、`entity_count` 一样不参与内容哈希）；具体形态由实现者定并写进活动日志，判定标准见 Notes。
  6. 内核调用经 `_gate.py` 串行化；数据驱动路径「不构造大模型客户端」的保证不受影响（只有本路径用模型）。
  7. `tests/workbench/kernel/test_text_generate.py`：全部用假模型——配合型（返回带定位的合法结构）与敌意型（返回不带定位、定位越界、说明里塞数字、含原始 HTML）；不调用真实服务。
- **Files**: `semantica/workbench/kernel/text_generate.py`、`tests/workbench/kernel/test_text_generate.py`。
- **Parallel?**: 是——与 T173 并行；T174 依赖本子任务。
- **Notes**: 来源依据的判定标准：(1) 随快照持久化，重启后仍能按类与属性查到；(2) 不进 `content_hash`（`data-model.md` 的值对象一节把溯源字段列为不参与哈希）；(3) 每条类与属性至少一条依据，定位落在来源文本内。`data-model.md` 没有为文本生成的草稿定义依据字段——这是文档缺口，见 Risks。
- **验证**: `pytest tests/workbench/kernel/test_text_generate.py -q`；把「定位必须落在来源内」的核对去掉后，「越界定位被拒」用例必须变红。

### Subtask T173 – `agent/dual_model.py`：交叉复核、辩论与一致性判定

- **Purpose**: 把「两个模型互相挑错、确定性质量门说了算、谈不拢交给人」写成一段可测试的协议，而不是一句口号。
- **Steps**:
  1. 模板常量：A–G 七个字母到中文文档原文的映射（逐字取自文档，不凭记忆转述）；审计者用 E（独立审计器）；代码、配置、界面、日志里不出现 H、I；文档里把审计者误写成 F 的那一处不跟随。
  2. 流程按文档的「三步闭环」：① 交叉互审——生成者按 D 产出草稿；审计者按 E 独立审计（输入含草稿与原始描述），输出问题清单 `{id, dimension: syntax|consistency|normalization|business_grounding, severity: error|warning|info, location, description, suggestion, evidence}` 与 `verdict`。② 逻辑博弈——生成者对每条问题二选一：修正，或举证辩护；产出修订版与《辩护与修订说明》，逐条记录。轮数有上限（默认值由实现者定并写成常量，建议不超过两轮），到上限仍有分歧即停。③ 共识与仲裁。
  3. **确定性质量门优先**：每一轮都先对当前草稿跑 `kernel/quality.py` 的 `run_quality`；质量门不通过时最终结论只能是「不通过」或「需返工」，即使两个模型都说通过——报告里写明「被确定性质量门拦下」及未通过的断言。
  4. 一致性判定：核心规则上的每条问题最终状态为「已修正」「双方接受辩护」「仍有分歧」之一；没有「仍有分歧」且质量门通过 → `agreed`，自动通过；否则 `disputed`，列出分歧点与双方证据。
  5. 核心规则清单：落成常量表并在报告里逐条可见；最低要求是确定性质量门的全部「错误」级断言都属于核心规则，其余哪些条目算核心以中文文档原文为准（由实现者读原文后确定并写入活动日志）。
  6. 审计方对可逐条核对的判断调用决策模型：对每条审计问题问一道是否题（这条问题是否成立），经 WP23 的 `agent/judgment.py`，`purpose: audit`，`think_mode: never`，状态只放该条问题与相关片段（不超过 300 个 token）；取返回的概率写进报告并留判断记录（发 `judgment.made`）；审计用途的阈值取得更保守（R-25），数值由 WP23 的评测集校准，本包只读取并把所用阈值随判断留痕；决策服务不可用时该条概率为空并标「未经模型核对」，不因此判为通过。
  7. 审计者只产问题清单，不修改本体；说明文字里的数字只能以占位符 `{{…}}` 出现，由服务端按结构化结果填充。
  8. `tests/workbench/agent/test_dual_model.py`：一致且质量门通过 → 自动通过并留痕；质量门不通过且两模型一致 → 不自动通过；分歧 → `disputed` 且带双方证据；敌意审计者（在说明文字里塞数字、请求审批动作、输出原始 HTML）的输出被拒并回退为固定说明；模板编号断言（不出现 H、I；审计者是 E）。
- **Files**: `semantica/workbench/agent/dual_model.py`、`tests/workbench/agent/test_dual_model.py`。
- **Parallel?**: 是——与 T172 并行；T174 依赖本子任务。
- **Notes**: 生成者与审计者可以是同一个模型，但页面要提示「宜来自不同模型家族」（`research.md` R7），报告里记录两个模型名。辩论轮数上限之外不再调用模型——费用与时长都要有界。
- **验证**: `pytest tests/workbench/agent/test_dual_model.py -q`；把第 3 步改成「两模型一致即通过、不看质量门」后，「质量门不通过时无论是否一致都不自动通过」用例必须变红。

### Subtask T174 – 编排为一次运行、人工终裁与路由

- **Purpose**: 让双模型流程成为一次可追溯的运行，分歧时确实停下来等人，终裁有据可查。
- **Steps**:
  1. `semantica/workbench/services/text_generation.py`：把流程编排为一次 `kind: "dual_model"` 的运行（`RunKind` 已含），步骤为：读取文档并探测 → 生成草稿 → 确定性质量门 → 独立审计（四维度）→ 交叉复核与辩论（有上限）→ 一致则自动通过 / 分歧则等待终裁。每一步声明 `reentrant` 与 `safe_point`；发起经 `POST /api/projects/{id}/runs`，或由 `routes/text_generation.py` 提供薄封装 `POST /api/projects/{id}/text-generation`（请求 `{source_id, generator?, auditor?}` → `202`，形态同 `RunAccepted`）。
  2. 模型配置：生成者与审计者各自一组 `{provider, model}`；密钥只从环境变量读，不落库、不写日志、不进审计正文。
  3. 自动通过的结果是一个新的草稿快照（L1 可逆写：更新当前草稿指针，可撤销）——**不是发布**；留痕：判断记录、审计事件、运行事件与审计报告工件。
  4. 分歧（机制已定，见 `data-model.md` Entity 30 与 `plan.md` IC-13）：确定性质量门不通过时不进入交叉复核；两模型在**核心规则**（`kernel/quality.py` 里严重级别为错误的断言）上不一致即构成分歧——运行在「应用生成结果」这一步之前照常暂停（WP16 的 `StepGate`），出一张 `kind = action`、动作类为 `adjudicate` 的提案（默认风险策略：L2、所需角色评审者、不可委托，见 WP03），双方证据写进提案的 `what`、`impact`、`basis`（`basis.dispute` 逐条列出分歧点、双方结论与概率、证据引用）；运行进入 `waiting_approval`，出现在「需要你」里。不新增运行状态值。
  5. 终裁：人在审批卡（WP21）上三选一——接受生成者 / 接受审计者 / 都不接受；提交走 WP15 的 `POST /api/proposals/{id}/approve`，选择写在决定记录的 `params.choice`（`accept_generator` | `accept_auditor` | `reject_both`），`note` 写理由；同一事务里写一条只增不改的终裁记录（Entity 30：分歧条目、结论、理由、终裁人、时刻）与审计事件。执行凭 WP15 的一次性执行授权，由唯一的执行函数调用本包注册的被批准动作 `adjudicate`（`register_action`）——按结论把结果落为草稿快照（接受生成者）或回到「需返工」（其余两种）；终裁前不产生任何自动结果；终裁人不能是发起者。不新增审批类端点。查询 `GET /api/adjudications/{id}` 返回终裁记录；`GET /api/runs/{id}/dual-model` 返回报告、各轮记录、生成者回应与终裁状态。
  6. 存储：报告与各轮记录作为工件保存；终裁记录表已由 WP02 的 `001_init.sql` 按 Entity 30 建好，本包默认不新增迁移——实现中若发现确有缺列，新增 `semantica/workbench/db/migrations/031_dual_model.sql`（本包归属清单里已有）并在活动日志记录理由。
  7. 测试 `tests/workbench/services/test_text_generation_service.py`、`tests/workbench/routes/test_text_generation.py`（全部用假模型与固定概率的假决策服务）：质量门不通过时不进入交叉复核；终裁前没有任何草稿落盘；三种结论各自的落点；`params.choice` 不在枚举内被拒；终裁只能做一次；发起者不能终裁；默认策略里没有 `adjudicate` 动作类时运行停下并明确报错，而不是跳过终裁。
- **Files**: `semantica/workbench/services/text_generation.py`、`semantica/workbench/routes/text_generation.py`、`semantica/workbench/db/migrations/031_dual_model.sql`（仅在确有缺列时）、`tests/workbench/services/test_text_generation_service.py`、`tests/workbench/routes/test_text_generation.py`。允许清单外的小改动：WP21 的审批卡为 `adjudicate` 动作显示三选一（`workbench/src/features/console/approval/**`，一个分支加文案；本包已声明依赖 WP21），理由：终裁入口就是审批卡，不另造审批界面。
- **Parallel?**: 否——依赖 T172 与 T173。
- **Notes**: 分歧的暂停与终裁都走既有机制：暂停靠 WP16 的 `StepGate`（前提是策略文件把这一步定为需批准——`adjudicate` 是内置动作类，WP03 的默认策略里有它；策略由人编辑，本包不改）；终裁靠 WP15 的批准接口与执行函数；终裁人不能是发起者、须持评审者角色。五条约束照旧成立：(1) 不新增 `RunStatus` 取值；(2) 终裁前不产生任何自动结果；(3) 终裁请求与双方证据、终裁人、时刻、结论持久化并可经审计检索；(4) 出现在「需要你」里并经项目流事件通知；(5) 终裁只能做一次。
- **验证**: `pytest tests/workbench/services/test_text_generation_service.py tests/workbench/routes/test_text_generation.py -q`；把「分歧时停下」改成直接采纳生成者后，「分歧进入人工终裁」用例必须变红。

### Subtask T175 – `AuditReport` 产物卡片

- **Purpose**: 让审计报告以产物卡片出现在轨迹里，由服务端写入数据；并且它的实现缺失会被目录一致性检查抓住。
- **Steps**:
  1. `semantica/workbench/a2ui/cards/AuditReport.json`：这是八张卡片之外、经「扩展目录」新增的产物卡片（FR-079：新增场景通过扩展目录增加组件，不必改协议）。绑定数据路径（节选）：`/audit/{reportId}/{verdict, qualityGate{passed, failedChecks[]}, dimensions[{code, label, items[{id, severity, probability, thresholdUsed, note, status}]}], rounds, agreement, arbitration{status, decidedBy?, decision?}, models{generator, auditor, fake}}`；标签与提示两种语言；协议写法照已有卡片定义。
  2. 渲染端实现 `workbench/src/features/generation/audit/AuditReportCard.tsx`：顶部结论（通过 / 需返工 / 不通过）、四个维度各一组（每条问题：位置、严重级别、说明、概率或「未经模型核对」、状态）、质量门一节（被拦下时写明）、模型信息（「假模型」标注可见但不做成横幅）。数字带 `data-source`。
  3. 把 `AuditReport` 写进 WP05 的注册表清单 `workbench/src/features/a2ui/registry.json`，组件经 `withComponentAnnotation` 包装（做法同 WP11 的七张卡片）；并加金标样本 `tests/workbench/a2ui/golden/cards/`（允许清单外的小改动，见 Files）。
  4. 协议消息只由服务端构建（`a2ui/builder.py`、`a2ui/compile.py`）；模型只给问题清单与说明文字，不书写协议消息与数据。
  5. 检查：`pytest tests/workbench/a2ui -q` 保持绿色且样本渲染了 `AuditReport`；把注册行去掉后必须变红。
- **Files**: `semantica/workbench/a2ui/cards/AuditReport.json`、`workbench/src/features/generation/audit/**`（卡片组件与其测试在 `workbench/tests/generation/**`）。允许清单外的小改动：`workbench/src/features/a2ui/registry.json`（注册表清单新增一项）、`tests/workbench/a2ui/golden/cards/**`（新增一份金标样本），理由：这两处是新增卡片的唯一挂载点与样本目录，由 WP05、WP11 拥有。
- **Parallel?**: 是——与 T174 并行（先按本文件写的数据路径搭卡片，用注入的假数据）；依赖 T173 的报告结构定稿。
- **Notes**: 目录声明了而渲染端没有实现的组件，渲染库只会登记 `unknown-type` 节点、不写控制台（R-14）——所以「加卡片」必须三件套齐全：定义、注册、样本。
- **验证**: `pytest tests/workbench/a2ui -q`；把 `AuditReportCard` 的注册去掉后 `tests/workbench/a2ui/test_catalog_consistency.py` 必须变红。

### Subtask T176 – 前端：文本驱动生成页、审计报告与终裁

- **Purpose**: 让业务专家能从一份文档走到「草稿 + 审计报告 + 我的裁决」，全程看得见依据。
- **Steps**:
  1. `workbench/src/features/generation/text/TextGenerationPage.tsx`，路由 `/projects/{id}/generation/text`：选择已登记的文本类来源（需求文档或业务描述，只传标识符）、生成者与审计者的提供商与模型（或勾选「假模型（演示用）」）→ 发起运行 → 在任务台或右侧侧板看轨迹。
  2. `workbench/src/features/generation/audit/DualModelReview.tsx`：运行结束后显示 `AuditReport` 卡片（T175）、每一轮的《辩护与修订说明》（修正了什么、辩护了什么）、交叉复核结论。
  3. 终裁界面：复用 WP21 的审批卡（本包已声明依赖 WP21）——为 `adjudicate` 动作显示三选一：逐条分歧点并列显示审计者的意见与证据、生成者的回应与证据；动作是「采纳审计者」「采纳生成者」「都不接受」，按钮旁用文字说明后果；可填备注。提交后显示「已由〈身份〉于〈时刻〉终裁」。终裁请求出现时焦点落在标题，不在主按钮上。
  4. 草稿里的类与属性能点开看到来源依据（定位到文档的段落）。
  5. 页面路由在 WP04 的 `router.tsx` 登记；文案两种语言同时加；组件测试放 `workbench/tests/generation/`。
- **Files**: `workbench/src/features/generation/text/**`、`workbench/src/features/generation/audit/**`、`workbench/tests/generation/**`。允许清单外的小改动：`workbench/src/router.tsx` 与 `workbench/src/i18n/{en,zh}.json`，理由：页面路由与文案键只能在这两处登记。
- **Parallel?**: 与 T175 并行；依赖 T174 的接口形态。
- **Notes**: 页面上不出现由模型生成的数字：计数来自报告的结构化数据；概率来自判断记录。真实模型的输出不可预先断言，界面只如实呈现。
- **验证**: `cd workbench && npm run test:shell`；把终裁界面改成提交后只在本地改状态、不调用接口后，「提交后显示终裁人与时刻」用例必须变红。

### Subtask T177 – 模型接入开关、假模型模式、虚构样例与端到端用例

- **Purpose**: 让这条依赖模型的路径在没有密钥的机器上也能跑通、能测试、能如实演示。
- **Steps**:
  1. 可注入的客户端工厂：`services/text_generation.py` 通过工厂取得生成者与审计者两个客户端；真实客户端来自 `kernel/llm.py` 的 `make_llm`（提供商、模型、密钥来自 `settings.py` 的模型配置，环境变量前缀 `SEMANTICA_WORKBENCH_`）；假客户端来自 `tests/workbench/agent/fakes/**` 的固定应答脚本化模型。
  2. 假模型模式：运行时可选择「假模型（演示用）」——不配置任何密钥即可走完全流程；界面、轨迹与审计报告上**始终标注「假模型」**。开关的设置项名由实现者定（沿用前缀 `SEMANTICA_WORKBENCH_`）；若必须改 `settings.py`，按「允许清单外的小改动」记录。
  3. 虚构样例：一份几百字的业务描述文档（三到五个对象类型、它们之间的关系与属性；不用真实企业名与单号），放 `tests/workbench/fixtures/`；配套的假模型固定应答里内置两组脚本——「两模型一致」与「审计者在一条核心规则上坚持、生成者辩护」的分歧。
  4. `workbench/e2e/text-driven.spec.ts`（假模型，只针对构建产物 + 真实应用 + 临时工作区）：发起 → 轨迹与四维度报告 → 交叉复核结论 → 制造一次分歧 → 人工终裁 → 留痕可见 → 页面标注「假模型」。
  5. 把演示用的启动命令、环境变量名、文档路径写进 `kitty-specs/ontology-workbench-01M8K940/demos/WP31/README.md` 的准备小节。
- **Files**: `workbench/e2e/text-driven.spec.ts`；工厂与开关的代码在 T174、T176 的归属文件内完成。允许清单外的小改动：`tests/workbench/fixtures/**`（新增虚构业务描述文档），理由：虚构样例与 WP08 的样本数据集放在同一处，测试、演示与回放共用。
- **Parallel?**: 与 T176 并行；依赖 T174 的工厂与开关。
- **Notes**: 测试里永远不用真实模型。真实模型下若当场没有产生分歧，演示时如实说明并改用假模型演示「分歧与终裁」那一行。
- **验证**: 在没有配置任何模型密钥的环境里 `cd workbench && npx playwright test e2e/text-driven.spec.ts` 必须通过；把「假模型」标注去掉后，用例里「页面标注假模型」的断言必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/agent/test_dual_model.py tests/workbench/kernel/test_text_generate.py -q
pytest tests/workbench/services/test_text_generation_service.py tests/workbench/routes/test_text_generation.py -q
pytest tests/workbench/a2ui -q                                   # AuditReport 有实现且被渲染过
pytest tests/workbench/agent/test_hostile_model.py -q             # WP19 的敌意假模型，本包沿用同一套假模型
cd workbench && npm ci && npm run build && npm run test:shell
cd workbench && npx playwright test e2e/text-driven.spec.ts       # 假模型，不需要任何密钥
```

夹具与数据：`tests/workbench/fixtures/` 里的虚构业务描述文档；`tests/workbench/agent/fakes/**` 里的配合型、敌意型与固定应答的假模型；决策模型用 WP23 `tests/workbench/agent/conftest.py` 里固定概率的假服务。真实对话模型与真实的 8090 决策服务不进任何常规测试。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行：不用开发服务器、不用伪造接口；用例走假模型模式。若 `package.json` 已有的测试脚本 glob 不覆盖新目录，按「允许清单外的小改动」加一个脚本并在活动日志记录。

既有测试不受影响：`pytest tests/workbench/guard -q`（含分层导入门：对 `semantica.*` 的导入只在 `kernel/` 之下）与 `pytest tests/test_python_support_policy.py -q` 仍然通过。

## Risks & Mitigations

- **内核的文本生成路径没有默认模型且未经核实可靠** → 显式传入提供商与模型；探针入库；适配层用 `kernel/llm.py` 兜底；两条路过同一套校验。
- **结构化输出不稳定（R-7）** → 校验与有限次修复循环、重试上限；失败回退为固定说明并明确标注；敌意假模型的每一条输出都必须被拒。
- **两模型一致被当成通过，绕过质量门** → 质量门先于并高于两个模型；用「质量门不通过且两模型一致仍不通过」的用例钉住。
- **决策模型时延与许可（R-24、R-25）** → `think_mode: never`、状态不超过 300 个 token、审计阈值更保守、不分发权重；服务不可用时标「未经模型核对」而不是通过。
- **分歧时的暂停机制与「核心规则」清单文档未定；`data-model.md` 没有来源依据与终裁记录的实体** → 按 T172、T174 的判定标准实现并写进活动日志；新增迁移文件；评审时确认没有新增 `RunStatus` 取值。
- **模板编号不一致（R-11）与真实模型输出不可断言** → 以 A–G 为准、常量逐字取自文档；测试全用假模型，演示的预期结果写「看到什么」而不是「必须是哪个结论」。

## Definition of Done

- [ ] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 卡片「独立测试」列出的四组 `pytest` 路径（全部用假模型）、`pytest tests/workbench/a2ui -q`、`npm run test:shell` 与 `npx playwright test e2e/text-driven.spec.ts` 全绿；`pytest tests/workbench/guard -q` 仍然通过。
- [ ] 确定性质量门不通过时无论两模型是否一致都不自动通过；一致则自动通过并留痕；分歧进入人工终裁且留痕。
- [ ] 每条类与属性带可定位的来源依据；审计报告四维度齐全并带概率或「未经模型核对」；模板编号只有 A–G，审计者为 E。
- [ ] `AuditReport` 卡片在渲染端有实现且被样本渲染；提交信息符合 Conventional Commits；没有真实企业名、真实单号；没有渐变、模糊、表情符号图标。
- [ ] 已按演示清单向用户演示（写明用的是真实模型还是假模型）并留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP31/README.md`（含用户结论「通过 / 需返工」）；没有这份留档不得标记完成。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M4 第 1 步与 `spec.md` US7 的两个验收场景为底。

**演示前准备**：

- 构建与启动同上；`--workspace` 指向一个空的临时目录，演示结束后整目录删除。
- 身份：首次启动时终端打印的**建模者**密钥；终裁时若实现要求换密钥，再用评审者或发布者密钥。
- **需要对话模型**。两种做法二选一，并在留档里写明用的是哪一种：(a) 真实对话模型——按 WP31 留档写明的环境变量提供提供商、模型名与密钥；(b) **如实的假模型**——不配置任何密钥，页面上勾选「假模型（演示用）」，运行时用固定应答的脚本化模型，界面、轨迹与报告上都有「假模型」标注。没有密钥时用 (b)，并当场说明这是假模型。
- 数据：`tests/workbench/fixtures/` 里的虚构业务描述文档（复制到 `<工作区根>/sources/` 后登记为文本来源）。
- 审计判断的概率**需要本地决策服务**（8090）；不在时报告里相应字段标「未经模型核对」，演示时如实说明。
- 分歧那一行用假模型脚本内置的分歧应答来制造；真实模型下若当场没有产生分歧，如实说明并切到假模型演示这一行。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|---------|
| 1 | 打开文本驱动生成页，选虚构的业务描述文档；模型处勾选「假模型（演示用）」（或填入真实的提供商与模型），点发起 | 任务台出现一次 `dual_model` 运行，轨迹逐行：读取文档、生成草稿、确定性质量门、独立审计、交叉复核；用假模型时页面顶部可见「假模型」标注，用真实模型时不出现 | FR-023 |
| 2 | 展开「生成草稿」那一步，点开一个类 | 能看到它的来源依据，并定位到文档里的某一段；每个类与属性都有依据 | FR-023 |
| 3 | 等运行结束，看审计报告卡片 | 结论是 通过 / 需返工 / 不通过 三者之一；语法、一致性、规范性、业务接地四个维度各有条目；每条带概率（决策服务在运行）或「未经模型核对」（服务不在） | FR-024 |
| 4 | 看「一致」情形的交叉复核结论 | 显示「自动通过」，快照时间线多出一个新快照（只是草稿，没有发布）；步骤展开里可见判断记录（概率、阈值、耗时、是否生效） | FR-024、FR-122 |
| 5 | 用内置的分歧脚本再发起一次（审计者在一条核心规则上坚持，生成者辩护） | 轨迹在「交叉复核」后停下，运行出现在「需要你」；在此之前快照时间线没有新增 | FR-024 |
| 6 | 打开终裁请求 | 逐条分歧点并列显示审计者的意见与证据、生成者的回应与证据；焦点落在标题；两个动作「采纳审计者」「采纳生成者」旁有后果说明（走提案机制时即审批卡的「批准并继续」与「拒绝」，卡上并列双方证据） | FR-024 |
| 7 | 选「采纳审计者」并提交 | 显示「已由〈身份〉于〈时刻〉终裁」；草稿回到「需返工」；在治理页的审计检索里能按这次运行查到终裁记录（当前密钥若无权访问审计检索，改用 `curl` 调 `GET /api/audit-events` 展示同一条记录） | FR-024、FR-064 |
| 8 | 现场核对模板编号 | `grep -rn "模板 H" semantica/workbench workbench/src` 与 `grep -rn "模板 I" …` 都无结果；报告或轨迹的模板信息里审计者标的是 E；`pytest tests/workbench/agent/test_dual_model.py -q` 的编号断言通过 | R-11、FR-024 |
| 9 | 现场核对目录契约 | `pytest tests/workbench/a2ui -q` 通过；审计报告卡片没有空白、浏览器控制台没有 `UNKNOWN_COMPONENT_TYPE` | FR-079 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP31/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」，并写明本次用的是真实模型还是假模型、决策服务是否在运行；截图或录屏放 `demos/WP31/`。**没有这份留档，工作包不得标记完成。**

**本包不演示的内容**：现成本体审计与它的审计报告（WP26）；决策模型的阈值校准与 `/api/decisions/probe`（WP23）；发布（WP15，自动通过的结果只是草稿）；Explorer 深链与 MCP 出口（WP32）；真实模型的输出质量评测（规格把文本驱动放在数据驱动与现成本体两条路之后，本 mission 不承诺其质量）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 质量门是否真的先于并高于两个模型：评审者自己构造「两模型一致但质量门不通过」，确认不自动通过。
2. 终裁前有没有任何草稿落盘；终裁记录是否能在审计检索里查到；有没有新增 `RunStatus` 取值。
3. 模板常量是否逐字取自中文文档；代码里搜 `H`、`I` 两个模板编号确认没有；审计者是否是 E。
4. 送给决策模型的状态是否只含该条问题与相关片段（数 token）；有没有问元问题。
5. `AuditReport` 三件套（定义、注册、样本）是否齐全：注释掉注册行，确认目录一致性检查变红。
6. 测试里有没有任何对真实模型或真实决策服务的调用；假模型模式下界面是否始终标注「假模型」。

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
