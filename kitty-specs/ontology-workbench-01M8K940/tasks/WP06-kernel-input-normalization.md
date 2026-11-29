---
work_package_id: WP06
title: 内核适配层：输入侧
dependencies:
- WP01
requirement_refs:
- FR-010
- FR-011
- NFR-001
- C-004
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T029
- T030
- T031
- T032
- T033
phase: Phase 1 - 内核适配与数据驱动闭环（M1）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: semantica/workbench/kernel/
create_intent:
- semantica/workbench/kernel/__init__.py
- semantica/workbench/kernel/_gate.py
- semantica/workbench/kernel/identify.py
- semantica/workbench/kernel/normalize_in.py
- tests/workbench/kernel/__init__.py
- tests/workbench/kernel/conftest.py
- tests/workbench/kernel/test_identify.py
- tests/workbench/kernel/test_normalize_in.py
- tests/workbench/kernel/test_gate.py
execution_mode: code_change
owned_files:
- semantica/workbench/kernel/__init__.py
- semantica/workbench/kernel/_gate.py
- semantica/workbench/kernel/identify.py
- semantica/workbench/kernel/normalize_in.py
- tests/workbench/kernel/__init__.py
- tests/workbench/kernel/conftest.py
- tests/workbench/kernel/fixtures/input/**
- tests/workbench/kernel/test_identify.py
- tests/workbench/kernel/test_normalize_in.py
- tests/workbench/kernel/test_gate.py
priority: P1
role: implementer
tags:
- M1
- backend-only
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP06 – 内核适配层：输入侧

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

本工作包是适配层的第一块，只做一件事：在数据进入 Semantica 内核**之前**把它整理成内核能稳定处理的样子，并把「调用内核」这件事本身管起来。交付 `semantica/workbench/kernel/` 的包骨架（三个异常类型、契约数据类）、内核调用的单锁门、标识符铸造与输入归一化，以及把它们钉住的金标测试。纯后端、没有界面（不需要演示）。完成即满足：

- 金标夹具（中文类型与字段，含 `公司`/`人物` 这类会撞 IRI 的组合；数值字段分别含 `None` 与 `""`；关系名与字段名同名；抽取器产出的对象输入；每种类型 1 条的小样本）全部得到期望的标识与标签：类与属性各有合法、绝对、唯一的 IRI（G-1），没有任何兜底名属性、每个中文关系各对应一个独立的对象属性（G-2），原文都保留在 `label` 或 `source_names` 里（G-3）。
- 数值字段的数据类型不因 `None` 或空字符串变成字符串，两类被剔除的值分别计数（G-4）；同名冲突不抛错、按规则消歧并留下记录（G-5）；关系两端全部是规范类名（G-8）。
- 用能探测并发重叠的假内核做多线程调用，断言没有重叠（G-16）；把锁换成空操作后，同一个检测器必须报告重叠。
- 判别力成立：直接断言归一化输出里的集合型列表已排序去重；不少于 16 个哈希种子下输出一致；把排序步骤换成恒等函数后测试变红。
- `pytest tests/workbench/kernel/test_identify.py tests/workbench/kernel/test_normalize_in.py tests/workbench/kernel/test_gate.py -q` 通过；`pytest tests/workbench/guard -q` 仍然通过（没有在 `kernel/` 之外导入内核模块，没有改上游文件）。

对应需求：FR-010、FR-011、NFR-001、C-004。

## Context & Constraints

**先读**（都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的 IC-04、不变量 I-1 与 I-8，Test Strategy 的「输入侧归一化」「确定性哈希」「内核串行化」三行，风险 R-2、R-11、R-12；`contracts/kernel-adapter.md` 的「定位」「公开函数」（`normalize_entities_relationships`）、「规范形态」规则 1–4（输入侧要为它准备什么）、「保证」G-1…G-8 与 G-16、「失败形态」「测试夹具」；`research.md` 的 R1（C4–C9）、R2（本体字典形态）、R3（端到端探针）、R11 的 X-6、X-7、X-11，决策 D-T1…D-T4、D-T7，未解决问题 Q-07；`data-model.md` 的 Entity 1（`base_uri` 约束）与 Entity 3（TermMap）；`quickstart.md` 的 M1 第 1、2 步与命令块。

**已核实的内核缺陷与本包的兜底**（每条都要有对应的测试；上游即便日后修好，工作台行为不变）：

| 缺陷 | 内核行为（已核实） | 本包的兜底 | 测试 |
|------|--------------------|------------|------|
| R1 C4 / G-1、G-2、G-3 | 中文类名与属性名的 IRI 静默折叠成 `…/Entity`、`hasProperty`；同一类上的中文字段合并成一个属性 | 进入内核前把每个名字换成 ASCII 安全标识，原文进标签 | `test_no_iri_collision`、`test_no_fallback_names`、`test_labels_preserved` |
| R1 C5 | `urljoin` 在基址无结尾斜杠或带 `#` 时丢路径或片段 | 基址校验 + 字符串拼接铸 IRI，不用 `urljoin` | `test_identify.py` |
| R1 C6、R11 X-6 / G-4 | 一个 `None` 或一个 `""` 就把数值字段变成 `xsd:string` | 进入内核前剔除并分别计数 | `test_empty_values` |
| R1 C7 / G-5 | 重名直接抛 `ValidationError`，整次调用失败 | 生成前检测并按规则消歧 | `test_name_collisions` |
| R1 C9 / G-8 | 关系两端是原始类型名，与类名对不上（SHACL 里属性丢失的唯一原因） | 两端归一到规范类名 | `test_endpoints_normalized` |
| R11 X-11 / G-16 | 内核有进程级单例（进度追踪器），并发调用互相干扰 | 适配层内单锁串行化 | `test_gate.py` |

**接上什么**：WP01 已交付 `semantica/workbench/` 包骨架、`tests/workbench/conftest.py`（临时工作区夹具、TestClient 工厂）与两道守卫（上游零改动、AST 导入门）。本包只新增 `semantica/workbench/kernel/` 与 `tests/workbench/kernel/` 下的文件。本包交付的东西由谁消费：WP07 的 `canonicalize` 与 `run_quality` 消费 `NormalizedInput`；WP08 的生成服务调用 `normalize_entities_relationships`、`validate_base_uri`、`mint_iri`，并经 `_gate.py` 调用内核；WP13 的草稿编辑消费 `TermMap` 与 `mint_iri`；WP25 的导入同样经 `_gate.py`。

硬性约束：

- **导入门（I-8）**：`kernel/` 是唯一允许导入 `semantica.*` 内部模块的目录，没有例外。本包里只有检测「归一后重名」需要用到内核的命名规则（`semantica/ontology/naming_conventions.py` 的 `NamingConventions`）；`normalize_in.py` 的其余部分是纯 Python。不得修改 `semantica/ontology/` 下的任何文件。
- **开闭原则（C-001）**：全部是新增文件；不碰 `pyproject.toml`、`uv.lock`、`MANIFEST.in`。
- **工程规范（C-006）**：`kernel/__init__.py` 顶层不做重量级导入（`semantica.ontology` 只在函数内导入）；核心依赖不得增加（仓库测试钉死为 22 个）；测试按模块运行；提交信息用 Conventional Commits；过 pre-commit（black、isort、flake8、mypy）。
- **失败形态只有三类**：`InputRejected`（服务层转 400）、`KernelFailure`（500）、`CapabilityUnavailable`（503）。适配层不向服务层抛别的异常；本包只会用到前两种。
- **C-004**：夹具全部虚构（虚构的类型名、字段名、数值），不出现真实企业名、真实单号。
- **不改期望值去迁就内核**：金标测试变红时修适配层（R-2）。

**本工作包不做什么**：规范形态与内容哈希、质量断言、差异、导出（WP07）；生成、来源、快照与 REST 接口（WP08）；术语映射的持久化与人工维护（WP13）；在 `generate_from_data` 的输出上再断言一次 G-1…G-3（WP08）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP01（包骨架、测试基座与两道守卫），待它合并回 `feature/ontology-workbench` 后开始：

```bash
spec-kitty agent action implement WP06 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T029 – 适配层包骨架：异常、版本、契约数据类与测试基座

- **Purpose**: 后续每个适配层模块都从这里取异常与数据类；先把「唯一入口」立起来，并提供加载金标夹具、扫哈希种子、探测并发重叠的测试基座。
- **Steps**:
  1. `semantica/workbench/kernel/__init__.py`：模块文档写明「本目录是唯一允许导入 `semantica.*` 内部模块的地方，没有例外」。定义 `InputRejected`、`KernelFailure`、`CapabilityUnavailable`；`KernelFailure` 带 `kernel_version` 与 `repro`（复现参数）两个属性，服务层转成 500 时原样放进 `details`。
  2. 同一文件定义常量 `ADAPTER_VERSION`（初值由实现者定，如 `"0.1.0"`；此后适配层行为有任何变化都递增，并写进活动日志）与函数 `kernel_version()`：用标准库 `importlib.metadata` 读已安装分发包 `semantica-cn` 的版本，惰性调用，读不到时返回 `"unknown"` 而不是抛错。
  3. 同一文件定义契约数据类（`dataclasses`，不可变）：`TermEntry`（`kind`、`source_name`、`identifier`、`label`、`origin`）、`TermMap`（按 `(kind, source_name)` 索引 `TermEntry` 的只读映射，提供 `get()` 与 `entries()`）、`NormalizeOptions`（字段按 T032 的需要定，初始只需 `min_occurrences`，默认 2，与内核默认一致）、`NormalizedInput`（字段见 T032 第 6 步）。顶层不得导入 `semantica.ontology` 或 `rdflib`。
  4. `tests/workbench/kernel/__init__.py` 与 `conftest.py`：`load_input_fixture(name)`（读 `fixtures/input/<name>.json`，缺失时报错而不是返回空）、`object_inputs(records)`（把字典包装成抽取器风格的对象：属性访问与 `model_dump()` 各一种）、`run_with_hash_seed(seed, code)`（以 `PYTHONHASHSEED=<seed>` 起子进程执行并取回标准输出——该变量只在解释器启动时生效，所以必须用子进程）、`OverlapDetector`（记录同一时刻在临界区内的调用数，供 T030 使用）。
- **Files**: `semantica/workbench/kernel/__init__.py`、`tests/workbench/kernel/__init__.py`、`tests/workbench/kernel/conftest.py`。
- **Parallel?**: 否——其余四个子任务都依赖它。
- **Notes**: 数据类只放字段与类型，不放行为；行为都在 `identify.py`、`normalize_in.py` 里。`KernelFailure` 的消息必须能独立复现：内核版本、传入的参数、失败的是哪条保证。
- **验证**: `pytest tests/workbench/guard/test_layering.py -q` 通过，且 `python -c "import sys, semantica.workbench.kernel; assert 'semantica.ontology' not in sys.modules"` 成功——在 `kernel/__init__.py` 顶层临时加一行 `import semantica.ontology` 必须让它变红（改完撤回）。

### Subtask T030 – `_gate.py`：内核调用的单锁串行化

- **Purpose**: 内核有进程级单例，两个请求同时调用会互相干扰；一把锁把全部内核调用排成一队。
- **Steps**:
  1. `semantica/workbench/kernel/_gate.py`：模块级 `threading.RLock`（可重入——适配层的公开函数会互相调用）；提供上下文管理器 `kernel_call()` 与等价的装饰器 `serialized`。
  2. 模块文档写清锁的边界——**锁内只有内核调用本身**（从调用内核函数到它返回或抛错）；路径校验、内容指纹、数据库事务、工件写入、HTTP 响应组装全部在锁外。用 `try/finally` 保证异常时也释放。
  3. `tests/workbench/kernel/test_gate.py`：用 `conftest.py` 的 `OverlapDetector` 包一个会自旋一小段的假内核，16 个线程各调用 50 次，断言 `max_overlap == 1`、调用总数等于 16×50、没有异常。
  4. 变异验证：把 `_gate` 模块里的锁对象换成空操作（`monkeypatch`），同一个检测器必须报告 `max_overlap > 1`——证明检测器不是恒真的。
  5. 再加一条：被 `serialized` 装饰的函数抛错后锁已释放（随后另一次调用能立即进入）。
- **Files**: `semantica/workbench/kernel/_gate.py`、`tests/workbench/kernel/test_gate.py`。
- **Parallel?**: 是（只依赖 T029 的包存在）。
- **Notes**: 不要用「每项目一把锁」或进程池替代——单例是进程级的，锁也必须是进程级的。后续工作包（WP07、WP08、WP25）的每个内核调用都必须经过这里；评审时若发现直接导入内核模块并调用而不经 `_gate`，一律要求改。内核的多数构造器会把全局进度追踪器强制设为启用；服务进程里是否需要像仓库样例 `examples/epcis/walk_chain.py` 那样设置 `SEMANTICA_DISABLE_PROGRESS=1`，由实现者实测后决定，判定标准：服务端输出与接口响应里不出现进度条或追踪信息。
- **验证**: `pytest tests/workbench/kernel/test_gate.py -q` 通过；把 `_gate.py` 里的 `with _LOCK:` 整段删掉后该测试必须变红（改完撤回）。

### Subtask T031 – `identify.py`：ASCII 安全标识、标签映射与 IRI 铸造

- **Purpose**: 让每个类与属性得到合法、绝对、唯一的标识符，且不受基础 IRI 写法影响（FR-011）；中文原文不丢（FR-010）。
- **Steps**:
  1. `validate_base_uri(base_uri) -> str`：必须以 `http://` 或 `https://` 开头、以 `/` 结尾、不含 `#`；否则抛 `InputRejected`，消息写明缺哪一条。不含 `#` 的原因：已核实中文类名会在 `…/Entity` 这类路径上撞车，而带 `#` 或缺结尾斜杠时 `urljoin` 还会丢路径或片段（R1 C5）。
  2. `resolve_identifier(kind, source_name, terms) -> TermEntry`，顺序固定：(a) 术语映射里有人工条目 → 用它（人工为权威）；(b) 原名已是 ASCII → 取**内核归一化之后**的形式（类 PascalCase、属性 camelCase），这样内核不会再改写它，规范形态里的 `name` 与术语映射表一致；(c) 其余 → `Term_<8 位十六进制>`，`label` 为原文。哈希算法与输入由实现者定（建议 SHA-256，输入为 `kind` 与原文的 UTF-8 编码），判定标准：同一原名永远得到同一标识；不同原名几乎总是不同；前 8 位撞车时按确定性规则加长，而不是共用一个标识。
  3. `kernel_name_of(identifier, kind) -> str`：返回内核会把这个标识改写成的名字（调用内核的 `NamingConventions`）。本机实测：`Term_1a2b3c4d` 作为类名变成 `Term1a2b3c4d`、作为属性名变成 `term1a2b3c4d`，`Persons` 变成 `Person`。WP07 的 `canonicalize` 靠它把内核输出里的名字映射回适配层的标识；第 4 步靠它检测归一后重名。
  4. `mint_iri(base_uri, identifier) -> str`：先 `validate_base_uri`，再**字符串拼接** `base_uri + identifier`，不用 `urljoin`。标识符必须匹配 `[A-Za-z_][A-Za-z0-9_]*`（与 data-model Entity 3 一致），否则 `InputRejected`。
  5. `is_empty_value(value) -> bool`：只有 `None` 与空字符串 `""` 算空（D-T3）——`0`、`False`、空列表都是合法取值，剔掉会改变类型推断。规则放在这里，`normalize_in.py` 按它剔除并计数。
  6. 消歧 `disambiguate(entries, terms) -> list[TermEntry]`：(a) 关系类型与字段同名 → 关系类型保留原名，字段加 `_value` 后缀（D-T4）；(b) 类型名经内核规则归一后重名 → 按确定性规则消歧（具体后缀由实现者定，判定标准：结果只取决于原名集合，与输入顺序和哈希种子无关，再次运行得到同一结果）。检测「归一后重名」必须调用内核自己的 `NamingConventions.normalize_class_name` / `normalize_property_name`，不要另写一份近似规则——内核会把复数还原成单数，另写的规则多半漏掉它，于是适配层认为不重名而内核判重名，整次调用失败（R1 C7）。消歧产生的条目 `origin = "auto"`，由调用方写回术语映射表以保持稳定。
  7. `tests/workbench/kernel/test_identify.py` 逐条断言：标识符合法且稳定（同一原名调用 100 次结果相同）；`is_empty_value` 对 `None` 与 `""` 为真、对 `0`、`False`、`[]`、`"0"` 为假；`公司` 与 `人物` 得到两个不同的 `Term_…`，IRI 不同；ASCII 原名（如 `worksFor`、`person`）得到 `worksFor`、`Person`；标签等于原文；基址 `https://example.org/demo/` 与 `http://example.org/a/b/` 下标识相同、IRI 等于基址加标识；`https://example.org/demo`、`https://example.org/demo#`、`ftp://example.org/x/` 各自被拒；`Term_` 形如 `Term_[0-9a-f]{8}`；人工条目优先于自动条目。
- **Files**: `semantica/workbench/kernel/identify.py`、`tests/workbench/kernel/test_identify.py`。
- **Parallel?**: 是（与 T030 并行；T032 依赖它）。
- **Notes**: 待命名标识 `Term_xxxxxxxx` 之后的「待命名」告警在 WP07 的质量断言里产生，本包只负责形态稳定。`resolve_identifier` 不做 I/O、不读库：术语映射由调用方（WP08 的生成服务）装好后传入。`NamingConventions` 的构造器会把进度追踪器强制设为启用——调用前记下 `enabled` 的旧值、调用后还原。
- **验证**: `pytest tests/workbench/kernel/test_identify.py -q` 通过；把第 2 步的 (c) 改成「直接返回原名」后，`公司`/`人物` 那条用例必须变红（改完撤回）。

### Subtask T032 – `normalize_in.py`：对象转字典、空值剔除、端点归一、集合稳定

- **Purpose**: 实现契约的 `normalize_entities_relationships(data, terms, options) -> NormalizedInput`：数据驱动来源（数据集、实体—关系、图谱导出的字典）进入内核前的唯一通道。
- **Steps**:
  1. 对象转字典：实体与关系既可以是字典，也可以是抽取器产出的对象（属性访问或 `model_dump()`）；统一转成普通字典后再处理。
  2. 改名：类型名、关系类型、字段名逐个经 `resolve_identifier`（T031）换成标识；跑 `disambiguate` 处理同名冲突；新产生的自动条目放进 `NormalizedInput.auto_terms`。
  3. 剔除空值：按 `is_empty_value`（T031）剔除，字段值为 `None` 与 `""` 的都不进入内核，**分别计数**（R1 C6、R11 X-6），记到 `dropped_values`（每个字段一条：`identifier`、`none_count`、`empty_string_count`）。某字段的值全部被剔除时该字段不进入内核，并照常出现在计数里。
  4. 端点归一与「原始类型名不匹配」：每条关系的两端类型换成第 2 步得到的类标识（规范类名）。解析不了两端的关系不进入内核，计入 `unresolved_relationships`；两端类型在来源里存在、但出现次数低于 `min_occurrences` 而不会成为类的关系同样不进入内核（否则内核会留下值域指向不存在类的对象属性——C9 的另一个来源；内核的类门槛是「该类型的实体数不少于 `min_occurrences`」），并注明原因 `below_threshold`。
  5. 集合稳定：实现中一切用集合或字典累积的列表（每个标识的 `source_names`、`placeholder_terms`、`auto_terms`、`dropped_values`、`unresolved_relationships`）都经一个**单独命名的步骤** `stable_collections()` 做排序去重——它必须是一个可以被测试替换掉的函数。
  6. `NormalizedInput` 的字段（WP07 的 `run_quality` 与 WP08 的生成服务按这些名字取值）：`entities`、`relationships`（已转字典、已改名、已剔除空值）、`labels`（标识 → 原文）、`source_names`（标识 → 映射到它的原文列表）、`identifier_by_kernel_name`（内核名 → 适配层标识；类名首字母大写、属性名首字母小写，键空间不重叠）、`auto_terms`、`placeholder_terms`、`dropped_values`、`unresolved_relationships`、`options`。
  7. `tests/workbench/kernel/test_normalize_in.py`，测试名逐字取自契约的保证表：`test_no_iri_collision`、`test_no_fallback_names`、`test_labels_preserved`（G-1、G-2、G-3）、`test_empty_values`（G-4）、`test_name_collisions`（G-5）、`test_endpoints_normalized`（G-8）。前三条分两层断言：归一化结果本身（标识两两不同、没有 `hasProperty`/`Entity` 这类兜底名、原文在标签里），以及把归一化结果直接喂给内核 `OntologyEngine(version="1.0", use_speaking_iris=True, provider=None).from_data(...)` 之后的原始输出（类的 IRI 两两不同、属性 IRI 两两不同且不与类重合、每个中文关系各是一个对象属性）。
- **Files**: `semantica/workbench/kernel/normalize_in.py`、`tests/workbench/kernel/test_normalize_in.py`。
- **Parallel?**: 与 T030、T031 并行开始；第 2、4 步依赖 T031 的函数签名。
- **Notes**: 内核只在对象属性上做频次过滤（R1 C3）；数据属性的频次过滤与「一次性字段」在 WP07 的规范化里做，本包不做。`test_empty_values` 的判别点：数值字段（如年龄）的值是 `[30, None, 41]` 与 `[30, "", 41]` 时，内核推断出的类型都必须是 `xsd:integer`，两类计数分别是 1 和 0、0 和 1。`test_name_collisions` 用两份数据：关系类型与字段同名；`Person` 与 `Persons` 并存——两份都不得抛错。`test_endpoints_normalized` 另加一例：关系指向一个只出现一次、而门槛是 2 的类型——该关系不进入内核，且在 `unresolved_relationships` 里带着 `below_threshold`。测试里调用内核是允许的（AST 导入门只扫描 `semantica/workbench/**/*.py`）。
- **验证**: `pytest tests/workbench/kernel/test_normalize_in.py -q` 通过；把第 3 步的空字符串剔除去掉后 `test_empty_values` 必须变红（改完撤回）。

### Subtask T033 – 金标夹具与判别力：把缺陷钉成会失败的测试

- **Purpose**: 没有一组能复现缺陷的数据，上面的保证只是声明；把 R3 的探针（当时未入库、无法重放——research.md 的 Q-07）变成可重放的回归测试，并证明这些测试在缺陷出现时真的会红。
- **Steps**:
  1. `tests/workbench/kernel/fixtures/input/`（全部虚构；每个数据集一个 `<name>.json`，配一个 `<name>.expected.json` 写明期望的标识、标签、计数）：
     - `zh_types_fields`：中文类型与字段，含 `公司`/`人物`；术语映射里带一条人工同义合并（两个原文 → 同一个标识），使某个 `source_names` 列表有两个元素。
     - `numeric_with_empty`：数值字段分别含 `None` 与 `""`。
     - `name_collisions`：关系名与字段名同名；`Person` 与 `Persons` 并存。
     - `extractor_objects`：抽取器产出的对象输入（夹具里是字典，测试用 `object_inputs()` 包成对象）。
     - `small_sample`：每种类型 1 条，`min_occurrences = 1`。
  2. 在 `test_normalize_in.py` 里用 `load_input_fixture` 逐个跑 `normalize_entities_relationships`，与 `.expected.json` 逐字段比较。期望文件由实现者按本文件的规则**手写并逐条核对**，不得由实现输出自动生成（否则是恒真的）。
  3. 判别力三件套（写在 `test_normalize_in.py`）：(a) 直接断言 `NormalizedInput` 里所有集合型列表已排序且无重复；(b) 用 `run_with_hash_seed` 扫不少于 16 个种子，各份夹具的 `NormalizedInput` 规范 JSON 完全一致；(c) 变异验证——`monkeypatch` 把 `stable_collections` 换成恒等函数后，(b) 必须在至少一个种子上变红；若没有变红，说明夹具缺少集合型数据，回到第 1 步补数据，而不是放宽断言。
  4. R3 探针重放：按 research.md R3 的数据（6 个实体：3 个 `person`、2 个 `organization`、1 个 `公司`；5 条关系；字段含一个 `None` 的 `age`、中文字段 `收入`）在 `test_normalize_in.py` 里构造，经归一化后调用 `OntologyEngine(version="1.0", use_speaking_iris=True, provider=None).from_data(...)`，断言 R3 观察到的现象都已消失：没有 `…/Entity` 撞车、`收入` 是独立的数据属性、`age` 推断为 `xsd:integer`、对象属性全部在内核结果里。
- **Files**: `tests/workbench/kernel/fixtures/input/**`、`tests/workbench/kernel/test_normalize_in.py`、`tests/workbench/kernel/test_identify.py`（期望值若需共享，放 `conftest.py`）。
- **Parallel?**: 是（在 T031、T032 的函数签名定下之后）。
- **Notes**: 期望文件里只写稳定的东西（标识、标签、计数、类型），不写任何易变字段。先在未归一化的数据上重放一次 R3，确认探针记录的现象仍然出现（撞车、`hasProperty`、`xsd:string`），再断言归一化之后消失——这样测试证明的是适配层起了作用，而不是内核自己变好了。
- **验证**: `PYTHONHASHSEED=0 pytest tests/workbench/kernel/test_normalize_in.py -q` 与 `PYTHONHASHSEED=3 pytest tests/workbench/kernel/test_normalize_in.py -q` 都通过；把 `stable_collections` 换成恒等函数后种子扫描必须变红（改完撤回）。

## Test Strategy

按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）：

```bash
uv pip install -e ".[workbench]"
pytest tests/workbench/kernel/test_identify.py tests/workbench/kernel/test_normalize_in.py tests/workbench/kernel/test_gate.py -q
pytest tests/workbench/kernel -q                     # quickstart M1
PYTHONHASHSEED=0 pytest tests/workbench/kernel -q    # X-7：只有种子 3 让值域顺序翻转，别的种子相同
PYTHONHASHSEED=3 pytest tests/workbench/kernel -q
pytest tests/workbench/guard -q                      # 上游零改动 + 分层导入门
```

夹具与数据：`tests/workbench/kernel/fixtures/input/**` 全部虚构。内核调用在测试里真实执行，不模拟——这些保证本身就是针对内核行为的。种子扫描用子进程（`PYTHONHASHSEED` 只在解释器启动时生效）；测试开始前设置 `SEMANTICA_DISABLE_PROGRESS=1`（与仓库样例一致），避免输出被进度条污染。

既有测试不受影响：`pytest tests/test_fibo_lei_example.py tests/test_epcis_example.py -q`（仓库自带的内核样例）与 `pytest tests/test_issue_1513_slim_core.py tests/test_python_support_policy.py -q`（核心依赖仍为 22 个）必须仍然通过。

## Risks & Mitigations

- **金标测试判别力不足（只用种子 0 与 2 时，不排序也能通过——R11 X-7）** → 直接断言排序去重、不少于 16 个种子、变异验证；评审时评审者自己跑一次变异。
- **期望文件由实现输出生成而恒真** → 期望文件手写并逐条核对；先在未归一化的数据上确认 R3 的现象仍在。
- **另写一份近似规则去检测重名，漏掉内核的复数还原** → 一律调用内核的 `NamingConventions`；上游合并后规则变了，金标测试会红，那时修适配层而不是改期望值（R-2）。
- **内核构造器把进度追踪器强制设为启用，服务端出现进度条** → 调用后还原旧值；判定标准是服务端输出里不出现追踪信息。
- **占位符哈希前 8 位撞车** → 确定性加长，不共用标识；测试里用打桩的哈希函数构造一次撞车。
- **后续工作包绕过 `_gate` 直接调用内核** → 评审时 grep `semantica.ontology` 的调用点，确认都在 `kernel_call()` 内。

## Definition of Done

- [ ] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [ ] `pytest tests/workbench/kernel/test_identify.py tests/workbench/kernel/test_normalize_in.py tests/workbench/kernel/test_gate.py -q` 全绿；`PYTHONHASHSEED=0` 与 `PYTHONHASHSEED=3` 各跑一遍结果相同。
- [ ] 变异验证各自真的会红：去掉排序步骤、去掉锁、去掉空字符串剔除、把占位符改回原名。
- [ ] `pytest tests/workbench/guard -q`、`pytest tests/test_issue_1513_slim_core.py tests/test_python_support_policy.py -q` 通过；允许清单之外的改动数为 0。
- [ ] 提交信息符合 Conventional Commits；夹具与文档没有真实企业名、真实单号。
- [ ] 本工作包没有界面，**不需要演示**（C-010 对纯后端工作包以自动化测试代替）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. 评审者自己跑四个变异（排序、锁、空字符串、占位符），确认各自变红。
2. 重名检测是否调用内核的 `NamingConventions`；`Persons`/`Person` 那条用例是否真的走了消歧。
3. 金标期望文件是不是手写的：抽一条期望值与实现输出对比，再故意改错一位看测试会不会红。
4. `stable_collections` 被替换后种子扫描变红的那一个种子是几号——没有就说明夹具不够。
5. `semantica.*` 内部模块的导入是否只出现在 `kernel/` 下，且每个内核调用都在 `kernel_call()` 内。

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
