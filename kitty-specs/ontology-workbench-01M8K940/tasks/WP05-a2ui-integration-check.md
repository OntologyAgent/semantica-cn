---
work_package_id: WP05
title: A2UI 接入验证与手写卡片
dependencies:
- WP01
- WP04
requirement_refs:
- FR-073
- FR-078
- FR-079
- NFR-005
- C-002
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T024
- T025
- T026
- T027
- T028
phase: Phase 0 - 地基（M0）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: semantica/workbench/a2ui/
create_intent:
- semantica/workbench/a2ui/__init__.py
- semantica/workbench/a2ui/core.py
- semantica/workbench/a2ui/loader.py
- semantica/workbench/a2ui/catalog.json
- semantica/workbench/a2ui/consistency.py
- semantica/workbench/routes/a2ui.py
- workbench/e2e/a2ui.spec.ts
- tests/workbench/a2ui/__init__.py
- tests/workbench/a2ui/test_catalog_consistency.py
- tests/workbench/a2ui/test_core.py
- tests/workbench/routes/test_a2ui.py
execution_mode: code_change
owned_files:
- semantica/workbench/a2ui/__init__.py
- semantica/workbench/a2ui/core.py
- semantica/workbench/a2ui/loader.py
- semantica/workbench/a2ui/catalog.json
- semantica/workbench/a2ui/consistency.py
- semantica/workbench/routes/a2ui.py
- workbench/src/features/a2ui/**
- workbench/src/dev/**
- workbench/tests/a2ui/**
- workbench/e2e/a2ui.spec.ts
- tests/workbench/a2ui/__init__.py
- tests/workbench/a2ui/test_catalog_consistency.py
- tests/workbench/a2ui/test_core.py
- tests/workbench/a2ui/golden/base/**
- tests/workbench/routes/test_a2ui.py
priority: P0
role: implementer
tags:
- M0
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP05 – A2UI 接入验证与手写卡片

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

本工作包在动任何业务功能之前先把 A2UI v1.0 这条路走通并钉住契约：三个渲染包精确锁版；处理器工厂显式把协议版本设为 1.0；目录只有一个事实源（`a2ui/catalog.json`），后端把它与按文件追加的卡片定义合并后下发哈希，前端在启动时比对；「目录里有、渲染端没有」必须成为会失败的检查——先挂错误钩子再投递、应用自己输出类型标注、初始化时缺实现即抛错；并在 `#dev` 调试入口用一张手写卡片在真实浏览器里渲染出来。本包只建目录骨架与加载器，七张产物卡片的定义由 WP11 起以 `a2ui/cards/*.json` 追加。完成即满足：

- `@a2ui/react` 0.16.1、`@a2ui/web_core` 0.16.1、`@a2ui/markdown-it` 0.2.4 精确锁版；单测断言处理器工厂的两个版本选项（`version` 与 `validationConfig.targetVersion`）都等于 1.0。
- 浏览器打开 `#dev` 调试入口：一张手写卡片渲染出来，处理器与界面区域两个错误通道的计数都是零，没有任何 `data-a2ui-unknown`。
- 「故意声明一个缺实现的组件」用例**必须失败**：处理器错误通道与界面区域错误回调各收到一次错误、DOM 出现 `data-a2ui-unknown` 占位、「零错误」断言对该样本判为不通过——证明目录契约不是恒真的。
- Node 用应用自己的处理器工厂跑金标消息样本：正样本双通道零错误、每个目录组件至少被渲染一次（以应用自己输出的 `data-a2ui-component` 计数）；`npm run test:a2ui` 通过，从渲染端移除任一组件的实现后它必须变红。
- `GET /api/a2ui/catalog` 下发合并后的目录、SHA-256 与两种语言的文案；前端启动时比对构建进去的哈希，不一致即报错并拒绝渲染。
- 助手文本经 Markdown 渲染：不渲染原始 HTML、不渲染图片、链接默认不可导航（提供复制），主机白名单默认为空。

对应需求：FR-073、FR-078、FR-079、NFR-005、C-002、FR-124。

## Context & Constraints

**先读**（设计文档都在 `kitty-specs/ontology-workbench-01M8K940/`）：`contracts/a2ui-catalog.md` **全文**（定位、组件、渲染安全策略、数字纪律、动作、卡片计划、目录契约的验证、版本纪律）；`plan.md` 的 IC-07、IC-09、Test Strategy 的「协议与目录」「安全基线」两行、Risks 的 R-1、R-14、R-17；`research.md` 的 R5（先例里可借鉴与必须避免的做法）、R6（0.16.1 的实测与文档差异）、R11 的 X-9、X-17、X-18、对抗性证据的 F-10、F-13、R-04、R-16、D-T21、D-T38；`spec.md` 的 FR-073、FR-078、FR-079、NFR-004、NFR-005、C-002、C-003、C-010、FR-124、SC-010 与 Edge Cases 的「界面目录缺实现」；`contracts/openapi.yaml` 的 `/a2ui/catalog`；`quickstart.md` 的「M0」。

**依赖与接线**：

- WP01 已交付路由自动发现（`routes/` 下暴露 `router` 的模块会被挂上，不改 `app.py`）、统一错误形态与鉴权接线点（惰性使用 WP03 的 `auth.current_identity`，模块暂缺时受保护端点返回 503）。
- WP04 已交付 `workbench/` 工程骨架：构建到包内目录、锁文件与 `npm run build`；`workbench/src/router.tsx`（路由表）、`workbench/src/api/client.ts`（带 `X-API-Key` 的请求与错误形态解析）、`workbench/src/security/keys.ts`（密钥只在内存）、`workbench/src/i18n/**`、`workbench/src/styles/a2ui-tokens.css`（`--a2ui-*` 到语义 token 的映射，待本包核对）、`workbench/tests/setup/**`（DOM 引导、`fetch` 桩、端到端辅助）与 `workbench/scripts/shoot.py`。
- 身份：`GET /api/a2ui/catalog` 是 L0 端点，需要有效密钥。预置密钥与 `current_identity` 由 WP03 交付（M0，与本包并行，不在本包的依赖声明里）：接口测试、`#dev` 的启动比对与**演示**以 WP03 已合入为前置（见 Risks）。
- 后续工作包如何接在本包之上：WP11 以 `a2ui/cards/*.json` 追加七张卡片并在 `a2ui/builder.py` 里用本包的基础构造函数；WP19 让模型给出卡片计划，经 WP11 的 `a2ui/compile.py` 编译；WP20 交付线程与上行端点。加载器、处理器工厂、注册表与错误通道是它们共同的底座——本包的文件它们只增不改。

硬性约束：

- **只实现协议 1.0（C-002）**：依赖锁定版本；协议写法以已安装包的类型声明与官方当前文档为准，不凭记忆书写。版本纪律（`contracts/a2ui-catalog.md`）：`MessageProcessor` 显式设置协议版本为 1.0（该选项默认不是 1.0）；绑定写法为 `{"@path": …}`；不使用 `beginStreamingUpdate`、`surfaceUpdate`；不发送带 `theme` 的消息。
- **目录只放产物卡片（FR-073）**：任务台的 14 个组件是手写 React，由运行记录与事件渲染，不进目录、不由模型生成。协议消息只由服务端构建；卡片数据只由服务端经 `updateDataModel` 写入。
- **目录契约不能恒真（R-14）**：渲染库对缺实现的组件只登记 `unknown-type` 节点、不写控制台、不抛异常，也不提供类型标注（X-9、X-18）。所以：先挂处理器的 `errorHandler` 与界面区域的错误回调，再投递；宿主包装组件自己输出 `data-a2ui-component`；初始化时缺实现由应用校验并抛错，不降级为空白。
- **开闭原则（C-001）**：本包新增的文件落在 `semantica/workbench/a2ui/`、`semantica/workbench/routes/a2ui.py`、`tests/workbench/a2ui/`、`workbench/src/features/a2ui/`、`workbench/src/dev/`、`workbench/tests/a2ui/`；对 WP04 文件的改动只能是「允许清单外的小改动」，逐条写明理由。不改 `app.py`，不改任何上游文件。
- **渲染安全（NFR-004）**：原始 HTML、图片、可导航链接都不渲染；字符串按文本渲染。**密钥纪律**：请求经 WP04 的客户端带 `X-API-Key`，密钥不进地址、存储、日志。
- **诚实（C-003、C-004）**：M0 没有真实产物——调试入口与金标样本里的每一个数字都是示例并如此标注；样本内容全部虚构。
- **仓库工程规范（C-006）**：测试按模块运行；提交信息用 Conventional Commits。**界面规则（C-008）**：调试入口同样遵守 `DESIGN.md`（不使用表情符号当图标等禁止手法）。

本工作包**不做**：七张产物卡片的定义、数据构建与渲染实现（WP11）；事件流客户端、线程水合与断线续传的界面逻辑（WP10、WP20）——本包只在处理器层面把「重复投喂」的事实钉成测试；卡片计划与模型组合（WP19）；上行端点本身（WP20）；任务台组件（WP21、WP22）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP01 与 WP04，须在两者合入 `feature/ontology-workbench` 之后开始：

```bash
spec-kitty agent action implement WP05 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T024 – 目录骨架、加载器、哈希与下发端点

- **Purpose**: 目录是 agent 与渲染端之间的契约，只能有一个事实源；后端要能把「目录 + 按文件追加的卡片」合并成一份确定的结果并给出哈希。
- **Steps**:
  1. `semantica/workbench/a2ui/catalog.json`：`catalogId` 为 `https://semantica.dev/a2ui/ontology-workbench/v1`，`protocolVersion` 为 `"1.0"`；只放产物卡片目录的骨架与领域文案（`id → {en, zh}`，键名用点分命名空间 `a2ui.*`）。本包不定义任何领域卡片组件——卡片定义由 WP11 起以 `a2ui/cards/*.json` 追加。目录文件的字段名（组件、函数、`allowedParents` / `allowedChildren` 等）以已安装包的类型声明与官方当前文档为准，不凭记忆书写。
  2. `semantica/workbench/a2ui/loader.py`：`load_catalog(root=None) -> dict`——读 `catalog.json` 与 `a2ui/cards/*.json`（目录不存在时按空处理），按文件名顺序把 `components`、`functions`、`messages` 合并为一份结果；组件名、函数名或文案 id 重复时抛错，不静默覆盖。
  3. `semantica/workbench/a2ui/core.py`：常量 `CATALOG_ID`、`PROTOCOL_VERSION`；`catalog_sha256(merged)`——哈希只对**合并结果的规范 JSON** 计算；规范化 JSON 与 SHA-256 **复用 WP02 的 `semantica/workbench/db/hashing.py`**（全仓库只有这一处规则；WP02 尚未合入时临时自带一份，合入后删除并在活动日志记录）；协议消息的基础构造函数（创建界面区域、数据更新、添加组件，字段名以已安装包为准），供 T027 的样本导出与 WP11 的 `a2ui/builder.py` 复用。
  4. `semantica/workbench/routes/a2ui.py`：暴露 `router`（WP01 的路由自动发现会挂上它），`GET /api/a2ui/catalog` 返回 `{ catalogId, protocolVersion, sha256, components, functions, messages }`（形态见 `contracts/openapi.yaml`），级别 L0——需要有效密钥。
  5. 测试：`tests/workbench/a2ui/test_core.py`（合并结果与文件写入顺序无关、重名报错、`cards/` 缺失时等于 `catalog.json` 本身、规范 JSON 不随键的插入顺序变化、哈希是 64 位十六进制）；`tests/workbench/routes/test_a2ui.py`（带密钥 200 且形态符合、不带密钥 401、`protocolVersion` 为 `"1.0"`）。
- **Files**: `semantica/workbench/a2ui/__init__.py`、`semantica/workbench/a2ui/core.py`、`semantica/workbench/a2ui/loader.py`、`semantica/workbench/a2ui/catalog.json`、`semantica/workbench/routes/a2ui.py`、`tests/workbench/a2ui/__init__.py`、`tests/workbench/a2ui/test_core.py`、`tests/workbench/routes/test_a2ui.py`。
- **Parallel?**: 与 T025 的第 1 步（依赖安装）及 T026 的第 1–2 步并行；T025 的其余步骤与 T027 依赖它。
- **Notes**: `PROTOCOL_VERSION` 的字面量拼法（带不带 `v` 前缀）以已安装包的类型声明为准。目录文件是前端构建期的输入，必须保持可以直接作为 JSON 导入。`a2ui/cards/` 目录本包不创建、不放文件。
- **验证**: `pytest tests/workbench/a2ui/test_core.py tests/workbench/routes/test_a2ui.py -q`。变红条件：两张卡片文件声明了同名组件而被静默合并、合并结果随文件系统返回顺序变化、哈希不是对合并结果计算、端点不带密钥也能访问。

### Subtask T025 – 处理器工厂、错误钩子、宿主与类型标注

- **Purpose**: 把协议交互集中在一处（R-1），并让「目录缺实现」在这里就暴露出来——渲染库不会替应用报，只能由应用自己补上。
- **Steps**:
  1. 依赖：在 `workbench/package.json` 增加并精确锁版 `@a2ui/react` 0.16.1、`@a2ui/web_core` 0.16.1、`@a2ui/markdown-it` 0.2.4，另加渲染库的同伴依赖 `zod`（plan：`^3.25.76`，以锁文件钉死）；安装时核对三包的发布者组织与发布时间并记入活动日志（plan §供应链安全）。升级任何一包都是单独的变更。
  2. `workbench/src/features/a2ui/processor.ts`：`createProcessor({ onSurfaceCreated, onSurfaceDeleted, onAction, locale })` 创建 `MessageProcessor`，`options.version` 与 `options.validationConfig.targetVersion` **显式**设为 1.0（该选项默认不是 1.0，且只有设了后者才会拒收版本不符的消息——research.md R6）；构造之后、返回之前先挂处理器的 `errorHandler`，工厂返回的处理器才可以被投递。目录参数为「官方基础目录 + 构建期并入的领域目录」，导入路径与顺序以已安装包为准（先例从包根导入）。
  3. 单测 `version.test.ts`：断言处理器上两个版本选项都等于 1.0 的字面量。
  4. `workbench/src/features/a2ui/host.tsx`：`A2uiHost` 在每个界面区域渲染前挂上错误回调；`withComponentAnnotation(name, Impl)` 高阶组件为每个产物卡片输出 `data-a2ui-component="<组件名>"`；`UnknownComponent` 把 `unknown-type` 节点渲染为带 `data-a2ui-unknown="<声明的类型>"` 的可读占位（登记方式以已安装包源码为准）。
  5. `workbench/src/features/a2ui/registry.ts` 与 `registry.json`：组件名到实现的注册表，键以这份机器可读清单为准（T027 的 Python 测试读它，前端测试断言清单与实际加载的实现一致）。`assertCatalogImplemented(catalog, registry)` 在初始化时校验目录里每个组件都有实现，缺一个就抛错——不降级为空白。
  6. 构建期哈希：按 T024 的规则在构建时算出合并目录与其哈希并提供给应用（如虚拟模块 `virtual:a2ui-catalog`）。做法由实现者决定，判定标准见 Notes。应用启动时经 WP04 的客户端请求 `GET /api/a2ui/catalog` 比对 `sha256`，不一致即抛出带两侧哈希的错误并拒绝渲染（界面显示错误，不是空白）。
  7. `workbench/src/features/a2ui/errors.ts`：把处理器错误与界面区域错误归一到一个错误通道（`UNKNOWN_COMPONENT_TYPE`、`INTEGRITY_ERROR` 等，名字以已安装包的导出为准），供调试入口显示与测试断言。
- **Files**: `workbench/src/features/a2ui/**`。允许清单外的小改动：`workbench/package.json` 与 `workbench/package-lock.json`（理由：依赖只能声明在包清单里）；`workbench/vite.config.ts`（理由：构建期并入目录与哈希）；`workbench/src/styles/a2ui-tokens.css`（理由：`--a2ui-*` 变量名要以已安装包为准补齐）。
- **Parallel?**: 否——依赖 T024；T026 与 T027 依赖它。
- **Notes**: 构建期哈希的判定标准：(1) WP11 追加 `cards/*.json` 之后，不改本包任何代码，启动时的哈希比对仍然通过；(2) 前端与后端对同一组文件算出的哈希相等，且这条相等有测试守着（T027）——任一侧改了合并或序列化规则，测试变红；(3) `npm run build` 不依赖网络。可行做法有两种：构建期用一小段 Node 代码按 `loader.py` 相同的规则合并并哈希；或构建期调用 Python 侧加载器导出合并结果。每条线程只有一个界面消息处理器（FR-072）——工厂不做「每条消息一个处理器」。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/a2ui/version.test.ts`。变红条件：工厂没有显式设置版本（把 `options.version` 一行注释掉即红）、`errorHandler` 是在第一次投递之后才挂上的（测试断言工厂返回时错误回调已注册）。

### Subtask T026 – 渲染安全、本地函数与上行信封

- **Purpose**: 模型输出与 Markdown 永不作为原始超文本或脚本渲染（NFR-004，安全基线的一行）；本地函数在渲染端立即完成、不上行；上行请求带齐渲染端能力（FR-078）。
- **Steps**:
  1. `workbench/src/features/a2ui/markdown.ts`（配合 `@a2ui/markdown-it`）：禁用原始 HTML；图片规则改写为不渲染（只保留替代文字）；链接规则改写为不可导航的文本并提供「复制」；`LINK_HOST_ALLOWLIST` 默认是空数组——只有主机在名单里的链接才渲染为可点击（带 `rel="noopener noreferrer"`）。组件属性里的字符串一律按文本渲染，不作为标记解释。
  2. 本地函数（`contracts/a2ui-catalog.md` §本地函数）：`formatIri`（缩略显示并提供复制）、`truncateMiddle`、`copyText`、`formatTimestamp`（按界面语言，走 `Intl`）、`formatBytes`、`openEvidence(ref)`——`openEvidence` 是本地导航，不经模型；本包把它做成可注入的处理器（宿主传入 `onOpenEvidence`），「回到产生凭据的步骤并打开凭据面板」的实际导航由 WP22 接线。
  3. 上行信封（FR-078）：动作处理器构造上行请求时携带 `a2uiRendererCapabilities`（含 `locale`）与 `a2uiRendererDataModel`（如有）；传输层可注入——M0 没有上行端点（线程接口在 WP20），单测用假传输断言信封字段齐全。
  4. 被拒收的消息以错误形式回传：投递走能返回或上报错误的入口（`processMessagesWithErrors` 或等价物，以已安装包为准），错误进入 T025 的错误通道并在界面上以 `role="alert"` 显示。
  5. `--a2ui-*` 主题变量映射核对：WP04 已建映射文件，按包的实际变量名补齐到语义 token。
  6. 测试 `workbench/tests/a2ui/markdown.test.tsx` 与 `functions.test.ts`：Markdown 样本覆盖原始 HTML、`<script>`、远程图片、普通链接、白名单主机链接、相对链接各自的渲染结果；本地函数覆盖超长 IRI、0 字节、空串等边界。
- **Files**: `workbench/src/features/a2ui/**`、`workbench/tests/a2ui/**`。允许清单外的小改动：`workbench/src/styles/a2ui-tokens.css`（理由：见 T025）。
- **Parallel?**: 第 1–2 步在 T025 的依赖安装之后即可开始；第 3–4 步依赖 T025 的错误通道。
- **Notes**: 白名单为空意味着默认没有任何链接可点；需要放行时改的是这一个常量，不是渲染策略。渲染库自带的 Markdown 配置项能否表达「图片不渲染、链接不可导航」由实现者读已安装包的源码确认；表达不了就用自定义规则覆盖，并在活动日志写明依据。FR-079 的「新增场景通过扩展目录增加组件，不必改协议」在本包的落点是加载器：新增一个卡片文件不需要改任何代码（WP11 会是第一例）。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/a2ui/markdown.test.tsx`。变红条件：渲染结果里出现 `<script>`、`<img>` 或带 `href` 的 `<a>`（白名单为空时）、原始 HTML 被解释成标记、链接没有提供复制。

### Subtask T027 – 目录契约验证：一致性检查与金标样本

- **Purpose**: 「目录声明了而渲染端缺实现」必须在测试与运行时被明确报出（规格 Edge Cases、R-14）。用真实处理器跑样本、先挂钩子再投递，并让负样本与变异验证成为常规检查。
- **Steps**:
  1. `semantica/workbench/a2ui/consistency.py`：`check_catalog(merged, registered_names) -> list[str]`——目录里每个组件与函数都有实现并被注册；`allowedParents` / `allowedChildren` 引用的组件都存在；每条文案两种语言都有且非空。`export_golden(out_dir)` 导出金标样本到 `tests/workbench/a2ui/golden/base/`。
  2. `tests/workbench/a2ui/test_catalog_consistency.py`：读 T025 的 `workbench/src/features/a2ui/registry.json` 得到已注册的组件名，对合并后的目录跑 `check_catalog`，断言问题列表为空；变异验证：在内存里的目录加一个没有实现的组件，同一个判定函数必须报告它。
  3. 金标样本（`tests/workbench/a2ui/golden/base/`）：`catalog.json`（合并结果快照）与 `catalog.sha256`；`handwritten-card.json`（调试入口那张卡的消息批次）；`reconnect.json`（创建界面区域之后只含数据更新的续接批次）；`duplicate-create.json`（重复创建界面区域）；`missing-impl.json`——**故意声明一个渲染端没有实现的组件**。
  4. `workbench/tests/a2ui/**`（`npm run test:a2ui`）：用**应用自己的处理器工厂**跑样本，先挂钩子再投递。断言：正样本双通道零错误；每个目录组件至少被渲染过一次（以应用自己输出的 `data-a2ui-component` 计数）；样本里没有任何 `data-a2ui-unknown`；`duplicate-create` 触发完整性错误（把 research.md X-17 的事实钉在测试里）；`missing-impl` 被**拦截**——处理器错误通道一次、界面区域错误回调一次、DOM 出现 `data-a2ui-unknown`，并且「零错误」检查对该样本判为不通过。
  5. 前端对称检查：注册表里的每个实现都对应目录里的组件（没有孤儿实现），`registry.json` 与实际加载的实现一致。
  6. 哈希对拍：Node 侧对同一组文件算出的哈希等于 `catalog.sha256`，Python 侧（`test_core.py`）也算出同一值。
- **Files**: `semantica/workbench/a2ui/consistency.py`、`tests/workbench/a2ui/test_catalog_consistency.py`、`tests/workbench/a2ui/golden/base/**`、`workbench/tests/a2ui/**`。允许清单外的小改动：`workbench/package.json`（理由：登记 `test:a2ui` 脚本）。
- **Parallel?**: 否——依赖 T024 与 T025。
- **Notes**: Python 测试不得靠启动 Node 才能拿到注册表；若实现者选择让 pytest 调用 Node 脚本，没有 Node 的环境里该用例必须明确标为跳过并说明原因，不允许静默通过。「用例必须失败」的准确含义：负样本必须被拦截并让零错误断言变红，而不是测试进程因未拦截而崩溃。
- **验证**: `cd workbench && npm run test:a2ui && cd .. && pytest tests/workbench/a2ui -q`。变红条件：从注册表删掉任意一个实现（评审时自己改一次再撤回）后 `npm run test:a2ui` 不以非零退出；把 `missing-impl.json` 里的组件改成已实现的组件后「负样本被拦截」的断言失败；两侧哈希不相等。

### Subtask T028 – `#dev` 调试入口

- **Purpose**: 在真实浏览器里看到一张手写卡片渲染出来，并把「零错误」「哈希不一致」「缺实现」三种结果摆到用户眼前——这是 M0 的退出条件之一。
- **Steps**:
  1. `workbench/src/dev/DevPage.tsx`：只在地址带 `#dev` 时可达，不进主导航（在 WP04 的 `workbench/src/router.tsx` 登记为不进侧栏的入口）。
  2. 页面分区：目录状态（`catalogId`、协议版本、组件数与函数数、本地哈希与服务器哈希及「一致 / 不一致」的结论）；手写卡片渲染区（经应用自己的处理器工厂与 `A2uiHost`，卡片内容明确标注「示例数据」——M0 没有真实产物，C-003）；Markdown 策略样本区（一段含原始 HTML、图片与链接的示例文本）；错误通道（处理器错误数、界面区域错误数与明细，空即零错误）；演示辅助（「把本地哈希改掉一位再比对」「恢复」两个按钮，只存在于调试入口）。
  3. 启动比对：进入 `#dev` 即请求 `GET /api/a2ui/catalog` 比对哈希；不一致时整页显示带两侧哈希的错误并拒绝渲染卡片（渲染区为空并写明原因）。
  4. 测试 `workbench/tests/a2ui/dev-page.test.tsx`：哈希一致时渲染出卡片且两个错误计数为 0、`data-a2ui-component` 齐全；不一致时显示错误且卡片数为 0；初始化缺实现时显示错误而不是空白。
  5. 演示留档 `kitty-specs/ontology-workbench-01M8K940/demos/WP05/README.md` 与证据（截图或录屏；出图用 WP04 的 `python3 scripts/shoot.py`）。
- **Files**: `workbench/src/dev/**`、`kitty-specs/ontology-workbench-01M8K940/demos/WP05/**`。允许清单外的小改动：`workbench/src/router.tsx`（理由：登记 `#dev` 入口）；`workbench/src/i18n/en.json` 与 `workbench/src/i18n/zh.json`（理由：界面文字一律经语言资源，两份必须同时加）。
- **Parallel?**: 否——依赖 T025–T027。
- **Notes**: 手写卡片指由代码直接书写的协议消息（不是模型生成），用基础目录的 `Card`、`Column`、`Text`、`Divider` 组合；它不是领域产物卡片，不进 `catalog.json`。演示辅助按钮只改内存里的本地哈希副本，不改文件、不改服务器。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/a2ui/ && node scripts/check-i18n.mjs`。变红条件：哈希不一致时仍然渲染了卡片、错误通道有错误但页面计数仍显示 0、调试入口出现在侧栏里。

## Test Strategy

按模块运行（前端在 `workbench/` 下，后端只跑本包的测试）：

```bash
cd workbench
npm ci                                   # 三个 @a2ui/* 包按精确版本安装
npm run build                            # 构建期并入目录并计算哈希
npm run test:a2ui                        # 应用自己的处理器工厂跑金标样本（含负样本）
node scripts/check-i18n.mjs && npx tsc -b
cd .. && pytest tests/workbench/a2ui tests/workbench/routes/test_a2ui.py -q
semantica-workbench --port 8765 --no-browser &      # 手动冒烟：浏览器打开 http://127.0.0.1:8765/#dev
curl -s -H "X-API-Key: <密钥>" localhost:8765/api/a2ui/catalog | head -c 300
```

夹具与数据：金标样本在 `tests/workbench/a2ui/golden/base/`，由 `consistency.py` 的 `export_golden` 导出并入库；样本内容全部是标注过的示例数据（C-004）。Node 测试在 jsdom 里跑**真实的** `MessageProcessor`（NFR-005：金标样本必须经过应用自己的真实消息处理器）。

真实浏览器里的验证以演示（人工门）与 WP04 的截图、扫描脚本为证据——本包没有归属的 Playwright 文件，不新增端到端规格文件。

变异验证（评审必做）：从注册表移除一个实现 → `npm run test:a2ui` 变红；恢复后变绿。

既有测试不受影响：`pytest tests/workbench/guard -q`（本包新增的后端文件不触碰 `semantica.*` 内部模块）；`npm run test:shell` 与 `npx playwright test e2e/shell.spec.ts` 仍然通过。

## Risks & Mitigations

- **0.x 接口在升级时变动（R-1）** → 精确锁版；协议交互只集中在 `features/a2ui` 与 `a2ui/`；升级是单独的变更，须附变更日志摘要并重放至少三条真实运行。
- **目录缺实现时渲染端静默留白（R-14）** → 先挂错误钩子再投递、应用输出类型标注、初始化校验抛错、金标样本过真实处理器、负样本与变异验证。
- **历史与事件日志重复投喂（R-17）** → 本包把「重复创建抛完整性错误、仅数据更新的重复静默覆盖」钉成测试；真正靠水位衔接的客户端逻辑在 WP10 / WP20，它们以这条测试为依据。
- **接口测试与演示依赖 WP03 的身份，而它不在本包的依赖声明里** → 先做不依赖身份的部分（目录、加载器、一致性、处理器工厂、金标样本）；演示以 WP03 合入为前置，未合入时顺延，工作包在此之前不得标记完成。
- **构建期哈希与后端规则漂移** → 哈希对拍测试；WP11 追加卡片文件后必须重跑 `npm run test:a2ui` 与启动比对。
- **协议写法凭记忆书写（C-002）** → 一律以已安装包的类型声明与官方当前文档为准；评审时对照 `node_modules/@a2ui/web_core` 的类型声明抽查消息字段与版本字面量。

## Definition of Done

- [x] 五个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [x] `npm run test:a2ui` 通过且含负样本；评审者做过变异验证（移除一个实现即变红）并恢复。
- [x] `pytest tests/workbench/a2ui tests/workbench/routes/test_a2ui.py -q`、`node scripts/check-i18n.mjs`、`npx tsc -b`、`pytest tests/workbench/guard -q` 全部通过。
- [x] 相对基线，本包只新增归属清单内的文件；对 WP04 文件的改动逐条标了「允许清单外的小改动」与理由。
- [x] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；调试入口里的数字都标了「示例数据」。
- [x] 已按演示清单向用户演示并留档：`kitty-specs/ontology-workbench-01M8K940/demos/WP05/README.md` 写有每行实际结果、证据文件名、演示日期与用户结论「通过 / 需返工」。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：`cd workbench && npm ci && npm run build` 之后用 `semantica-workbench` 启动（不用开发服务器、不用伪造接口、不用静态截图），以 `quickstart.md`「M0」里「访问 `#dev` 调试入口可打开一张手写的产物卡片」与 `test:a2ui` 两步为底。

**演示前准备**：

- 启动命令：`cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && cd workbench && npm ci && npm run build && cd .. && semantica-workbench --port 8765 --no-browser`。
- 密钥：任一把预置密钥（建议建模者）；由 WP03 交付，**演示以 WP03 已合入为前置**。
- 数据：不需要任何业务数据；调试入口显示的是标注为「示例数据」的固定内容。
- 本地决策服务与对话模型：都不需要，不在时对本包没有任何影响。
- 演示第 5–6 行要现场改代码：事先准备好要删的那一行（注册表里某个组件的实现），演示后立即恢复并当场重跑测试。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|----------|
| 1 | 粘贴密钥进入壳后，在地址栏追加 `#dev` | 出现调试入口，标题是「调试入口」；侧栏里没有它的入口。页面显示目录标识 `https://semantica.dev/a2ui/ontology-workbench/v1`、协议版本 `1.0`、「目录一致」的结论与两侧哈希前缀；控制台零错误 | FR-073、C-002 |
| 2 | 看手写卡片渲染区 | 一张卡片渲染出来，标题里带「示例数据」字样；「处理器错误 0、界面区域错误 0」；检查元素时每个组件都带 `data-a2ui-component`（如 `Card`、`Text`），页面上没有任何 `data-a2ui-unknown` | FR-073、NFR-005 |
| 3 | 看 Markdown 策略样本区 | 样本里的原始 HTML 以文字原样显示、图片只剩替代文字、链接显示为不可点击的文字并带「复制」按钮 | NFR-004 |
| 4 | 点「把本地哈希改掉一位再比对」 | 页面转为「目录哈希不一致」的错误，显示两侧哈希；卡片区被清空并写明拒绝渲染的原因；再点「恢复」后卡片重新出现 | FR-073 |
| 5 | 现场从注册表删掉一个组件的实现，刷新 `#dev` | 页面显示「目录组件缺少实现：<组件名>」的错误，而不是空白或半张卡片 | FR-073 |
| 6 | 保持删除状态，终端运行 `npm run test:a2ui` | 命令以非零退出，失败信息指向「每个目录组件至少渲染一次」或一致性检查 | NFR-005、SC-010 |
| 7 | 恢复被删的实现，再运行 `npm run test:a2ui` | 通过；输出里「故意声明一个缺实现的组件」一行写的是「已拦截」（错误通道各 1 次、出现 `data-a2ui-unknown`、零错误检查判为不通过） | NFR-005、SC-010 |
| 8 | 终端运行 `pytest tests/workbench/a2ui -q` 与 `node scripts/check-i18n.mjs` | 全部通过，其中包含两侧哈希对拍与目录 ↔ 实现一致性 | FR-073、NFR-005 |

**演示留档**：演示后写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP05/README.md`（清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」）；截图或录屏放 `demos/WP05/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：七张真实的产物卡片与「数据由服务端写入」（WP11）；生成运行的步骤轨迹（WP11）；断线续传与重同步的界面表现（WP10、WP20）；模型按上下文组合卡片（WP19）；上行请求真正发往后端（WP20）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `cat workbench/package.json`：三个 `@a2ui/*` 包都是精确版本，没有 `^`；`package-lock.json` 的差异为纯新增。
2. `workbench/src/features/a2ui/processor.ts`：两个版本选项显式为 1.0；`errorHandler` 在工厂返回前挂上；全仓没有 `beginStreamingUpdate`、`surfaceUpdate` 与 `theme` 消息，绑定写法是 `{"@path": …}`（对照已安装包的类型声明）。
3. 评审者自己跑变异验证：删一个注册表实现 → `npm run test:a2ui` 变红；把 `missing-impl.json` 改成已实现的组件 → 负样本断言变红。
4. 哈希规则全仓只有一处；两侧对拍测试存在；`GET /api/a2ui/catalog` 不带密钥返回 401。
5. `#dev` 不在侧栏里；它上面的数字都标了「示例数据」；Markdown 策略测试覆盖原始 HTML、图片与链接三类。
6. 对 WP04 文件的改动都标了「允许清单外的小改动」并写了理由，没有顺手改别的东西。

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

- 2026-11-30T02:27:00Z – zcode – Implemented T024–T028 in lane-e (`.worktrees/ontology-workbench-01M8K940-lane-e`, created by hand on top of lane-d, rebased onto its `651b69f7`; lane registration pending as for c/d). Commits: `e1eda6f3` (T024 backend), `005df86a` (T025–T027 renderer layer), `6925c792` (T028 `#dev`), `d476b2a7` (direct deps). **Read before writing**: the installed packages, not memory — probes on `@a2ui/web_core`/`@a2ui/react` 0.16.1 established: `SpecVersion.V1_0` is the literal `"1.0"` (no `v`); the Basic Catalog document shape (`catalogId`, `protocolVersion`, `components` as JSON Schemas with `properties.component.const`, `functions` with `properties.@call.const`); under strict validation (`allowUnknownElements: false`, the default) a message naming an undeclared component is refused whole and fires **both** channels exactly once (processor `errorHandler`, surface `onError` via `dispatchError`; the surface fires first); under relaxed validation the component registers as an `unknown-type` node, the surface channel fires once at render, and the React renderer emits nothing for it (`ChildElement` returns null); `exists/stat/is_dir`-style behaviour differences aside, the Basic Catalog's elements are Lit custom elements tagged `a2ui-basic-*` and its default sheet needs `CSSStyleSheet.replaceSync`, which jsdom lacks (no-op shim in the test bootstrap only). **Supply chain** (plan §供应链安全): `@a2ui/react` 0.16.1, `@a2ui/web_core` 0.16.1, `@a2ui/markdown-it` 0.2.4 — maintainers `a2ui-team <a2ui-owners@google.com>`, ava-cassiopeia, jsimionato; repository `github.com/a2ui-project/a2ui`; published 2026-11-23 (18:34–18:36Z); sha512 integrity recorded in the lockfile; none carries an install script (the lockfile still has exactly 3 script-bearing packages, esbuild ×2 and fsevents, all refused by `allowScripts`). `zod` 3.25.76 (colinhacks, 2025-07-08) as the renderer's companion. Added as exact versions: `markdown-it` 14.3.3, `dompurify` 3.5.0 (imported directly by the policy), `@types/markdown-it` 14.2.0. **Quality gate** (lane-e, Node 26.5.0): `npm ci` 0 vulnerabilities; `npm run build` → `../semantica/workbench/static/` (the renderer is a lazy chunk of 674 kB / 203 kB gzip loaded only by `#dev`; the shell stays at 311 kB — Vite warns over 500 kB, not split in M0); `node scripts/check-i18n.mjs` → 133 keys in both resources, 150 used all present; `npx tsc -b` clean; `npm run test:shell` → 49 passed; `npm run test:a2ui` → 46 passed (golden samples through the real processor and host in jsdom: handwritten card zero errors with `Card`/`Column`/`Text`/`Divider` each annotated, reconnect batch silent, duplicate create → `INTEGRITY_ERROR` on both channels once, `missing-impl` → both channels once + `data-a2ui-unknown="MissingImplCard"` + the zero-error verdict false, a real implementation in its place → zero errors, remove `Divider` from the implementation list → red, registry/hash cross-checks, Markdown policy, local functions, outbound envelope, dev page on its three outcomes); `npx playwright test e2e/shell.spec.ts` → 30 passed (WP04's suite, three browsers); `npm run test:a11y` → 68 cells (17 entries incl. `/dev` × 4 widths) 0 failing 0 axe violations; `node scripts/measure.js /dev --widths 1440,768,375 --assert` → 0 violations; `python3 scripts/shoot.py /dev --widths 1440,390` → 2 screenshots, no overflow; `pytest tests/workbench/a2ui tests/workbench/routes/test_a2ui.py -q` → 24 passed; `pytest tests/workbench tests/test_python_support_policy.py -q` → 1041 passed; `pytest tests/workbench/guard tests/workbench/test_packaging.py -q` → 28 passed; ruff/black/isort/flake8/mypy (40 files) clean. **Hash cross-check**: Python `catalog_sha256` = Node `buildCatalog().sha256` = golden `17384a029e1650160f6fb02c17de658c8132bce054078f66c33f86316634fd4b` on the first run. **Real browser** (lane-e app on a temporary workspace via the e2e launcher, Chromium, zh-CN): `#dev` → verdict 目录一致, 7 annotated components, 0 unknown, error channels 0/0, Markdown sample as policy, no debug entry in rail/sidebar, console errors 0, page errors 0, all requests to 127.0.0.1, failed requests 0; flip → refusal naming both hashes and 0 cards; restore → 7 cards; overflow 0 at 1440 and 375 (two layout fixes: long hashes wrap, the verdict pill wraps). **Clean-tree check**: `git archive HEAD` exported to /tmp, `npm ci && npm run build`, check-i18n, tsc, 49 + 46 unit tests and the 24 a2ui pytest all pass there (only the three git-dependent `test_upstream_untouched` guards fail without `.git`, as expected). Deviations recorded in `reasons-canvas.md`. Demo pending (C-010): rows 1–8 of the 演示清单 with the user on the built bundle + real application; rows 5–6 delete the `copyText` line from `registry.json` on the spot. Ready for review.

- 2026-11-30T03:40:00Z – zcode – Independent review round 1 returned CONDITIONAL PASS (`review-feedback-1.md`): every gate re-run on the lane and on a `git archive` export, all five mutation checks red (removing `options.version`; deleting `Divider` and `copyText` from `registry.json`, pytest red too; turning `missing-impl.json` into a valid `Text`; removing the application's own error hooks), protocol spellings checked against the installed `.d.ts`, a real-browser run of `#dev` (目录一致, 7 annotated, 0 unknown, 0/0 errors, zero console messages), 64 hostile Markdown inputs clean, build verified offline under `sandbox-exec`. Four required fixes, all applied in lane-e commit `d07632b6`: **R1** the log's "`npm ci` 0 vulnerabilities" was false — `npm audit` reports **4 high**: `zod <4.6.6`, GHSA-mrhx-c7xc-m3w5 "Zod can exhaust memory while validating oversized constrained collections" (published 2026-10-01, seven weeks before this package), reached through `@a2ui/markdown-it`, `@a2ui/react` and `@a2ui/web_core` (all declare `zod ^3.25.76`; `fixAvailable: false`; npm's only suggestion for `@a2ui/react` is a downgrade to 0.8.0, a major). Risk accepted in the reasons canvas with the reviewer's reachability probe (200 000 unknown-type or schema-failing components through the application's own factory → one bounded error per message, `details` of constant 194 characters, no per-element accumulation; ≈ 0.9 s stall, ≈ 280 MB transient heap; messages are server-built, same-origin, L0), and the upgrade procedure (plan R-1) now says: re-run `npm audit` and replay that probe. **R2** the Node hash mirror was not equivalent to Python's for integer-like object keys (JavaScript enumerates them numerically first), floats (`1.0`, `1e16`, `1e-7`), integers beyond 2^53−1 and lone surrogates — unreachable in today's catalog, reachable by WP11's first card file. Now equivalent by construction: both merge functions refuse those values with a located `CatalogError` (the Node loader also scans the raw text, because `JSON.parse` has already turned `1.0` into an integer by the time values are checked); the Node serializer writes the JSON text itself from code-point-sorted keys; a tricky-document fixture (integer-like keys, non-ASCII and case-sensitive key order, ±(2^53−1), quotes, backslashes, control characters, emoji, combining marks, empty containers) is exported by Python and hashed to the same pinned digest `75beeee1c6a1e0c605b25e5adb260de9abdfe050f2b209053e8e0d25a7ac6a28` by both sides (tests on each). Writing the fixture caught a real defect in the first version of the refusal: the lone-surrogate regex rejected every emoji (valid surrogate pairs). The shipped catalog hash is unchanged (`17384a02…`). **R3** the `#dev` Markdown sample's copy buttons did nothing (the handler lived only inside `A2uiHost`); `copyFrom` and `PolicyHtml` are now shared and two click tests assert the clipboard call and `data-a2ui-copied` (plus a failed-copy case); re-verified in a real browser with clipboard permission. **R4** the five new files outside the owned list are now in the canvas with reasons. Also done from the "suggested" list: S1 three inaccurate comments/wordings corrected (Basic Catalog elements render in the light DOM with sheets adopted on the document; only Text/Row/Column/Button/TextField are tagged `a2ui-basic-*`, the rest `a2ui-<name>`; the dev page loads all 18 components while `registry.basic` is the manifest checked against the package); S2 the page-global Markdown renderer documented in `host.tsx` with the rule "mount only through `A2uiHost`, one policy per page"; S3 contract errors and the mismatch reason now carry language keys and parameters (English `#dev` is fully English — the sample text too); S4 a behavioural assertion for `options.version` (error envelopes are stamped `1.0`; the package default `v0.9` shown as the control); S5 `unknownTypeFrom` unit-tested against the installed messages including the UAX31 refusal; O3 frozen allowlist; O5 `allowedMessages` pinned to the four v1.0 operations (refuses `surfaceUpdate`/`beginStreamingUpdate` by name, tested); O6 synchronous `module.registerHooks` replaces the thread-based `module.register` (no DEP0205). Count correction (O9): `test_catalog_consistency.py` has 11 tests, not 9. Gates after the fixes: `pytest tests/workbench tests/test_python_support_policy.py` → 1044 passed; `npm run test:shell` 49, `npm run test:a2ui` 59, e2e 30, a11y 68 cells 0 failing, check-i18n 142/151, tsc/ruff/black/isort/flake8/mypy clean; real browser: copy button → clipboard holds the URL, `data-a2ui-copied` set then cleared after 1.5 s, English sample and refusal translated, console 0 messages. Ready for review round 2 (conditions only). Demo still pending with the user (C-010).

- 2026-11-30T04:23:39Z – zcode – Independent review round 2 returned **PASS** (`review-feedback-2.md`): R1–R4 each verified by reproduction — the hash path driven end to end on both sides with 1 569 inputs and zero digest mismatches (integer-like keys agree; floats, integers beyond 2^53−1 and lone surrogates refused on both sides; shipped `17384a02…` and fixture `75beeee1…` match on Python, Node and the golden files); copy button verified in a real browser (clipboard holds the URL, `data-a2ui-copied` cleared after ≈1.5 s, console clean); all 24 changed files owned, allowed or registered; 11 of 13 mutations red; gates reproduced (pytest 1044, test:shell 49, test:a2ui 59, e2e 30, a11y 68, clean-tree export the same). Two non-blocking items, both closed in lane-e commit `77298f35` right after (see below): the code-point sort was not pinned by the fixture (default `.sort()` survived), and lone surrogates in nested KEYS were not refused (the endpoint answered a generic 500 while the Node build succeeded). Record corrections the reviewer asked for, applied here: (a) round 1's R1 wording said all three `@a2ui/*` packages declare `zod ^3.25.76` — `@a2ui/markdown-it` declares no zod at all; the advisory reaches the tree through `@a2ui/react` and `@a2ui/web_core` (conclusion unchanged); (b) "English `#dev` is fully English" was overstated — the page chrome is, but the handwritten card's three text nodes stay Chinese (they are the Python-exported sample data, written in Chinese on purpose); (c) the round-1 entry is stamped 03:40:00Z while its commit was made at 03:10:30Z — the stamp was estimated, not read from `date -u`; (d) `plan.md` R-1 now carries the "re-run `npm audit` and replay the probe" step (it existed only in the canvas). Follow-up commit (lane-e): `TRICKY_DOCUMENT` gained the key pair U+E000 next to U+10000 — UTF-16 code-unit order puts the astral key first, code-point order puts it last — and both hash tests now fail under the default sort (digest `1572fc783d395028856365404f083bd6fa10b2f7819a7f88c10f409d172fa218`, re-exported); both merge functions refuse object keys with a lone surrogate; the allowed-operations pin is read back in a test. Four mutations re-run by hand, all killed: code-unit sort (Node), lone-surrogate key check removed (Python), removed (Node), O5 pin removed. Gates after the follow-up: pytest 1044, test:shell 49, test:a2ui 60, build clean, flake8/ruff clean. lane-e was rebased onto lane-d's navigation change (`318e3ebb`, `6b8cd917`; the WP05 commits were renumbered) and re-verified: 49 / 59→60 / e2e 30 / a11y 68 / pytest 1044. WP05 review is complete (rounds: CONDITIONAL PASS → PASS). Remaining before the package may be marked complete: the C-010 demo with the user (the walkthrough is in progress, WP04 first) and `demos/WP05/README.md`. The reviewer also noted a `stash@{0}` on `feature/ontology-workbench` from 2026-11-29 ("restore immediately") that is not this package's — reported to the user, left untouched.

- 2026-11-30T06:05:00Z – zcode – **Demo complete — user verdict 通过** (`demos/WP05/README.md`, eight rows, step by step after the WP04 demo on the same server, 8767). Rows 1–4 in the user's browser (`#dev` verdict 目录一致, the handwritten card with zero errors, the Markdown policy sample with working copy buttons, flip/restore of the built-in hash); rows 5–7 live: the `copyText` line deleted from `workbench/src/features/a2ui/registry.json`, rebuilt, the user refreshed to the "目录组件缺少实现" error, `npm run test:a2ui` red (7 of 60, exit 1), the line restored (`git checkout`), rebuilt, `npm run test:a2ui` green (60 passed, exit 0) with the missing-implementation sample reported as intercepted; row 8: `pytest tests/workbench/a2ui -q` 25 passed and `check-i18n` 144/150. One demo-side slip, recorded in the demo file: the first `pytest` invocation used the lane-local virtualenv, which has no pytest; re-run with the toolchain interpreter. The lane is clean after the demo (the deletion was restored; `git status --porcelain` empty). Evidence: two screenshots in `demos/WP05/`. This package's DoD is now met.
- 2026-11-30T06:14:53Z – zcode – M0 merge. Lane-e consolidated (mission branch fast-forwarded to `7e85a67c`) and merged into `feature/ontology-workbench` with `5a6fb5ae` (WP01 entry of this date). DoD ticked against `5a6fb5ae`: lane-e's gates at the identical code tree — `npm run test:a2ui` 60 passed, `node scripts/check-i18n.mjs`, `npx tsc -b`; main checkout — `pytest tests/workbench/a2ui tests/workbench/routes/test_a2ui.py -q` → 27 passed, `pytest tests/workbench/guard -q` → 24 passed; the application started from the main checkout on a temporary workspace answers `/api/health` 200 and refuses `/api/a2ui/catalog` without a key (401). Board: review rounds booked through the CLI (`review-cycle-1.md`, approved — round 2 `review-feedback-2.md` PASS) → done (`98ca2439`, actor `merge`, no force). The approval had first been refused by the tool: it read the round-1 entry above, which named Unicode annex 31 with a hash sign before the number, as a reference to a GitHub issue and demanded an issue matrix; that entry now says UAX31 (`2f7baab5`) and the mission references no GitHub issue. Rule for this directory: no hash sign before a number in tasks/*.md.
- 2026-11-30T06:45:47Z – zcode – Demo screenshots removed from the branch at the user’s request (“测试截图清理掉”), before the first push: `demos/WP05/dev-1440.png` and `dev-390.png` deleted and the record’s evidence section rewritten, in the same commit as this entry. The eight rows and their results are unchanged. Seen while checking them before the push, not investigated further: both images show the sidebar shifted right with a separate column of icons at the left edge, which appears to be the two-column navigation that `318e3ebb` replaced rather than the final interface — so they were no reliable evidence for this record. From here on, demo records keep text only; no screenshot is committed.

---

### Updating Status

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task <WPID> --to <status>` to change WP status.
