# WP05 A2UI 接入验证与手写卡片 — 评审反馈（第 1 轮）

- 评审人：独立评审（review round 1）
- 日期：2026-11-30T02:50:00Z
- 被评对象：lane-e，分支 `kitty/mission-ontology-workbench-01M8K940-lane-e`，HEAD `d476b2a7`（基线 `651b69f7`，4 个提交，57 个文件 +4464/−24）
- **裁决：CONDITIONAL PASS（有条件通过）** — 全部门禁本人重跑通过；Review Guidance 1–6 的判定项逐条实测成立；5 组变异全部变红；真实浏览器里 `#dev` 的三类结果与活动日志一致。需要一次小修（R1–R4）：两条是记录不实（供应链审计结果、清单外新增文件未登记），一条是「一种规则、两处实现」的哈希镜像在三类输入上并不等价（今天不可达，WP11 追加卡片文件时可达），一条是 `#dev` 上 Markdown 样本区的「复制」按钮是死的（演示第 3 行可见）。均不动架构。

---

## 1. 门禁重跑（全部由评审本人执行；Node v26.5.0 / npm 11.17.0 / Python 3.13.3）

变异与探针全部在 `/tmp/wp05-review-mut`（`git archive HEAD` 的副本）里做；车道内只跑只读命令。

| 命令 | 结果 |
|---|---|
| 车道 `git status --porcelain`（开始 / 每次 pytest 后 / 结束） | 空（0 行）；HEAD `d476b2a7` 不变 |
| `pytest tests/workbench/a2ui tests/workbench/routes/test_a2ui.py -q`（车道） | 24 passed（`test_core.py` 11、`test_catalog_consistency.py` 11、`test_a2ui.py` 2） |
| `pytest tests/workbench tests/test_python_support_policy.py -q`（车道） | **1041 passed** |
| `pytest tests/workbench/guard tests/workbench/test_packaging.py -q`（车道） | **28 passed** |
| ruff / black --check / isort --check-only / flake8（`--max-line-length=88 --extend-ignore=E203,W503`）/ mypy（`--ignore-missing-imports --cache-dir=/dev/null semantica/workbench`） | 全部干净；mypy `no issues found in 40 source files` |
| 干净树：`git archive HEAD \| tar -x -C /tmp/wp05-review-clean` → `npm ci` | exit 0，158 packages；**审计结果见 §8/R1** |
| 干净树 `npm run build`（另在 `sandbox-exec` 禁网下重跑） | 成功；`DevPage-*.js` 674.23 kB（gzip 202.93 kB）、`index-*.js` 311.46 kB；禁网构建 exit 0，产物同名同字节 |
| 车道现有 `semantica/workbench/static/` 与 HEAD 干净构建 | `diff -rq` 完全一致（5 个资源文件 sha256 相同） |
| `node scripts/check-i18n.mjs` | `133 keys in both resources, 150 keys used in src/ all present` |
| `npx tsc -b` | exit 0 |
| `npm run test:shell` | 49 passed / 0 failed |
| `npm run test:a2ui` | 46 passed / 0 failed（有一条 `DEP0205 module.register() is deprecated` 警告，见 O6） |
| `npx playwright test e2e/shell.spec.ts`（干净树，8795） | **30 passed (24.3s)**，SIGTERM 优雅退出 |
| `npm run test:a11y`（干净树，8796） | **68 cell(s), 0 failing, 0 axe violation(s)**；`dev @ 375/768/1024/1440` 四格 ok |
| `node scripts/measure.js /dev --widths 1440,768,375 --assert` | `3 width(s), 0 violation(s)`，exit 0 |
| `python3 scripts/shoot.py /dev --widths 1440,390` | 2 张截图，390px 无横向溢出，exit 0（截图目检：标题带「示例数据」章、卡片、Markdown 样本、零错误、演示按钮；侧栏 7 项无调试入口；无表情符号图标） |
| 干净树 `pytest tests/workbench/a2ui tests/workbench/routes/test_a2ui.py -q` | 24 passed |
| 干净树 `pytest tests/workbench tests/test_python_support_policy.py -q` | 1038 passed + **3 failed**（`guard/test_upstream_untouched.py` 的三条 git 依赖用例，无 `.git` 时如活动日志所述失败） |
| 干净树 `pytest tests/workbench/guard tests/workbench/test_packaging.py -q` | 25 passed + 同样 3 条 git 依赖用例失败 |
| 哈希三方对拍 | Python `catalog_sha256` = Node `buildCatalog().sha256` = `tests/workbench/a2ui/golden/base/catalog.sha256` = 真实服务器 `GET /api/a2ui/catalog` 的 `sha256` = `17384a029e1650160f6fb02c17de658c8132bce054078f66c33f86316634fd4b` |

## 2. Review Guidance 1–6

**1. 精确版本与锁文件 — 成立。** `package.json`：`@a2ui/react`/`@a2ui/web_core` 0.16.1、`@a2ui/markdown-it` 0.2.4、`zod` 3.25.76、`markdown-it` 14.3.3、`dompurify` 3.5.0、`@types/markdown-it` 14.2.0 全部无 `^`；带 `^` 的只有 WP04 原有的 i18next/react/react-dom/react-i18next。锁文件按 `packages` 映射逐项比对（脚本）：208 → 234 条，**移除 0 条、新增 26 条**，既有条目里只有根条目的 `dependencies`/`devDependencies` 列表变化（文本 diff 唯一的 `-` 行是 `react-i18next` 的行尾逗号）。带安装脚本的包恰为 `esbuild`、`fsevents`、`vite/node_modules/esbuild` 三个，均在 `allowScripts: false`。

**2. 版本选项与钩子 — 成立。** `processor.ts:71-72` 两个选项都是 `PROTOCOL_VERSION = '1.0'`；`errorHandler` 在构造参数里（构造即挂），界面区域的 `onError` 在 `onSurfaceCreated` 回调里订阅（界面区域创建那一刻，早于任何渲染）。变异 M1：注释掉 `version: PROTOCOL_VERSION,` → `npm run test:a2ui` **exit 1，1 failed**（`version.test.ts:16` `undefined !== '1.0'`）。全仓 grep `beginStreamingUpdate|surfaceUpdate`：只出现在断言它们不存在的测试与 docstring；`theme` 同；绑定只有 `{"@path": …}`（`core.py:173`）。运行时探针（应用自己的工厂）：`surfaceUpdate`、`beginStreamingUpdate`、带 `theme` 的 `createSurface` 三条消息全部被拒收并各记入两个通道（`VALIDATION_FAILED`，如 `action 'surfaceUpdate' is not supported in protocol version 1.0`、`Unrecognized key(s) in object: 'theme'`）。

**3. 变异验证 — 全部变红，逐个恢复。**

| 变异 | 结果 |
|---|---|
| M1 去掉 `options.version` | test:a2ui exit 1，1 failed（`options.version`） |
| M2 删 `registry.json` basic 行 `Divider` | test:a2ui exit 1，**5 failed**（`registry.json's basic list disagrees with the installed @a2ui/web_core: missing ["Divider"]` ×2，dev-page ×3）；pytest **1 failed**（`assert 17 == 18`） |
| M3 删 `registry.json` 函数行 `copyText`（演示第 5–6 行的改法） | test:a2ui exit 1，**6 failed**；pytest 1 failed（`function copyText is declared but not implemented`） |
| M4 把 `missing-impl.json` 的组件改成 `Text`（只改类型） | 3 failed（"已拦截"断言红） |
| M4b 同上但换成合法 `Text` 组件（与测试自带的对照一致） | 2 failed：`since` 实得 `[0,0]`，期望 `[1,1]` |
| M5 去掉应用自己的 `errors.record('processor', …)` 与 `errors.record('surface', …)` | 5 failed（重复创建、缺实现样本、两条变异用例、钩子注册）→ 拦截确实来自应用自己的钩子 |

**4. 哈希规则与端点 — 成立（有一条前向风险，见 R2）。** `semantica/workbench` 内 Python 侧只有 `db/hashing.py` 定义规范 JSON + SHA-256；`a2ui/core.py` 直接 `from semantica.workbench.db.hashing import canonical_json, sha256_hex`，没有临时副本；其余 `hashlib.sha256` 是 `artifacts.py`/`domain/risk_policy.py` 对原始字节的哈希（基线既有、不在本包 diff 内）。JS 侧只有 `scripts/support/a2ui-catalog.mjs` 一处 `canonicalJson`/`sha256Hex`，两侧对拍测试各一条（`registry.test.ts` 的 `buildCatalog().sha256 === goldenHash()`；`test_catalog_consistency.py` 的 `catalog.sha256 == catalog_sha256(merged)`）。真实服务器：`GET /api/a2ui/catalog` 不带密钥 → **401** `{"error":{"code":"UNAUTHORIZED",…}}`；伪造密钥 → 401；带密钥 → 200，六个键齐全。

**5. `#dev` — 成立。** `navRoutes()` 只列 `nav: true`；真实浏览器里图标栏 7 项（概览…治理）、侧栏 7 项，均无「调试入口」；页面右上「示例数据」章，卡片标题与脚注各带「示例数据」（页面共 3 处）。Markdown 测试覆盖原始 HTML、`<script>`、图片、普通链接、白名单主机、相对链接（`markdown.test.ts` 7 条）。演示第 3 行的复制按钮**不可用**，见 R3。

**6. WP04 文件改动 — 16 个已登记或任务卡允许，5 个新增文件未登记**（见 R4）。`app.py` 无 diff；`semantica/` 下只有 `a2ui/` 5 个文件与 `routes/a2ui.py`；无上游文件。

## 3. C-002：对照已安装包（`node_modules/@a2ui/web_core/src/**/*.d.ts`）

- `spec_versions.d.ts`：`V1_0 = "1.0"`（无 `v`）✓；`MessageProcessorOptions.version` 文档写明默认 `'v0.9'` ✓；`errorHandler?: (error: RendererErrorMessage) => void` ✓；`ValidationConfig.targetVersion` / `allowUnknownElements`（默认 false）✓。
- `v1_0/schema/agent-to-renderer.d.ts`：`version: z.ZodLiteral<"1.0">`；`createSurface{surfaceId, catalogId?, sendDataModel?, …}` strict；`updateComponents{surfaceId, components[]}`；`updateDataModel{surfaceId, path?, value}` — 与 Python 构造函数逐字段一致 ✓。绑定字面量 `@path` 在 `v1_0/schema/helpers.d.ts` ✓（注意该 schema 同时接受旧式裸 `path` 键，见 O4）。
- `Catalog` 构造函数有两条重载：现行 `(id, protocolVersion, components?, functions?, …)` 与已弃用的 `(id, components?, functions?, …)`；`host.tsx:70` 与 `processor.ts:53` 都用现行顺序，运行时 `domain.protocolVersion === '1.0'` ✓。
- `createFunctionImplementation(api, execute)`：`api{name, returnType, schema, allowedCallers?, requiresUserActivation?, description?}`、`execute(args, context, abortSignal?)` — `functions.ts` 六处调用一致 ✓；`A2uiReturnTypeMap` 含 `void` ✓。
- `@a2ui/react` `index.d.ts`：`A2uiSurface: FC<{surface}>`、`MarkdownContext: Context<MarkdownRenderer | undefined>` ✓。
- `basicCatalog.toJson()` 顶层键：`$schema, $id, protocolVersion, title, description, catalogId, instructions, components, functions, $defs`；组件/函数是带 `name` 的 map，`properties.component.const` / `properties.@call.const` ✓；18 个组件、15 个函数 ✓。
- **凭内部实现才成立的写法**：`version.test.ts` 读 `processor.defaultVersion` / `.validationConfig` / `.errorHandler`，`functions.test.ts` 直接调 `processor.invokeOutboundListener`。它们是已安装包里 TypeScript 的 `private`，运行时是普通自有可枚举属性（实测 `own=true enum=true`）。精确锁版下稳定，升级后改名只会变红不会假通过；但 `options.version` 这一项**没有行为级断言**——M1 去掉它后只有读私有字段的那条断言红，其余 45 条照过（见 S4）。

## 4. R-14：目录契约不恒真

- 负样本由应用自己的钩子拦截：M5 证实去掉应用的 `errorHandler`/界面区域订阅后「已拦截」断言得 `[0,0]`。测试本身没有额外挂钩，`feed()` 只是 `processMessagesWithErrors` 的薄封装。
- `data-a2ui-unknown` 与 `data-a2ui-component` 都不是渲染器发出的：`grep -rE "data-a2ui-(unknown|component)" node_modules/@a2ui/` 零命中；前者由宿主按错误通道（严格路径）或注册表扫描（宽松路径）渲染。
- 严格 vs 宽松探针（复刻工厂配置）：**严格** → 处理器 1、界面区域 1，各一次，界面区域先触发；错误文案 `Unknown component type 'MissingImplCard' not found in catalog '…basic/catalog.json'.`；`componentsMap.size = 0`（整条消息被拒）。**宽松** → 投递后两通道皆 0，组件登记为 `MissingImplCard` 节点；挂载宿主后界面区域通道恰一次 `UNKNOWN_COMPONENT_TYPE`，处理器 0，渲染器对该节点不输出任何元素，占位由 `unresolvableTypes` 扫描得出。与活动日志、画布第 91 行一致。
- `unknownTypeFrom` 的正则：类型含引号、空格、反引号、双引号时，已安装包先以 UAX #31 拒绝（`Component type 'Foo'Bar' must be a valid UAX #31 identifier`），根本到不了 `Unknown component type` 文案，正则返回 null，错误仍进两通道并在页面明细里显示；非 ASCII 标识符（`日本語`）走该文案并被正确解析。`[^']+` 足够，不构成问题（缺直接单测，见 S5）。
- 版本纪律的运行时事实：不带 `version`、`v1.0`、`1.0.0`、`0.9`、`v0.9`、`2.0`、`1` 七种写法全部被拒，只有字面量 `"1.0"` 被接受。
- 畸形投递（`[null]`、`[42]`、`["x"]`、`[{}]`、`[{version:'1.0'}]`、`[{version:1}]`、`[["nested"]]`、`[NaN]`、`[]`）无一从 `feed()` 抛出：要么忽略，要么记入两通道。20,000 层数据 → `RECURSION_LIMIT_EXCEEDED`（5 ms）。

## 5. 哈希与构建

- **构建不依赖网络**：`sandbox-exec -p '(version 1)(allow default)(deny network*)'` 下 `npm run build` exit 0，产物与正常构建同名同字节；`vite.config.ts`、`a2ui-catalog.mjs`、两个 loader 钩子里没有任何网络 API。
- **读同一组文件**：Node `readCatalogFiles` 读 `semantica/workbench/a2ui/catalog.json` + `a2ui/cards/*.json`（按码点排序），与 `loader.py` 一致；`a2ui/cards/` 目前不存在，两侧都按空处理。另读 `tests/workbench/a2ui/golden/base/handwritten-card.json`（见 O1）。
- **属性测试**（`/tmp/wp05-review-scripts/prop_canonical2.py`，两侧各自解析同一份文本后比较 SHA-256）：
  - 「安全语言」随机文档 **200/200 一致**：含非 ASCII 字符串 48 份、含数字 130 份、含大写 97 份，覆盖 emoji、组合字符、RTL、全角、`ensure_ascii` 两种拼法；合并规则（名字含数字/大小写，21 个随机顺序组件）两侧排序与摘要一致。
  - **不一致的输入类**（R2）：整数样键 `{"10":1,"9":2,"1":3}` → Python `{"1":3,"10":1,"9":2}`，Node `{"1":3,"9":2,"10":1}`；`1.0`/`0.0`/`-0.0` → Python 原样，Node `1`/`0`/`0`；`1e16` → Python `1e+16`，Node `10000000000000000`；`1e-7` → Python `1e-07`，Node `1e-7`；`9007199254740993` → Node 解析成 `9007199254740992`；孤立代理项 `\ud800` → Python 抛裸 `UnicodeEncodeError`（不是 `CatalogError`）。
- **启动比对确实拒绝渲染**：`dev-page.test.tsx` 实跑（46 条里的 6 条）；真实浏览器（车道应用经 `tests/setup/e2e-server.mjs --port 8797`，Chromium，zh-CN，不改动任何文件）：`#dev` → 结论「目录一致」、两侧哈希均为金标、`[data-a2ui-component]` 7 个（Column/ Card/ Column/ Text/ Divider/ Text/ Text）、`data-a2ui-unknown` 0、`零错误 处理器错误 0 · 界面区域错误 0`；点「把本地哈希改掉一位再比对」→ `role="alert"` 的「目录哈希不一致，拒绝渲染」，两侧哈希前缀 `07384a029e16…` / `17384a029e16…`，标注组件 0 个，卡片区写明「卡片未渲染：目录契约不成立」；点「恢复」→ 7 个组件回来。`/api/a2ui/catalog` 请求带 `x-api-key` 头、URL 无密钥；全部请求同源；**整轮控制台 0 条消息（含 warning）、页面错误 0、失败请求 0、≥400 响应 0**；CSP 为 `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'`，页面无内联 style 属性、无 CSP 违例。375px 无横向溢出；`/dev` 路径直达同一页。服务器随后以 SIGTERM 停止，临时工作区与密钥套接字已删除，8765/8766/8767 未触碰。

## 6. 安全（NFR-004）

- Markdown 策略敌意样本 **64 条，0 条产生不该有的东西**：原始 `<script>`/`<img onerror>`/`<svg onload>`/`<iframe>`/`<object>`/`<embed>`/`<style>`/`<math>`/`<form>`/`<meta refresh>`/`<base>`/`<link>`/`<details ontoggle>`/`<marquee>` 全部以文字显示；`javascript:`（含实体编码、制表符、换行、大小写、零宽字符）、`vbscript:`、`data:`、`file:` 链接不被 markdown-it 当作链接（显示为原文）或落成不可导航的 `span` + 复制按钮；自动链接 `<https://…>`、引用式链接、链接内图片、属性注入尝试（`" data-a2ui-copy=`）均无可导航 `href`、无可加载标签、无事件属性。经真实 Lit 元素路径（`Text` 组件绑定含 `<script>`/`<img>`/链接的数据）同样干净。
- 白名单精确匹配：`example.org.evil.test`、子域、尾点、`@` 用户信息、`//` 协议相对、反斜杠编码均 false；`LINK_HOST_ALLOWLIST = []`；`DevPage` 未传 `linkHostAllowlist`。白名单为空时无 `<a href>`；放行时带 `rel="noopener noreferrer" target="_blank"`。
- `dangerouslySetInnerHTML` 全 `src` 只有一处（`DevPage.tsx:232`），喂的是 `policy.render(SAMPLE_MARKDOWN)`（经 DOMPurify 显式允许清单）。新代码无 `console.*`；`src/api`、`src/security` 无 diff；真实浏览器里 URL、localStorage、sessionStorage、cookie 均无密钥。
- 基础目录的 `Text` 把 `text` 交给 `MarkdownContext` 的渲染器并以 Lit `unsafeHTML` 注入（包自己的注释：渲染器负责消毒）——所以宿主提供的策略就是全部 `Text` 内容的安全边界，设计成立（见 S2 的全局性说明）。

## 7. 范围、提交与 C-003/C-004

- 清单外文件 21 个：16 个已登记或任务卡允许（`package.json`/lock、`vite.config.ts`、`a2ui-tokens.css`、`router.tsx`、两份 i18n；画布第 97 行登记的 `main.tsx`、`AppShell.tsx`、`shell.css`、`base.css`、`tests/setup/dom.mjs`、`tests/shell/*`、`scripts/a11y-scan.mjs`、`test_app_skeleton.py`）；**5 个新增文件未登记**（R4）。
- 新增行里无 `公司|集团|有限公司|Inc|Ltd|Corp|GmbH|LLC`；≥7 位数字串只有哈希的子串；无 `fibo`/`examples/` 引用；主机名全是 `.test`/`.invalid`/规范 URL。
- 提交信息符合 Conventional Commits，正文写明依据。`workbench/e2e/a2ui.spec.ts` 未新增，与 Test Strategy「本包没有归属的 Playwright 文件」一致（归属清单里列了它，属清单与策略的不一致，非缺陷）。

## 8. 记录核对

- 供应链事实（`npm view <pkg>@<ver> maintainers time --json`）：三个 `@a2ui/*` 包维护者均为 `a2ui-team <a2ui-owners@google.com>`、`ava-cassiopeia`、`jsimionato`，发布于 2026-11-23 18:34:03 / 18:35:08 / 18:36:58Z，仓库 `git+https://github.com/a2ui-project/a2ui.git`，无安装脚本 ✓；`zod` 3.25.76（colinhacks，2025-07-08）✓；`markdown-it` 14.3.3（2026-10-16）、`dompurify` 3.5.0（2026-11-22）、`@types/markdown-it` 14.2.0（2026-08-17）✓。
- 关于已安装包的经验性断言：`SpecVersion.V1_0`、Basic Catalog 文档形态、严格/宽松两路径、`@a2ui/markdown-it` 的 `renderMarkdown` 只读 `tagClassMap` 且用 DOMPurify 默认配置（`purify.sanitize(html)` 无参数）——均属实。两处措辞不准见 S1。
- 其余门禁数字（674/203/311 kB、133/150、49、46、24、1041、28、30、68、mypy 40 文件）全部复现。
- **不实一项**：「`npm ci` 0 vulnerabilities」，见 R1。
- 画布第 90–96、98 行与事实相符；第 91 行「解析规则有测试」只有间接覆盖（S5）；第 97 行清单不全（R4）。
- 演示留档 `demos/WP05/README.md` 尚不存在（活动日志已写明「Demo pending」），见 O8。

---

## 9. 必须处理（修复后复审即可转 PASS）

**R1（中｜记录不实 + 需显式接受风险）`npm ci` 不是 0 漏洞。** 今天在 HEAD 干净树执行 `npm ci` 输出 `4 high severity vulnerabilities`；`npm audit --json`：`zod <4.6.6`，GHSA-mrhx-c7xc-m3w5「Zod can exhaust memory while validating oversized constrained collections」，`published_at = 2026-10-01T18:32:46Z`（早于本包工作七周），`fixAvailable: false`，经 `@a2ui/react`、`@a2ui/web_core`、`@a2ui/markdown-it` 传递（三者都声明 `zod ^3.25.76`，`overrides` 到 4.x 超出其声明范围，不可行）。要求：(a) 改正活动日志；(b) 在画布记一条风险接受，写明可达性——评审探针：经应用工厂投递 20 万个未知类型或 20 万个不合 schema 的组件，已安装处理器每条消息只报一个有界错误（`details` 长度恒定 194 字符），不逐元素累积 issue，代价是约 0.9 秒停顿与约 280 MB 瞬时堆；协议消息只由服务器构建、同源、L0，故 M0 可接受；(c) 在升级流程（R-1）里加一句「重跑 `npm audit` 并重放该探针」。

**R2（中｜地基的正确性）Node 镜像的规范 JSON 与 Python 并不等价。** `scripts/support/a2ui-catalog.mjs` 头注释称「mirrors … exactly」，实测对三类输入不同（§5）：整数样对象键（JS 对象把整数样键按数值优先枚举，`out[key] = …` 的插入顺序不起作用）、非整数数字（`1.0`、`-0.0`、`1e16`、`1e-7` 的写法两侧不同）、超出 ±2^53 的整数（`JSON.parse` 丢精度）；孤立代理项在 Python 侧抛裸 `UnicodeEncodeError`。今天的 `catalog.json` 没有数字与整数样键，所以金标与门禁都过；但 WP11 的卡片定义是 JSON Schema，`"default": 0.0`、`"minimum": 1.0`、`"multipleOf": 1e-7` 之类一旦出现，Node 构建出的哈希就与 Python 不同——表现是 `registry.test.ts` 变红和 `#dev` 报「目录哈希不一致」，而原因与哈希无关。要求（改动很小）：(a) 两侧的合并函数都拒绝对方无法复现的值——非整数数字、绝对值超过 2^53−1 的整数、含孤立代理项的字符串——并抛带位置的 `CatalogError`；(b) Node 序列化器直接按排序后的键拼 JSON 文本，不依赖对象属性顺序；(c) 增加一份入库的刁钻文档夹具（整数样键、非 ASCII 键、数字边界），Python 测试与 Node 测试各自算摘要并必须相等，使「任一侧改了序列化规则，测试变红」覆盖到发货样本之外；(d) 改正头注释。

**R3（中｜演示可见的功能缺陷）`#dev` Markdown 样本区的「复制」按钮无效。** `DevPage.tsx:232` 用 `dangerouslySetInnerHTML` 渲染样本，没有点击处理；复制逻辑只在 `A2uiHost` 的 `SurfaceHost` 里（`host.tsx:147-153`）。真实浏览器点击后没有 `data-a2ui-copied`、剪贴板为空；jsdom 里点两个按钮 `clipboard` 调用 0 次。经 `A2uiHost` 的同一按钮可用（注入剪贴板得到 `["https://example.test/spec"]`、`data-a2ui-copied` 置位），所以地基没问题，缺的是样本区的接线。成功判据写的是「提供复制」，演示第 3 行会点到它。要求：把点击处理抽成两处共用的帮手接到样本区；补两条测试（`#dev` 与 `A2uiHost` 各一）点击按钮并断言剪贴板调用与 `data-a2ui-copied`——现在包里没有任何测试点过复制按钮。

**R4（低｜记录）5 个清单外新增文件未在画布登记。** `workbench/scripts/support/a2ui-catalog.mjs`、`workbench/scripts/support/a2ui-catalog.d.mts`、`workbench/src/virtual/a2ui-catalog.d.ts`、`workbench/tests/setup/virtual-a2ui-hooks.mjs`、`workbench/tests/setup/virtual-a2ui.mjs`。位置本身合理（T025 第 6 步允许实现者决定做法），但 DoD 要求「只新增归属清单内的文件；清单外逐条写理由」。要求：画布补一条，逐个写明理由。

## 10. 建议处理（不阻塞本轮裁决；WP11 之前做）

- **S1** 关于已安装包的三处注释/措辞不准：`dev.css:61-62`「渲染器样式在它的 shadow root 里」——基础目录元素渲染在轻 DOM（Chromium 与 jsdom 中 7 个元素 `shadowRoot` 均为 null，样式经 `document.adoptedStyleSheets` 挂 5 张表）；活动日志「tagged `a2ui-basic-*`」——只有 Text/Row/Column/Button/TextField 如此，Card 是 `a2ui-card`、Divider 是 `a2ui-divider` 等；`golden.test.tsx:182`「应用从 registry.basic 构建处理器」——`DevPage` 不传 `basic`，处理器恒加载全部 18 个，`registry.basic` 是被 `assertRegistryMatchesPackage` 核对的清单。后续包写卡片样式选择器时会依赖这些事实。
- **S2** `@a2ui/react` 0.16.1 的 `A2uiSurface` 用 `setMarkdownRenderer(markdownRenderer)` 把渲染器设成**模块全局**，卸载后不还原（实测卸载后仍为应用的渲染器）。含义：一页实际只有一个策略（最后挂载的宿主的策略作用于页面上所有基础 `Text`，包括 `A2uiHost` 之外的）；从未挂过宿主的页面里裸 `A2uiSurface` 退回纯文本并打一条 console warning。建议把这条写进 `features/a2ui` 的说明并立规矩：一律经 `A2uiHost` 挂载，一页不出现两个不同策略。
- **S3** 界面文字没走语言资源：`catalog.ts` 的四条原因（`目录标识不一致` 等）、`registry.ts` 的两条错误（`目录组件缺少实现：`、`实现没有对应的目录项：`）、`DevPage` 的 `SAMPLE_MARKDOWN`。英文界面下 `#dev` 会显示中文句子；任务卡要求「界面文字一律经语言资源，两份必须同时加」。
- **S4** `options.version` 缺行为级断言（M1 只红在读私有字段的那条）。已安装处理器在消息缺 `version` 时用 `defaultVersion` 生成错误信封上下文（`extractEnvelopeErrorContext(item, this.defaultVersion)`），可据此加一条不读私有字段的断言；或至少在测试里注明这是对 0.16.1 实现细节的依赖，升级时须重验。
- **S5** 给 `unknownTypeFrom` 补直接单测（已安装文案原样；`Foo'Bar` → UAX #31 文案 → null；`日本語` → 解析成功）。
- **S6** 没有任何端到端/扫描断言覆盖 `#dev` 的控制台干净度（WP04 的 e2e 巡游不含它，a11y-scan 只查 axe 与溢出）。本次由评审的独立浏览器运行证实为 0 条；建议 WP11 加 Playwright 文件时把 `/dev` 纳入「同源、零错误」巡游。

## 11. 观察项（无需行动）

- **O1** 生产构建经 `virtual:a2ui-samples` 读 `tests/` 下的金标文件（画布第 95 行的有意设计）；sdist 从不含 `workbench/`，无打包影响；金标文件挪位会让 `npm run build` 以裸 ENOENT 失败。
- **O2** `merge_documents` 拒绝卡片文件顶层的 `$defs`（「unknown top-level keys」），而已安装包自己的文档带 `$defs`。WP11 若需共享定义，要么逐组件内联，要么两侧（含 Node 镜像）同步放宽 `_DOCUMENT_KEYS`。
- **O3** `LINK_HOST_ALLOWLIST` 只有类型层 `readonly`，未 `Object.freeze`。
- **O4** 已安装绑定 schema 同时接受旧式裸 `path` 键；Python 构造函数只写 `@path`，WP11 的编译步骤应保留「不出现裸 `path`」的断言。
- **O5** `ValidationConfig.allowedMessages` 可把操作白名单显式钉为 `createSurface/deleteSurface/updateComponents/updateDataModel`，作为廉价加固（今天适配器已拒绝 `surfaceUpdate`/`beginStreamingUpdate`）。
- **O6** `tests/setup/virtual-a2ui.mjs` 的 `module.register()` 在 Node 26 上有 `DEP0205` 弃用警告（建议 `module.registerHooks()`，受支持的 Node ≥24 都有）。
- **O7** 组件数量无上限：一条消息里 2 万个合法 `Text` 290 ms 处理完、零错误；契约的「一步卡片数量上限」是 WP11/WP19 的服务端纪律。
- **O8** 演示留档尚未产生（活动日志已声明待办）。按任务卡，八行演示完成并写入 `demos/WP05/README.md` 之前工作包不得标记完成；第 5–6 行（现场删 `copyText` 行）已由 M3 证实会变红，第 3 行在 R3 修好前会露出无效按钮。
- **O9** 任务描述里的两处小出入：`test_catalog_consistency.py` 实为 11 条（不是 9），总数 24 与活动日志一致；文件名是 `markdown.test.ts` 而非任务卡验证命令里的 `.tsx`。
- **O10** zod 公告可达性探针的完整数据见 R1；另 `tsc -b` 在 `npm run build` 内重复执行无害。

## 12. 清理与复位

- 所有变异与探针文件只存在于 `/tmp/wp05-review-mut`（`git archive` 副本），每个变异后立即从干净副本恢复并 `diff -rq` 核对；8797 的服务器经 SIGTERM 停止，临时工作区与 `/tmp/semantica-workbench-keys-8797.sock` 已删除；8795/8796 由脚本自行启停，结束后无监听、无残留工作区。
- 车道最终 `git status --porcelain` 为空，HEAD `d476b2a7`，`git diff --stat` 为空。本轮在 `/tmp` 之外只写了本文件。
