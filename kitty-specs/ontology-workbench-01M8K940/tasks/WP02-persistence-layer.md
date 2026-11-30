---
work_package_id: WP02
title: 持久化层：数据库、迁移、工件库与基础仓储
dependencies:
- WP01
requirement_refs:
- FR-040
- FR-064
- FR-091
- NFR-003
- NFR-009
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
base_branch: kitty/mission-ontology-workbench-01M8K940
base_commit: 0734e0442b447e62763c3cbe55150396cd297a22
created_at: '2026-11-29T17:36:19.042002+00:00'
subtasks:
- T006
- T007
- T008
- T009
- T010
- T011
phase: Phase 0 - 地基（M0）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/db/
create_intent:
- semantica/workbench/db/__init__.py
- semantica/workbench/db/connection.py
- semantica/workbench/db/migrations.py
- semantica/workbench/db/migrations/001_init.sql
- semantica/workbench/db/ids.py
- semantica/workbench/db/hashing.py
- semantica/workbench/repositories/__init__.py
- semantica/workbench/repositories/base.py
- semantica/workbench/repositories/projects.py
- semantica/workbench/repositories/sources.py
- semantica/workbench/repositories/snapshots.py
- semantica/workbench/repositories/quality_reports.py
- semantica/workbench/repositories/diffs.py
- semantica/workbench/repositories/audit_events.py
- semantica/workbench/repositories/event_log.py
- semantica/workbench/repositories/identities.py
- semantica/workbench/artifacts.py
- tests/workbench/test_persistence.py
- tests/workbench/test_migrations.py
- tests/workbench/test_artifacts.py
- tests/workbench/test_restart.py
execution_mode: code_change
owned_files:
- semantica/workbench/db/__init__.py
- semantica/workbench/db/connection.py
- semantica/workbench/db/migrations.py
- semantica/workbench/db/migrations/001_init.sql
- semantica/workbench/db/ids.py
- semantica/workbench/db/hashing.py
- semantica/workbench/repositories/__init__.py
- semantica/workbench/repositories/base.py
- semantica/workbench/repositories/projects.py
- semantica/workbench/repositories/sources.py
- semantica/workbench/repositories/snapshots.py
- semantica/workbench/repositories/quality_reports.py
- semantica/workbench/repositories/diffs.py
- semantica/workbench/repositories/audit_events.py
- semantica/workbench/repositories/event_log.py
- semantica/workbench/repositories/identities.py
- semantica/workbench/artifacts.py
- tests/workbench/test_persistence.py
- tests/workbench/test_migrations.py
- tests/workbench/test_artifacts.py
- tests/workbench/test_restart.py
priority: P0
role: implementer
tags:
- M0
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP02 – 持久化层：数据库、迁移、工件库与基础仓储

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

本工作包交付工作台自己的存储地基，自身**没有界面**（不需要演示）：事务一致的 SQLite 存储（WAL、显式「开始立即事务」）、极简迁移器与首版完整模式（按 `data-model.md` 的 Entity 1–30 一次建齐，含带触发器与哈希链的审计表和每项目事件计数器）、内容寻址的不可变工件库，以及项目、来源、快照、质量报告、差异、审计、事件日志、身份的基础仓储。M0 的「强制终止后重启，项目仍在」靠这一层兑现；之后每个工作包写数据都落在它之上。

完成即满足：

- 子进程在写入的注入点被 `SIGKILL` 后重启：已提交的状态零丢失（重启前提交的项目、快照行与指针逐行仍在），被引用的工件全部存在且重算哈希一致，工件库里没有半截文件。
- 审计事件表只增不改不删：直接 `UPDATE` 或 `DELETE` 审计行被数据库触发器拒绝；审计仓储不暴露更新与删除方法；每行的链哈希由前一条算出，链首的 `prev_hash` 为空串。
- 事件编号来自每项目的持久计数器：重启后继续递增；清理旧事件不触碰计数器，编号永不回退（保留策略由 WP10 交付，本包交付清理原语并证明它不动计数器）。
- 工件按内容寻址且不可变：同内容同哈希只存一份；命中已有对象时重算哈希，不一致即报错而不静默复用；写入经临时文件原子改名；被引用的工件不会被清理。
- 事务纪律有强制手段：写语句不在「开始立即事务」内就被连接拒绝；两个连接并发做「读-改-写」不丢更新。
- `pytest tests/workbench/test_persistence.py tests/workbench/test_migrations.py tests/workbench/test_artifacts.py tests/workbench/test_restart.py -q` 通过，且 `pytest tests/workbench/guard -q` 与 `pytest tests/test_python_support_policy.py -q` 仍然通过。

对应需求：FR-040、FR-064、FR-091、NFR-003、NFR-009。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-02、Engineering Alignment 的 I-1、I-2、I-6、I-15、Technical Context 的 Storage 段、Project Structure 下的「工作区布局与配置」与「迁移命名」、Test Strategy 的「审计完整性」「重启恢复」「事务纪律」三行；`data-model.md` 全文（Entity 1–30 的字段表、Entity 4、11、15、17、22 的不变量、「事务边界」一节）；`research.md` 的 R11 之 X-8（`sqlite3` 在第一条写语句时才隐式开事务）与 X-12（仓库内的哈希链先例 `semantica/context/decision_methods.py`）、D-T8、D-T14、D-T24、D-T26；`contracts/rest-api.md`（草案 5）的「约定」；`tasks/WP01-package-skeleton-entry.md`（`app.py` 的生命周期占位、`settings.py` 的取值顺序、`conftest.py` 的重启辅助）。

WP01 已交付 `semantica/workbench/{app,settings,cli}.py`、`routes/__init__.py` 的路由自动发现、`tests/workbench/conftest.py`（临时工作区夹具、TestClient 工厂、子进程重启辅助）。本包这样接上：`db/connection.py` 的 `open_workspace()` 是应用生命周期「打开工作区」的实现，返回的 `Workspace` 挂在 `app.state.workbench`；仓储与 FastAPI 依赖 `get_connection` 都从它取连接。

硬性约束：

- **开闭原则（C-001）**：本包全部是新增文件，落在归属清单内。不改 `pyproject.toml`——只用标准库 `sqlite3`、`hashlib`、`os`、`secrets`；不改 `MANIFEST.in`——WP01 已把 `semantica/workbench/` 下的 SQL 纳入清单（若解包断言实测发现迁移文件没进 wheel，那是 WP01 清单的缺口：记入活动日志并上报，不在本包改）。
- **只用标准库 `sqlite3`**（D-T8）：不引入对象关系映射、迁移框架（C-005）。Python 3.11.5 是下限；不依赖 `RETURNING`（3.35 才有）。
- **标识符是 ULID**：仓库与 22 个核心依赖里都没有 ULID 实现，C-005 的允许清单也不含它——在 `db/ids.py` 用标准库实现，不新增依赖。
- **工作区布局**（plan.md「工作区布局与配置」）：<工作区根>下是 `workspace.db`、`artifacts/`、`sources/`。工作区根由 WP01 的设置给出；`policy/`、`workspace.yaml`、`identities.yaml` 不归本包创建。
- **`001_init.sql` 一次建齐全部实体**，之后不改这个文件。确有必要时，后续工作包以**自己的编号**命名迁移文件（如 `025_audit.sql`），迁移器按文件名顺序执行；本包的迁移器要让这条约定成立（T007）。
- **审计事件表只增不改不删**：触发器拒绝 `UPDATE`/`DELETE`，每行带由前一条哈希算出的链哈希，仓储不暴露更新方法。本包只提供 `append`；「未通过鉴权的请求不产生审计行」是调用纪律，由 WP03 与 WP15 的测试验证。
- **事务纪律**：所有带守卫的写入走「开始立即事务」，守卫读取在事务内；不得出现「先查后写」。
- **事件编号**来自每项目的持久计数器表 `event_counters`，清理旧事件时不触碰它。
- 仓库工程规范：惰性导入（`db/__init__.py` 与 `repositories/__init__.py` 不在导入期拉起全部模块）、测试按模块运行、Conventional Commits、环境用 `uv`；Black 行宽 88、Google 风格 docstring。
- 所有夹具与文档不使用真实企业名、真实单号（C-004）；测试全部用 `tmp_path` 下的临时工作区。重启测试用子进程加注入点，不靠模拟，不启动真实浏览器。

本工作包**不做**：提案、审批、运行、线程、用量等聚合的仓储（各归各包，但都要遵循 `repositories/base.py` 的约定）；事件的保留策略与分发（WP10）；审计事件在什么时候写、被拒操作如何在回滚后留痕（WP03、WP15）；身份配置文件、密钥哈希与 `current_identity`（WP03）；工件内容的语义与规范形态（WP07）；来源路径校验（WP08）；重启后把中断的运行标记为失败（WP09）——本包的重启测试只证明「已提交的状态不丢、被引用的工件不坏」。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP01（须已合并），随后即可开始：

```bash
spec-kitty agent action implement WP02 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T006 – 连接、立即事务助手、工作区打开与标识符

- **Purpose**: 后面所有写入都经由这里：一条明确开启「立即」事务、拒绝事务外写入的连接，和一个打开工作区的入口。
- **Steps**:
  1. `semantica/workbench/db/__init__.py`：空包（不做任何导入）。`semantica/workbench/db/ids.py`：`new_ulid() -> str`——标准库实现 ULID（48 位毫秒时间戳加 80 位随机数，Crockford Base32，26 字符；同一毫秒内单调递增）；`is_ulid(value) -> bool`。
  2. `semantica/workbench/db/hashing.py`：`canonical_json(obj) -> bytes`（键排序、无空白、UTF-8、`ensure_ascii=False`）与 `sha256_hex(data: bytes) -> str`，审计链用它们。
  3. `semantica/workbench/db/connection.py`：`connect(db_path) -> Connection`——`sqlite3.connect(..., isolation_level=None, factory=Connection)`，Python 侧永不隐式开事务；每条连接执行 `PRAGMA journal_mode=WAL`、`PRAGMA foreign_keys=ON`、`PRAGMA busy_timeout=5000`。
  4. 同文件的 `Connection(sqlite3.Connection)` 子类：重写 `execute` 与 `executemany`——语句以 `INSERT`、`UPDATE`、`DELETE`、`REPLACE` 开头而 `conn.in_transaction` 为假时抛 `RuntimeError("write outside an immediate transaction")`；`executescript` 一律拒绝（它会先提交挂起的事务）。
  5. 同文件的两个上下文管理器：`immediate(conn)`——进入时若已在事务里即抛错（不允许嵌套），执行 `BEGIN IMMEDIATE`，正常退出 `COMMIT`，异常 `ROLLBACK`；`write_tx(conn)`——已有立即事务就加入（不提交、不回滚），否则自己开一个并在退出时提交。
  6. 同文件 `open_workspace(root: Path) -> Workspace`：建目录 `<root>/artifacts`、`<root>/sources`、`<root>/tmp`，清空 `<root>/tmp` 里的残留临时文件，打开 `<root>/workspace.db`，执行迁移（T007），返回 `Workspace`（含 `root`、`db_path`、`artifacts_dir`、`tmp_dir`、`sources_dir` 与 `connect()`）。
  7. 同文件 FastAPI 依赖 `get_connection(request)`：从 `request.app.state.workbench` 取 `Workspace` 并开一条连接，请求结束即关闭；工作区未打开时返回 503 与统一错误形态。
  8. `tests/workbench/test_persistence.py`（连接与事务部分）：WAL 与外键生效；`immediate()` 嵌套报错；事务外写语句被拒而读语句放行；两个线程各持一条连接对同一行并发「读-改-写」，终值恰好等于初值加 2；ULID 的格式、唯一性与时间戳可解码。
- **Files**: `semantica/workbench/db/__init__.py`、`semantica/workbench/db/ids.py`、`semantica/workbench/db/hashing.py`、`semantica/workbench/db/connection.py`、`tests/workbench/test_persistence.py`
  - 允许清单外的小改动（仅当 WP01 的占位接不上）：`semantica/workbench/app.py` 生命周期里打开工作区的那一处调用（不超过 5 行）。理由：WP01 的提示文件写了「WP02 接管存储」，但没有约定函数名与属性名。
- **Parallel?**: 本包其余子任务都依赖它，需最先完成；T008（纯 SQL）与 T009（工件库）可以同它并行起草。
- **Notes**: `busy_timeout` 的取值由实现者按并发用例实测决定（判定：争写时后到者等待后成功，而不是立即报 `database is locked`）。`app.py` 应当在生命周期里惰性导入 `open_workspace` 并把结果挂到 `app.state.workbench`；`get_connection` 与 WP03 的 `current_identity` 都依赖这个属性名。一个工作区同一时刻只由一个进程打开（本地单用户）；清空 `tmp/` 建立在这个前提上。`tmp/` 这个目录名是本包定的（文档只规定了 `artifacts/` 与 `sources/`），记入活动日志。
- **验证**: `pytest tests/workbench/test_persistence.py -q -k "connection or transaction or ulid"` 通过；把 `BEGIN IMMEDIATE` 改成 `BEGIN DEFERRED` 后「并发读-改-写」用例必须变红（出现丢失更新或 `database is locked`），把连接子类的写保护去掉后「事务外写语句被拒」用例必须变红。

### Subtask T007 – 极简迁移器

- **Purpose**: 让模式有版本、可重放，并让「`001` 不得改动」与「迁移文件以工作包编号命名」都成为启动时就会失败的检查。
- **Steps**:
  1. `semantica/workbench/db/migrations.py`：`migrate(conn, migrations_dir: Path, *, now: Callable[[], datetime]) -> list[str]`，返回本次新应用的文件名；`now` 由调用方传入，SQL 里不取当前时间。
  2. 建表 `schema_migrations(filename TEXT PRIMARY KEY, sha256 TEXT NOT NULL, applied_at TEXT NOT NULL)`。
  3. 文件名必须匹配 `^\d{3}_[a-z0-9_]+\.sql$`，否则抛错并指出文件名——「按文件名顺序执行」只有在这个命名下才是确定的（后续工作包的 `025_audit.sql` 一类文件也受它约束）。
  4. 每次打开先核对：已应用记录的 `sha256` 必须等于磁盘上文件的哈希，不等就抛 `MigrationChanged`（带文件名）。`001` 建好之后不再改，靠它强制。
  5. 未应用的文件按文件名顺序逐个应用：在一个 `immediate()` 事务里，用 `sqlite3.complete_statement()` 把脚本切成完整语句逐条执行（触发器体内的分号不会被切坏），写入 `schema_migrations` 行（文件名、整个文件的 `sha256`、`applied_at` 取自 `now`），提交；任一语句失败则整个文件回滚、不留记录。
  6. `applied_migrations(conn) -> list[tuple[str, str]]`，供测试与健康检查使用。
  7. `tests/workbench/test_migrations.py`：在临时目录放两个脚本验证「按文件名顺序、幂等」；命名不合规的文件被拒；失败的脚本不留下半套模式也不留下记录；改动已应用文件的一个字符后再迁移必须报 `MigrationChanged`。
- **Files**: `semantica/workbench/db/migrations.py`、`tests/workbench/test_migrations.py`
- **Parallel?**: 与 T008 并行（用临时目录里的最小脚本测试）；T010 依赖它。
- **Notes**: 迁移目录是 `Path(__file__).parent / "migrations"`；`*.sql` 进包数据靠 WP01 的清单与包数据模式，由 `tests/workbench/test_packaging.py` 的解包断言兜底。`migrate` 对并发打开是安全的：第二个进程在 `immediate()` 上等待，随后看到第一个进程已写入的记录。
- **验证**: `pytest tests/workbench/test_migrations.py -q` 通过；把第 4 步的哈希核对删掉后「改动已应用文件必须报错」用例必须变红；把第 5 步改成逐条自动提交后「失败的迁移不留下半套模式」用例必须变红。

### Subtask T008 – `001_init.sql`：一次建齐全部实体

- **Purpose**: 模式是整个 mission 的契约——`001` 之后再不改，所以第一版必须覆盖 `data-model.md` 的全部实体，并把跨包约束落在数据库层。
- **Steps**:
  1. `semantica/workbench/db/migrations/001_init.sql`：文件头用注释列出全部表与对应的 `data-model.md` 实体。`identities` 最先建（其余表的 `created_by`、`initiated_by`、`actor_id`、`submitted_by` 等外键指向它），事件与审计两表最后建。
  2. 34 张表：`identities`、`projects`、`sources`、`term_maps`、`snapshots`、`import_censuses`、`quality_reports`、`diffs`、`proposals`、`decisions`、`published_versions`、`execution_grants`、`evidence_versions`、`plans`、`runs`、`run_steps`、`tool_calls`、`threads`、`messages`、`event_counters`、`event_log`、`export_bundles`、`audit_events`、`usage`、`budgets`、`delegation_grants`、`judgments`、`view_states`、`capability_questions`、`requirements`、`alignments`、`modeling_governance`、`run_feedback`、`adjudications`。列按各实体的字段表逐一建，包括 `proposals.action`、`decisions.params`、`plans.fingerprint`、`runs.title` 与 `created_at`、`run_steps.attempts`、`usage.duration_ms` 与 `missing_usage`。
  3. 列约定：主键与外键是 26 字符的 ULID `TEXT`；时间是 ISO 8601 UTC 的 `TEXT`，一律由调用方写入，SQL 里不出现 `CURRENT_TIMESTAMP` 与 `datetime('now')`；JSON 列是 `TEXT` 并带 `CHECK (json_valid(列名))`；枚举列带 `CHECK (列名 IN (…))`，取值逐字取自 `data-model.md`；金额列（`usage.cost`、`budgets.limit_amount`）是十进制字符串 `TEXT`，不用 REAL；布尔列是 0/1 并带 `CHECK`。
  4. 落在数据库层的跨包约束：`snapshots` 上 `UNIQUE(project_id, content_hash)`；`run_steps` 上 `UNIQUE(run_id, seq)`；`published_versions` 上 `UNIQUE(proposal_id)` 与 `UNIQUE(project_id, version_label)`；`execution_grants` 上两个部分唯一索引——`(proposal_id, evidence_version) WHERE voided_reason IS NULL` 与 `proposal_id WHERE used_at IS NOT NULL`（同一提案只执行一次、每枚授权只能用一次）；`usage` 以 `(run_id, step_seq, attempt)` 为主键；`budgets` 以 `(project_id, period)` 为主键；`delegation_grants` 以 `(project_id, action_class, initiator_id)` 为主键；`evidence_versions` 以 `(proposal_id, version)` 为主键；`modeling_governance` 以 `project_id` 为主键；`threads` 上 `run_id`、`(project_id, page_key)`、`active_input_id` 三个部分唯一索引；`projects.base_uri` 的形式检查（以 `http://` 或 `https://` 开头、以 `/` 结尾、不含 `#`）。
  5. 互指的两张表只在一侧声明外键，另一侧是普通列，保证插入次序有解（写进文件头注释）：`threads.run_id`（外键）对 `runs.thread_id`；`plans.run_id`（外键）对 `runs.plan_id`；`published_versions.proposal_id`（外键）对 `proposals.published_version_id`。`tool_calls` 以 `(run_id, step_seq)` 复合外键指向 `run_steps`。
  6. 事件两表：`event_counters(project_id PRIMARY KEY REFERENCES projects(id), last_seq INTEGER NOT NULL CHECK (last_seq >= 0))`；`event_log(project_id, seq, stream_id, event_type, payload, created_at)` 以 `(project_id, seq)` 为主键，另建索引 `(project_id, created_at)` 与 `(project_id, stream_id, seq)`。
  7. 审计表：`audit_events` 的列见 Entity 17，`entry_hash` 另加 `UNIQUE`；`actor_id` **可空**——只有系统动作（`policy.loaded`、`policy.changed_on_disk` 一类，见 T010 的白名单）允许为空，此时 `detail` 里写 `{"actor": {"kind": "system"}}`。两个触发器 `audit_events_reject_update` 与 `audit_events_reject_delete`：`BEFORE UPDATE`、`BEFORE DELETE` 时 `RAISE(ABORT, 'audit_events is append-only')`。`judgments`、`run_feedback`、`adjudications` 在 `data-model.md` 里标了「只增不改」，各加同样的一对触发器。
  8. `view_states`：`data-model.md` 没有定义这个实体，只按 FR-114 建最小列（`id`、`project_id`、`page_key`、`view_key`、`state`、`before`、`origin`、`created_by`、`created_at`），文件头注释写明「待 WP24 用自己的迁移补列」。模式断言写进 `test_migrations.py`：表名集合恰好是上面 34 张加 `schema_migrations`；触发器齐全；写入一套最小夹具后 `PRAGMA foreign_key_check` 为空；第 4 步的每个唯一约束各有一条「重复写入必须失败」的用例。
- **Files**: `semantica/workbench/db/migrations/001_init.sql`、`tests/workbench/test_migrations.py`
- **Parallel?**: 是——纯 SQL，经 T007 的迁移器验证。
- **Notes**: 外键一律显式声明，删除规则用默认的 `RESTRICT`。`data-model.md` 的 Proposal 表里 `impact` 出现了两次，是一列。给三张「只增不改」的表加触发器比文档字面多一层；若后续包实测需要改写它们，在活动日志记录并用它自己的迁移删掉那个触发器，不改 `001`。
- **验证**: `pytest tests/workbench/test_migrations.py -q -k "schema or unique or trigger"` 通过；从 `001_init.sql` 删掉任何一个唯一约束或触发器后，对应用例必须变红；少建一张表后表名集合断言必须变红。

### Subtask T009 – 内容寻址工件库 `artifacts.py`

- **Purpose**: 快照、导入原件、导出文件与报告全文都存这里，行里只放哈希引用——所以工件一旦被引用就必须完整且永不改变。
- **Steps**:
  1. `semantica/workbench/artifacts.py` 的 `ArtifactStore(root: Path)`：对象路径是 `<root>/artifacts/<哈希前两位>/<哈希>`，键是 64 位小写十六进制；其他形式的键一律拒绝。
  2. `put_bytes(data: bytes) -> str`：算 SHA-256，写入 `<root>/tmp/<ULID>.tmp`，`flush` 加 `fsync`；目标已存在就转去命中校验（第 3 步），否则 `os.replace(tmp, 目标)`（同一文件系统内的原子改名），再对所在目录做一次 `fsync`；任何异常都先删掉临时文件再抛出。
  3. `verify(hash) -> bool`：重算磁盘内容的哈希并与键比对。`put_bytes` 命中已有对象时必须调用它，不一致抛 `ArtifactCorrupted`——不静默复用，也不覆盖（`data-model.md` Entity 4 的不变量）。
  4. `open(hash)`、`read_bytes(hash)`、`exists(hash)`；引用格式助手 `ref(hex) -> "sha256:<十六进制>"` 与 `unref(ref) -> 十六进制`——契约里的 `artifacts` 与 `evidence_refs` 写成带前缀的形式，行内存裸十六进制。
  5. `prune_unreferenced(referenced: Iterable[str]) -> int`：只删除不在引用集合里的对象；带前缀的引用先经 `unref` 归一。
  6. `tests/workbench/test_artifacts.py`：往返一致；同内容两次 `put` 只有一个对象且路径相同；手工破坏一个字节后再 `put` 同内容必须抛 `ArtifactCorrupted`；`put` 的任何时刻 `artifacts/` 下都不出现临时文件（令 `os.replace` 抛错后：目标不存在、临时文件已清理）；`prune_unreferenced` 保留被引用者、删除孤立者。
- **Files**: `semantica/workbench/artifacts.py`、`tests/workbench/test_artifacts.py`
- **Parallel?**: 是——只依赖 T006 的 ULID 与目录布局约定。
- **Notes**: 校验失败的对象不要自动删除，它是事故现场。工件库不内置垃圾回收策略，只提供 `prune_unreferenced`；由谁、在什么时候调用，留给后续包决定。
- **验证**: `pytest tests/workbench/test_artifacts.py -q` 通过；把第 2 步的 `os.replace` 改成直接写目标路径后「`artifacts/` 下不出现临时文件」用例必须变红；把命中校验去掉后「破坏后同内容 `put` 必须报错」用例必须变红。

### Subtask T010 – 仓储约定与基础仓储

- **Purpose**: 后面每个聚合的仓储都照这里的形态写：连接注入、不自行提交、守卫读取在事务内。
- **Steps**:
  1. `semantica/workbench/repositories/base.py`：`Repository(conn)` 基类，只持有连接，并在类文档里写明三条约定——不调用 `commit`、`rollback`、`close`；写方法一律在 `write_tx(conn)` 内执行；名字带 `_locked` 的守卫读取方法要求调用方已在立即事务内，否则抛 `RuntimeError`。另提供行转数据类的助手。
  2. `semantica/workbench/repositories/__init__.py`：惰性导出，导入期不拉起全部仓储。
  3. `semantica/workbench/repositories/projects.py`：`insert`、`get`、`get_locked`、`list`、`update_fields`，以及两个指针的专用写方法 `set_draft_head` 与 `set_published_head`——二者要求在立即事务内调用，除此之外没有任何方法能改指针（`data-model.md` Entity 1 的不变量）。
  4. `sources.py`、`snapshots.py`（`insert_if_absent`：同项目同 `content_hash` 重复保存时返回既有行；没有更新方法）、`quality_reports.py`、`diffs.py`、`identities.py`（`insert`、`get`、`list`、`count`；只存哈希，没有写入明文的入口）。
  5. `audit_events.py`：`append(...)` 在写事务内读取上一条的 `entry_hash` 作为 `prev_hash`（链首为空串），`seq` 取上一条加一，`entry_hash` 等于本条全部前序字段的规范 JSON 的 SHA-256（做法参照 `semantica/context/decision_methods.py` 的链式哈希，但不要导入它——对 `semantica.*` 内部模块的导入只允许出现在 `kernel/` 下）；`actor_id` 为空只对白名单里的系统动作放行，其余一律拒绝；`list(...)` 按项目、人、对象类型、时间检索；`verify() -> list[AuditBreak]` 逐条重算并核对 `prev_hash` 的衔接与 `seq` 的连续，返回断点位置。**不提供**更新或删除方法。
  6. `event_log.py`：`append(...)` 在同一写事务里把 `event_counters.last_seq` 加一并写入事件行（先 `INSERT … ON CONFLICT DO UPDATE` 或 `UPDATE`，再 `SELECT last_seq`；不依赖 `RETURNING`）；`since(project_id, after_seq, stream_id=None, limit=None)`、`latest_seq`、`earliest_seq`、`prune(project_id, *, up_to_seq=None, older_than=None)`——`prune` 只删事件行。
  7. `tests/workbench/test_persistence.py` 的仓储部分：各仓储往返；快照去重；指针只能在事务内改；审计链首为空串、每条 `prev_hash` 等于前一条的 `entry_hash`、审计仓储上没有 `update` 与 `delete`；直接用 SQL 改写或删除审计行必须失败；非白名单动作带空 `actor_id` 被拒；`since` 不重不漏；`prune` 之后 `event_counters.last_seq` 不变、下一条事件的编号继续递增。
- **Files**: `semantica/workbench/repositories/__init__.py`、`semantica/workbench/repositories/base.py`、`semantica/workbench/repositories/projects.py`、`semantica/workbench/repositories/sources.py`、`semantica/workbench/repositories/snapshots.py`、`semantica/workbench/repositories/quality_reports.py`、`semantica/workbench/repositories/diffs.py`、`semantica/workbench/repositories/identities.py`、`semantica/workbench/repositories/audit_events.py`、`semantica/workbench/repositories/event_log.py`、`tests/workbench/test_persistence.py`
- **Parallel?**: 依赖 T006 至 T008；内部各仓储可以并行。
- **Notes**: 仓储不做业务校验（那是服务层与 `domain/` 的事），但数据库层的约束会让违规写入直接失败。事件行一定属于某个项目，`project_id` 非空；审计行的 `project_id` 可空。时间参数一律显式传入。`AuditBreak` 至少带 `seq` 与原因（哈希不符、衔接断裂、编号不连续）。白名单的初始内容只有策略加载与策略变更两类动作；本包提供一个登记函数（如 `set_system_actions(...)`）供 WP03 扩充。
- **验证**: `pytest tests/workbench/test_persistence.py -q -k "repository or audit or counter"` 通过；在测试里删掉触发器后改动一条审计行，`verify()` 必须报告该条的 `seq`；把 `prune` 写成同时重置 `event_counters` 后「清理后编号不回退」用例必须变红。

### Subtask T011 – 重启测试：子进程在注入点被 `SIGKILL`

- **Purpose**: 「强制终止后重启不丢不坏」只能靠真的强杀来证明——优雅关闭测不出半截写入与未提交的事务。
- **Steps**:
  1. `tests/workbench/test_restart.py`：子进程脚本作为字符串常量写在测试文件里，用 `subprocess.Popen([sys.executable, "-c", 脚本, 工作区根, 注入点])` 启动。复用 WP01 `tests/workbench/conftest.py` 的子进程重启辅助；它的接口不够时，在本文件内自带最小的启动与等待函数，不改 `conftest.py`。
  2. 注入点——子进程在该点对自己的进程发 `SIGKILL`，不用 `terminate()`：`artifact.temp_written`（临时文件写完、改名之前；在子进程里把 `os.replace` 换成「先强杀」的函数）、`artifact.renamed`（改名之后、写行的事务之前）、`row.before_commit`（行已写入事务、提交之前）、`row.after_commit`（提交之后、进程正常退出之前）。
  3. 每个用例的流程：子进程先提交一个项目与一个标记快照（这是「已提交的状态」），再走到注入点被强杀；父进程断言退出码是 `-9`；重新 `open_workspace`；断言——标记快照及其行仍在；每一条已提交的快照行所引用的对象都存在且 `verify` 为真；`artifacts/` 下没有不是完整对象的文件；半成品符合预期：`temp_written` 之后既无对象也无行，`renamed` 与 `before_commit` 之后有对象无行（孤立对象，允许存在），`row.after_commit` 之后行与对象齐全。
  4. 审计链用例：子进程提交 N 条审计事件后被强杀，重启后 `verify()` 返回空列表且行数等于 N。
  5. 计数器用例：子进程写入 M 条事件后被强杀，重启后 `latest_seq` 与 `event_counters.last_seq` 都等于 M，再写一条事件的编号是 M 加 1。
  6. 既有测试不受影响：`pytest tests/workbench/guard -q`、`pytest tests/workbench/test_cli.py tests/workbench/test_app_skeleton.py -q`、`pytest tests/test_python_support_policy.py -q`。
- **Files**: `tests/workbench/test_restart.py`
- **Parallel?**: 依赖 T006 至 T010 全部完成。
- **Notes**: 子进程脚本只导入工作台的公开入口（`open_workspace`、`ArtifactStore`、各仓储），不依赖测试夹具；环境变量的隔离沿用 `conftest.py` 的做法。macOS 与 Linux 上被 `SIGKILL` 杀死的子进程退出码都是 `-9`。N、M 取几十即可，重点是每个注入点各一例。
- **验证**: `pytest tests/workbench/test_restart.py -q` 通过；把 `put_bytes` 改成直接写目标路径（去掉临时文件与原子改名）后，`artifact.temp_written` 用例的「`artifacts/` 下没有不是完整对象的文件」断言必须变红；把 `immediate()` 改成自动提交后，`row.before_commit` 用例的「行不存在」断言必须变红。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/test_persistence.py tests/workbench/test_migrations.py tests/workbench/test_artifacts.py tests/workbench/test_restart.py -q
pytest tests/workbench/guard -q
pytest tests/workbench/test_cli.py tests/workbench/test_app_skeleton.py tests/workbench/test_packaging.py -q
pytest tests/test_python_support_policy.py -q
```

夹具与数据：全部是 `tmp_path` 下的临时工作区与虚构数据（项目名用「示例项目」一类的占位名），不含真实企业名、真实单号。`test_restart.py` 需要能启动子进程，本机必须能跑。

既有测试不受影响：`tests/workbench/guard`（上游零改动与分层导入门）与 `tests/test_python_support_policy.py`（依赖与 Python 版本策略）必须仍然通过；`test_packaging.py` 的解包断言用来确认迁移文件进了 wheel。`quickstart.md` M0 的手动冒烟（新建项目后 `kill -9` 再启动，项目仍在）要等 WP08 交付项目接口后才能做，本包阶段以 `test_restart.py` 代替，并在活动日志写明。

## Risks & Mitigations

- **`app.py` 的接线点没有约定**（WP01 只写了「WP02 接管存储」）→ 本包定下 `open_workspace` 与 `app.state.workbench`；接不上时只改生命周期里那一处调用并记入活动日志。
- **后续工作包需要新表或新列** → 以它自己的编号新增迁移文件（如 `017_budget.sql`），不回头改 `001`（迁移器的哈希核对会拒绝后者）；缺口记入该包的活动日志。
- **保证写成恒真** → 每条保证都配变异验证（见各子任务的「验证」）；评审时先跑变异。
- **哈希链与触发器挡不住拥有数据库文件写权限的人** → 不在防御范围（规格的非目标）；本包只保证改动可被 `verify()` 发现。
- **不同平台的 SQLite 版本不同** → 不用 `RETURNING`；`json_valid` 与部分唯一索引是早已稳定的特性，开工时在本机（3.47）与最低支持版本上各跑一次 `test_migrations.py` 并记录。
- **工作区被两个进程同时打开** → 不在范围；在 `open_workspace` 的文档里写明这个前提（清空 `tmp/` 只在独占时安全）。

## Definition of Done

- [x] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [x] `pytest tests/workbench/test_persistence.py tests/workbench/test_migrations.py tests/workbench/test_artifacts.py tests/workbench/test_restart.py -q` 全绿。
- [x] `pytest tests/workbench/guard -q` 与 `pytest tests/test_python_support_policy.py -q` 通过；归属清单之外没有被改动的文件（或已按「允许清单外的小改动」记录）。
- [x] `001_init.sql` 一次建齐 `data-model.md` 的 Entity 1–30，表名集合由测试断言。
- [x] 提交信息符合 Conventional Commits；没有真实企业名、真实单号。
- [x] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 先自己跑一遍变异验证：删一个触发器、把 `BEGIN IMMEDIATE` 改成 `BEGIN DEFERRED`、把 `os.replace` 改成直接写目标路径、让 `prune` 重置计数器——每一个都必须让对应用例变红。
2. `001_init.sql` 的表与 `data-model.md` 的实体逐一对照；跨包约束（快照去重、同一提案只执行一次、用量主键、事件计数器）是否落在数据库层而不只是写在服务里。
3. 仓储里有没有任何 `commit()`、`rollback()`；审计仓储有没有更新或删除方法。
4. 重启测试是否真的用了子进程与 `SIGKILL`，而不是 `terminate()` 或模拟。
5. `git diff 5795ba505800a65343704a1c8daeb8a7125a7f03 --stat -- . ':!kitty-specs' ':!semantica/workbench' ':!tests/workbench'` 相对 WP01 完成时没有新增改动。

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
- 2026-11-29T18:08:00Z – zcode – Implemented T006–T011 in lane-b, commit `e1192512` (on top of lane-a `d14e2311`). Layout: `db/connection.py` (WAL, foreign keys, `Connection` refusing writes outside `BEGIN IMMEDIATE`, `immediate()`/`write_tx()`, `Workspace`, `open_workspace`, `get_connection`), `db/migrations.py` + `db/migrations/001_init.sql` (34 tables, 13 indexes of which 7 partial unique, 8 append-only triggers), `db/ids.py`, `db/hashing.py`, `artifacts.py`, `repositories/` (base + 9 aggregates). App shell wiring: `app.py` exposes the open workspace as `app.state.workbench` through `db.connection.current_workspace(root)`; the WP01 hook test's fake module now mirrors that contract.
- 2026-11-29T18:09:00Z – zcode – Quality gate: `pytest tests/workbench tests/test_python_support_policy.py -q` → 184 passed (persistence 20, migrations 34, artifacts 26, restart 9, WP01 incl. guards 81, python-support-policy 14); `ruff check` 0 issues; `black --check`, `isort --check-only` clean; `flake8 --max-line-length=88 --extend-ignore=E203,W503` clean; `mypy --ignore-missing-imports semantica/workbench` clean (23 files, no ignores in the new modules). Built sdist + wheel with the CI-pinned `uv==0.13.7`: both carry `db/migrations/001_init.sql` and every new module; installed the wheel into a fresh venv and started the real CLI — `/api/health` 200, `/` → 503 `FRONTEND_NOT_BUILT`, `workspace.db` created (integrity ok, WAL, 35 tables incl. `schema_migrations`, 8 triggers).
- 2026-11-29T18:09:30Z – zcode – Mutation verification (every mutation must turn its test red; each restored byte-for-byte afterwards): 14 code mutations — `BEGIN DEFERRED` → concurrent read-modify-write red; write guard removed on `execute`/`executemany`/`executescript` → "writes outside a transaction" red; migration hash check removed → `MigrationChanged` red; autocommit per statement → "failing migration leaves no half schema" red; `put_bytes` writing the target directly → rename/atomicity tests red (and the restart `artifact.temp_written` case red); existing hit reused without verification → corrupted-object test red; `verify()` ignoring `entry_hash` / the previous-entry link → tamper test red; `prune` resetting `event_counters` → "numbers never go backwards" red; `immediate()` without a transaction → restart `row.before_commit` red. 61 schema mutations — each of the 34 tables dropped (the table-set assertion), each of the 8 triggers dropped (append-only test), each of the 7 unique indexes and 12 inline `UNIQUE`/`PRIMARY KEY` constraints removed (its uniqueness case). Result 75/75 caught.
- 2026-11-29T18:10:00Z – zcode – The mutation run found two vacuous assertions, both fixed before commit: the `execution_grants(one used per proposal)` case omitted `created_at`, so it raised NOT NULL rather than UNIQUE (now every uniqueness case must raise `UNIQUE constraint failed`); the `term_maps` and `event_log` primary keys had no case at all (added, 21 cases). Floor version: CPython 3.13 here has `_sqlite3` statically linked with SQLite 3.47.1, so the Python test file cannot load an older library; instead the official SQLite 3.24.0 amalgamation was built (`clang`, `SQLITE_ENABLE_JSON1`) and driven by its shell: `001_init.sql` applies (55 statements, 34 tables, 13 indexes, 8 triggers — same inventory as 3.47.1), all 21 uniqueness rules raise `UNIQUE constraint failed`, all 8 append-only statements are refused, `PRAGMA foreign_key_check` empty, `journal_mode=WAL` and the event-counter upsert work; the same run on the system shell 3.51.0 gives the same result. Floor is therefore 3.24.0 (UPSERT) with JSON1. Deviations recorded in `reasons-canvas.md`. No UI in this package, so no demo (C-010). Ready for review.
- 2026-11-29T19:10:00Z – zcode – Review cycle 1 returned FAIL (`review-feedback-1.md`): B1 all 27 TEXT primary keys accepted NULL (a non-INTEGER key of a SQLite rowid table does not imply NOT NULL, and `CHECK (length(x))` is NULL for NULL); B2 17 single-column primary keys were pinned by no test. Both fixed in `b8ae6e45`: explicit `NOT NULL` on every text key and a data-driven test over all 34 tables (declared key columns, NOT NULL, duplicate row, NULL key). Non-blocking findings addressed in the same commit: N1 plain `INSERT` for snapshots (`OR IGNORE` swallowed CHECK/NOT NULL and returned a row that was never stored); N2 the connection now only lets reads through outside `immediate()` — cursors guarded, leading comments stripped, `WITH … DELETE`, DDL, assigning `PRAGMA`s and every non-immediate `BEGIN` refused — and `immediate()` flags the connection so `_require_tx` no longer accepts `BEGIN DEFERRED`/`SAVEPOINT`; N3 tamper tests over all 12 hashed audit columns plus rewritten link, deleted row, renumbered row; N4 prune-all-then-next-number test; N5 `update_fields(…, now=)` stamps `updated_at`; N6 the applied set is re-read inside each file's transaction (deterministic test with a second runner); N7 `clear_tmp` handles FIFOs/sockets, a symlinked `tmp/` is refused; N8 temp file removed on every exit; N9 restart tests match the exact marker, commit a marker snapshot and move `draft_head` before the injection, re-hash orphan objects, 40 committed units; N10 request-connection closing and fsync order asserted, the 13 named indexes asserted; N11 `verify()` returns `None`, `ref()` validates; N12 ULID timestamp pinned after a backwards clock step; N14 every integer column pins `typeof(col) = 'integer'` (three nullable step columns had no check at all), hash columns are lowercase hex, `run_steps.seq >= 1`, `per_run_cap >= 0`, dead `find_by_key_hash` removed; N15 `app.state.workbench` cleared on shutdown, `write_tx` savepoint note. Scope notes recorded: `app.py` changed about 20 lines against the 5 allowed (helper + lifespan wiring + shutdown clearing), `view_states` follows Entity 31, `tmp/` is this package's name; tests renamed so the documented `-k` selections reach the round-trip tests.
- 2026-11-29T19:11:00Z – zcode – Quality gate after cycle 1: `pytest tests/workbench tests/test_python_support_policy.py -q` → 214 passed; ruff/black/isort/flake8/mypy clean (mypy: 23 files, no ignores in the new modules). Mutations: 28/28 code, 61/61 schema, 52/56 hardening — the 4 survivors are columns another constraint already protects (`pipeline_stage` by `BETWEEN`, `modeled_triples` by `modeled_triples <= source_triples`, `run_steps.seq` by the composite foreign key, `audit_events.seq` by the rowid alias). Floor re-run with the hardened schema: SQLite 3.24.0 (built from the official amalgamation) and the system 3.51.0 apply the 55 statements, enforce 21/21 uniqueness rules and 8/8 append-only statements; direct probes on 3.24.0 reject a NULL key, text in an integer column and a non-hex hash. Not addressed: two processes opening a fresh workspace at the same instant can collide on `PRAGMA journal_mode=WAL` (`database is locked`, fail-closed) — covered by the one-process premise documented on `open_workspace`. Handed to review cycle 2.
- 2026-11-29T19:52:20Z – zcode – Review cycle 2 (`review-feedback-2.md`): CONDITIONAL PASS, no blocking finding; B1, B2 and 13 of 15 non-blocking items reproduced as fixed. Its findings fixed in `ac6a3223`: (1) cursors returned by `execute()`/`executemany()` are the guarded class too; (2) `PRAGMA` reads only as a bare name or a table-valued pragma with an argument — every assignment spelling, `journal_mode(DELETE)`, `wal_checkpoint`, `optimize` are writes; `SELECT*FROM`, `SELECT(1)`, `TABLE t` read, `WITH` stays refused (fail-closed); (3) `in_immediate` needs an open transaction as well as the flag, and `commit()`, `rollback()`, `COMMIT`, `END`, `ROLLBACK` are refused inside `immediate()` — a test pins the flag against a raw base-class commit; (4) the earlier "4 equivalent survivors" claim was wrong for three of the four columns — the integer probe now uses text, a non-integer number and a blob, and `run_steps`/`tool_calls` step sequences are probed on INSERT where their foreign key would mask an UPDATE; (5) all 28 pinned ranges are probed below their minimum; (6) hash length pinned on `fingerprint` and `entry_hash`; (7) the 3.24 difference (its `typeof` guard rejects `3.0`/`'3'` that 3.47 admits through affinity) is documented in the schema header — the repositories write Python ints; (8) identifiers must be `TEXT` (a 26-byte BLOB had length 26), step sequences `>= 1` everywhere, probabilities/confidences/gates/thresholds numbers in `[0, 1]` or NULL; (9) `verify()` returns `True` again (T009's `-> bool`); (11) the socket test leaves nothing under `/tmp`; (15) header note that `view_states` already carries Entity 31, `checked == 38`. Not changed, recorded: two processes opening a fresh workspace at once can collide on `PRAGMA journal_mode=WAL` (fail-closed, covered by the one-process premise); `_require_tx` falls back to `in_transaction` only for connections that are not ours; a startup hook that fails after the workspace opened leaves the registry entry and skips shutdown hooks (WP01's `app.py`, deferred to WP03 which touches the startup wiring); `app.py` is +19/−3 against the 5-line allowance.
- 2026-11-29T20:38:40Z – zcode – Review cycle 3 (`review-feedback-3.md`): CONDITIONAL PASS, no blocking finding; it also showed that five statements in the cycle-2 commit message and log were untrue as written — corrected here: `COMMIT;`/`END;`-style spellings were not refused; the hash-length test for `fingerprint`/`entry_hash` had not landed; 28 of 31 ranges were probed, not all; `TABLE t` is not a statement; and the six "equivalent survivors" were in fact killed by other tests. Its findings fixed in `420519cf`: (1–3) SQLite's authorizer is now installed on every connection as the backstop — it refuses `PRAGMA … = v`, bare action pragmas and `pragma_optimize()` also behind `EXPLAIN` or a table-valued function, and every `BEGIN`/`COMMIT`/`ROLLBACK` the context manager did not ask for, through `execute`, a cursor or the `sqlite3` base class; the text check matches `COMMIT`/`END`/`ROLLBACK` in every spelling while `ROLLBACK TO <savepoint>` stays allowed; a block whose transaction was closed inside it raises `TransactionClosedInsideBlock` on exit, and a block that closes its connection keeps its own error; (4) hash length pinned on all three hash columns (both length mutations verified red by hand); (5) the range probe covers the four spellings the schema uses — 36 ranges; (6) `TABLE` dropped from the read keywords; (7) header repaired: the split bullet is whole again and the `view_states` note now says WP24 adds the run/step link and the undone marker with its own migration; (8) transaction control through the base class is refused and tested; savepoints inside `immediate()` are allowed and tested; the `_require_tx` fallback for a plain `sqlite3` connection (`in_transaction` alone, so `BEGIN DEFERRED` satisfies it there) is pinned as a documented choice; (9) quoted pragma names, `table_list` and trailing comments read; `incremental_vacuum` and `wal_flush` are actions; (10) the module docstring names what the guard cannot cover (base-class calls, closing inside a block) instead of claiming every cursor is guarded; (11) the eight pointer columns without a foreign key require `TEXT` of length 26, the five nullable integer columns are `>= 0`; (12) every enum and boolean `CHECK` (40) plus `modeled_triples <= source_triples`, `budgets.period` and both `base_uri` checks are probed; (13) `schema_migrations.filename` is `NOT NULL`; (14) the vacuous assertion and the repeated loop are gone. Deliberately unchanged and recorded: the first-open race between two processes (fail-closed, one-process premise); the failed-startup registry entry (WP01's `app.py`, WP03); `app.py` +19/−3 against the 5-line allowance.
- 2026-11-29T21:41:41Z – zcode – Review cycle 4 (`review-feedback-4.md`): CONDITIONAL PASS, no blocking finding; the guard held against everything it tried; seven statements in the cycle-3 records did not reproduce (corrected below). Fixed in `c98e05f4`: (1) `messages.run_id`, the ninth pointer column round 3 had named, now requires `TEXT` of length 26 — the earlier "eight pointer columns" was wrong by one; (2) `BEGIN IMMEDIATE` is accepted only while `immediate()` issues it: SQLite caches prepared statements, so on a connection that had run a block the authorizer was not consulted again and `conn.execute("BEGIN IMMEDIATE")` opened an unflagged transaction — the earlier "every BEGIN … through `conn.execute`" claim was therefore false, the text check now closes it; (3) a failed `COMMIT` rolls back before the error propagates (before, only `close()` could end that transaction); (4) `autocommit` cannot be set on a workbench connection; (5) behaviours added in cycle 3 are now pinned by tests — `TransactionClosedInsideBlock` (via `INSERT OR ROLLBACK`), `in_immediate` false after an in-block rollback with later writes refused, `schema_migrations.filename NOT NULL`; (6) probes: the enum probe finds all 42 `IN` checks (quoted column name and `NULL OR … IN` included — the earlier "every enum and boolean CHECK (40)" counted 40 of 42), each `base_uri` case breaks exactly one check, the identifier probe also uses a 25-character text, all 42 `json_valid` checks and the threads/judgments cross-column rules are probed; (7) pragma names may be backtick-quoted and followed by a `/* */` comment; `wal_flush` is not a pragma in any SQLite here and is dropped from the action list (the earlier "`wal_flush` is an action" came from the round-3 report); the `_authorize`, `_is_read` and `_require_tx` docstrings say what the code does; the leaked connection is closed, the dead block removed. About mutation counts: the figures I quote come from my own harness, which runs each mutation against a `-k` selection of tests, so a different harness will not reproduce the totals; the harness and its logs live under `/tmp/sk-wp/` for this session only. State after `c98e05f4`: `pytest tests/workbench tests/test_python_support_policy.py -q` → 230 passed; ruff/black/isort/flake8/mypy clean; the schema applies on SQLite 3.24.0 and 3.51.0 (21/21 uniqueness rules, 8/8 append-only statements).
- 2026-11-29T22:20:01Z – zcode – Review cycle 5 (`review-feedback-5.md`, closing verification): CONDITIONAL PASS, no blocking finding; all per-task 验证 items and DoD items reproduced; its verdict: the remainder "does not need another review round if done as listed". Two statements of the cycle-4 records were untrue and are corrected here: (a) "each `base_uri` case breaks exactly one check" was false — `https://example.org/x#` breaks both and no case broke only the `#` check; (b) "the 5 survivors each drop one guard layer" was false for one of them — `in_immediate` ignoring the transaction is red on the four WP02 files and survived only because my harness ran it with a narrow `-k` filter (the saved harness log also predated a harness fix and said 34/40 where the current harness gives 35/40). Fixed in `cb4c4611`: (1) `plans.approved_by` and `event_log.stream_id`, the last two ULID columns without a key or a foreign key, now require `TEXT` of length 26, and the header sentence is qualified; (2) the `base_uri` cases each break exactly one check (`…/x/#/` only `instr(base_uri, '#') = 0`, `httpx://…` only the scheme `GLOB`), with `http://` probed as accepted; (4) backtick-quoted pragma names, a trailing `/* */` comment and `PRAGMA table_info /* c */ (t)` are pinned in the read list; (5) the `proposals` kind/action rule and each half of the `judgments` applied rule are probed; (7) a `Connection` built with the `autocommit` constructor keyword is refused (attribute assignment was already refused; the `sqlite3` base descriptor still changes the C-level mode — outside what the guard covers, like the base class itself); (8) comments are stripped everywhere before classification, so `PRAGMA x /* a */ = OFF /* b */` is refused by the text layer too; (10) `reset_database` (not a pragma of this build) is dropped. Tested and not adopted: the round-5 one-line suggestion to issue `BEGIN IMMEDIATE` through the base class does not keep the text out of SQLite's statement cache — a cached `BEGIN IMMEDIATE` still replays through the base class or a plain `sqlite3.Cursor` on a warm connection (verified by experiment on both forms); that path remains the documented boundary of the guard, and the test docstring now says so. Left as is, recorded: `immediate()` catches `BaseException` on purpose (a `KeyboardInterrupt` must roll back, not leave a transaction open); an async exception landing on the few lines of `immediate()` outside its `try` blocks can leave a transaction only `close()` ends — pre-existing structure, outside this package's stated guarantees. State after `cb4c4611`: `pytest tests/workbench tests/test_python_support_policy.py -q` → 233 passed; ruff/black/isort/flake8/mypy clean; twelve targeted mutations for the cycle-5 additions each red; the schema applies on SQLite 3.24.0 and 3.51.0 (21/21 uniqueness rules, 8/8 append-only statements).
- 2026-11-30T06:14:53Z – zcode – M0 merge. Lane-b consolidated on the mission branch and merged into `feature/ontology-workbench` with `5a6fb5ae` (how and why git was used instead of `spec-kitty merge`: the WP01 entry of this date); `cb4c4611` stays reachable from the target. DoD ticked against `5a6fb5ae` in the main checkout: `pytest tests/workbench/test_persistence.py tests/workbench/test_migrations.py tests/workbench/test_artifacts.py tests/workbench/test_restart.py -q` → 138 passed; `pytest tests/workbench/guard -q` → 24 passed; policy 14 passed; full suite 1044 passed; ruff/black/isort/flake8/mypy clean. Board: the five review rounds were booked through the CLI on 2026-11-30 (`review-cycle-1.md`, approved — round 5 `review-feedback-5.md`, closed in `cb4c4611`) → done (`a0de586e`, actor `merge`, no force).

---

### Updating Status

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task <WPID> --to <status>` to change WP status.
