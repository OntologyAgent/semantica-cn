---
work_package_id: WP04
title: 前端壳与设计规范
dependencies:
- WP01
- WP03
requirement_refs:
- FR-080
- FR-082
- FR-083
- NFR-004
- NFR-006
- C-006
- C-008
- FR-124
planning_base_branch: feature/ontology-workbench
merge_target_branch: feature/ontology-workbench
branch_strategy: Planning artifacts for this mission were generated on feature/ontology-workbench. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feature/ontology-workbench unless the human explicitly redirects the landing branch.
subtasks:
- T018
- T019
- T020
- T021
- T022
- T023
phase: Phase 0 - 地基（M0）
history:
- at: '2026-11-29T13:20:12Z'
  actor: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: frontend-freddy
authoritative_surface: workbench/src/shell/
create_intent:
- workbench/DESIGN.md
- workbench/README.md
- workbench/.gitignore
- workbench/.npmrc
- workbench/package.json
- workbench/package-lock.json
- workbench/tsconfig.json
- workbench/vite.config.ts
- workbench/vitest.config.ts
- workbench/playwright.config.ts
- workbench/scripts/shoot.py
- workbench/scripts/measure.js
- workbench/scripts/a11y-scan.mjs
- workbench/scripts/check-i18n.mjs
- workbench/src/main.tsx
- workbench/src/App.tsx
- workbench/src/router.tsx
- workbench/src/api/client.ts
- workbench/src/api/identity.ts
- workbench/e2e/shell.spec.ts
execution_mode: code_change
owned_files:
- workbench/DESIGN.md
- workbench/README.md
- workbench/.gitignore
- workbench/.npmrc
- workbench/package.json
- workbench/package-lock.json
- workbench/tsconfig.json
- workbench/vite.config.ts
- workbench/vitest.config.ts
- workbench/playwright.config.ts
- workbench/scripts/shoot.py
- workbench/scripts/measure.js
- workbench/scripts/a11y-scan.mjs
- workbench/scripts/check-i18n.mjs
- workbench/src/main.tsx
- workbench/src/App.tsx
- workbench/src/router.tsx
- workbench/src/styles/**
- workbench/src/i18n/**
- workbench/src/security/**
- workbench/src/api/client.ts
- workbench/src/api/identity.ts
- workbench/src/shell/**
- workbench/tests/setup/**
- workbench/tests/shell/**
- workbench/e2e/shell.spec.ts
priority: P0
role: implementer
tags:
- M0
- has-ui
- demo-required
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP04 – 前端壳与设计规范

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

本工作包是全部前端工作包的地基，交付「可交付页面」深度的应用壳：设计规范先于任何组件落盘（预设、豁免、退让顺序、每个界面回答的问题，以及为任务台预留的裁决位置），然后是语义 token、五态七态、国际化（键集对等与类型增强两半都搬）、只存内存的密钥、带鉴权的接口客户端、应用壳（图标栏、侧栏、内容区、页面框架）与通用状态原语，并把构建产物输出到包内 `semantica/workbench/static/`。本包只有壳，没有任何业务页面——项目、本体、任务台由后续工作包以 `src/features/<域>/**` 追加。完成即满足：

- **设计规范先行**：`workbench/DESIGN.md` 单独提交且早于第一个组件文件；写明中性预设、语义 token、五态七态、数字排版、退让顺序、每个界面回答的问题，以及任务台的预留裁决（深色任务队列作为签名元素的理由、1280 以下的响应式特例）。
- `cd workbench && npm ci && npm run build` 成功，产物落在 `semantica/workbench/static/`（有 `index.html` 与 `assets/`），不落在 Explorer 使用的共享静态目录。
- 真实应用启动后粘贴密钥进入壳：浏览器控制台零错误、零内容安全策略违例、没有任何远程资源请求；地址、本地存储、会话存储、日志里都没有密钥。
- 换用另一把密钥即切换身份，壳内显示的显示名与角色随之变化；中英切换后界面不出现原始键名，`node scripts/check-i18n.mjs` 通过。
- `npx playwright test e2e/shell.spec.ts` 通过——只针对「构建产物 + 真实应用 + 临时工作区」，不针对开发服务器。
- `npm run test:a11y` 在壳的「页面 × 可直达状态 × 四档宽度」上无严重问题（serious / critical），且无横向滚动、焦点不被遮挡。

对应需求：FR-080、FR-082、FR-083、NFR-004、NFR-006、C-006、C-008、FR-124。

## Context & Constraints

**先读**（设计文档都在 `kitty-specs/ontology-workbench-01M8K940/`）：`plan.md` 的「Technical Context」「供应链安全（新增依赖）」「Project Structure」、IC-08、IC-18（任务台裁决的出处）、Test Strategy 的「端到端」「可访问性」「人工门」三行、Risks 的 R-4 与 R-13；`research.md` 的 R4（Explorer 的构建会清空共享静态目录、国际化「两半」的做法）、R6（界面技能要点与实测差异）、R10（仓库工程约束）、D-T9、D-T10；`spec.md` 的 FR-080、FR-082、FR-083、NFR-004、NFR-006、NFR-007、C-006、C-008、C-010、FR-124；`contracts/rest-api.md` 的「约定」（错误形态、主机校验、内容安全策略、`/health`、`/identity`）与 `contracts/openapi.yaml` 的 `Health`、`Identity`；`quickstart.md` 的「准备」与「M0」。界面规则的只读参考（不复制进仓库）：`/Users/luofisher/ToolsChain/UI Design/skill/ai-admin-ui/SKILL.md`、`references/agent-interaction-design.md`（§3.1 任务台布局与响应式特例、§7.5 暗色任务队列、§13 冲突裁决）、`assets/DESIGN.template.md` 与 `assets/tokens-neutral.css`（章节结构与 token 取值的来源）。

**依赖与接线**：

- WP01 已交付入口 `semantica-workbench`（`--host`、`--port`、`--workspace`、`--no-browser`）、`create_app()`（主机校验、跨源校验、内容安全策略、把 `semantica/workbench/static/index.html` 挂载到 `/` 并对非接口路径回退到前端路由、统一错误形态 `{ "error": { "code", "message", "details" } }`）与无鉴权的 `GET /api/health`（含 `frontend_present`）。本包的构建目录就是它检测的那个目录；本包不改任何后端文件。
- 身份不在本包的依赖声明里，但「粘贴密钥进入壳」需要它：预置三个身份（建模者 / 评审者 / 发布者）的密钥与 `GET /api/identity`（`{ id, display_name, roles, assurance }`）由 WP03 交付，与本包同属 M0、并行开发。因此：模块与组件的单测用测试替身；端到端、可访问性扫描与**演示**以 WP03 已合入 `feature/ontology-workbench` 为前置（见 Risks）。
- 后续工作包的接入点只有两处：新增 `workbench/src/features/<域>/**`，在 `workbench/src/router.tsx` 登记（属于它们的小改动）。路由表、状态原语、接口客户端、语言资源与端到端辅助都要按「别人只增不改」来设计。

硬性约束：

- **开闭原则（C-001）**：本包全部是新增文件，落在 `workbench/` 与 `kitty-specs/ontology-workbench-01M8K940/demos/WP04/`；允许触碰的既有文件只有 `pyproject.toml` / `uv.lock` / `MANIFEST.in`，本包一个都不碰。不改上游 `.gitignore`，不新增持续集成文件（决策 D-CI）。
- **构建输出目录**必须是包内 `../semantica/workbench/static`（相对 `workbench/vite.config.ts`），绝不能是 `../semantica/static`：Explorer 的 Vite 配置对该目录设了 `emptyOutDir: true`，写进去的东西会被它的构建清掉（R-4、D-T9）。
- **依赖与供应链**：不引入界面组件库、路由库、状态管理库、对象关系映射（plan 的前端依赖清单里没有）；依赖经 `npm ci` 按锁文件安装，锁文件入库；Playwright 与 axe 封装精确锁版；安装脚本纪律见 T019。文档没有给出的版本号（Node 线、Playwright、axe、测试工具包）不照抄任何现成数字，由实现者核对后写入并记入活动日志。
- **密钥纪律（NFR-004）**：密钥只存内存——不进地址、`localStorage`、`sessionStorage`、Cookie、日志、错误对象；身份只由每请求的 `X-API-Key` 确定，服务端没有代为切换身份的入口，「切换身份」就是换一把密钥。保证级别 `local` 在界面上如实显示为「本地」。
- **界面规则（C-008）**：以 `DESIGN.md` 为准；不使用渐变、玻璃模糊、圆角配彩色左侧条、彩色圆底图标、表情符号或 Unicode 字符充当图标、斑马纹配大写表头、KPI 迷你折线；组件内不写裸色值；每屏一个实心主按钮、一个名词性 `h1`；表格数字右对齐、tabular、等宽；页面永不横向滚动；键盘全程可达、焦点不被吸顶栏遮住、图标按钮有可访问名、不禁粘贴。
- **仓库工程规范（C-006）**：提交信息用 Conventional Commits；测试按模块运行，不要全量 `pytest`（仓库已知有跨测试状态污染）；后端环境用 `uv`；示例与夹具一律虚构（C-004）。
- **内容安全策略**：以 WP01 实际下发的响应头为准。若 `style-src` 不含 `'unsafe-inline'`，组件不得使用内联 `style` 属性与 `<style>` 标签（样式一律走 CSS 文件与 CSS 变量）；不加载任何远程字体、图片或脚本。

本工作包**不做**：任何业务页面，也不做用示例数据冒充的功能（项目与来源页面是 WP12；类表、属性表、质量、快照页面是 WP14；任务台是 WP21、WP22；页内 AI 是 WP24）；A2UI 渲染库及其宿主（WP05）；事件流客户端 `src/api/sse.ts`（WP10）；暗色主题（开放问题 Q-02 未裁决）；接入上游持续集成（D-CI）。

## Branch Strategy

- **Strategy**: Planning artifacts were generated on feature/ontology-workbench; completed changes must merge back into feature/ontology-workbench.
- **Planning base branch**: `feature/ontology-workbench`
- **Merge target branch**: `feature/ontology-workbench`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

执行工作树按 `lanes.json` 计算出的车道分配；本工作包依赖 WP01，须在它合入 `feature/ontology-workbench` 之后开始：

```bash
spec-kitty agent action implement WP04 --agent zcode
```

## Subtasks & Detailed Guidance

### Subtask T018 – 设计规范先行：`DESIGN.md`

- **Purpose**: 界面技能的工作流固定为「先落 `DESIGN.md` 再动笔」（FR-083）。后续每个前端工作包都以它为裁决依据；任务台的裁决必须在这里先留位，否则 WP22 会各写各的。
- **Steps**:
  1. 新建 `workbench/DESIGN.md`，章节顺序照技能的 `assets/DESIGN.template.md`：Overview → Colors → Typography → Layout → Elevation & Depth → Shapes → Motion & Micro-interaction → Voice & Content Strategy → Components → Do's and Don'ts。Overview 写明：深度为「可交付页面」（任务台在 M2 升为 agent 界面）；预设为「中性」，配一句理由（没有品牌色相的授权；暖纸预设有「AI 聚集外观」的风险，见技能冲突裁决第 2 条）。
  2. 「每个界面回答的问题」表：一行一个界面，写明「最大的那块」是什么。至少覆盖 `contracts/a2ui-catalog.md` 组件表「回答的问题」一列与 FR-100 已给出的界面：项目列表与设置、来源、类表、属性表、草稿编辑、术语映射、质量报告、快照时间线与差异、任务台（「它在做什么、需不需要我」）、运行视图（「这个任务在做什么，需要我做什么」）、治理页。
  3. 状态矩阵与数字排版：五态（加载阶梯、空态三分、错误三问、正常、边界）与七态逐项写本项目的落点；表格数字右对齐、tabular、等宽只给机器标识与量；列表默认 6 行加「另外 N 条」，完整列表回管理台分页。
  4. 退让顺序（FR-082）：折叠导航 → 收起侧板 → 表格转两行列表；管理台档位：设计 1280 与 1440、测试 375 / 768 / 1024 / 1440，窄于 980 侧栏折叠、窄于 640 表格转两行列表，页面永不横向滚动；对话是旁路——不加常驻聊天侧栏，入口挂在已有位置。
  5. **为任务台预留的裁决**（本包只写裁决与理由，不做组件，WP22 落实）：(a) 豁免记录——任务台的队列栏用深色，理由：它不是导航，是状态队列（机器在活动的区域）；管理台导航保持浅色；`--machine-*` 一组 token 已定义，把它们指向亮色 token 即可整体切回。(b) 签名元素——深色任务队列，每屏最多一处。(c) 1280 以下的响应式特例表：不低于 1440 四区并列；1280–1439 凭据栏收到 280；980–1279 凭据栏变为运行视图里的抽屉或页签、队列收到 200；窄于 980 单列，顶部页签切换队列 / 运行 / 凭据，队列进抽屉，审批卡吸顶，输入旁路固定在底部；窄于 640 步骤行两行化，审批卡的三个动作纵向堆叠、批准按钮高 44。(d) 管理台里的 agent 侧板宽 400（320–480），按画布宽度而不是视口退让。
  6. 「盘点」「示例数据的来源」「Do's and Don'ts」：示例数据一律虚构并标注（C-003、C-004）；把最容易被违反的禁止手法逐条列进 Do's and Don'ts。
  7. 单独提交本文件（`docs(workbench): …`），之后才开始组件的提交。
- **Files**: `workbench/DESIGN.md`。
- **Parallel?**: 与 T019 并行（工程骨架不含组件）；T020–T023 必须在它合入之后。
- **Notes**: 技能文档的原文段落不整段搬进仓库——`DESIGN.md` 写的是本项目的裁决与理由；token 的变量名与取值可以取自技能的中性预设（plan §Project Structure）。暗色主题未裁决（Q-02）：写明「全站亮色；`--machine-*` 仅用于任务台队列栏」。开放问题（审批超时、放权阈值等数值）不要在这里编造，写「待按业务校准」。
- **验证**: `cd workbench && for k in "## Colors" "## Layout" "## Components" "退让" "状态队列" "1280" "回答的问题" "Do's and Don'ts"; do grep -q -- "$k" DESIGN.md || { echo "DESIGN.md 缺少: $k"; exit 1; }; done`，再核对 `git log --diff-filter=A --format=%ct -- workbench/DESIGN.md` 早于 `git log --diff-filter=A --format=%ct -- workbench/src/shell` 的第一条。变红条件：任一裁决或章节缺失；`DESIGN.md` 与组件在同一次提交里首次出现。

### Subtask T019 – 工程骨架与构建到包内目录

- **Purpose**: 让 `npm ci && npm run build` 成为唯一的前端构建入口，产物直接落进后端包内目录，被 WP01 的应用壳挂载。
- **Steps**:
  1. `workbench/package.json`：`private: true`、`type: module`；`engines` 钉实施时仍受支持的 Node LTS 线（R-13：不沿用已过维护期的 Node 20；主版本号由实现者核对 Node 发布计划后写入）；`scripts` 至少含 `build`（`tsc -b && vite build`）、`typecheck`、`test:shell`、`test:a11y`、`check:i18n`、`e2e`。依赖：`react` / `react-dom` `^19.2.4`，`i18next` `^26.4.1` 与 `react-i18next` `^17.0.13`（与 Explorer 已锁的版本线一致），`vite` `^6.4.4`，`typescript` `~5.9.3`（均来自 plan）；其余工具包的版本由实现者核对后写入，Playwright 与 axe 的 Playwright 封装用精确版本。
  2. 安装脚本纪律（plan §供应链安全、开放问题 Q-09）：做法由实现者实测本机 npm 后决定——若 npm 支持脚本允许机制（`allowScripts` / `strict-allow-scripts` 一类），把允许清单写进 `package.json` 并在 `.npmrc` 打开严格模式；否则 `.npmrc` 设 `ignore-scripts=true`，只对确需安装脚本的包逐个评估后单独重建。判定标准：干净克隆里 `npm ci` 不执行允许清单之外任何包的生命周期脚本；锁文件里带 `hasInstallScript` 的包逐个在活动日志列出用途。
  3. `workbench/.npmrc`：`engine-strict=true`、公共 npm 注册表、上面的脚本策略。`workbench/.gitignore`：`node_modules/`、`screenshots/`、`playwright-report/`、`test-results/`、`.tmp/`、`*.tsbuildinfo`（构建产物在仓库别的目录，由 WP01 的 `semantica/workbench/.gitignore` 忽略）。
  4. `workbench/tsconfig.json`：与 `explorer/tsconfig.app.json` 同口径（`moduleResolution: "bundler"`、`strict`、`verbatimModuleSyntax`、`jsx: "react-jsx"`、`noUncheckedSideEffectImports`），另开 `resolveJsonModule`（语言资源与后续的目录文件以 JSON 导入）；是否沿用它的三文件工程引用结构由实现者决定。
  5. `workbench/vite.config.ts`：`build.outDir` 为 `path.resolve(__dirname, '../semantica/workbench/static')`，`emptyOutDir: true`（专属目录，清空无副作用）；`base: '/'`；开发服务器把 `/api` 代理到本机工作台端口（只为本地开发，端到端与演示都不用它）；构建目标与 esbuild 相关问题参照 `explorer/vite.config.ts` 里的注释处理。
  6. `npm ci && npm run build`；启动 `semantica-workbench --port 8765 --no-browser`，`curl -s localhost:8765/api/health` 的 `frontend_present` 为 `true`，浏览器打开 `http://127.0.0.1:8765` 得到构建产物而不是 503。
  7. `workbench/README.md`：安装、构建、测试、端到端与脚本的用法；三条硬规则（端到端只打构建产物 + 真实应用 + 临时工作区；密钥只存内存；产物目录是包内 `semantica/workbench/static/`）；提交 `package-lock.json`。
- **Files**: `workbench/package.json`、`workbench/package-lock.json`、`workbench/.npmrc`、`workbench/.gitignore`、`workbench/tsconfig.json`、`workbench/vite.config.ts`、`workbench/README.md`。
- **Parallel?**: 与 T018 并行；T020–T023 依赖它。
- **Notes**: `package.json` 的 `scripts` 会被后续工作包追加（`test:a2ui`、`test:console` 等），命名保持 `test:<域>`。Vite 的依赖预构建与构建目标保持一致，避免 Explorer 注释里提到的 esbuild 降级语法问题。
- **验证**: `cd workbench && npm ci && npm run build && test -f ../semantica/workbench/static/index.html && ls ../semantica/workbench/static/assets | head -1 && ! grep -n "semantica/static'" vite.config.ts`。变红条件：安装或构建失败、产物没有落在包内目录、输出目录被写成了 Explorer 的共享静态目录。

### Subtask T020 – 语义 token、基础样式与国际化

- **Purpose**: 把「样式只认语义 token」与「两种语言键集对等」变成构建期就会失败的检查，避免后续页面各写各的颜色、界面显示原始键名（research.md 里国际化只搬一半的教训 F-20）。
- **Steps**:
  1. `workbench/src/styles/tokens.css`：语义 token，变量名与取值取自技能的中性预设——`--ground`、`--surface`、`--raised`、`--card`、`--active`、`--border`、`--rule`、`--control`、`--text`、`--muted`、`--faint`、`--primary`（含 `--primary-hover`、`--primary-ink`）、`--accent`、`--positive` / `--negative` / `--warning` 及各自的胶囊底与墨色、`--attention-*`、`--machine-*`，以及圆角、间距、行高、控件高度、字族、`--mono` 与字阶。命名按用途不按色相。
  2. `workbench/src/styles/base.css`：重置、可见的 `:focus-visible` 焦点环（不写没有替代的 `outline: none`）、`prefers-reduced-motion`、`.num`（tabular）与 `.mono`、表格基础样式（表头 12px、常规字重；数字列右对齐）、滚动容器的键盘可达（`tabindex="0"` 加可访问名）。
  3. `workbench/src/styles/a2ui-tokens.css`：把 A2UI 渲染库的 `--a2ui-*` 主题变量映射到语义 token。变量清单以 WP05 安装的已发布包为准：本包先建文件并把已知变量指过去，WP05 核对补齐（届时是它的小改动）。
  4. `workbench/src/i18n/en.json` 与 `zh.json`：根键 `translation`，键名用点分命名空间（`nav.*`、`shell.*`、`state.*`、`identity.*`）。`workbench/src/i18n/index.ts` 照 `explorer/src/i18n/index.ts` 的做法把**两半都搬**过来：`zh.translation` 用 `satisfies` 约束为「不缺 `en` 的任何键、也不多出 `en` 没有的键」；`workbench/src/i18n/types.d.ts` 用 `CustomTypeOptions` 做类型增强，让写错的键名编译失败。资源内联、初始化同步完成、`fallbackLng` 为 `en`、`useSuspense: false`。
  5. 初始语言解析顺序照 Explorer：地址里的 `?lang=` → 本地存储的语言偏好（键 `semantica.workbench.lang`，**只有语言偏好可以进本地存储**）→ `navigator.language` 以 `zh` 开头 → `en`；`languageChanged` 时同步 `<html lang>` 与 `document.title`。
  6. 语言切换控件：有可访问名，切换不重载页面，当前语言不只靠颜色表达。
  7. `workbench/scripts/check-i18n.mjs`：读两份资源，断言键集（递归）完全相同、没有空字符串、`zh` 没有独有键；再扫描 `src/**/*.ts(x)` 里 `t('…')` / `t("…")` 的字面量键，断言两份资源里都有；任何一条不满足即非零退出并列出差异。
- **Files**: `workbench/src/styles/**`、`workbench/src/i18n/**`、`workbench/scripts/check-i18n.mjs`。
- **Parallel?**: 与 T021 并行（不同目录）；T022 依赖两者。
- **Notes**: 中文与英文的文案预留三到四成的长度膨胀；时间相对化、数字本地化走 `Intl`，不硬编码日期格式。任务台组件的文案（审批卡九态、步骤行八态、凭据面板八种情况）以后也放在这两份资源里（`contracts/a2ui-catalog.md` §定位）。
- **验证**: `cd workbench && node scripts/check-i18n.mjs && npx tsc -b && ! grep -rnE '#[0-9a-fA-F]{3,8}\b' src --include='*.tsx'`。变红条件：任一语言缺键或多键、代码里用了资源中不存在的键（类型增强让 `tsc` 同时失败）、组件源码里出现裸色值。

### Subtask T021 – 密钥、身份与接口客户端

- **Purpose**: 身份只认每请求的 `X-API-Key`，密钥只能待在内存里；所有页面都经同一个客户端说话，错误形态只解析一次。
- **Steps**:
  1. `workbench/src/security/keys.ts`：模块级内存状态——`setActiveKey(key)`、`getActiveKey()`、`clearActiveKey()`、`rememberIdentity(identity, key)`、`switchIdentity(id)`、`subscribe(listener)`。本会话验证过的身份可以在它们之间切换（会话内选择身份），刷新即丢失。禁止写 `localStorage` / `sessionStorage` / Cookie / `indexedDB`，禁止把密钥拼进地址、交给 `console.*`、放进抛出的错误对象或 `cause`。
  2. `workbench/src/api/client.ts`：`request(path, init)` 封装 `fetch`——自动带 `X-API-Key`；非 2xx 解析统一错误形态 `{ "error": { "code", "message", "details" } }` 为 `ApiError { status, code, message, details }`；401 清除当前密钥并广播 `unauthorized`；503 且表示「尚未配置身份」时抛出带标记的错误（界面显示专门的出路）；网络失败抛 `OfflineError`。导出 `getJson` / `sendJson`。
  3. `workbench/src/api/identity.ts`：`verifyKey(key)` 调 `GET /api/identity`，返回 `{ id, display_name, roles, assurance }`；`useIdentity()` 钩子给出当前身份、加载态与错误态。
  4. 测试替身：`workbench/tests/setup/**` 里的 `fetch` 桩按路径返回固定响应，并记录请求头供断言。
  5. 单测 `workbench/tests/shell/keys.test.ts` 与 `client.test.ts`：见「验证」。
- **Files**: `workbench/src/security/**`、`workbench/src/api/client.ts`、`workbench/src/api/identity.ts`、`workbench/tests/shell/**`、`workbench/tests/setup/**`。
- **Parallel?**: 与 T020 并行。
- **Notes**: 不做「记住密钥」「自动登录」；密钥输入框的类型是密码且允许粘贴。403 的文案要区分「身份缺少所需角色」与「主机或来源不被允许」（后者是部署问题，提示检查监听地址与主机头）。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/shell/keys.test.ts tests/shell/client.test.ts`。变红条件：密钥模块调用了任何存储的 `setItem`（测试给 `localStorage` / `sessionStorage` 打桩并断言调用次数为零）、请求没带 `X-API-Key`、错误形态没被解析成 `ApiError`、401 之后密钥仍在内存里。

### Subtask T022 – 应用壳、页面框架、路由与状态原语

- **Purpose**: 给全部管理台页面一个一致的壳，并把五态七态做成可复用的原语，后续工作包不再各画加载与错误。
- **Steps**:
  1. `workbench/src/main.tsx` 挂载 `workbench/src/App.tsx`：没有密钥渲染密钥入口 `KeyGate`，有密钥渲染 `AppShell`；最外层错误边界显示壳级错误态而不是白屏。
  2. `KeyGate`：密码型输入框（允许粘贴）+「进入」（本屏唯一实心主按钮）+ 一句说明「密钥只保存在本页内存，刷新后需重新输入」；错误显示在输入框下方（`role="alert"`，保留输入）：401「密钥无效」、503「服务端尚未配置身份」、离线「无法连接服务」，各给出下一步。
  3. `AppShell`（`workbench/src/shell/AppShell.tsx`）：图标栏（宽 56，模块入口，带可访问名）+ 侧栏（宽 210–260，浅色，行高 32、节距 34，选中态是中性灰胶囊、不带左侧色条）+ 内容区 + `PageFrame`（每屏一个名词性 `h1`，24px / 600，不写欢迎语；标题右侧只放真实操作与新鲜度戳）。身份区显示显示名、角色与保证级别「本地」，提供「换一把密钥」与本会话已验证身份之间的「切换身份」。
  4. `workbench/src/router.tsx`：手写路由表（不引入路由库）——`routes: RouteEntry[]`，每项含 `path`、`nav`（是否进侧栏）、`labelKey`、`delivered`、`component`（动态 `import()` 懒加载）。本包登记：`/`（壳的落地页「概览」，只显示真实事实——`GET /api/health` 的能力逐项可用性与 `frontend_present`、`GET /api/identity` 的当前身份与角色）和后续模块的占位目的地（项目、本体、质量、版本、任务台、治理：`delivered: false`，侧栏里标「未交付」，内容区显示壳的未交付状态，不出现任何示例数据）。未知地址显示「找不到页面」状态。
  5. 窄屏退让：窄于 980px 侧栏折叠成图标栏或顶栏（保留可访问名）；提供表格转两行列表的样式钩子（窄于 640px，字段不丢只换行）；页面永不横向滚动。
  6. 状态原语（`workbench/src/shell/states/**`）：`Loading`（阶梯：不到 300ms 不指示、300ms–2s 轻量指示、2–10s 与内容同尺寸的灰条骨架；禁无限转圈）、`Empty`（首次使用 / 无结果 / 已清空三分）、`ErrorState`（发生了什么、为什么、能做什么 + 重试 + 上次正常时间）、`Partial`、`Forbidden`（无权限：专门文案与出路，不是 404）、`Offline`、`NotDelivered`（未交付模块）。取数的块配齐五态，按钮、输入框、侧栏项配齐七态（default / hover / focus / active / disabled / loading / error）。
  7. 每个状态都要能靠地址直达：把状态写进地址的哈希（如 `#state=loading`、`#state=error`、`#state=forbidden`、`#state=offline`），切换入口只放在页脚的一行文字链接里或只在地址带哈希时出现，不做浮动按钮——供可访问性扫描与截图使用。
- **Files**: `workbench/src/main.tsx`、`workbench/src/App.tsx`、`workbench/src/router.tsx`、`workbench/src/shell/**`、`workbench/tests/shell/**`。
- **Parallel?**: 否——依赖 T020 与 T021；T023 的端到端依赖它。
- **Notes**: 地址形态（路径段还是哈希段）由实现者决定，判定标准：`#dev` 这类哈希入口可用（WP05 的调试入口依赖它）；刷新任意地址回到同一页面（WP01 已对非接口路径回退 `index.html`）；密钥永不进地址；不新增路由依赖。占位目的地必须明示「未交付」，后续工作包登记真实页面时把对应占位项替换掉。
- **验证**: `cd workbench && node --import tsx --import ./tests/setup/dom.mjs --test tests/shell/`。变红条件：没有密钥时直接渲染了壳、未知地址渲染成空白、一屏的 `h1` 不恰好一个、切换语言后 `<html lang>` 没有同步、侧栏选中态带彩色或左侧色条、窄于 980px 时侧栏没有折叠。

### Subtask T023 – 测试、端到端与审查工具链

- **Purpose**: 让「在真实浏览器里读到界面的 DOM」成为可重复的命令：单元测试基座、只打构建产物的端到端、可访问性扫描矩阵、截图与尺寸测量。
- **Steps**:
  1. `workbench/tests/setup/**`：(a) DOM 引导模块——把 `explorer/tests/explorerCapabilities.test.tsx` 里内联的 jsdom 引导抽成共享模块，经 `--import` 加载；(b) 测试用的国际化初始化；(c) `fetch` 桩与请求记录器；(d) 端到端辅助：启动真实应用到临时工作区并取得预置密钥、`enterKey(page, role)`、`api()`、`createProject()`——后续工作包复用，缺什么由它们以小改动补充。
  2. `workbench/tests/shell/**`：密钥、接口客户端、身份、路由、壳与状态原语的单元测试，逐条覆盖 T021、T022 的变红条件。
  3. `workbench/playwright.config.ts`：`testDir` 为 `./e2e`；`webServer` 用 WP01 的入口启动**真实应用**到临时工作区（`semantica-workbench --host 127.0.0.1 --port <固定端口> --no-browser --workspace <临时目录>`），`reuseExistingServer: false`；`baseURL` 指向它；浏览器项目 chromium、firefox、webkit。配置里不得出现 Vite 开发服务器。
  4. `workbench/e2e/shell.spec.ts`：(a) 粘贴建模者密钥 → 壳出现，身份显示名「建模者」；(b) 全程收集控制台错误、页面异常、内容安全策略违例与全部请求的来源主机，断言零错误、零违例、全部同源；(c) 每一步断言地址不含密钥、`localStorage` 与 `sessionStorage` 里没有密钥；(d) 无效密钥 → 「密钥无效」且停留在入口；(e) 换评审者密钥 → 显示名与角色变化；(f) 语言切换 → 文案变化且无原始键名；(g) 375 与 768 宽度下无横向滚动、导航可达；(h) 刷新后回到密钥入口；(i) 未知地址 → 找不到页面状态。
  5. `workbench/scripts/measure.js`（Node + Playwright）：对给定页面与宽度进入应用后测量——视口、是否横向溢出、逐个可聚焦元素获得焦点后是否在视口内且未被遮挡（`elementFromPoint` 命中焦点元素或其后代）、带 `data-m` 的元素尺寸；带 `--assert` 时违例非零退出。
  6. `workbench/scripts/a11y-scan.mjs`（Node + Playwright + axe）：矩阵「页面 × 可直达状态 × 四档宽度 375 / 768 / 1024 / 1440」；每格跑 axe（WCAG 2.x A 与 AA 规则标签按所装 axe 版本的实际标签名），`impact` 为 serious 或 critical 即失败，同时执行测量脚本的溢出与焦点遮挡断言；`--shoot` 时每格出图；矩阵条目写在本脚本的清单里，后续工作包追加（它们的小改动）。
  7. `workbench/scripts/shoot.py`：保留技能的命令手感（`python3 scripts/shoot.py <页面> --widths 1440,768,390 [--measure]`），内部转调上面的 Node 脚本——应用要先粘贴密钥，纯无头 Chrome 命令行做不到；窄于 500px 用 Playwright 的真实视口，不用会出假图的窗口参数；输出到 `workbench/screenshots/`（不入库）。
  8. `workbench/vitest.config.ts`：默认不创建，取舍见 Notes。
- **Files**: `workbench/tests/setup/**`、`workbench/tests/shell/**`、`workbench/playwright.config.ts`、`workbench/e2e/shell.spec.ts`、`workbench/scripts/shoot.py`、`workbench/scripts/measure.js`、`workbench/scripts/a11y-scan.mjs`；条件创建 `workbench/vitest.config.ts`。
- **Parallel?**: 第 5–7 步的脚本可与 T022 并行；端到端在 T022 之后。
- **Notes**: 单元测试运行器按 plan 是 Node 内置 test runner（tsx + jsdom + testing-library，与 Explorer 一致），归属清单里的 `workbench/vitest.config.ts` 与之不一致（见 Risks）。端到端里密钥的来源由实现者根据 WP03 的实际交付决定：优先用工作区的身份配置在临时工作区预置测试身份；否则由启动包装进程捕获首次启动打印的密钥并只在测试进程的内存里传递。判定标准：测试结束后临时工作区不残留明文密钥文件，密钥不出现在 Playwright 的报告与追踪文件里。
- **验证**: `cd workbench && npx playwright test e2e/shell.spec.ts && npm run test:a11y`。变红条件：出现任何控制台错误或远程请求（哪怕一个字体请求）、地址或存储里出现密钥、窄屏出现横向滚动、axe 报出 serious 或 critical；`webServer` 不是 `semantica-workbench` 时评审直接打回。

## Test Strategy

按模块运行（前端在 `workbench/` 下，后端只跑与本包相关的守卫）：

```bash
cd workbench
npm ci                                   # 按锁文件安装，不执行清单外的安装脚本
npm run build                            # 产物进 semantica/workbench/static/，不入库
node scripts/check-i18n.mjs              # 两套语言键集对等 + 代码里用到的键都存在
npx tsc -b                               # 类型增强让写错的键名编译失败
node --import tsx --import ./tests/setup/dom.mjs --test tests/shell/
cd .. && semantica-workbench --port 8765 --no-browser &      # 手动冒烟：curl -s localhost:8765/api/health
cd workbench && npx playwright test e2e/shell.spec.ts        # 构建产物 + 真实应用 + 临时工作区
npm run test:a11y                        # 页面 × 可直达状态 × 四档宽度
python3 scripts/shoot.py shell --widths 1440,768,390         # 截图审查（人工门）
pytest tests/workbench/guard -q && pytest tests/workbench/test_packaging.py -q
```

夹具与数据：单元测试用 `workbench/tests/setup/**` 的 `fetch` 桩与测试身份，不依赖 WP03；端到端用临时工作区与真实启动的预置身份（前置 WP03）。壳没有业务数据——本包的界面上不出现任何示例数字；唯一出现的文字是真实接口返回的事实与「未交付」说明。

端到端只针对「构建产物 + 真实应用 + 临时工作区」在真实浏览器中运行；不用开发服务器加伪造接口，不复用已运行的服务。

既有测试不受影响：`pytest tests/test_python_support_policy.py -q` 通过；`cd explorer && npm run test:graph-store` 的结果与本包之前一致（Explorer 的构建目录没有被碰过）。

## Risks & Mitigations

- **输出目录写错会清空 Explorer 的静态目录** → 配置里写死包内路径并在 T019 的「验证」里断言；评审第一眼就看这个文件。
- **演示与端到端依赖 WP03 的身份，而它不在本包的依赖声明里** → 单测用替身先把壳做完；端到端、扫描与演示以 WP03 合入为前置。若演示时 WP03 未合入，只能演示「服务端尚未配置身份」的错误态，完整清单顺延到它合入之后补做，工作包在此之前不得标记完成。
- **测试运行器归属不一致**：归属清单含 `workbench/vitest.config.ts`，而 plan 规定前端用 Node 内置 test runner（与 Explorer 一致）→ 默认用内置 runner、不创建该文件，并在活动日志写明。只有实测证明内置 runner 无法满足本包测试（判定标准：testing-library 的环境或模块模拟在内置 runner 下有具体、可复现的障碍）时才切换：新增 vitest 依赖、启用该配置文件，并记入证据。
- **npm 的安装脚本允许机制不可用（Q-09）** → 退到 `ignore-scripts` 加逐包重建；锁文件差异里出现新的带脚本包即为评审阻断项。
- **内联样式与内容安全策略冲突** → 组件不写内联 `style`；以 WP01 实际响应头为准，评审时在浏览器里确认零违例。
- **占位目的地被误当成已交付功能** → 占位项一律 `delivered: false` 并明示「未交付」；后续工作包登记真实页面时必须替换对应占位项。

## Definition of Done

- [x] 六个子任务的「验证」逐条成立，命令与输出记入活动日志。
- [x] `node scripts/check-i18n.mjs`、`npx tsc -b`、单元测试、`npx playwright test e2e/shell.spec.ts`、`npm run test:a11y` 全部通过。
- [x] `workbench/DESIGN.md` 先于任何组件提交，任务台的预留裁决（深色队列的理由、1280 以下特例表、侧板宽度、退让顺序）都在文内。
- [x] 相对基线，本包只新增 `workbench/**` 与 `kitty-specs/**` 下的文件；`pytest tests/workbench/guard -q` 与 `pytest tests/workbench/test_packaging.py -q` 仍然通过。
- [x] 提交信息符合 Conventional Commits；没有真实企业名、真实单号；界面没有渐变、模糊、表情符号图标。
- [x] 已按演示清单向用户演示并留档：`kitty-specs/ontology-workbench-01M8K940/demos/WP04/README.md` 写有每行实际结果、证据文件名、演示日期与用户结论「通过 / 需返工」。

## 演示清单（开发完成后向用户演示 — C-010）

演示在**真实构建产物 + 真实应用**上进行：`cd workbench && npm ci && npm run build` 之后用 `semantica-workbench` 启动（不用开发服务器、不用伪造接口、不用静态截图），以 `quickstart.md`「准备」与「M0」的步骤为底，逐行操作给用户看。

**演示前准备**：

- 启动命令：`cd /Users/luofisher/ToolsChain/semantica-cn && source .venv/bin/activate && uv pip install -e ".[workbench]" && cd workbench && npm ci && npm run build && cd .. && semantica-workbench --port 8765 --no-browser`。
- 密钥：首次启动时终端打印建模者、评审者、发布者三把预置密钥（只打印一次）；演示用到建模者与评审者两把。它们由 WP03 交付，**演示以 WP03 已合入为前置**。密钥只贴进浏览器的输入框，不写进任何文件、幻灯片或截图。
- 数据：不需要任何业务数据（壳没有业务页面）。本地决策服务与对话模型都不需要——`/api/health` 里它们可用或不可用都不影响本包。
- 降级演示：另起一个空工作区（`semantica-workbench --port 8766 --no-browser --workspace <新的空目录>`）用于展示错误态；身份模块未就绪时受保护端点返回 503，壳应显示「服务端尚未配置身份」而不是白屏。

| # | 操作 | 预期结果（用户肉眼可核对） | 对应需求 |
|---|------|---------------------------|----------|
| 1 | 浏览器打开 `http://127.0.0.1:8765` | 看到密钥入口：一个名词性标题、一个密码型输入框、唯一的实心按钮「进入」、一行说明「密钥只保存在本页内存，刷新后需重新输入」；控制台零错误，网络面板的全部请求都发往 `127.0.0.1:8765` | FR-080、NFR-004 |
| 2 | 粘贴一串随手编的密钥，点「进入」 | 输入框下方出现「密钥无效」（错误色文字，输入保留），仍停在入口；地址栏里没有那串字符 | NFR-004 |
| 3 | 粘贴「建模者」密钥，点「进入」 | 进入壳：左侧图标栏与侧栏、右侧内容区；内容区标题「概览」，显示当前身份「建模者」、角色 `modeler`、保证级别「本地」，以及 `/api/health` 各项能力「可用 / 不可用」；控制台仍为零错误 | FR-080 |
| 4 | 依次点侧栏里的目的地 | 内容区切换、地址随之变化；选中项是中性灰胶囊（没有彩色、没有左侧色条）；标「未交付」的目的地进入后只有一行「此模块尚未交付」的说明，没有空白也没有示例数据 | FR-080、C-003 |
| 5 | 点语言切换，切到英文再切回中文 | 侧栏标签与页面标题在「概览 / Overview」之间变化，检查元素看到 `<html lang>` 在 `zh-CN` 与 `en` 之间变化；任何位置都不出现 `nav.`、`shell.` 这类原始键名 | FR-080 |
| 6 | 在身份区点「换一把密钥」，粘贴「评审者」密钥 | 身份区变为「评审者」、角色 `reviewer`；地址与存储里仍然没有密钥 | FR-092 |
| 7 | 把窗口缩到 980px 以下（或开发者工具切到 768、375 宽） | 侧栏折叠成图标栏或顶栏，图标都有名称提示；页面底部没有横向滚动条；标题完整可见 | FR-082、NFR-006 |
| 8 | 按 F5 刷新 | 回到密钥入口（密钥不持久）；开发者工具里本地存储与会话存储中没有密钥（至多只有语言偏好一项） | NFR-004 |
| 9 | 终端运行 `npm run test:a11y` 与 `python3 scripts/shoot.py shell --widths 1440,768,390` | 扫描输出 0 serious、0 critical，无横向溢出与焦点遮挡；`workbench/screenshots/` 下出现三张不同宽度的截图 | NFR-006 |

**演示留档**：演示后写入 `kitty-specs/ontology-workbench-01M8K940/demos/WP04/README.md`（清单、每行的实际结果、证据文件名、演示日期、用户结论「通过 / 需返工」）；截图或录屏放 `demos/WP04/`。没有这份留档，工作包不得标记完成。

**本包不演示的内容**：任何业务页面（项目与来源是 WP12；类表、属性表、质量、快照是 WP14）；`#dev` 调试入口与 A2UI 卡片（WP05）；任务台、审批卡、运行条（WP21、WP22）；停止与「从这里继续」（WP16）；预算条与权限清单（WP28）；暗色主题（未裁决）。

## Review Guidance

`/spec-kitty.review` 的重点：

1. `cat workbench/vite.config.ts`：输出目录是否为包内 `../semantica/workbench/static`；`git status` 确认 Explorer 的共享静态目录没有被动过。
2. `workbench/DESIGN.md` 是否先于第一个组件提交；任务台的四处预留裁决是否在文内（深色队列的理由、1280 以下特例表、侧板宽度、退让顺序）。
3. `cd workbench && grep -rnE "localStorage|sessionStorage|document\.cookie" src` 只命中语言偏好一处；`grep -rn "X-API-Key" src` 只在 `api/client.ts`。
4. 国际化两半都在：`index.ts` 的 `satisfies` 与 `types.d.ts` 的 `CustomTypeOptions`；故意在 `zh.json` 删一个键，`node scripts/check-i18n.mjs` 与 `npx tsc -b` 都应变红。
5. `playwright.config.ts` 的 `webServer` 命令是 `semantica-workbench` 且 `reuseExistingServer: false`；演示证据取自构建产物（地址是 `127.0.0.1:<端口>`，不是 Vite 的开发端口）。
6. 没有渐变、模糊、表情符号图标；组件源码里没有裸色值。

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

- 2026-11-30T00:05:00Z – zcode – Implemented T018–T023 in lane-d (`.worktrees/ontology-workbench-01M8K940-lane-d`, created by hand on top of lane-c because `spec-kitty agent action implement` needs the main checkout on the feature branch and it is on `main`; lane registration pending). Commits in order: `e7b874d7` (T018 DESIGN.md committed first, before any component), `482536c1`/rebased `633ee4a1` (T019 skeleton), `3ea79808`/rebased `5ea29ace` (T020 tokens + i18n + check-i18n), `7a4888f2`/rebased `54cfa3a0` (T021 keys + client), `7b81c483` (T022 shell/router/states), `0c586fb6`+`bf4039c2` (defects found by writing the tests + T023 tests/e2e), `d8671deb` (measure/a11y/shoot scripts; CSS-driven sidebar fold). Lane-d rebased onto lane-c's review-fix commit `f6291d48`. Quality gate (all run on the rebased lane, Node v26.5.0 / npm 11.17.0): `npm ci` clean (0 vulnerabilities, install scripts of esbuild/fsevents refused by the strict allowlist); `npm run build` → `../semantica/workbench/static/` (tsc -b + vite, 208 packages, no vitest config — see deviations); `node scripts/check-i18n.mjs` → 99 keys in both resources, 109 keys used in src/ all present; `npx tsc -b` clean; `npm run test:shell` → 49 passed (Node test runner + tsx + jsdom + testing-library); `npx playwright test e2e/shell.spec.ts` → 30 passed (chromium/firefox/webkit × 10) against the REAL application: `semantica-workbench --host 127.0.0.1 --port 8795 --no-browser --workspace <mkdtemp>` via `tests/setup/e2e-server.mjs`, `reuseExistingServer: false`, graceful SIGTERM, temp workspace deleted after the run, the three preset keys relayed over an owner-only Unix socket (never a file, never Playwright output; trace/video/screenshot off); brief items (a)–(i) each a test, and (b)+(c) re-asserted after every test via `watchPage.assertClean` + `assertNoKeyLeak` (zero console errors of page origin, zero CSP violations, all requests same-origin 127.0.0.1:8795, no key in address/localStorage/sessionStorage/cookie/rendered text/console); `npm run test:a11y` → 64 cells (16 matrix entries × 4 widths) 0 failing, 0 axe violations, axe 4.14.1 tags wcag2a/2aa/21a/21aa/22aa, plus overflow + focus-occlusion checks per cell, `--shoot` wrote 64 PNGs; `node scripts/measure.js / --widths 1440,768,375 --assert` → 0 violations (every focusable element in-viewport and un-covered via elementFromPoint, exactly one h1 per cell); `python3 scripts/shoot.py shell --widths 1440,768,390 --measure` → 3 screenshots, 0 violations (screenshots/ not committed); `pytest tests/workbench/guard -q` → 23 passed; `pytest tests/workbench/test_packaging.py -q` → 4 passed; `tests/test_python_support_policy.py` → 14 passed. Review-guidance greps: `localStorage|sessionStorage|document.cookie` in src → the language preference only (plus comments); `X-API-Key` in src → `src/api/client.ts` only. Headless smoke at 1440/768/375 in Chinese locale: no horizontal overflow (scrollWidth == innerWidth), the sidebar folds under 980px into a drawer, the rail keeps every module by accessible name. Defects found by writing the tests and fixed (commit 0c586fb6): an undelivered module had no h1 (now the module's noun title above the one-line state); the shell grid had three tracks for four children (7px horizontal overflow at 375px); both language buttons switched to the same "other" language; X-API-Key was attached in two files (now only api/client.ts via requestWithKey); a literal drawer shadow became the `--shadow-float` token; ErrorState edited translated text (last-good label split into its own key); the overview refetched on a language switch (data does not depend on language). Deviations recorded in `reasons-canvas.md`. The A2UI variable mapping (`src/styles/a2ui-tokens.css`) maps the @a2ui/web_core 0.16.1 base set onto the semantic tokens; WP05 verifies against the installed package and completes the per-component variables. Demo pending (C-010): the 演示清单 rows 1–9 will be walked with the user on the built bundle + real application before this WP may be marked complete; WP04 depends on WP03's identity work being merged (it is, via the rebase). Ready for review.

- 2026-11-30T00:22:00Z – zcode – Independent review round 1 returned CONDITIONAL PASS; feedback at `kitty-specs/ontology-workbench-01M8K940/tasks/WP04-frontend-shell-design/review-feedback-1.md`. The reviewer re-ran every gate (npm ci / build / check-i18n / tsc / 49 unit / 30 e2e twice / a11y 64 cells / measure / shoot / pytest guard 23 + packaging 4 + policy 14), confirmed scope clean (59 files, all under workbench/**; static output untracked; Explorer's semantica/static untouched), DESIGN.md committed first, and ran mutation checks proving the tests are genuine: a key leak to localStorage turns 4 unit tests red; duplicate h1 turns exactly the 3 h1 tests red; a remote <img> turns e2e red via CSP img-src; an injected <style> turns e2e red via style-src-elem; a coloured left bar turns both the CSS unit test and the e2e computed-style check red; deleting or adding an i18n key fails both check-i18n AND tsc. Empirically launched e2e-server standalone: relay socket mode 0600, temp workspace holds only workspace.db + risk_policy.yaml (no plaintext keys), socket + workspace removed on stop. The strict-allow-scripts mechanism proven by A/B (removing allowScripts → npm ci fails with ESTRICTALLOWSCRIPTS). All 10 reasons-canvas deviations verified true; C-004 clean. Two required fixes, both applied and committed (`d8afeb78`): R1 — a 304 is a cache revalidation, not a failed request; `assertClean` now records only status >= 400 (this was the one-off reload-test flake; the full e2e suite passed three times consecutively after the fix); R2 — `watch.cspViolations` was a closure array the init script never wrote, so its afterEach assertion was vacuous; removed, keeping the real `cspViolations(page)` check. Reviewer recommendations recorded for later WPs (not defects): filter the key pattern on child stderr too; extend assertNoKeyLeak to title/IndexedDB/window.name; note React style objects compile to CSSOM and bypass both CSP and the no-inline-style grep (the rule currently rests on review + tsc's rejection of style strings). Demo pending with the user (C-010). Ready for re-verification of the two conditions, then demo.

- 2026-11-30T01:40:00Z – zcode – Lane-d rebased at 08:49:42 local onto the WP03-reviewed lane-c HEAD `38ceea60`; the nine WP04 commits are byte-identical before and after (patch-ids equal; the review-fix commit is now `3ba917df`, previously `d8afeb78`). Independent review round 2 returned **PASS** (`review-feedback-2.md`): R1 reproduced — with the pre-fix `!response.ok()` filter the reload test fails 4/4 on a freshly built bundle (assets are served without `Cache-Control`, so Chromium's heuristic freshness has not yet made them stale and the reload revalidates with 304s on the css and js); with the HEAD filter the same test is green 5/5 and the full suite 30/30 twice, and a raw-status probe confirms the 304s do occur inside the green runs; R2 mutation-verified — an inline `<style>` or a remote script in the built `index.html` turns the afterEach red at the CSP check on all three browsers. Gates on the rebased lane: npm ci 0 vulnerabilities, build byte-identical, check-i18n / tsc clean, 49 unit, 30 e2e ×2, pytest 28 (guard 24 + packaging 4; +1 from WP03's purity tests), no leftover workspaces or relay sockets. Corrections to the round-1 entry and the commit message: the flake involved **two** 304 entries (css + js), not ten — "10" was the diff's line count; the new filter tolerates every 3xx, not only 304 (the same-origin assertion still holds any redirect to account). Housekeeping the reviewer reported: the first round-2 reviewer attempt was cut off by a quota limit mid-mutation and left `tests/setup/e2e.ts` reverted in the working tree plus an untracked `e2e/zz-reviewer-r1-probe.spec.ts`; the second attempt preserved both to /tmp and restored the lane to HEAD before any gate run (verified clean afterwards). WP04 review is complete (rounds: CONDITIONAL PASS → PASS); remaining before the package may be marked complete: the C-010 demo record (`demos/WP04/README.md`), which waits for the user's row-by-row verdict — the demo server is running on 8765 with the three preset keys handed over.

- 2026-11-30T02:05:00Z – zcode – Post-review defect found while building WP05 on top of this package: `workbench/scripts/lib/session.mjs` (the real-app session behind `measure.js`, `a11y-scan.mjs` and `shoot.mjs`) had **never been committed** — the repository's root `.gitignore` excludes `lib/`, so `git add` silently skipped it; every gate so far ran in a working tree where the file existed on disk, which is why three review rounds never saw it. A clean checkout would have failed `npm run test:a11y` / `measure.js` / `shoot.py` with `ERR_MODULE_NOT_FOUND`. Fixed in lane-d commit `651b69f7`: the directory is now `scripts/support/` (not ignored; the root `.gitignore` is untouched), the three scripts' imports updated. Lesson applied to WP05: its gates were re-run on a `git archive` export of the committed tree (no untracked files), where all frontend gates and the a2ui tests pass.

- 2026-11-30T04:30:00Z – zcode – **Demo started with the user, step by step** (the user asked to restart the walkthrough from the beginning and confirm each step; recorded in `demos/WP04/README.md`). Rows 1–4 confirmed by the user (key gate, invalid key, modeler entry, navigation). During row 4 the user ruled on the navigation: the two bars (icon rail + text sidebar) should be **one bar that folds to icons and unfolds to icon + name, expanded by default**. Implemented in lane-d: `318e3ebb` — one `Sidebar` component with two states (expanded 240px by default on a wide screen; folded to the 56px icon strip by the button; under 980px folded by default and unfolded as a panel over the content; `nav.railLabel` removed, the bar is "导航 / Navigation"); `6b8cd917` — the shell grid had kept four tracks after the rail was gone, so the content area sat in a fixed `auto` track and wide content pushed the side panel off the viewport (52px on the `#dev` page at 1024) → three tracks (two under 980px). `DESIGN.md` Layout rewritten accordingly. Two real findings on the way, both fixed: axe `label-content-name-mismatch` (an expanded row's visible text "项目 未交付" was not contained in its `aria-label` "项目" — expanded rows are now named by their visible text, folded rows by an explicit name), and the measurement script measured the bar's 200ms width animation mid-way after a viewport change (it now waits for running transitions). Gates on lane-d after the change: `npm run test:shell` 49, `npx playwright test e2e/shell.spec.ts` 30 (the (g) test now also folds and unfolds the bar on the wide screen), `npm run test:a11y` 64 cells 0 failing 0 axe violations, measure 0 violations. lane-e (WP05) rebased onto both commits; its gates re-run green (49 / 59 / 30 / a11y 68 / pytest 1044). Rows 5–9 of the demo remain to be confirmed with the user.

- 2026-11-30T05:40:00Z – zcode – **Demo complete — user verdict 通过** (`demos/WP04/README.md`, nine rows). Two things the demo changed: (1) the navigation ruling recorded above (one collapsible bar); (2) the user found in row 5 that the English UI still showed 建模者 in the identity area — the three preset identity names are server-stored data that bypassed the language resources. Fixed in lane-e `7e85a67c` (the shell maps the three preset names, in either language, to `identity.names.*`; any other identity keeps its given name; the `GET /api/identity` contract is unchanged), with the unit test asserting Modeler in English, 建模者 in Chinese, and a non-preset name untouched; gates re-run on lane-e: test:shell 49, test:a2ui 60, e2e 30, a11y 68 cells 0 failing. Row 6 failed once for a demo-side reason — two servers with two key sets (8765 for lane-d, 8767 for lane-e) and the user pasted the 8767 key on 8765 — resolved by running one server (8767, lane-e's build, which contains the same shell) for rows 5–9. Evidence: the three screenshots in `demos/WP04/`, the a11y output. This package's DoD is now met; the post-review changes (navigation, grid, preset names) were verified by the full gate set and the demo, not by a further independent review round — flagged for the coordinator.
- 2026-11-30T06:14:53Z – zcode – M0 merge. Lane-d consolidated and merged into `feature/ontology-workbench` with `5a6fb5ae` (WP01 entry of this date); `6b8cd917`, which contains the reviewed `3ba917df`, stays reachable. DoD ticked against `5a6fb5ae`: the merged code tree is byte-identical to lane-e `7e85a67c` (0 diff lines outside `kitty-specs/`), where every gate was re-run today — `node scripts/check-i18n.mjs` (144 keys in both resources, 150 used, all present), `npx tsc -b`, `npm run test:shell` 49 passed, `npx playwright test e2e/shell.spec.ts` 30 passed, `npm run test:a11y` 68 cells 0 failing; in the main checkout `pytest tests/workbench/guard tests/workbench/test_packaging.py -q` → 28 passed. `DESIGN.md` is lane-d's first commit (`e552513b`), before the skeleton and every component. Demo record: `demos/WP04/README.md`, 9 rows, verdict 通过. Board: review rounds booked through the CLI (`review-cycle-1.md`, approved — round 2 `review-feedback-2.md` PASS) → done (`5864cfe4`, actor `merge`, no force).
- 2026-11-30T06:45:47Z – zcode – Demo screenshots removed from the branch at the user’s request (“测试截图清理掉”), before the first push: `demos/WP04/shell-{1440,768,390}.png` deleted and the record’s evidence section rewritten, in the same commit as this entry. The nine rows and their results are unchanged. They had been copied in against the rule stated in `scripts/shoot.py` itself, that its output is not committed. From here on, demo records keep text only; no screenshot is committed.

---

### Updating Status

Status is managed via `status.events.jsonl`. Use `spec-kitty agent tasks move-task <WPID> --to <status>` to change WP status.
