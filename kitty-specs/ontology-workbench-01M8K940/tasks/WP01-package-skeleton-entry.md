---
work_package_id: WP01
title: 包骨架、入口、打包与守卫测试
dependencies: []
requirement_refs:
- FR-090
- FR-093
- NFR-007
- NFR-008
- C-001
- C-005
- C-006
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
base_branch: kitty/mission-ontology-workbench-01M8K940
base_commit: 0734e0442b447e62763c3cbe55150396cd297a22
created_at: '2026-11-29T15:06:32.539546+00:00'
subtasks:
- T001
- T002
- T003
- T004
- T005
phase: Phase 0 - 地基（M0）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: reviewer-renata
authoritative_surface: semantica/workbench/
create_intent:
- semantica/workbench/__init__.py
- semantica/workbench/__main__.py
- semantica/workbench/cli.py
- semantica/workbench/app.py
- semantica/workbench/settings.py
- semantica/workbench/.gitignore
- semantica/workbench/routes/__init__.py
- semantica/workbench/routes/meta.py
- tests/workbench/__init__.py
- tests/workbench/conftest.py
- tests/workbench/test_packaging.py
- tests/workbench/test_cli.py
- tests/workbench/test_app_skeleton.py
- tests/workbench/guard/__init__.py
- tests/workbench/guard/baseline.json
- tests/workbench/guard/test_upstream_untouched.py
- tests/workbench/guard/test_layering.py
execution_mode: code_change
owned_files:
- semantica/workbench/__init__.py
- semantica/workbench/__main__.py
- semantica/workbench/cli.py
- semantica/workbench/app.py
- semantica/workbench/settings.py
- semantica/workbench/.gitignore
- semantica/workbench/routes/__init__.py
- semantica/workbench/routes/meta.py
- pyproject.toml
- uv.lock
- MANIFEST.in
- tests/workbench/__init__.py
- tests/workbench/conftest.py
- tests/workbench/test_packaging.py
- tests/workbench/test_cli.py
- tests/workbench/test_app_skeleton.py
- tests/workbench/guard/__init__.py
- tests/workbench/guard/baseline.json
- tests/workbench/guard/test_upstream_untouched.py
- tests/workbench/guard/test_layering.py
priority: P0
role: reviewer
tags:
- M0
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP01 – 包骨架、入口、打包与守卫测试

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

本工作包是全部后续工作包的地基，自身**没有界面**（不需要演示）。完成即满足：

- 一条命令安装并启动：`uv pip install -e ".[workbench]"` 之后 `semantica-workbench --host 127.0.0.1 --port 8765 --no-browser` 可用；`--help` 的返回不触发任何重量级导入。
- 应用壳成立：主机校验、跨源校验、内容安全策略、静态挂载、路由自动发现、统一错误形态、`GET /api/health`（无鉴权）。
- 没有前端产物时：服务以**仅接口模式**启动并在终端给出构建说明，页面路径返回 503 与说明（不是 404、不是空白页）。
- 对上游**零改动**：允许清单之外没有任何路径被改动（含新增文件）；对 `semantica.*` 内部模块的导入只允许出现在 `semantica/workbench/kernel/` 之下。两道守卫各自带变异验证——故意违反时必须变红。
- 打包成立：构建源码包 → 解包 → 构建 wheel → 解包，入口脚本与包内数据文件（测试中伪造的静态文件）齐全；`uv lock --check` 通过。

对应需求：FR-090、FR-093、NFR-007、NFR-008、C-001、C-005、C-006。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的「Project Structure」「对既有文件的改动清单」与 IC-01；`research.md` 中与打包、Explorer 构建会清空 `semantica/static/`、发布流程只构建 Explorer 前端有关的事实；`spec.md` 的 C-001、C-005、C-006 与 NFR-007；`contracts/rest-api.md` 的「约定」一节（错误形态、主机校验、内容安全策略、`/health`）。

硬性约束：

- **开闭原则（C-001）**：允许触碰的既有文件只有三处——`pyproject.toml`（新增一个控制台入口、一个可选依赖组、一行包数据模式）、`uv.lock`（`uv lock` 重新生成，差异必须是纯新增）、`MANIFEST.in`（新增一行）。其余全部是新增文件，落在 `semantica/workbench/` 与 `tests/workbench/`。**不改**上游 `.gitignore`，**不新增**持续集成文件（用户已确认不接入上游 CI 与发布构建，决策 D-CI）。
- **核心依赖不得增加**（仓库测试钉死为 22 个）：`fastapi`、`uvicorn` 等一律进 `[project.optional-dependencies]` 的 `workbench` 组；只加本包用到的。
- **上游零改动的基线**：`5795ba505800a65343704a1c8daeb8a7125a7f03`（`main` 的当前提交，也是本分支的分叉点）。允许清单（与计划 I-7 一致）：`pyproject.toml`、`uv.lock`、`MANIFEST.in`、`semantica/workbench/**`、`workbench/**`、`tests/workbench/**`、`kitty-specs/**`、`.kittify/memory/available_tooling.md`、`.kittify/config.yaml`。
- **前端构建产物的位置**：包内 `semantica/workbench/static/`（由 WP04 的构建写入，不入库）。**不能**是 `semantica/static/workbench/`——Explorer 的构建会清空 `semantica/static/`。
- 仓库工程规范：惰性导入（入口模块顶层不导入重量级依赖）、可选依赖要有守护、测试按模块运行、提交信息用 Conventional Commits、环境用 `uv`。
- 所有夹具与文档不使用真实企业名、真实单号（C-004）。
- 测试中不要启动真实浏览器；本包的验证全部是进程内或子进程级。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包没有依赖，可直接开始：

```bash
spec-kitty agent action implement WP01 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T001 – 包骨架、可选依赖组与控制台入口

- **Purpose**: 让工作台成为 `semantica` 下的一个惰性子包，能以可选依赖安装，并有一条 `semantica-workbench` 命令。
- **Steps**:
  1. 在 `pyproject.toml` 的 `[project.scripts]` 增加 `semantica-workbench = "semantica.workbench.cli:main"`；在 `[project.optional-dependencies]` 增加 `workbench` 组（本包只需要网页框架与服务器：`fastapi`、`uvicorn`；后续工作包按需追加，并把理由写进活动日志）；在 `[tool.setuptools.package-data]` 增加 `"semantica.workbench"` 一行（静态、目录 JSON、策略与迁移文件）。
  2. `semantica/workbench/__init__.py` 与 `__main__.py`：只暴露 `main`（`python -m semantica.workbench` 也能启动），顶层不做重量级导入。
  3. `semantica/workbench/settings.py`：配置的取值顺序是**环境变量 > 工作区配置文件 `<工作区根>/workspace.yaml` > 内置默认**（环境变量前缀 `SEMANTICA_WORKBENCH_`）：工作区根目录、监听主机与端口、来源允许根（默认 `<工作区根>/sources`）、预算总上限 `budget_cap` 与币种 `currency`、单价表 `pricing`（按模型的输入/输出 token 单价）、对话模型与本地决策模型的地址；默认只监听回环地址；未知键报错而不是静默忽略。
  4. `semantica/workbench/cli.py`：用仓库已有的 `click`；选项 `--host`、`--port`、`--workspace`、`--no-browser`；启动前检测前端产物，缺失时进入仅接口模式并打印构建说明；惰性导入 `app.create_app` 与服务器。
  5. `uv lock` 重新生成 `uv.lock`，检查差异为纯新增；`uv pip install -e ".[workbench]"`。
- **Files**: `pyproject.toml`、`uv.lock`、`semantica/workbench/__init__.py`、`semantica/workbench/__main__.py`、`semantica/workbench/settings.py`、`semantica/workbench/cli.py`、`tests/workbench/test_cli.py`。
- **Parallel?**: 否——这是其余子任务的前提。
- **Notes**: 可选依赖缺失时的守护：没有安装 `workbench` 组而调用入口，要给出明确的安装指引而不是 `ImportError` 堆栈。`test_cli.py` 断言 `--help` 成功且进程未导入内核的重量级模块（用 `python -X importtime` 或 `sys.modules` 差集断言）。
- **验证**: `semantica-workbench --help` 在干净 shell 中 1 秒内返回；`uv lock --check` 通过；`pytest tests/workbench/test_cli.py -q` 通过。

### Subtask T002 – 应用壳：`create_app()`

- **Purpose**: 一个所有后续工作包都往里挂路由的应用壳，且挂路由时**不需要改本文件**。
- **Steps**:
  1. `semantica/workbench/app.py`：`create_app(settings)` → FastAPI 应用；生命周期里打开工作区（WP02 之前只做目录与身份配置的占位检查，WP02 接管存储）；全局异常处理输出统一错误形态 `{"error": {"code", "message", "details"}}`。
  2. 主机校验中间件：`Host` 不是回环地址或 `localhost[:port]` → 403；跨源请求的 `Origin` 不是自身来源 → 拒绝。两者都不进审计（审计由 WP03 引入，本包只需保证这两个失败不会走到任何审计写入）。
  3. 内容安全策略：所有页面响应带 `Content-Security-Policy`，只允许同源的脚本、样式与连接，禁止加载任何远程资源；页面响应不带 `Access-Control-Allow-Origin: *`。
  4. 静态挂载：`semantica/workbench/static/index.html` 存在时挂载到 `/`（HTML 回退到前端路由）；不存在时页面路径返回 503 与一段固定的构建说明 JSON，`/api/*` 照常。
  5. `semantica/workbench/routes/__init__.py`：**自动发现** `routes/*.py` 中暴露 `router` 的模块并按模块名排序注册；发现失败要抛错，不静默跳过。
  6. `semantica/workbench/routes/meta.py`：`GET /api/health`（无鉴权）——存活、三项能力的可用性（本体序列化、SHACL 校验、本地决策模型：探测其 `/health`，短超时）、是否已配置身份、是否有前端产物。
  7. 鉴权接线点：`app.py` 通过**惰性导入**使用 `semantica.workbench.auth.current_identity`（WP03 交付）；该模块暂缺时受保护端点返回 503（fail-closed），`/api/health` 不受影响。
  8. 两个启动接线点写进 `create_app` 的生命周期，按名字惰性调用、模块暂缺时跳过：`semantica.workbench.db.connection.open_workspace(settings)`（WP02 交付：打开或初始化工作区数据库）与 `semantica.workbench.auth.bootstrap(settings)`（WP03 交付：首次启动生成预置身份的密钥并打印一次）。这样 WP02、WP03 不需要改 `app.py`。
- **Files**: `semantica/workbench/app.py`、`semantica/workbench/routes/__init__.py`、`semantica/workbench/routes/meta.py`、`tests/workbench/test_app_skeleton.py`。
- **Parallel?**: 与 T003 并行（不同文件）。
- **Notes**: 不要在 `app.py` 里写任何业务路由。默认监听地址只能是回环地址；配置成 `0.0.0.0` 时启动要拒绝并说明原因（C-007）。
- **验证**: `pytest tests/workbench/test_app_skeleton.py -q`：换 `Host` 头 403；跨源 403；页面响应带内容安全策略；无前端产物时页面路径 503 且 `/api/health` 200；自动发现能挂上一个测试用的路由模块。

### Subtask T003 – 打包清单与「源码包 → wheel → 解包」断言

- **Purpose**: 包内静态与数据文件不进源码分发包就不会进 wheel——用解包断言兜住，而不是相信配置看起来对。
- **Steps**:
  1. `semantica/workbench/.gitignore` 只写 `static/`。
  2. `MANIFEST.in` 新增一行，把 `semantica/workbench/` 下的静态、JSON、YAML、SQL 文件纳入源码分发包（与既有的两行风格一致）。
  3. `tests/workbench/test_packaging.py`：在临时目录里放一个伪造的 `semantica/workbench/static/index.html` 与一个数据文件 → `python -m build --sdist` → 解包 → 从解包目录 `python -m build --wheel` → 解包 → 断言入口脚本、静态文件、数据文件、迁移目录都在 wheel 里；再删掉伪造文件确认测试会因为没有它们而失败（变异验证）；`uv lock --check`。
- **Files**: `semantica/workbench/.gitignore`、`MANIFEST.in`、`tests/workbench/test_packaging.py`。
- **Parallel?**: 与 T002 并行。
- **Notes**: 构建可能较慢，测试打上 `packaging` 标记并在默认运行中包含（本包的退出标准依赖它）；如果仓库已有同类测试的辅助函数，复用它而不是复制。wheel 里**不含**工作台页面是预期的（发布不接入，NFR-007 如实标为受阻）——测试只验证「本地构建后数据文件齐全」。
- **验证**: `pytest tests/workbench/test_packaging.py -q` 通过；注释掉 `MANIFEST.in` 的新行后该测试必须变红。

### Subtask T004 – 守卫一：上游零改动

- **Purpose**: 让「相对约定基线，允许清单之外没有任何路径被改动」成为一条会失败的检查。
- **Steps**:
  1. `tests/workbench/guard/baseline.json`：写死基线提交号 `5795ba505800a65343704a1c8daeb8a7125a7f03` 与允许清单（见上文）。
  2. `tests/workbench/guard/test_upstream_untouched.py`：比对**已提交的树**——`git diff --name-status <基线> HEAD`（新增文件一旦提交就在其中，绕不过去）；任何不在允许清单内的路径都失败，错误信息列出路径。不检查工作区的未提交改动与未跟踪文件（I-7：比对对象是已提交的树，不受未提交改动影响；开发者的本地文件不该让守卫变红）。
  3. 变异验证：在临时目录里对允许清单外的路径造一个改动，调用同一个判定函数，断言它报告该路径。
- **Files**: `tests/workbench/guard/baseline.json`、`tests/workbench/guard/test_upstream_untouched.py`。
- **Parallel?**: 是——与 T002、T003、T005 互不相干。
- **Notes**: 比对的是**已提交的树**与写死的基线，不看工作区的未提交改动；新增文件只要提交了就会被比对到。基线号只在这个文件里出现一次。
- **验证**: `pytest tests/workbench/guard/test_upstream_untouched.py -q` 通过；把允许清单改空后必须变红（当前分支有 `kitty-specs/**`、两份 `.kittify` 文件与三处既有文件的改动）。

### Subtask T005 – 守卫二：分层导入门与测试基座

- **Purpose**: 对 Semantica 内部模块的导入只允许出现在适配层；并为后续测试提供统一基座。
- **Steps**:
  1. `tests/workbench/guard/test_layering.py`：遍历 `semantica/workbench/**/*.py`，用 `ast` 找出所有 `import semantica.<非 workbench 子模块>` 与 `from semantica.<非 workbench 子模块> import …`，只允许出现在 `semantica/workbench/kernel/` 之下；惰性导入（函数体内的）同样算。
  2. 变异验证：对一个内存中构造的越界导入样例调用同一个判定函数，断言它被报告。
  3. `tests/workbench/conftest.py`：临时工作区夹具（`tmp_path` 下的工作区根、隔离的环境变量）、TestClient 工厂（注入设置）、子进程重启辅助（WP02 的重启测试会复用）。
- **Files**: `tests/workbench/guard/test_layering.py`、`tests/workbench/__init__.py`、`tests/workbench/guard/__init__.py`、`tests/workbench/conftest.py`。
- **Parallel?**: 是。
- **Notes**: 判定逻辑写成纯函数（输入源码与路径，输出违规列表），测试与变异验证都调用它。导入门同时拒绝 `importlib.import_module("semantica.…")` 这类字面量动态导入（能识别的都识别）。
- **验证**: `pytest tests/workbench/guard -q` 通过；在 `app.py` 里临时加一行 `from semantica.core import x` 必须使测试变红（改完撤回）。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
uv lock --check
pytest tests/workbench/test_cli.py tests/workbench/test_app_skeleton.py -q
pytest tests/workbench/test_packaging.py -q
pytest tests/workbench/guard -q
semantica-workbench --port 8765 --no-browser &   # 手动冒烟：curl -s localhost:8765/api/health
```

既有测试不受影响：`pytest tests/test_python_support_policy.py -q`（依赖与 Python 版本策略）必须仍然通过。

## Risks & Mitigations

- **`uv.lock` 未同步使持续集成的锁文件检查失败** → 改完 `pyproject.toml` 立刻 `uv lock`，并把 `uv lock --check` 写进测试。
- **入口模块顶层导入重量级依赖拖慢 `--help`** → 惰性导入 + `test_cli.py` 的导入差集断言。
- **包数据或清单漏项导致 wheel 里没有数据文件** → 解包断言（T003）兜住，不靠目测配置。
- **守卫写成恒真** → 每道守卫都有变异验证；评审时先看变异验证是否真的会红。
- **后续工作包不断改 `app.py` 挂路由** → 路由自动发现；评审时若发现 `app.py` 被改，要求说明为什么不能做成新增路由文件。

## Definition of Done

- [x] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [x] `pytest tests/workbench/test_cli.py tests/workbench/test_app_skeleton.py tests/workbench/test_packaging.py tests/workbench/guard -q` 全绿。
- [x] `uv lock --check` 与 `pytest tests/test_python_support_policy.py -q` 通过。
- [x] 上游零改动：相对基线，允许清单之外的改动数为 0。
- [x] 提交信息符合 Conventional Commits；没有真实企业名、真实单号。
- [x] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `git diff 5795ba505800a65343704a1c8daeb8a7125a7f03 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'` 只出现三处既有文件，且改动范围与上文一致。
2. 两道守卫的变异验证各自真的会红（评审者自己跑一次）。
3. `semantica-workbench --help` 的耗时与导入列表。
4. 没有前端产物时的 503 文案是否给出了可照做的构建说明。
5. `uv.lock` 的差异是否为纯新增。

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
- 2026-11-29T15:32:00Z – zcode – Started implementation in the lane-a worktree (profile python-pedro loaded; tests written before code for every subtask).
- 2026-11-29T15:58:00Z – zcode – T001–T005 implemented; 52 tests green. Both guards proven on the real tree: a kernel import appended to app.py turned the layering guard red (reverted → green); the upstream-untouched guard caught a stray tool log (kitty-ops/…) which was removed in 65863389.
- 2026-11-29T16:14:00Z – zcode – Quality gate: ruff diff-scoped check: 0 issues, exit 0; black/isort/flake8 clean; mypy clean (15 files); pytest tests/workbench: 52 passed; smoke on the real server (API-only 503 with build hint, Host/Origin spoof → 403, CSP present); clean venv install of [workbench] + `semantica-workbench --help` OK; `uv lock --check` passes with the CI-pinned uv 0.13.7; requirements-ci.txt freshness unchanged. Supply-chain check for the new extra: fastapi/starlette/uvicorn are already in the repo's dependency set and lock (PyPI only, no lifecycle scripts, versions unchanged). Deviations recorded in reasons-canvas.md. Implementation complete, ready for review.
- 2026-11-29T16:40:00Z – zcode – Review cycle 1 returned four blocking findings (feedback file review-feedback-1.md). All fixed in 5a8763b0: framework 404/405 now use the error envelope (handler on starlette's base class, body assertions added); SEMANTICA_WORKBENCH_ROOT honoured by the entry point again (regression test); conftest gains the autouse env-isolation fixture and subprocess restart helpers (child_env/start_child/wait_for_line); dead workspace_file replaced by a used helper. Non-blocking findings applied: websocket scopes checked too, 403 carries CSP/nosniff, strict Host parsing + duplicate-header rejection, probe without redirects and robust to non-HTTP replies, proxy_headers=False, no browser in API-only mode, narrow ImportError handling, static-root files served before SPA fallback, JSON charset=utf-8, CSP literal pinned in tests, _builder residue removed, allow-list narrowed to the mission directory, docstrings. Deviations recorded in reasons-canvas.md (tomlkit pin, text lock check, packaging redundancy). Quality gate: ruff diff-scoped check: 0 issues, exit 0; black/isort/flake8/mypy clean; pytest tests/workbench: 77 passed; real-server smoke confirmed the envelopes and headers. Ready for review (cycle 2).
- 2026-11-29T17:14:00Z – zcode – Review cycle 2: conditional pass; all four cycle-1 blocking findings independently reproduced as fixed. Conclusions for the cycle-1 sub-items that cycle 2 found only partly done: (12) pyproject comment — fixed in 2b0e261a; (13) charset on successful responses — fixed via a default response class; (11) browser positive case — added with a synchronous timer stub (the old assertion was vacuous). Cycle-2 findings handled in 2b0e261a: malformed/overlong page paths fall back to the shell instead of 500 (mutation-verified), unhandled 500s set CSP/nosniff themselves, fastapi.testclient skipped inside the fixture again (guard tests run without the extra), wait_for_line drains stderr, Settings kept picklable (plain dicts; read-only by convention, documented), whitespace-only SEMANTICA_WORKBENCH_ROOT falls back to the default, web_stack() typed without Any, CLI tests moved to test_cli.py, no-CORS-header and NOT_FOUND-code assertions added. Not done, by decision: none. Note: mypy is clean only with --ignore-missing-imports (PyYAML ships no stubs in this environment; same as the rest of the repository). Quality gate: ruff diff-scoped check: 0 issues, exit 0; black/isort/flake8 clean; pytest tests/workbench: 77 passed; uv lock --check exit 0. Ready for review (cycle 3).
- 2026-11-29T17:35:00Z – zcode – Review cycle 3 (final verification): conditional pass, no blocking findings; the three cycle-2 medium items reproduced as fixed. Its remaining findings closed in d14e2311 (tests only, app.py unchanged): the no-CORS-header assertion now sends an Origin (verified: adding a CORS '*' middleware turns it red); traversal payloads that really reach the page fallback (parent file, encoded dot segments, symlink inside static/ pointing outside) assert the shell is served and nothing outside is read (verified: removing the containment check turns them red); without the optional web stack the suite skips instead of erroring (importorskip before imports, FastAPI as a type-only import, CLI tests skip first); wait_for_line uses read1, fails as soon as the child exits and joins the stderr drain; regression tests for pickling/deep-copying Settings and for a whitespace-only SEMANTICA_WORKBENCH_ROOT. Gate: pytest tests/workbench: 81 passed (with the web stack); ruff diff-scoped check: 0 issues, exit 0; black/isort/flake8 clean; mypy clean with --ignore-missing-imports. WP01 approved; its lane stays as-is until the mission merge (lanes are consolidated by `spec-kitty merge`; dependent lanes rebase onto lane-a).
- 2026-11-30T06:14:53Z – zcode – Lane-a consolidated on the mission branch (`kitty/mission-ontology-workbench-01M8K940`, fast-forwarded `0734e044` → `7e85a67c`) and merged into `feature/ontology-workbench` with the true merge `5a6fb5ae` (33 lane commits from WP01–WP05; parents `e9533d53` + `7e85a67c`), so `d14e2311` stays reachable from the target. `spec-kitty merge` was not usable for this partial merge: it iterates every lane in `lanes.json` and exits on the first one without a branch (lane-f), and requires every work package to reach done. DoD ticked against `5a6fb5ae` in the main checkout: `pytest tests/workbench/test_cli.py tests/workbench/test_app_skeleton.py tests/workbench/test_packaging.py tests/workbench/guard -q` → 95 passed; `pytest tests/test_python_support_policy.py -q` → 14 passed; `uv lock --check` exit 0 (uv 0.7.3); full suite 1044 passed. Board: approved (2026-11-29, `review-cycle-3.md`) → done (`4973aabe`, actor `merge`, no force).

---

### Updating Status

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task <WPID> --to <status>` to change WP status.
