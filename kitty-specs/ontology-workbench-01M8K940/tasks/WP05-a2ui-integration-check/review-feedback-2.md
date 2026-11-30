# WP05 A2UI 接入验证与手写卡片 — 评审反馈（第 2 轮：条件复核）

- 评审人：独立评审（review round 2，仅复核第 1 轮的 R1–R4 与所声称的建议项）
- 日期：2026-11-30T03:37Z
- 被评对象：lane-e，分支 `kitty/mission-ontology-workbench-01M8K940-lane-e`，HEAD `d07632b6`（叠在第 1 轮状态 `d476b2a7` 之上，1 个提交，24 个文件 +877/−120）
- **裁决：PASS** — 第 1 轮的四项必须处理（R1–R4）逐条按复现成立；全部门禁本人重跑通过；13 组变异里 11 组变红。**没有必须处理项。**
- 两处不变红的变异都落在同一个角落——「键」：码点排序规则没有被入库夹具钉住（§5 N1），嵌套键里的孤立代理项没有被拒绝（§5 N2）。实现本身是对的（1569 份输入两侧摘要零不一致），今天是不可达输入，失败形态是响亮且闭合的（构建或端点直接报错），不会出现「两侧哈希不同」。所以不阻塞本轮裁决，但要在 WP11 的第一份卡片文件合入之前做完。
- 另有三处记录措辞需要更正（§6，docs-only）。
- 本裁决不等于工作包完成：演示留档 `demos/WP05/README.md` 仍不存在（C-010 人工门，见 §7）。

---

## 1. 门禁重跑（全部由评审本人执行；Node v26.5.0 / npm 11.17.0 / Python 3.13.3）

车道内只跑只读命令；构建、变异、浏览器与端到端都在 `/tmp/wp05-r2/clean`（`git archive d07632b6` 的导出 + `npm ci`）里做。

| 命令 | 结果 |
|---|---|
| 车道 `git status --porcelain`（开始 / 每次 pytest 后 / 结束） | 空（0 行）；HEAD `d07632b6` 不变 |
| `pytest tests/workbench tests/test_python_support_policy.py -q`（车道） | **1044 passed**（3 条 warning 都是 starlette/anyio 的第三方弃用提示） |
| `pytest tests/workbench/a2ui tests/workbench/routes/test_a2ui.py -q`（车道） | **27 passed**（`test_core.py` 14、`test_catalog_consistency.py` 11、`test_a2ui.py` 2；比第 1 轮多 3 条，即 R2 的三条） |
| ruff / black --check（72 files）/ isort --check-only / flake8（`--max-line-length=88 --extend-ignore=E203,W503`）/ mypy（`--ignore-missing-imports --cache-dir=/dev/null semantica/workbench`） | 全部干净；mypy `no issues found in 40 source files` |
| `npx tsc -b`（车道） | exit 0（tsbuildinfo 落在被忽略的 `node_modules/.tmp`） |
| `npm run test:shell` | 49 passed / 0 failed |
| `npm run test:a2ui` | **59 passed / 0 failed / 0 skipped**；输出里**没有任何 warning 行**（无 DEP0205、无 ExperimentalWarning）→ O6 成立 |
| `node scripts/check-i18n.mjs` | `142 keys in both resources, 151 keys used in src/ all present` |
| 干净树 `npm ci` | exit 0，111 个顶层包；**输出 `4 high severity vulnerabilities`**（与 R1 的记录一致） |
| 干净树 `npm run build` | 成功；`DevPage-*.js` 674.36 kB（gzip 202.78 kB）、`index-*.js` 313.09 kB；内嵌哈希 `17384a02…` 在 DevPage 块里恰好出现 1 次；**车道现有 `semantica/workbench/static/` 与之逐字节相同** |
| 干净树 `npm run test:shell` / `npm run test:a2ui` / check-i18n | 49 / 59 / 142·151 |
| 干净树 `npx playwright test e2e/shell.spec.ts`（8795） | **30 passed (25.0s)**，SIGTERM 优雅退出，无残留 |
| 干净树 `npm run test:a11y`（8796） | **68 cell(s), 0 failing, 0 axe violation(s)**；`dev @ 375/768/1024/1440` 四格 ok |
| 干净树 pytest a2ui / pytest workbench+policy | 27 passed / 1041 passed + 3 failed（仍是 `guard/test_upstream_untouched.py` 那三条依赖 `.git` 的用例，导出树没有 `.git`，与活动日志一致） |
| 哈希对拍 | 发货目录：Python `catalog_sha256` = Node `buildCatalog().sha256` = `catalog.sha256` = 真实服务器 `GET /api/a2ui/catalog` = `17384a029e1650160f6fb02c17de658c8132bce054078f66c33f86316634fd4b`；夹具：Python `tricky_document_sha256()` = 把 `tricky-document.json` 当卡片文件重新合并 = Node `mergeDocuments` + `catalogSha256` = `tricky-document.sha256` = `75beeee1c6a1e0c605b25e5adb260de9abdfe050f2b209053e8e0d25a7ac6a28`；入库文件与 `TRICKY_DOCUMENT` 相等 |

## 2. R1–R4 复核

**R1（记录）— 成立，附三处措辞更正（§6）。**
(a) 车道 `npm audit --json`：`metadata.vulnerabilities = {high: 4, total: 4}`；`zod` `range <4.6.6`，GHSA-mrhx-c7xc-m3w5「Zod can exhaust memory while validating oversized constrained collections」（CWE-770，CVSS 7.5）；`fixAvailable: false`（`zod`、`@a2ui/web_core`、`@a2ui/markdown-it`），`@a2ui/react` 的是 `{version: 0.8.0, isSemVerMajor: true}`——活动日志把这一条也写对了。发布日期：npm 11.17.0 的 audit JSON 不带 `published_at`，改从公开 advisory 记录核对：`2026-10-01T18:32:46Z`，首个修复版 4.6.6（CVE-2023-54404）。活动日志（`03:40:00Z` 条目）对以上各项的陈述属实。
(b) 画布第 99 行有风险接受条目，探针数字（每条消息一个有界错误、`details` 恒 194 字符、约 0.9 秒停顿、约 280 MB 瞬时堆）与第 1 轮 R1 的原文一致，理由与「advisory 有 3.x 修复版时立即升级」都在。
(c) 同一条写明「升级流程（plan R-1）加一步：每次升级 `@a2ui/*` 都重跑 `npm audit` 并重放该探针」。按本任务的分工这是实现者该落笔的地方（本任务里只有 `spec(kitty)` 提交改过 `plan.md`，WP 提交只动画布、任务卡与反馈文件）。但 `plan.md` 第 707 行的 R-1 与任务卡第 258 行的 Risks 本身仍没有这一步——**需要协调者把它同步进 `plan.md`**（docs-only，不在车道内）。

**R2（哈希按构造等价）— 按其验收标准成立；两处残留见 §5。**
- 代码与声称一致：`core.py` 的 `_check_json_value` 在 `merge_documents` 里对每份文档调用；`a2ui-catalog.mjs` 的 `readCatalogFiles` 读文件时先 `assertIntegerNumberTokens`（原始文本）再 `checkJsonValue`（解析后的值）；`canonicalJson` 自己按 `.sort(byCodePoint)` 的键拼文本，不再依赖对象属性顺序；`LONE_SURROGATE` 正确放行代理对。
- 属性测试（`/tmp/wp05-r2/scripts/prop_r2.py`，本轮改走**完整路径**：Python 用真实的 `load_catalog` 读临时根目录，Node 走文件形式的 `readCatalogFiles`；种子 20261130；1500 份随机安全文档 + 69 条显式边界输入）：**安全语言 1500/1500 两侧摘要相同**（含非 ASCII 506 份、同一对象里混有增补平面键与 U+E000–U+FFFF 键的 703 份、含整数样键的 703 份）；**1569 份输入里两侧都给出摘要而摘要不同的：0 份。**
- 第 1 轮列出的不一致类，现在的结果：整数样键 `{"10":1,"9":2,"1":3}`（含深层、超长数字键、与增补平面键混排）→ 一致；`1.0 0.0 -0.0 2.5 0.1 1e16 1e-7 1E2 1e0 0e0 1e+3 1.5e3 1e400` → 两侧都拒绝（`CatalogError`）；`9007199254740993`、其负值、`2^63`、`10^30` → 两侧都拒绝；`9007199254740991` → 一致；值里的孤立代理项（高、低、成双的高位、高位接合法对、合法对接孤立低位）→ 两侧都拒绝并带位置；合法代理对（转义写法、字面、ZWJ 家庭 emoji）→ 一致。Python 侧 `1.0` 被当作 float 拒绝（`non-integer number 1.0`），Node 侧在读文件时按原始文本拒绝（`one.json: non-integer number 1.0`）。
- 第 1 轮的 `prop_canonical2.py` 原样重跑已不是合适的视角：它比较的是两个裸序列化器，而 Python 侧的拒绝在合并层，不在 `db/hashing.py`（WP02 的文件，不该改）。生产路径上 `catalog_sha256` / `catalogSha256` 的每个调用点都喂的是合并结果（`routes/a2ui.py:24`、`consistency.py:253/298`、`buildCatalog`），所以合并层的拒绝确实覆盖了真实路径。

**R3（复制按钮）— 成立，真实浏览器里逐项观察到。**
- 代码：`copyFrom` 与 `PolicyHtml` 从 `host.tsx` 导出；`SurfaceHost` 与 `DevPage` 的 Markdown 样本区共用同一个 `copyFrom`。全 `src` 只剩一处 `dangerouslySetInnerHTML`（`host.tsx:177`，喂的是策略消毒后的输出）。比第 1 轮多了一处改进：`data-a2ui-copied` 现在只在复制成功时置位。
- 真实浏览器（干净树构建经 `tests/setup/e2e-server.mjs --port 8797`，Chromium，zh-CN，给该来源授予 `clipboard-read`/`clipboard-write`，真实点击）：样本区 2 个 `<button type="button">`，`data-a2ui-copy` 分别为 `https://example.invalid/spec` 与 `/spec`。点第 1 个：**41 ms 时读到 `data-a2ui-copied="true"`（另一个按钮为 null），同一时刻剪贴板为 `https://example.invalid/spec`；1544 ms 时标记消失（保持 1503 ms）**。点第 2 个：剪贴板 `/spec`，保持 1498 ms。点在文字上（不是按钮）：剪贴板不变、无标记。键盘聚焦后回车：剪贴板为该 URL。英文界面下按钮文案为 Copy，点击结果相同。两个状态都是从 DOM 直接读到的，不是由计时推断的。
- 同一轮里的其它事实：结论「目录一致」，两侧哈希均为金标，`[data-a2ui-component]` 7 个，`data-a2ui-unknown` 0，零错误 0/0；样本区 0 个 `<script>`、0 个 `<img>`、0 个 `<a>`，原始 HTML 以文字显示；点「把本地哈希改掉一位再比对」→ `role="alert"` 的「目录哈希不一致，拒绝渲染」+ 两侧哈希前缀 + 原因，标注组件 0 个，卡片区换成「卡片未渲染：目录契约不成立（见上方错误）。」（`data-m="card-empty"`），点「恢复」→ 7 个组件回来；**整轮控制台 0 条消息（含 warning）、页面错误 0、失败请求 0、≥400 响应 0**；全部请求同源，`/api/a2ui/catalog` 带 `x-api-key` 头、URL 无密钥；localStorage 只有 `semantica.workbench.lang`；375px 无横向溢出。

**R4（记录）— 成立。** 24 个文件逐一归类：18 个在归属清单内；`src/i18n/en.json`、`zh.json` 是任务卡 T028 明文允许的清单外小改动；`scripts/support/a2ui-catalog.mjs`、`a2ui-catalog.d.mts`、`src/virtual/a2ui-catalog.d.ts`、`tests/setup/virtual-a2ui.mjs` 与已删除的 `tests/setup/virtual-a2ui-hooks.mjs` 都在画布第 100 行，逐个写了理由，并说明 hooks 文件已并入 `virtual-a2ui.mjs`；`tests/shell/i18n.test.tsx` 是 WP04 文件，落在画布第 97 行登记的 `tests/shell/*.test.tsx`（i18n 参数袋）之内。**未登记的文件：0 个。** 全仓没有对已删除的 hooks 文件的残留引用。

## 3. 变异验证（每个变异单独施加、确认 diff 已生效、跑完立即从干净副本恢复并 `diff` 核对）

| 变异 | 结果 |
|---|---|
| Node：去掉 `.sort(byCodePoint)`（保留 `Object.keys(v)`） | test:a2ui exit 1，**8 failed** |
| Node：`canonicalJson` 改回 `JSON.stringify(value)` | exit 1，**10 failed** |
| Node：去掉 `readCatalogFiles` 里的原始文本扫描 | exit 1，**1 failed**（恰是「loader 在哈希前拒绝浮点卡文件」那条——这道扫描只有一条测试守着） |
| Node：把 `LONE_SURROGATE` 换回朴素的 `/[\ud800-\udfff]/` | exit 1，**5 failed**（印证「夹具抓到了第一版拒绝规则」） |
| Python：`db/hashing.py` 改 `sort_keys=False` | pytest **5 failed** |
| Python：去掉 `merge_documents` 里的 `_check_json_value` 调用 | pytest **2 failed** |
| Python：只去掉孤立代理项那个子句 | pytest **1 failed** |
| 去掉 `PolicyHtml` 的 `onClick`（`#dev` 样本区） | exit 1，**1 failed**（样本区点击那条） |
| 去掉 `SurfaceHost` 的 `onClick`（`A2uiHost` 路径） | exit 1，**1 failed**（Text 内链接那条） |
| 复制失败也置 `data-a2ui-copied` | exit 1，**1 failed**（失败不置位那条） |
| 注释掉 `version: PROTOCOL_VERSION` | exit 1，**2 failed**（读私有字段那条 + S4 的行为级那条）→ S4 成立 |
| 去掉 `allowedMessages` | **exit 0，59 passed——不变红**（见 §4 O5） |
| 把 `.sort(byCodePoint)` 换成默认的 `.sort()` | **exit 0，59 passed——不变红**（见 §5 N1） |

## 4. 建议项抽样

- **S1 成立。** 已安装的 `@a2ui/web_core` 0.16.1 里带 `a2ui-basic-` 前缀的自定义元素标签恰好 5 个（button、column、row、text、textfield），其余是 `a2ui-card`、`a2ui-divider` 等；`dev.css`、`host.tsx` 头注释、`golden.test.tsx` 的注释与之一致。`annotatedBasicCatalog()` 不传 `names` 时按已安装包的全部 18 个组件构建（`DevPage` 不传），所以「调试页加载全部 18 个」属实。残留：`processor.ts` 里 `basic?: readonly string[]` 的文档注释仍写「defaults to the registry's list」，实际默认值是已安装包的全部组件（本轮没动的一行，同类不准）。
- **S2 成立。** `host.tsx` 头注释写明 Markdown 渲染器是模块全局，并立了「只经 `A2uiHost` 挂载、一页不出现两个不同策略」的规矩。
- **S3 成立。** `CatalogMismatchError` 带 `reasonKey`（4 个键）、`A2uiContractError` 带 `key` + `params`（4 个键），两份语言资源齐全，页面用 `t(key, params)` 翻译；样本文字来自 `dev.markdownSample`。真实浏览器切到英文：标题、目录状态、结论、零错误、Markdown 样本、拒绝渲染的原因全部是英文；`registry.test.ts` 有两条语言各断言一次的测试。两处残留见 §5 N3 与 §6。
- **S4 成立**（上表：变异后 2 条变红，其中一条不读私有字段）。
- **S5 成立。** `unknownTypeFrom` 有 7 条直接断言，含 UAX #31 文案 → `null` 与 `日本語` 解析成功。
- **O3 成立。** `LINK_HOST_ALLOWLIST = Object.freeze([])`。
- **O5 钉子已加，但测试守的是结果，不是这一行。** `allowedMessages` 钉为四个 v1.0 操作；测试断言 `surfaceUpdate`/`beginStreamingUpdate` 被拒。去掉 `allowedMessages` 后 59 条照样全绿——v1.0 的 schema 本来就拒绝这些键，没有任何输入是「只有白名单才拒绝」的。作为纵深防御留着没有问题；只是要知道删掉它不会有测试提醒。要守这一行只能读 `validationConfig.allowedMessages`（私有字段）。
- **O6 成立。** `module.registerHooks` 同步钩子；车道与干净树的 test:a2ui、test:shell 输出里没有任何警告行。

## 5. 新发现（不阻塞本轮；WP11 的第一份卡片文件合入之前做）

**N1（低｜守卫覆盖）码点排序规则没有被入库夹具钉住。** `byCodePoint`（`a2ui-catalog.mjs:76-83`）存在的理由是：JavaScript 默认的 `.sort()` 按 UTF-16 码元比较，Python 的 `sorted()` 按码点比较，两者只在「增补平面字符开头的键」与「首字符在 U+E000–U+FFFF 的键」同处一个对象时才不同。入库夹具 `tricky-document.json` 的键是 `10 9 1 A a Z z 名前 名 emoji quoted`——全部在 BMP，**增补平面的键 0 个、≥ U+E000 的键 0 个**。把比较器换成默认 `.sort()`：59/59 绿。也就是说，R2(c) 要的「任一侧改了序列化规则，测试变红」对整数样键成立（去掉排序 → 8 条红），对这条新引入的规则不成立。实现本身没有问题（属性测试里 703 份混合键文档两侧全部一致）。修法很小：`TRICKY_DOCUMENT` 的 `properties` 里加一对能区分两种顺序的键（例如 `"🦊"` 与 `"ｆ"`），用 `export_golden` 重新导出并更新 `tricky-document.sha256`。验收就是上表最后一个变异变红。

**N2（低｜拒绝规则不完整）嵌套对象键里的孤立代理项两侧都不拒绝。** `_check_json_value`（`core.py:89-92`）与 `checkJsonValue`（`a2ui-catalog.mjs:156-158`）都只递归检查值，不检查键；`canonicalJson` 对键直接 `JSON.stringify(key)`（`:230`）。复现：`a2ui/cards/one.json` 写成 `{"components":{"Alpha":{"type":"object","properties":{"component":{"const":"Alpha"},"data":{"\ud800":1}}}}}`。Python：`load_catalog()` **成功**，随后 `GET /api/a2ui/catalog` 返回 **500 `{"error":{"code":"INTERNAL_ERROR","message":"服务端错误","details":null}}`**（`routes/a2ui.py:24` 在请求时才哈希，抛出的是裸 `UnicodeEncodeError`）；Node：`buildCatalog()` **成功**并给出哈希 `3c3a334b…`。顶层键、组件名/函数名/文案 id 里的代理项会分别被「unknown top-level keys」与名称正则以 `CatalogError` 拒绝，漏掉的只有嵌套对象的任意键（`properties` 的下级、JSON Schema 关键字的下级）。这正是 R2(a) 点名的失败形态（裸 `UnicodeEncodeError` 而不是带位置的 `CatalogError`），只是位置从值换到了键。不会出现两侧哈希不同，前端看到的是目录端点 500（壳的错误态）。修法：两侧各补一行对键本身的同样检查。

**N3（低｜S3 残留）名称列表的分隔符写死为 `、`。** `registry.ts` 里 `missing.join('、')`、`orphans.join('、')`——英文界面下缺多个实现时会显示「The catalog declares A、B, which this renderer does not implement」。单个名称时看不出来（演示第 5 行就是单个）。把分隔符做成参数或按语言选择即可。

## 6. 记录更正（docs-only；写第 2 轮的活动日志条目时一并改掉）

- **「三个 `@a2ui/*` 包都声明 `zod ^3.25.76`」不准确**（活动日志 `03:40:00Z` 条目与画布第 99 行）。已安装的 `@a2ui/markdown-it` 0.2.4 **根本没有声明 zod**（依赖是 `dompurify ^3.4.17`、`markdown-it ^14.2.0`，同伴是 `@a2ui/web_core ^0.16.1`），它只是经 `web_core` 传递到达。声明 zod 的是两个包：`@a2ui/react`（依赖 + peer）与 `@a2ui/web_core`（依赖）。结论不受影响（`overrides` 到 4.x 仍超出两者的声明范围）。**这个错出自第 1 轮反馈 R1 的原文，实现者是照抄的**；同一段里的「七周」也沿用了第 1 轮的说法，实际是八周半（10-01 → 11-29/30）。
- **「English `#dev` is fully English」说过了头。** 页面框架确实全部是英文，但手写卡片的三个 `Text` 节点在英文界面下仍是中文（「示例数据 · 手写卡片」等）——它们是 Python 导出的金标消息批次里的字面文本，属于样本内容，不是界面文字。英文页面上剩下的 CJK 文本节点共 5 个：卡片 3 个、语言切换器里的「中文」、服务端给的身份名「建模者」。建议把措辞改成「界面文字全部经语言资源；手写卡片内容目前是固定中文批次」，并在 WP11 决定卡片内容如何跟随界面语言。
- **活动日志 `03:40:00Z` 的时间戳晚于它所在的提交。** `35d855ee` 的提交时间是 `03:10:30Z`，条目却写 `03:40:00Z`（当时还没到）。任务卡要求时间戳取当时的 UTC。
- **画布第 97 行的参数清单过时。** 写的是「i18n 参数袋补 `type/count/prefix`」，本轮 `tests/shell/i18n.test.tsx` 又补了 `names/missing/unknown/listed/loaded`。
- **`plan.md` R-1 待同步**（§2 R1(c)）：协调者动作。

## 7. 观察项（无需在本包行动）

- **演示留档尚未产生。** `demos/WP05/README.md` 仍不存在。按任务卡，八行演示完成并留档之前工作包不得标记完成；本轮裁决只覆盖评审条件。第 3 行现在会点出一个可用的复制按钮。
- **仓库里有一条不属于本包的 stash。** `stash@{0}`，`2026-11-29 22:49:19 +0800`，在 `feature/ontology-workbench` 上创建，说明是「temp: pre-existing dirty files during record-analysis (restore immediately)」。stash 引用由所有工作树共享，与本轮无关，我没有触碰；提醒协调者确认是否还需要它。
- **真实浏览器检查会写系统剪贴板。** headless Chromium 用的是真实的 macOS 剪贴板。我在检查前把剪贴板的纯文本内容备份到仅属主可读的临时文件（没有查看其内容），结束后发现它被测试值覆盖，已恢复；如果原本有富文本或图片内容，恢复不了。实现者自己做浏览器验证时同样会覆盖用户的剪贴板。
- **两个只朝一个方向的不对称（无害）。** 重复键 `{"x":1.0,"x":2}`：Python 取后者并接受，Node 按原始文本拒绝；带 UTF-8 BOM 的文件：Python 按字节解码后接受，Node 拒绝。两者都是 Node 的构建响亮失败，不会产生错误的哈希。
- **`hash.test.ts` 每跑一次留下一个临时目录。** `mkdtempSync(.../a2ui-float-*)` 没有清理；本机已有 21 个（只含一个极小的 `catalog.json` 与 `one.json`，无密钥）。加一句 `t.after(() => rmSync(root, {recursive: true, force: true}))` 即可。
- **`PolicyHtml` 的 `{...rest}` 排在 `onClick` 之后。** 调用方若传入自己的 `onClick` 会覆盖复制处理；`DevPage` 没有这样做。把 `{...rest}` 放到前面就不可能被覆盖。
- **夹具里没有增补平面的键**这件事本身见 N1；值里有 emoji（`description` 与文案），所以值这一侧是覆盖到的。

## 8. 清理与复位

- 所有变异、探针与构建只在 `/tmp/wp05-r2/clean`（`git archive` 导出）里进行；每个变异后立即恢复并 `diff` 核对；全部做完后该副本与重新导出的 HEAD 逐字节相同（差异只有被忽略的构建产物与 Playwright 的 `test-results`）。大目录已删除，只留下 `/tmp/wp05-r2/scripts`（`prop_r2.py`、`browser-check-r2.cjs`）与 `/tmp/wp05-r2/out` 的日志，供第 3 轮（如有）复用。
- 8797 的应用经 SIGTERM 停止，密钥套接字与临时工作区已删除；8795/8796 由脚本自行启停，结束后无监听、无残留。**8765/8766/8767 的演示服务器全程未触碰**（PID 始终是 63075 / 33036 / 88449）。
- 车道最终 `git status --porcelain` 为空，HEAD `d07632b6`，`git diff --stat` 为空。本轮在 `/tmp` 之外只写了本文件。
