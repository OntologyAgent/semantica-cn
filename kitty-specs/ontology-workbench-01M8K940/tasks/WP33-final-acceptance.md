---
work_package_id: WP33
title: 整体验收、里程碑退出的核对与回放评测固化
dependencies:
- WP27
- WP28
- WP29
- WP30
- WP31
- WP32
requirement_refs:
- FR-117
- FR-124
- FR-093
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T182
- T183
- T184
- T185
- T186
phase: Phase 4 - 文档驱动与衔接（M4）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: tests/workbench/acceptance/
create_intent:
- workbench/e2e/acceptance.spec.ts
execution_mode: code_change
owned_files:
- tests/workbench/acceptance/**
- workbench/e2e/acceptance.spec.ts
- workbench/tests/acceptance/**
priority: P3
role: implementer
tags:
- M4
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP33 – 整体验收、里程碑退出的核对与回放评测固化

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

本工作包是整个 mission 的收口：按 `quickstart.md` 逐里程碑走一遍全部验收场景并固化——M0–M4 的退出标准、成功标准的逐条核对（SC-001…SC-014；卡片写作「十三条」，以 `spec.md` 现行的十四条为准，多出的是 SC-014 演示留档）、回放评测集固化（六类夹具 + 评测断言）、上游既有测试前后一致、分发链路（源码包 → wheel → 解包）复验；产出验收记录。验收记录**只写事实**：通过、未通过、受阻。完成即满足：

- `quickstart.md` 里 M0–M4 的每条「预期」都有对应的自动化用例或人工走查记录，而且这种对应关系由一条会失败的检查保证（有「预期」没有对应记录即变红）。
- SC-001…SC-014 逐条有结论与证据；结论只有三种取值：通过、未通过、受阻；受阻要写明受阻在哪个决策或哪个条件上（如 NFR-007 后半句受「不接入上游 CI 与发布构建」的已登记决策所限）。
- `cd workbench && npx playwright test e2e/acceptance.spec.ts` 通过（端到端全流程，只针对构建产物 + 真实应用 + 临时工作区）。
- 回放评测集固化：六类运行各有一份由真实运行录制的夹具，夹具的事件结构哈希与当前一致，每一类的界面断言（含徽标与运行条）作为回归测试固定下来。
- 演示留档目录 `demos/` 的齐全性核对成立：19 个有界面的工作包各有一份留档（清单、证据、用户结论）。
- 上游既有测试结果前后一致；分发链路复验通过；验收记录在 `kitty-specs/ontology-workbench-01M8K940/acceptance/` 下。

对应需求：FR-117、FR-124、FR-093。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`quickstart.md` 全文（M0–M4 的每条「预期」与「陷阱速查」）；`spec.md` 的「里程碑与退出标准」、NFR-001 至 NFR-012、C-001 至 C-010、「Success Criteria」、D-10；`plan.md` 的 IC-15、IC-21、Test Strategy（整张对照表：每类保证对应哪个会失败的检查）、Rollout 与风险 R-3、R-4、R-10、R-13、R-23；`contracts/sse-events.md`（回放夹具的组成与事件结构）、`contracts/a2ui-catalog.md` 的「目录契约的验证」。

**依赖与本包的接法**：WP27、WP28、WP29、WP30、WP31、WP32 全部合并后才开始（M3、M4 的功能齐备）。本包**不新增任何功能代码**：归属文件只有验收测试、端到端用例、验收记录与自己的演示留档。

硬性约束：

- **开闭原则（C-001）**：只新增文件，不改任何产品代码与其他工作包的测试；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包不动它们）。路径白名单（计划 I-7）：`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`。
- **发现缺陷不在本包修**：记入验收记录（未通过 + 复现步骤 + 归属工作包），交调度者安排返工；返工合并后重跑本包的检查。
- **诚实（C-003）**：结论只有通过、未通过、受阻三种；没测的写「未测」并归入受阻，不写成通过；「受阻」要写明受阻的决策或条件与解除条件。
- 仓库工程规范：测试按模块运行、不全量 `pytest`（仓库已知有跨测试状态污染；本包的一致性脚本按命令分组运行）；提交信息用 Conventional Commits；环境用 `uv`。
- **端到端只针对「构建产物 + 真实应用 + 临时工作区」**在真实浏览器中运行，含深链刷新；不用开发服务器、伪造接口或静态截图。
- 所有夹具、截图与文档不使用真实企业名、真实单号（C-004，R-10）；评审清单固定一项。
- **界面演示是人工门（C-010、FR-124、SC-014）**：截图审查与向用户演示都不能被自动化测试代替。

**本包不做**：新功能与缺陷修复（归属各自的工作包）；决策模型阈值的评测集校准（WP23；真实服务的校准单独运行，不进常规回归）；持续集成接入与发布的 wheel 构建（已登记为不做，NFR-007 后半句因此受阻）；暗色主题等开放问题（Q-02）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP27、WP28、WP29、WP30、WP31、WP32，待它们全部合并回 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP33 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T182 – 验收记录骨架与成功标准逐条核对

- **Purpose**: 让「完成」可以被别人复核：每一条成功标准都有三态结论和能重跑或重走的证据，而不是一句「已满足」。
- **Steps**:
  1. `kitty-specs/ontology-workbench-01M8K940/acceptance/README.md`：验收记录的入口——验收日期、验收所用的提交号、环境（Python、Node、操作系统、是否安装 SHACL 引擎、决策服务与对话模型是否可用）、命令清单。
  2. `acceptance/success-criteria.md`：一张表，SC-001…SC-014 每条一行：`编号 | 原文 | 结论（通过 / 未通过 / 受阻）| 证据（自动化用例的路径与命令、输出摘要，或人工走查的截图文件名）| 日期 | 备注`。写之前逐条重跑或重走一遍，不抄前人的结论。
  3. 证据来源（以实际用例名为准）：SC-002 与 SC-011 看 `tests/workbench/kernel/test_canonical.py`、`test_export_roundtrip.py`；SC-003 看 `tests/workbench/test_restart.py` 与 `run_engine/test_restart_waiting.py`；SC-004 看 `tests/workbench/agent/test_hostile_model.py` 与端到端轨迹用例；SC-005 看 `tests/workbench/guard`；SC-010 看 `tests/workbench/a2ui` 与 `npm run test:a2ui`；SC-012 看 `tests/workbench/test_replays.py` 与 `npm run test:console`；SC-013 看 `tests/workbench/run_engine/test_state_matrix.py`；SC-014 看 T186 的留档核对。SC-001（10 分钟内完成、无需代码或模型）、SC-006（无模型走通 P1 三条旅程）、SC-007（九态与八态的可直达状态、三档宽度截图审查）需要人工走查，记录放 `acceptance/walkthroughs/`。
  4. 同一文件里再放一张 NFR-001…NFR-012 的表（同样三态结论）。明确预判为受阻的条目如实写：NFR-007 后半句（随发布的 wheel 分发）受阻于「不接入上游 CI 与发布构建」的已登记决策，前半句按本地构建验收；NFR-012（决策模型时延）与需要真实决策服务或真实对话模型的场景，验收时服务不在就写「受阻：本机 8090 服务未运行」，不写成通过。
  5. `acceptance/milestones.md`：M0–M4 的退出标准逐条，同样三态结论与证据。
  6. 模板里不预填「通过」；空着的行在记录定稿时视为未完成。
- **Files**: `kitty-specs/ontology-workbench-01M8K940/acceptance/README.md`、`acceptance/success-criteria.md`、`acceptance/milestones.md`、`acceptance/walkthroughs/**`。
- **Parallel?**: 是——骨架先建，表里的结论随 T183–T186 的产出回填。
- **Notes**: 规格 `Status` 列里 NFR 全部是 Open——验收记录是它们第一次拿到结论的地方；拿不到证据的就是受阻或未测，不要为了好看填「通过」。
- **验证**: `pytest tests/workbench/acceptance/test_acceptance_record.py -q`（见 T183）；把 `success-criteria.md` 里 SC-009 那一行的结论删掉后，「每条成功标准都有三态结论之一」用例必须变红。

### Subtask T183 – 里程碑退出的核对用例：quickstart 的每条「预期」都有归属

- **Purpose**: 用一条会失败的检查保证「验证脚本里的每条预期都有人认领」，而不是靠人记得。
- **Steps**:
  1. `tests/workbench/acceptance/quickstart_map.yaml`：给 `quickstart.md` M0–M4 的每一条「预期」编号（如 `M1-4`、`M3-2`、`M3-5b`、`M2-9`），逐条登记它对应的证据——自动化用例的节点标识（`路径::用例名`），或人工走查记录的文件名（`acceptance/walkthroughs/<编号>.md`，附截图文件名）。
  2. `tests/workbench/acceptance/test_acceptance_record.py`：用纯函数解析 `quickstart.md`，抽出全部「预期」条目，与映射表逐条比对——缺一条即失败并打印缺的是哪一条；每条登记的用例节点必须真实存在（用 pytest 的收集结果核对）；登记为人工走查的，记录文件必须存在且含日期与结论。解析函数的判定标准：M0–M4 每一条带「预期」的段落与列表项都被抽到，条数与人工数出来的相同。
  3. `quickstart.md` 的 M3 没有覆盖 WP27（版本、差异、生长、重复）与 WP29（治理、交付）的步骤：以 `spec.md` US6、US8 的验收场景为准补走查，并在映射表里标明来源是规格而不是 quickstart。
  4. 同一个测试文件里核对成功标准表：SC-001…SC-014 每行都有三种结论之一，且「通过」与「未通过」必须填证据；「受阻」必须写明受阻的决策或条件。
  5. 人工走查记录统一放 `acceptance/walkthroughs/`，每份含：操作、预期、实际看到的内容、截图文件名、走查人、日期、结论。
- **Files**: `tests/workbench/acceptance/quickstart_map.yaml`、`tests/workbench/acceptance/test_acceptance_record.py`、`kitty-specs/ontology-workbench-01M8K940/acceptance/walkthroughs/**`。
- **Parallel?**: 否——依赖 T182 的骨架。
- **Notes**: 测试只核对「有没有对应的证据且证据存在」，不代替人判断走查结论是否属实。
- **验证**: `pytest tests/workbench/acceptance/test_acceptance_record.py -q`；从映射表里删掉任意一行（如 `M2-9`）后必须变红并指出缺的编号。

### Subtask T184 – 回放评测集固化

- **Purpose**: 把六类运行的回放夹具与评测断言固定成回归测试——任何一处不同步（队列、轨迹、审批卡、凭据、预算）都会变红。
- **Steps**:
  1. 核对 `tests/workbench/replays/**` 下六类运行（顺利、部分失败、等待审批、超时停止、失败、预算用完）各有一份夹具，每份含 `events.jsonl`、`a2ui_messages.json`、`viewer_snapshots.json`、`schema_hash.txt`、`manifest.json`，且由真实运行录制（`manifest.json` 记录录制用的引擎版本与参数）。
  2. `tests/workbench/acceptance/test_replay_eval.py`：对每一类夹具断言——后端回放重建的运行状态与查看者快照逐项一致；夹具的事件结构哈希与当前一致（事件结构变了而夹具没重录即变红）；「需要你」计数等于侧栏徽标数也等于运行条徽标数。
  3. 评测断言写成数据：`tests/workbench/acceptance/replay_assertions.yaml` 记录每类夹具在哪些事件编号上期望哪些状态（队列分组、焦点步骤、审批卡状态、凭据面板、预算）；测试读表执行；新增一类运行必须补一组断言。
  4. 前端的对称用例放 `workbench/tests/acceptance/`：线上视图与回放视图由同一个折叠函数（`workbench/src/features/console/fold.ts`）产出且一致。
  5. 若 M3、M4 新增或改变了事件类型与字段（如 `run.finished.summary`、`judgment.made` 的 `purpose` 取值），先用 `semantica/workbench/tools/export_replay.py` 重录夹具再固化（重录是 WP18 文件的小改动，见 Files）。
  6. `pytest tests/workbench/test_replays.py -q` 仍然通过。
- **Files**: `tests/workbench/acceptance/test_replay_eval.py`、`tests/workbench/acceptance/replay_assertions.yaml`、`workbench/tests/acceptance/**`。允许清单外的小改动：`tests/workbench/replays/**`（仅在事件结构变化时重录夹具），理由：夹具必须由真实运行录制，WP18 的导出脚本是唯一的录制途径。
- **Parallel?**: 是——与 T182、T185 并行。
- **Notes**: 夹具是手写假状态就等于没测：评审时看 `manifest.json` 与录制命令。
- **验证**: `pytest tests/workbench/acceptance/test_replay_eval.py -q`；手工改「等待审批」夹具里任一事件的一个字段名后，「事件结构哈希一致」用例必须变红（改完还原）。

### Subtask T185 – 上游既有测试前后一致与分发链路复验

- **Purpose**: 用两份可对照的记录证明「工作台加入前后，Explorer、命令行与 REST 服务的既有测试结果一致」，并复验安装与分发链路。
- **Steps**:
  1. 基线：`tests/workbench/acceptance/upstream_baseline.json` 记录工作台加入前的既有测试结果——每条命令的通过、失败、跳过计数与失败用例名。优先在守卫里写死的基线提交号上跑（用 `git worktree add` 在临时目录检出，并确保测试导入的是该目录的 `semantica` 而不是当前工作树的可编辑安装；做法由实现者实测后定并写进记录）；做不到就如实写明，改用「当前工作树里排除 `tests/workbench` 的结果」作为对照。
  2. `tests/workbench/acceptance/check_upstream_parity.py`（脚本，不放进默认的 pytest 运行）：跑同一组命令——`pytest tests/explorer tests/test_server_build.py -q`、`pytest tests/cli tests/test_cli_commands.py tests/test_cli_foundation.py -q`、`pytest tests/test_python_support_policy.py tests/test_issue_1513_slim_core.py -q`、`tests/test_mcp_*.py` 里与两个服务器相关的用例、`cd explorer && npm run test:graph-store && npm run test:graph-workspace`——输出 `acceptance/upstream_parity.md`（前后各一列、差异逐条列出）。基线本来就失败的用例不算回归，但要列出。
  3. 守卫：`pytest tests/workbench/guard -q` 全部通过（上游零改动、分层导入门、审计防篡改、执行导入门）；各做一次变异验证并记入活动日志（评审者自己再跑一次）。
  4. 分发链路：重跑 `pytest tests/workbench/test_packaging.py -q`（源码包 → 解包 → wheel → 解包 → 断言入口脚本、静态与数据文件齐全；`uv lock --check`）；本地构建后在一个干净的虚拟环境里安装该 wheel，确认 `semantica-workbench --help` 可用、终端用户无需 Node.js。
  5. 兼容性（NFR-008：Python 3.11–3.13 与 macOS/Linux）：本机只验其一，其余如实标「未测」或「受阻」，不写成通过。
  6. 覆盖率门槛（NFR-005：后端新增代码分支覆盖率 ≥ 90%）：用仓库已有的 `pytest-cov` 跑 `pytest tests/workbench -q -m "not e2e and not perf" --cov=semantica.workbench --cov-branch --cov-fail-under=90 --no-cov-on-fail`，结果写进验收记录；低于 90% 如实标「未达标」并列出缺口文件，不调低门槛。
- **Files**: `tests/workbench/acceptance/upstream_baseline.json`、`tests/workbench/acceptance/check_upstream_parity.py`、`kitty-specs/ontology-workbench-01M8K940/acceptance/upstream_parity.md`。
- **Parallel?**: 是——与 T182、T184 并行。
- **Notes**: 不要为了「一致」去修既有测试——那是上游的文件；差异一律如实列出并交调度者。
- **验证**: `python tests/workbench/acceptance/check_upstream_parity.py` 当且仅当出现基线之外的失败时以非零退出；在基线文件里把一条命令的失败计数改小后重跑，脚本必须报告差异并非零退出。

### Subtask T186 – 端到端验收、演示留档齐全性与验收记录定稿

- **Purpose**: 把全流程串成一条用户看得见的线，并让「每个有界面的工作包都演示过」成为一条会失败的检查。
- **Steps**:
  1. `workbench/e2e/acceptance.spec.ts`（无模型的脚本化模式）：建项目 → 登记虚构样本 → 生成（看轨迹与产物卡片，数字与后端产物同值）→ 编辑（指定父类并保存）→ 导出并重新导入、哈希相同 → 发起「生成并发布」走完审批（评审者密钥批准）→ 导入现成本体并审计（对账等式成立）→ 生成交付包（批准后成功、清单哈希一致）→ 在已发布版本上取 Explorer 启动参数（注入假启动器）。每一步断言用户肉眼能看到的关键文字或数字。
  2. `tests/workbench/acceptance/test_demo_records.py`：读取 `tasks/WP*.md` 的 frontmatter，找出全部 `has_ui: true` 的工作包（现为 19 个：WP04、WP05、WP11、WP12、WP14、WP18、WP20、WP21、WP22、WP23、WP24、WP26、WP27、WP28、WP29、WP30、WP31、WP32、WP33）；除 WP33 外逐个断言 `demos/<WP>/README.md` 存在、含演示日期与用户结论（「通过」或「需返工」）、列出的证据文件名在 `demos/<WP>/` 下真实存在；WP33 的留档在本包演示后才有，存在时同样校验。留档数必须等于有界面的工作包数（SC-014）。
  3. `acceptance/demos-check.md`：列出 19 个工作包的留档核对结果（齐全 / 缺失 / 结论为需返工）；「需返工」的不算完成，交调度者。
  4. 端到端全流程演示（见演示清单），留档 `demos/WP33/README.md` 与截图。
  5. 验收记录定稿：`acceptance/README.md` 汇总各表；未通过与受阻的条目单独列成「遗留清单」，每条写归属工作包与建议处置；交调度者。
- **Files**: `workbench/e2e/acceptance.spec.ts`、`tests/workbench/acceptance/test_demo_records.py`、`kitty-specs/ontology-workbench-01M8K940/acceptance/demos-check.md`、`kitty-specs/ontology-workbench-01M8K940/acceptance/README.md`、`kitty-specs/ontology-workbench-01M8K940/demos/WP33/**`。
- **Parallel?**: 端到端用例可与 T183–T185 并行编写；留档核对与定稿要等四者完成。
- **Notes**: 端到端用例里不要写死会随夹具变化的数字——断言「页面上的数等于接口返回的数」；确需具体值的地方用虚构样本的已知值。
- **验证**: `pytest tests/workbench/acceptance/test_demo_records.py -q`；把任一 `demos/<WP>/README.md` 临时改名为 `.bak` 后，该用例必须变红并指出缺的是哪个工作包（改完还原）；`cd workbench && npx playwright test e2e/acceptance.spec.ts` 通过。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染；一致性脚本按命令分组运行）：

```bash
pytest tests/workbench/acceptance -q                                   # 记录完整性、回放评测、演示留档齐全性
pytest tests/workbench/test_replays.py tests/workbench/guard tests/workbench/test_packaging.py -q
python tests/workbench/acceptance/check_upstream_parity.py             # 既有测试前后一致（慢，单独运行）
cd workbench && npm ci && npm run build
cd workbench && npm run test:a2ui && npm run test:shell && npm run test:console && npm run test:a11y
cd workbench && npx playwright test                                     # 全部端到端用例，含 acceptance.spec.ts
```

`npm run test:a2ui` 里「故意声明一个缺实现的组件」的用例**必须失败**——这是目录契约不是恒真的证据（`quickstart.md` 的 M0）。

夹具与数据：`tests/workbench/fixtures/` 的虚构样本数据集；仓库内 `examples/fibo-lei/fibo-slice.ttl` 与 `examples/epcis/` 的两份数据；六类回放夹具；预置的建模者、评审者、发布者密钥（临时工作区首次启动时打印一次）。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行，含深链刷新；不用开发服务器、伪造接口或静态截图。Explorer 的启动器在测试里是注入的假实现。

既有测试不受影响：本包不改任何产品代码；上游零改动与既有测试前后一致由 T185 复验。若 `package.json` 已有的测试脚本 glob 不覆盖 `workbench/tests/acceptance/`，按「允许清单外的小改动」加一个脚本并在活动日志记录。

## Risks & Mitigations

- **恒真的测试是最大的风险（IC-15）** → 每项核对都配变异验证并写进本文件：删一行映射、改一个事件字段、改一个留档文件名、改一个基线计数，都必须变红；评审者自己各跑一次。
- **范围过大、上游工作包未齐（R-3）** → WP27 至 WP32 未全部合并时不开始；发现缺陷只记录不修，交调度者安排返工，返工后重跑本包检查。
- **夹具与真实事件漂移（R-23）** → 重录夹具并更新事件结构哈希；`test_replays.py` 与 T184 都保持绿色。
- **把「受阻」或「未测」写成「通过」** → 表格只允许三态结论，脚本检查「通过」必须带证据；评审时逐条看受阻项的理由是否属实。
- **既有测试基线本身有失败** → 基线如实记录、不算回归；两份记录用同一组命令与同样的环境，差异逐条列出。
- **截图审查与演示是人工门** → 写进完成定义；`demos/` 齐全性由会失败的检查兜底，评审清单固定一项看有没有真实企业名、真实单号（R-10）。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/acceptance tests/workbench/test_replays.py tests/workbench/guard tests/workbench/test_packaging.py -q` 全绿；`npx playwright test e2e/acceptance.spec.ts` 通过；`test:a2ui` 里「缺实现的组件」用例按预期失败。
- [ ] `quickstart.md` M0–M4 的每条「预期」都有对应的自动化用例或走查记录；SC-001…SC-014 逐条有结论与证据。
- [ ] 受阻项如实标注（至少 NFR-007 后半句受阻于已登记的决策；真实服务不在时相关项标受阻或未测），没有把未测写成通过。
- [ ] 既有测试前后两份记录逐项一致（基线失败项如实列出）；分发链路复验通过；提交信息符合 Conventional Commits，没有真实企业名、真实单号。
- [ ] 端到端全流程已按演示清单向用户演示并留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP33/README.md`（含用户结论「通过 / 需返工」）；`demos/` 下 19 份留档齐全（`test_demo_records.py` 通过）；没有这些不得标记完成。

## 演示清单（开发完成后向用户演示 — C-010）

演示是**端到端全流程**，在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M1 第 1–6 步、M2 第 1–4 步、M3 第 1、2 步、M4 第 2 步为底，串成一条线。

**演示前准备**：

- 构建与启动同上；`--workspace` 指向一个空的临时目录（演示后整目录删除），这样首次启动会在终端打印三把密钥。
- 身份：**建模者**密钥（建项目、编辑、发起任务）、**发布者**密钥（批准并继续）；第 6 步还要故意用建模者密钥点一次批准来展示被拒。
- 数据：WP08 的虚构样本数据集（仓库的 `tests/workbench/fixtures/`）；仓库内 `examples/fibo-lei/fibo-slice.ttl` 与 `examples/epcis/` 两份数据；一个用于重新导入的新项目。
- **本地决策服务与对话模型都不是必需的**：主流程在无模型的脚本化模式下走完（决策服务不在时相关判断交给人，功能不受影响）。第 11 行（文本驱动生成）需要时按 `demos/WP31/README.md` 的说明准备真实模型或如实的假模型。
- 第 10 行（Explorer 深链）需要 `explorer` 可选组与 Explorer 前端已构建（`cd explorer && npm ci && npm run build`）。
- 工具：`curl`（现场对照接口数字）、Python 里可用的 rdflib（现场重新解析下载的文件）、`shasum`。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|---------|
| 1 | 新建项目：基础 IRI 先填一个以 `#` 结尾的，再改成 `https://example.org/demo/` | 第一次被拒并说明原因；第二次成功，项目出现在列表里，流水线阶段与生命周期两列独立显示 | FR-001、SC-001 |
| 2 | 登记虚构样本数据集（含中文名的关系类型与字段、一个 `None`、一个空字符串） | 探测结果显示记录数、格式、内容指纹与脱敏预览，与文件实际一致 | FR-003、SC-001 |
| 3 | 运行生成（无模型） | 任务台出现步骤轨迹：运行头（标题、运行编号、始终可见的「停止」）、每步一行（状态、标题、一行结论、耗时）；类表、属性表、质量报告作为产物卡片出现；展开一步能看到工具、参数与产物链接；卡片里的数字带来源标注，与 `curl` 取到的后端产物同值；中文名的关系各自成为一个独立的对象属性 | FR-020、FR-102、SC-004 |
| 4 | 给一个类指定父类并保存；再把父类指成它自己 | 保存后出现新快照，差异恰好列出这次的修改；自指被拒并说明违反的断言 | FR-094、SC-001 |
| 5 | 下载 Turtle 与 SHACL；把 Turtle 重新导入一个新项目 | 两个文件现场用 rdflib 重新解析成功，Turtle 里有对应的 `rdfs:subClassOf`；重新导入得到的快照内容哈希与原快照相同（两个哈希并排对照） | FR-062、SC-011 |
| 6 | 任务台输入「生成并发布」，看计划预览后点「开始执行」 | 计划预览有目标、预计步骤、要批准的工具、影响范围、标注「估计」的耗时；运行在「发布」之前停下，审批卡出现（三问齐全、写明停止时刻）；「需要你」计数、侧栏徽标、运行条徽标三处数字相同 | FR-107、SC-012 |
| 7 | 先用建模者密钥点批准，再换发布者密钥点「批准并继续」 | 第一次被拒绝并写入审计；第二次发布以该批准者身份执行一次，后续步骤继续；轨迹里该步折叠成带时间、批准人、依据版本的一行 | FR-054、SC-013 |
| 8 | 导入 `examples/fibo-lei/fibo-slice.ttl`；对两份 EPCIS 数据运行 SHACL 校验；生成审计报告两次 | 对账页的等式成立（已建模 + 未建模 = 源文件总数）；合格数据通过，反例报出具体的违反路径；两次报告的哈希相同 | FR-021、FR-031、SC-008 |
| 9 | 在交付页生成交付包：先在没有已批准提案时点一次，批准后再执行 | 第一次被拒并写明原因；第二次成功，清单里每个文件的 `sha256` 与 `shasum -a 256` 的结果相同 | FR-062 |
| 10 | 在已发布版本上点「在 Explorer 中查看」 | 按钮下方写明仅本地匿名模式等限制；点击后 Explorer 以该版本的导出产物启动，工作台显示启动记录（端口、图文件、来源版本） | FR-062、SC-009 |
| 11 | （可选）按 WP31 的说明运行一次文本驱动生成 | 说明用的是真实模型还是假模型；看到四维度审计报告与交叉复核结论 | FR-023、FR-024 |
| 12 | 打开 `kitty-specs/ontology-workbench-01M8K940/acceptance/` | 成功标准 SC-001…SC-014 逐条有结论与证据；受阻项（如 NFR-007 后半句）如实标注并写明原因；`demos/` 下 19 个工作包的留档齐全 | FR-117、SC-014、C-010 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP33/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」；第 5 行的两个哈希、第 9 行的哈希对照输出与第 12 行的目录列表一并留档；截图或录屏放 `demos/WP33/`。**没有这份留档，工作包不得标记完成；这份留档也是 `demos/` 齐全性核对里的最后一份。**

**本包不演示的内容**：新功能（本包不新增功能）；各工作包的细节演示（看各自的 `demos/<WP>/` 留档，例如审批卡九态、逐步放权、治理页、任务模板）；需要真实模型或真实决策服务才能成立的结论（服务不在时如实标「受阻」或「未测」，不演示）；发布的 wheel 分发（受阻于已登记的决策，只验本地构建）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 抽查三条成功标准的证据能否复现：评审者自己跑命令或重走一遍。
2. 受阻与未通过的条目是否如实（尤其 NFR-007 后半句、NFR-012、跨平台与多版本 Python）；有没有「未测」被写成「通过」。
3. 变异验证：改一个事件字段、删一条 quickstart 映射、改一个留档 README 的名字、改一个基线计数，四项检查都必须变红。
4. 上游一致性报告里基线本来就失败的用例有没有被误当成「一直通过」；两份记录是否用同一组命令与同样的环境。
5. 回放夹具是否仍由真实运行导出（看 `manifest.json`），有没有手写的假状态。
6. 本包是否改了任何产品代码或其他工作包的测试（不应有）；截图与留档里有没有真实企业名、真实单号。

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
