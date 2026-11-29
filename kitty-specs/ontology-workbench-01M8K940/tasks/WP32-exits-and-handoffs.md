---
work_package_id: WP32
title: 出口与衔接：Explorer 深链与 MCP 出口
dependencies:
- WP15
- WP26
requirement_refs:
- FR-062
- NFR-008
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T178
- T179
- T180
- T181
phase: Phase 4 - 文档驱动与衔接（M4）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/mcp/
create_intent:
- semantica/workbench/kernel/explorer_graph.py
- semantica/workbench/services/handoff.py
- semantica/workbench/routes/explorer.py
- workbench/e2e/handoff.spec.ts
- tests/workbench/test_mcp_exit.py
- tests/workbench/services/test_handoff_service.py
- tests/workbench/routes/test_explorer.py
execution_mode: code_change
owned_files:
- semantica/workbench/mcp/**
- semantica/workbench/kernel/explorer_graph.py
- semantica/workbench/services/handoff.py
- semantica/workbench/routes/explorer.py
- workbench/src/features/explorer-link/**
- workbench/src/features/mcp/**
- workbench/tests/handoff/**
- workbench/e2e/handoff.spec.ts
- tests/workbench/test_mcp_exit.py
- tests/workbench/services/test_handoff_service.py
- tests/workbench/routes/test_explorer.py
priority: P3
role: implementer
tags:
- M4
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP32 – 出口与衔接：Explorer 深链与 MCP 出口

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

本工作包做「出口」：从工作台走到既有的两个入口。其一，在已发布版本上点「在 Explorer 中查看」，Explorer 以该版本的导出产物启动——**只在本地匿名模式下可用，界面如实说明限制**。其二，给外部智能体的 MCP 出口：以**新增模块**暴露已发布版本与产物，不改动仓库里已有的两个 MCP 服务器实现。完成即满足：

- 深链生成的启动参数指向该版本的导出产物：`--graph` 所指的文件由该已发布版本的不可变交付物派生，启动记录里写着来源版本与所依据产物的哈希。
- 非本地匿名模式下「在 Explorer 中查看」不可用，并在按钮旁用文字写明原因，不只置灰。
- MCP 出口只读：只实现资源的列出与读取，没有任何写方法；只暴露**已发布**版本的产物——草稿快照、提案、线程消息、审计事件的哈希一律读不到。
- Explorer、命令行与 REST 服务的既有测试结果在工作台加入前后一致：守卫测试（上游零改动、分层导入门）与既有测试各跑一遍并记录。
- `pytest tests/workbench/test_mcp_exit.py tests/workbench/services/test_handoff_service.py tests/workbench/routes/test_explorer.py -q` 与 `cd workbench && npx playwright test e2e/handoff.spec.ts` 通过。

对应需求：FR-062、NFR-008、FR-124。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-14、I-7、I-8 与风险 R-4、R-5；`contracts/rest-api.md` 的「约定」（主机校验、鉴权、错误形态）与「导出与交付」；`contracts/kernel-adapter.md` 的导出函数与「导出视图」（已发布版本的交付物是什么）；`data-model.md` 的 Entity 10（PublishedVersion：不可变、`manifest_ref` 是交付清单工件的哈希）；`spec.md` 的 US10、FR-062、NFR-008、D-03、D-04、C-001、C-005、C-007；`research.md` 的 R4（Explorer：鉴权是单把共享密钥、`SEMANTICA_ALLOW_ANONYMOUS=true` 可绕过、命令行 `--graph` 必填、状态全在内存、构建会清空 `semantica/static/`）与 R1 的 C19（两个 MCP 服务器不一致；`semantica-mcp` 入口用的是没有本体资源的那个）；`quickstart.md` 的 M4 第 2 步。

**代码阅读确认的事实**（B 级，实现时请再核对一次，以代码为准）：

- Explorer 的命令行入口是 `semantica-explorer`（`semantica/explorer/__init__.py`）：`--graph` 的帮助原文是 `Path to a ContextGraph JSON file to load.`，是必填项；默认主机 `127.0.0.1`、端口 8000；有 `--no-browser`。
- 仓库里的两个 MCP 服务器（`semantica/mcp_server/` 与 `semantica_mcp/mcp/`）都是在 stdio 上手写的 JSON-RPC 2.0（`protocolVersion` 为 `"2024-11-05"`），都不依赖外部 MCP SDK；`mcp` 这个包不在 `pyproject.toml` 的依赖或可选组里，也不在 `uv.lock` 里。

**依赖与本包的接法**：

- WP15 交付 `repositories/published_versions.py`（已发布版本：`snapshot_id`、`manifest_ref`）与发布时写下的不可变交付物。
- WP26 交付现成本体审计（本包在它合并后开工）。已发布版本与产物以发布时的交付清单为准。
- 间接依赖：WP29 的交付包清单（与本包并行；它让「产物」再多一类带清单的交付包，接口以 WP29 的文件为准）；WP08 的 `artifacts.py` 与导出服务；WP27 的版本页（挂载按钮的位置）；WP04 的 `router.tsx` 与 WP01 的 `settings.py`。

硬性约束：

- **开闭原则（C-001）**：只新增文件；允许触碰的既有文件只有 `pyproject.toml`、`uv.lock`、`MANIFEST.in`（本包不需要动它们——MCP 出口用 `python -m semantica.workbench.mcp` 启动，不新增控制台入口）。路径白名单（计划 I-7）：`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/ontology-workbench-01M8K940/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`。**`semantica/mcp_server/**` 与 `semantica_mcp/**` 一个字节都不改**——任何改动都会让上游零改动守卫变红。
- **不改变 Explorer、命令行、REST 服务的任何既有行为（NFR-008）**：深链只是以参数启动既有的 Explorer，不改它；不把 Explorer 的内存状态当作权威数据源（D-03、D-04）。
- **深链只在本地匿名模式下可用（R-5）**：Explorer 要求启动时必须有图文件，且它的界面不携带密钥——所以工作台只能以匿名方式、在回环地址上替用户启动它；界面上如实说明这一限制。
- 对 `semantica.*` 内部模块的导入只能出现在 `semantica/workbench/kernel/` 之下（AST 导入门）。
- **依赖最小化（C-005）**：本包不新增任何第三方依赖；MCP 出口不引入 MCP SDK（见 T180）。
- 仓库工程规范：惰性导入；可选依赖（`explorer` 组）要有守护；测试按模块运行、不全量 `pytest`；提交信息用 Conventional Commits；环境用 `uv`。
- **本地优先（C-007）**：工作台默认只监听回环地址；深链启动的 Explorer 也只绑回环地址。
- 所有夹具、截图与文档不使用真实企业名、真实单号（C-004）。
- **界面规则（C-008）**：不用渐变、模糊、表情符号图标；不可用的按钮旁用文字说明原因；机器标识（命令、URI、哈希）等宽并可复制；文案两种语言同时加。

**本包不做**：Explorer 的图可视化与编辑器（不替换、不扩展）；发布与交付包的生成（WP15、WP29）；版本页本身（WP27，本包只挂一个按钮）；既有两个 MCP 服务器的修补或统一（它们的「不一致」是上游事实，本包绕开而不是修）；多用户认证（不在本 mission 范围）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP15 与 WP26，待二者合并回 `feature/ontology-workbench` 后再开始：

```bash
spec-kitty agent action implement WP32 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T178 – `services/handoff.py`：为已发布版本准备 Explorer 的启动

- **Purpose**: 把「以该版本的导出产物启动 Explorer」做成一件可测试、可核对、失败时说清楚原因的事。
- **Steps**:
  1. `prepare_explorer_launch(project_id, version_id) -> ExplorerLaunch | Unavailable`：读已发布版本与其清单；清单里的文件必须都在工件库里且重算哈希一致（`artifacts.py` 命中时重算校验），否则返回不可用并说明「交付物不完整」。版本不是已发布版本时返回 404。
  2. 图文件：Explorer 加载的是 ContextGraph JSON，而已发布版本的交付物是 OWL 序列化、SHACL 与文档——从交付物派生 Explorer 能加载的图文件这一步规划文档没有给出做法，由实现者实测后决定（判定标准见 Notes）。产物落在 `<工作区根>/handoff/<version_id>/`，文件名含版本标识，旁边写一份来源记录（版本编号、快照哈希、所依据产物的哈希）。
  3. 可用性判定 `handoff_availability() -> {available, reason?}`：只有本地匿名模式可用。「本地匿名模式」指工作台监听回环地址、且工作区允许以匿名方式启动 Explorer——后者读一个布尔设置（默认允许；设置项名由实现者按 `settings.py` 的既有前缀 `SEMANTICA_WORKBENCH_` 命名）。至少覆盖三种不可用，各带一句原因：`explorer` 可选依赖组未安装（惰性探测，不是 `ImportError` 堆栈）；工作区不允许匿名启动 Explorer；交付物不完整。环境里设置了 `SEMANTICA_API_KEY` 时是否影响可用性，取决于 Explorer 鉴权里「匿名绕过」与「共享密钥」的判定顺序——由实现者读 `semantica/explorer/dependencies.py` 后确定并写进活动日志，不凭印象决定。
  4. 启动 `launch()`：以子进程启动 `semantica-explorer --graph <图文件> --host 127.0.0.1 --port <端口> --no-browser`；子进程环境显式设置 `SEMANTICA_ALLOW_ANONYMOUS=true`，只绑回环地址；端口优先 8000（Explorer 默认），被占用则取下一个空闲端口。返回 `{launch_id, pid, port, url, graph_file, source_version_id, source_artifacts[{path, sha256}]}`。
  5. 生命周期：同一版本重复点击时复用已在运行的实例，不再开一个；工作台退出时终止由它启动的 Explorer 进程；启动记录可被查询与停止。
  6. 测试 `tests/workbench/services/test_handoff_service.py`（进程内测试，注入假的启动器与设置，不启动真实浏览器与真实 Explorer）：启动参数里的 `--graph` 指向由该版本产物派生的文件；来源记录里的产物哈希等于清单里的哈希；同一版本两次派生的图文件哈希相同；三种不可用各一例。
- **Files**: `semantica/workbench/services/handoff.py`、`tests/workbench/services/test_handoff_service.py`。允许清单外的小改动：`semantica/workbench/settings.py`（新增一个布尔设置项，一行）、`semantica/workbench/kernel/explorer_graph.py`（仅当派生图文件需要导入 `semantica.*` 内部模块时新增），理由：前者是工作区设置的唯一定义处（WP01 拥有）；后者是因为分层导入门只允许在 `kernel/` 之下导入内部模块——只用 rdflib 与标准库可以留在 `services/handoff.py`。
- **Parallel?**: 是——与 T180 并行；T179 依赖本子任务。
- **Notes**: 派生图文件的判定标准：(1) 不修改 Explorer 的任何文件；(2) 只读已发布版本的不可变交付物，不读当前草稿；(3) 需要导入 `semantica.*` 内部模块的代码只能放 `kernel/` 下；(4) 派生失败时按钮给出原因，不打开一个空图；(5) 同一版本两次派生的文件哈希相同。若实测发现 Explorer 在当前环境里根本无法以任意本体产物启动，停止并在活动日志记录，交调度者决策——不要为此改 Explorer。
- **验证**: `pytest tests/workbench/services/test_handoff_service.py -q`；把 `--graph` 改成指向当前草稿的序列化文件后，「启动参数指向该版本交付物」用例必须变红。

### Subtask T179 – `routes/explorer.py` 与「在 Explorer 中查看」入口

- **Purpose**: 把可用性、启动与限制说明诚实地交到用户手上。
- **Steps**:
  1. 路由：`GET /api/projects/{id}/versions/{version_id}/explorer-link` → `{available, reason?, launch?}`（只读，L0）；`POST /api/projects/{id}/versions/{version_id}/explorer-launch` → `202 {launch}`，不可用时 403（非匿名模式）或 503（依赖缺失、交付物不完整），原因写在 `error.details.reason`；`DELETE /api/projects/{id}/explorer-launch/{launch_id}` 停止实例。版本必须是已发布版本，否则 404。
  2. 路由模块不直接启动进程，只调用 `services/handoff.py`；主机校验与鉴权沿用应用壳（`app.py`），不另写。
  3. `workbench/src/features/explorer-link/ExplorerLinkButton.tsx`：入口挂在版本页的已发布版本行上。可用时按钮「在 Explorer 中查看」→ 调用启动端点 → 打开返回的 `url`；按钮下方固定一行说明：Explorer 以该版本的导出产物启动、运行在本地匿名模式、不携带工作台密钥、它的内存状态不是权威数据。
  4. 不可用时按钮不可用，**旁边文字写明原因**（来自接口的 `reason`），不只置灰；点击不发出请求。
  5. 启动后显示启动记录（端口、图文件路径、来源版本与产物哈希）与「停止」。
  6. 测试 `tests/workbench/routes/test_explorer.py`（临时工作区 + 注入的假启动器）；`workbench/tests/handoff/`（可用与不可用两种渲染，说明文字齐全）。
- **Files**: `semantica/workbench/routes/explorer.py`、`workbench/src/features/explorer-link/**`、`tests/workbench/routes/test_explorer.py`、`workbench/tests/handoff/**`。允许清单外的小改动：`workbench/src/features/versions/**`（版本页上挂载按钮的一行）、`workbench/src/router.tsx`、`workbench/src/i18n/{en,zh}.json`，理由：按钮的挂载点、页面路由与文案键由 WP27、WP04 拥有。
- **Parallel?**: 依赖 T178；可与 T180 并行。
- **Notes**: 接口返回的 `url` 只指向回环地址；工作台不代理 Explorer 的请求，也不把密钥写进这个地址。
- **验证**: `pytest tests/workbench/routes/test_explorer.py -q`；把不可用分支改成照常返回 202 后，「非匿名模式被拒并写明原因」用例必须变红。

### Subtask T180 – `semantica/workbench/mcp/`：只读的 MCP 出口

- **Purpose**: 让外部智能体能读到工作台**已发布**的本体模式与产物，而不给任何写入口，也不碰上游的两个服务器。
- **Steps**:
  1. 新增模块，自带入口 `python -m semantica.workbench.mcp`（`mcp/__main__.py`）；**不导入、不修改、不继承** `semantica/mcp_server/` 与 `semantica_mcp/` 里的任何代码。
  2. 传输与协议：与仓库既有两个服务器同一种做法——stdio 上的行分隔 JSON-RPC 2.0，`initialize` 返回 `protocolVersion: "2024-11-05"`；日志只写 stderr。不引入 MCP SDK；若实测必须引入，停止并在活动日志记录，交调度者决策（那会超出 C-005 的依赖清单）。
  3. 只读：实现 `initialize`、`resources/list`、`resources/read`；`tools/list` 返回空列表；其余方法一律返回 `-32601`（方法不存在）。
  4. 资源（URI 方案 `semantica-workbench://`）：`projects`（有已发布版本的项目）；`projects/{project_id}/versions`（已发布版本：标签、快照哈希、发布时刻、发布人）；`projects/{project_id}/versions/{version_id}`（版本详情与清单：每个文件的 `path`、`sha256`、`bytes`）；`projects/{project_id}/versions/{version_id}/files/{sha256}`（清单内某个文件的内容，按哈希取）。
  5. 访问纪律：只读工作区的数据库与工件库，且只经仓储的读接口；只暴露已发布版本清单里出现的哈希——草稿快照、提案、线程消息、审计事件、密钥一律不可读；请求的哈希不在任何已发布版本的清单里时返回错误而不是内容。
  6. 读接口 `GET /api/mcp/exit`（供说明页使用）：返回启动命令、协议版本、资源 URI 清单与当前暴露的已发布版本（数量与标签）。放在 `routes/explorer.py` 里并加注释分组；若实现者另起 `routes/mcp_exit.py`，按「允许清单外的小改动」记录。
  7. 测试 `tests/workbench/test_mcp_exit.py`：把 JSON-RPC 帧喂给分发函数（进程内）或起子进程走 stdio，二选一由实现者定；断言——只有已发布版本出现；读草稿哈希得到错误；`tools/list` 为空；写方法被拒；`initialize` 的协议版本正确；请求清单外的哈希得到错误。
- **Files**: `semantica/workbench/mcp/**`、`tests/workbench/test_mcp_exit.py`。允许清单外的小改动：`semantica/workbench/routes/mcp_exit.py`（仅当实现者选择把读接口 `GET /api/mcp/exit` 另起一个路由文件时），理由：归属清单里本包只有 `routes/explorer.py` 一个路由文件。
- **Parallel?**: 是——与 T178、T179 并行。
- **Notes**: MCP 出口不鉴权——它是在用户本机、以用户身份运行的本地进程，与规格「不防御拥有本机数据库文件写权限的人」同一口径；它不监听网络端口。
- **验证**: `pytest tests/workbench/test_mcp_exit.py -q`；把「只暴露已发布版本」的过滤去掉后，「读草稿哈希得到错误」用例必须变红；在 `semantica_mcp/` 下任意改一个字节后 `pytest tests/workbench/guard/test_upstream_untouched.py -q` 必须变红（改完撤回）。

### Subtask T181 – 既有行为前后一致、MCP 说明页与端到端用例

- **Purpose**: 用两份可对照的记录证明「工作台加入前后，Explorer、命令行与 REST 服务的既有测试结果一致」，并把两个出口各走一遍。
- **Steps**:
  1. 开工第一天先跑一遍基线，把结果（通过、失败、跳过的计数与失败用例名）记入活动日志：`pytest tests/explorer tests/test_server_build.py -q`、`pytest tests/cli tests/test_cli_commands.py tests/test_cli_foundation.py -q`、`pytest tests/test_mcp_stdio_roundtrip.py tests/test_mcp_server_version.py tests/test_mcp_package_version.py -q`、`cd explorer && npm run test:graph-store && npm run test:graph-workspace`。基线本来就失败的用例如实记录，不算回归；跑不起来的命令如实写明原因。
  2. 本包完成后把同一组命令再跑一遍，逐项比对并记入活动日志；`pytest tests/workbench/guard -q`（上游零改动、分层导入门、审计防篡改、执行导入门）必须通过。
  3. `workbench/src/features/mcp/McpExitPage.tsx`，路由 `/mcp`：显示启动命令 `python -m semantica.workbench.mcp`（可复制）、协议版本、资源 URI 清单，以及当前暴露的已发布版本（数量与标签，来自 `GET /api/mcp/exit`）；页面写明「只读、只暴露已发布版本、不监听网络端口」。
  4. 页面路由在 WP04 的 `router.tsx` 登记；文案两种语言同时加。
  5. `workbench/e2e/handoff.spec.ts`（只针对构建产物 + 真实应用 + 临时工作区）：在已发布版本上点「在 Explorer 中查看」→ 接口返回的启动参数指向该版本产物（注入假的 Explorer 启动器，不真的打开浏览器）；非匿名模式下按钮不可用且写明原因；MCP 说明页显示的已发布版本与数据库一致。
- **Files**: `workbench/src/features/mcp/**`、`workbench/e2e/handoff.spec.ts`。允许清单外的小改动：`workbench/src/router.tsx` 与 `workbench/src/i18n/{en,zh}.json`（理由同 T179）。
- **Parallel?**: 说明页可与 T178–T180 并行；端到端用例要等三者完成。
- **Notes**: 基线命令清单以仓库实际可运行为准；不要为了「一致」去修既有测试——那是上游的文件。
- **验证**: `pytest tests/workbench/guard -q` 与 `cd workbench && npx playwright test e2e/handoff.spec.ts`；在 `routes/explorer.py` 里临时加一行 `from semantica.explorer import x` 后 `pytest tests/workbench/guard/test_layering.py -q` 必须变红（改完撤回）。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench,explorer]"        # Explorer 深链需要 explorer 可选组；只验 MCP 出口可不装
pytest tests/workbench/test_mcp_exit.py tests/workbench/services/test_handoff_service.py tests/workbench/routes/test_explorer.py -q
pytest tests/workbench/guard -q
# 既有行为前后一致（开工时与本包完成后各跑一遍，结果记入活动日志）
pytest tests/explorer tests/test_server_build.py -q
pytest tests/cli tests/test_cli_commands.py tests/test_cli_foundation.py -q
pytest tests/test_mcp_stdio_roundtrip.py tests/test_mcp_server_version.py tests/test_mcp_package_version.py -q
cd explorer && npm run test:graph-store && npm run test:graph-workspace
cd workbench && npm ci && npm run build && npx playwright test e2e/handoff.spec.ts
```

夹具与数据：临时工作区里走一次「生成 → 提交 → 批准 → 发布」得到一个已发布版本（复用 WP15 的测试辅助与预置身份）；Explorer 启动器与浏览器在测试里都是注入的假实现；MCP 出口的测试用同一个临时工作区。真实的 Explorer 进程只在演示时启动。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行：不用开发服务器、不用伪造接口。

注意：Explorer 的前端构建会清空 `semantica/static/`（`emptyOutDir`），与工作台产物所在的 `semantica/workbench/static/` 互不影响；演示需要 Explorer 的页面时，先 `cd explorer && npm ci && npm run build`。

## Risks & Mitigations

- **Explorer 深链受鉴权与启动参数限制（R-5）** → 只在本地匿名模式提供；子进程显式设置 `SEMANTICA_ALLOW_ANONYMOUS=true` 且只绑回环地址；界面如实标注限制；不可用时写明原因。
- **Explorer 要的是 ContextGraph JSON，交付物是 OWL 与 SHACL，派生方式文档未定义** → 按 T178 的五条判定标准实现并写进活动日志；实测走不通就停下上报，不改 Explorer。
- **引入 MCP SDK 会带来 C-005 之外的新依赖** → 与既有服务器同一做法：手写 stdio JSON-RPC，不依赖 SDK；必须引入时停下交调度者决策。
- **误改既有 MCP 服务器或 Explorer** → 路径白名单守卫会变红；评审时看 `git diff --stat`，确认没有 `semantica/mcp_server/**`、`semantica_mcp/**`、`semantica/explorer/**`。
- **MCP 出口泄露未发布内容或密钥** → 只经仓储读接口、只暴露已发布版本清单内的哈希；用「读草稿哈希得到错误」的用例钉住。
- **既有测试基线本身有失败、端口冲突或残留进程** → 基线如实记录、不算回归；启动记录可停止，工作台退出时终止子进程。

## Definition of Done

- [ ] 四个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] 卡片「独立测试」列出的 `pytest` 路径、`pytest tests/workbench/guard -q` 与 `npx playwright test e2e/handoff.spec.ts` 全绿。
- [ ] 启动参数指向该已发布版本的导出产物；非本地匿名模式下按钮不可用并写明原因；界面如实说明限制。
- [ ] MCP 出口只读、只暴露已发布版本；既有测试前后各一份记录且逐项一致（基线失败项如实列出）。
- [ ] 没有改动 `semantica/mcp_server/**`、`semantica_mcp/**`、`semantica/explorer/**` 与 `pyproject.toml`；提交信息符合 Conventional Commits；没有真实企业名、真实单号；没有渐变、模糊、表情符号图标。
- [ ] 已按演示清单向用户演示并留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP32/README.md`（含用户结论「通过 / 需返工」）；没有这份留档不得标记完成。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：先 `cd workbench && npm ci && npm run build`，再 `semantica-workbench --port 8765 --no-browser` 启动；不用开发服务器、不用伪造接口、不用静态截图。以 `quickstart.md` 的 M4 第 2 步与 `spec.md` US10 的两个验收场景为底。

**演示前准备**：

- 工作台：构建与启动同上；`--workspace` 指向一个空的临时目录，演示结束后整目录删除。
- Explorer：`uv pip install -e ".[workbench,explorer]"`，并 `cd explorer && npm ci && npm run build` 构建它的前端；演示前确认 8000 端口空闲。第 4 行要把「允许以匿名方式启动 Explorer」的设置关掉（设置项名以实现为准，写进留档），第 5 行再改回。
- 身份：首次启动时终端打印的**建模者**密钥（两个出口都是只读操作）。
- 数据：演示前用虚构样本走一次「生成 → 提交 → 批准 → 发布」，得到一个已发布版本。
- MCP 客户端：任一 MCP 兼容工具（把命令 `python -m semantica.workbench.mcp` 配成 stdio 服务器），或直接用管道手工发 JSON-RPC 帧——帧的原文写进留档。
- 本地决策服务与对话模型都**不需要**。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|---------|
| 1 | 打开一个有已发布版本的项目的版本页，找到「在 Explorer 中查看」 | 按钮下方有一行说明：仅本地匿名模式、以该版本的导出产物启动、不携带工作台密钥、Explorer 的内存状态不是权威数据 | R-5、C-003 |
| 2 | 点「在 Explorer 中查看」 | 新标签页打开 `http://127.0.0.1:<端口>/`，Explorer 显示**该版本**的类与属性（版本标签与快照哈希可在工作台的启动记录里对照）；工作台里显示启动记录：端口、图文件路径、来源版本与产物哈希 | FR-062 |
| 3 | 回到工作台再点一次 | 复用已在运行的实例（端口号相同），没有开出第二个进程：`pgrep -fl semantica.explorer` 只有一个对应进程 | FR-062 |
| 4 | 把「允许以匿名方式启动 Explorer」关掉后重启，打开同一页面 | 按钮不可用，旁边文字写明原因（非本地匿名模式）；点击没有反应，也没有请求发出 | FR-062、R-5 |
| 5 | 把设置改回允许后重启，点「停止」 | 按钮恢复可用；点「停止」后对应的 Explorer 进程退出 | FR-062 |
| 6 | 用 MCP 客户端连接（命令 `python -m semantica.workbench.mcp`），执行 `initialize` | 返回的 `protocolVersion` 为 `2024-11-05` | FR-062、US10 |
| 7 | 执行 `resources/list`，再读 `semantica-workbench://projects/{id}/versions` | 列出该项目全部已发布版本（标签、快照哈希、发布时刻），与版本页逐一相同；未发布的草稿不在其中 | FR-062、US10 |
| 8 | 读某个版本的详情，再读其中一个文件 | 详情里的文件清单每个带 `sha256` 与字节数；读出的文件内容用 `shasum -a 256` 对照相同 | FR-062 |
| 9 | 请求读一个草稿快照的哈希；再调用一个写方法 | 前者返回错误而不是内容；后者返回 `-32601` | C-003、NFR-008 |
| 10 | 打开工作台的 MCP 说明页 | 显示启动命令（可复制）、协议版本、资源 URI 清单与当前暴露的已发布版本数量；写明「只读、只暴露已发布版本」 | FR-062 |
| 11 | （佐证）展示活动日志里的两份既有测试记录 | 工作台加入前后，Explorer、命令行与 REST 服务的既有测试结果逐项一致（基线本来就失败的用例两份都在）；`pytest tests/workbench/guard -q` 通过 | NFR-008 |

**演示留档**：演示后由开发者写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP32/README.md`——清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」；MCP 用到的 JSON-RPC 帧原文、第 8 行的哈希对照输出与第 11 行的两份记录一并留档；截图或录屏放 `demos/WP32/`。**没有这份留档，工作包不得标记完成。**

**本包不演示的内容**：交付包与清单的生成（WP29，第 8 行读到的产物来自发布时的交付物）；Explorer 自身的图可视化与编辑功能（上游既有能力）；既有两个 MCP 服务器的功能与它们之间的差异（上游事实，本包不修）；版本页的其他功能（WP27）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `git diff --stat` 里有没有 `semantica/mcp_server/**`、`semantica_mcp/**`、`semantica/explorer/**`、`pyproject.toml` 的改动（都不应有）。
2. 图文件的派生是否只读已发布版本的交付物、是否确定性（同一版本两次哈希相同）；取舍是否写进了活动日志。
3. 深链是否只绑回环地址、子进程是否显式匿名；非匿名模式下按钮是否写明原因。
4. MCP 出口有没有任何写方法；评审者自己请求一个草稿哈希与一个清单外的哈希，确认都得到错误。
5. 有没有引入 MCP SDK 或其他新依赖。
6. 既有测试的两份记录是否可比（同一组命令、同样的环境）；基线失败项有没有被悄悄算成通过。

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
