# WP04 前端壳与设计规范 — 评审反馈（第 1 轮）

- 评审人：独立评审（review round 1）
- 日期：2026-11-30T00:16:09Z
- 被评对象：lane-d，分支 `kitty/mission-ontology-workbench-01M8K940-lane-d`，HEAD `d8671deb`（基线 `f6291d48`）
- **裁决：CONDITIONAL PASS（有条件通过）** — 全部门禁实测通过、规格逐条成立；需要一次小修（R1、R2），均为测试基建，不动产品代码。

---

## 1. 门禁重跑（全部由评审本人执行，Node v26.5.0 / npm 11.17.0）

| 命令 | 结果 |
|---|---|
| `npm ci` | 0 vulnerabilities，132 packages；esbuild/fsevents 安装脚本被跳过（机制验证见 §4） |
| `npm run build` | tsc -b + vite 成功，产物在 `../semantica/workbench/static/`（index.html + assets/）；`../semantica/static` 未被触碰（Explorer 目录无改动） |
| `node scripts/check-i18n.mjs` | `99 keys in both resources, 109 keys used in src/ all present`，exit 0 |
| `npx tsc -b --force` | exit 0 |
| `npm run test:shell` | 49 passed / 0 failed |
| `npx playwright test e2e/shell.spec.ts`（第 1 次） | 30 passed (29.3s)，SIGTERM 优雅退出 |
| `npx playwright test e2e/shell.spec.ts`（第 2 次） | 30 passed (28.7s) |
| `npm run test:a11y` | `64 cell(s), 0 failing, 0 axe violation(s)` |
| `node scripts/measure.js / --widths 1440,768,375 --assert` | 0 violation(s)，exit 0 |
| `python3 scripts/shoot.py shell --widths 1440,768,390 --measure` | 3 张截图 + 0 violations，exit 0；screenshots/ 未入库 |
| `pytest tests/workbench/guard -q` | 23 passed |
| `pytest tests/workbench/test_packaging.py -q` | 4 passed |
| `pytest tests/test_python_support_policy.py -q` | 14 passed |

评审期间四次 `git status --porcelain` 复位核验，最终为空；`git ls-files | grep -c '^semantica/workbench/static'` = 0（产物未入库）。

## 2. 范围与提交顺序

- `git diff --name-only f6291d48 d8671deb`：59 个文件全部在 `workbench/**` 下，无清单外文件。
- `workbench/DESIGN.md` 是 WP04 第一笔提交：`10a73204`（%ct 1795996152）早于第一个组件提交 `7b81c483`；骨架提交 `633ee4a1` 的 `main.tsx` 只是 `<div>semantica workbench</div>` 占位，不是组件 —「设计规范先于组件」成立。
- 四处任务台预留裁决全部在 DESIGN.md 文内：深色队列豁免 + `--machine-*` 整体切回（§Colors/豁免记录）、签名元素（§Overview）、1280 以下特例表（§Layout 五档表格）、侧板宽 400（320–480）按画布退让（§Layout）、退让顺序（§Layout）。
- DESIGN.md 还包含：每个界面回答的问题表（16 行）、示例数据来源（点名 `examples/fibo-lei/records/` 永不复用）、Do's and Don'ts、开放问题不编造（「待按业务校准」）。

## 3. 密钥纪律（NFR-004）— 读代码 + grep + 变异三重验证

- `grep -rnE "localStorage|sessionStorage|document\.cookie|indexedDB" src` → 只有 `src/i18n/index.ts` 的语言偏好（`semantica.workbench.lang`）与 keys.ts 的注释。✓
- `grep -rn "X-API-Key" src` → 只有 `src/api/client.ts`（第 84 行 `requestWithKey`，唯一挂头处）。✓
- `grep -rn "fetch(" src`（排除 client.ts）→ 无其他网络出口；`index.html` 无远程引用；`grep -rnE "https?://" src index.html` → 空。✓
- `console.*` 只有 ErrorBoundary 的 `console.error(error.name, componentStack)` — 不含错误消息（key 无法经它泄漏）。✓
- `requestWithKey`（候选密钥路径）确实不触碰 store：fetch 失败时丢弃原始错误（防 echo 头部）抛 OfflineError；单测 `client: a candidate key rejected with 401 leaves the active key alone` 钉住。401 清密钥只在 `request()`。✓
- 变异 (a)：在 `keys.ts rememberIdentity` 注入 `localStorage.setItem('leaked-key', key)` → 4 条单测变红（`the key reached the storage`），含 keys 与 shell 两处。已精确还原，`git status --porcelain` 为空。✓

## 4. 供应链机制实测（Q-09 / strict-allow-scripts）

- `.npmrc`：`engine-strict=true` + 公共 registry + `strict-allow-scripts=true`；`package.json` `allowScripts: { esbuild: false, fsevents: false }`（deny 条目）；engines `>=24 <27`；Playwright 1.65.1 / axe-core 4.14.1 / @axe-core/playwright 4.14.1 精确钉版。✓
- **A/B 实验证实机制真实生效（npm 11.17.0 原生支持）**：临时删掉 `allowScripts` 后 `npm ci` 直接失败 — `npm error code ESTRICTALLOWSCRIPTS: 3 package(s) have install scripts not covered by allowScripts: esbuild@0.28.2, fsevents@2.3.3, esbuild@0.25.12`；恢复 deny 条目后 `npm ci` 成功且 `--foreground-scripts` 下 esbuild 的 postinstall 无任何输出（脚本被跳过；平台二进制来自 `@esbuild/darwin-arm64` 可选依赖，构建不依赖脚本）。已还原并重装，lane 干净。✓
- 锁文件 208 个 packages 条目（活动日志的「208 packages」指锁文件条目；npm ci 报告安装 132 个顶层包 — 建议措辞二选一说清，见 §7）。

## 5. 端到端基础设施审查

- `playwright.config.ts`：webServer 命令是 `node tests/setup/e2e-server.mjs`（真实应用 `semantica-workbench --host 127.0.0.1 --port 8795 --no-browser --workspace <mkdtemp>`），`reuseExistingServer: false`，trace/video/screenshot 全关，retries 0，workers 1。✓
- 密钥中继实测：独立起 `e2e-server.mjs --port 8799`，`ls -la` 显示套接字 `srw-------`（0600，仅属主）；工作区只有 `workspace.db` 与 `policy/risk_policy.yaml`，`grep -rl "wbk_"` 无命中 — **临时工作区无明文密钥**。stop 后套接字与工作区均删除；`process.on('exit')` 有同步兜底清理；30 分钟陈旧工作区清扫在代码里（removeStaleWorkspaces）。✓
- 应用 stdout 的密钥行（`\twbk_…$`）被包装进程截留不进 Playwright 输出；但 **stderr 未做同样过滤**（见 §7 R3 建议）。✓（当前密钥只走 stdout）
- 401 控制台行分类（`assertClean` 的 `failedUrls` 过滤）：Chromium 的 "Failed to load resource" 行 location 即请求 URL，属响应状态而非页面错误 — 分类成立；`pageErrors`（未捕获异常）永不过滤；`assertNoKeyLeak` 扫的是未过滤的原始 consoleErrors，泄漏扫描不受该过滤器影响。✓

## 6. 变异检查（测试不是为通过而通过）

| 变异 | 注入点 | 结果 |
|---|---|---|
| (a) 密钥写 localStorage | `keys.ts rememberIdentity` | 4 条单测红（`the key reached the storage`）✓ |
| (b) 一屏两个 h1 | `PageFrame.tsx` | 恰好 3 条 h1 断言测试红（gate / shell / PageFrame）✓ |
| (c) 远程资源 | `index.html` 加 `<img src="https://example.com/…">` | e2e 红 — CSP `img-src` 违例被 afterEach 捕获 ✓ |
| (d) 内联样式（字符串属性） | `KeyGate.tsx style="color: red"` | **tsc 直接编译失败**（JSX 类型安全挡住）✓ |
| (d') 真实 CSP 违例（`<style>` 注入） | KeyGate useEffect `insertAdjacentHTML('<style>…</style>')` | e2e 红 — `style-src-elem inline` 被 `cspViolations(page)` 捕获 ✓ |
| (d'') React style 对象 `style={{ color: 'red' }}` | KeyGate.tsx | **不被捕获** — React 走 CSSOM（`el.style`），CSP 不拦、运行时也确实不是违例。含义：CSP 检查无法作为「组件不写内联 style」的自动化守卫，该规则目前只靠评审与 grep（评审 grep `style={` src → 0 命中）。建议（非必须）把 `style={{` 加入 check 脚本或 grep 清单。 |
| (e) 选中态彩色左条 | `shell.css .sidebar__item--selected` 加 `border-left: 4px solid var(--negative)` | 单测红（`.sidebar__item--selected has no bar and no shadow`）；e2e 目的地巡游的 computed-style 断言（borderLeftWidth==0、r==g==b）是第二道网 ✓ |
| i18n 删 zh 键 | zh.json 删 `state.offlineTitle` | check-i18n exit 1（2 problems）+ tsc exit 1（TS1360 satisfies 失败）✓ |
| i18n 加 zh 独有键 | zh.json 加 `state.zhOnly` | check-i18n exit 1 + tsc exit 1（`never` 不兼容）✓ |

全部变异均已精确还原（`git status --porcelain` 为空），恢复后 check-i18n 99/109、tsc 干净。

## 7. 发现的问题

### R1（必须修）：`assertClean` 把 HTTP 304 当失败请求 — e2e (h) 存在真实 flake

- 位置：`tests/setup/e2e.ts` 第 104–109 行：`page.on('response')` 用 `if (!response.ok())` 收集失败请求，而 Playwright 的 `response.ok()` 对 **304 Not Modified** 返回 false。
- 实证：评审在变异 (d) 的一次 chromium 运行中捕获 — 测试 (h)（唯一调用 `page.reload()` 的用例）失败，`unexpected` 含 **10 条 304**：`/assets/index-DYq3IuXv.css`、`/assets/index-BSSh-IVc.js`。根因：WP01 用 StaticFiles 挂 `/assets`（带 ETag/Last-Modified、无 Cache-Control），启发式新鲜度≈0，reload 时浏览器重新验证 → 304。服务端日志过滤（e2e-server.mjs 的 `ROUTINE_ACCESS`）已把 304 视为「例行」，断言侧却没有对齐。
- 概率：评审干净树上 4 次 (h) + 2 次全 chromium 全绿，但触发条件（重新验证与否）取决于缓存时序，**任务描述里「此前一次一次性失败」很可能就是它**。retires=0 下偶发红会阻塞门禁。
- 修法建议（一行级别）：304 不算失败 — `if (response.status() !== 304 && !response.ok())`，或把 304 列入与 aborted 同级的豁免。修后重跑 (h) 若干次确认。

### R2（必须修）：`watch.cspViolations` 是永空的死断言

- 位置：`tests/setup/e2e.ts` — `watchPage` 里局部数组 `cspViolations` 从未写入（init script 往 `window.__cspViolations` 推），返回对象却带出这个空数组；`shell.spec.ts` afterEach 第 48 行 `expect(watch.cspViolations).toEqual([])` 因此**恒真**（CSP 的真实检查在第 47 行 `await cspViolations(page)`，那个有效 — `<style>` 变异就是它抓的）。
- 修法：删掉这个空数组与对应断言（或让 init script 真正回填）。留着会让读者高估覆盖面。

### R3（建议）：e2e-server 的 stderr 不过滤密钥行

- stdout 的 `\twbk_…$` 行被截留，stderr 原样透传。WP01/03 现在只往 stdout 打密钥，但这是跨工作包的默契而非机制；将来任何密钥走到 stderr 就会进 Playwright 输出。建议对 stderr 复用同一 KEY_PATTERN 过滤（几行改动），或在 README 硬规则里写明「密钥只允许 stdout」的约定。

### R4（建议）：`assertNoKeyLeak` 的覆盖面补齐

- 现覆盖 href/localStorage/sessionStorage/cookie/innerText/console/pageErrors。未覆盖：`document.title`、IndexedDB、`window.name`。keys store 今天到不了这些地方（keys.test 的存储桩 + 变异 (a) 证明写入即红），风险低；后续工作包扩展 store 时这些是便宜的断言补位。

### R5（记录小疵，不阻塞）

- 活动日志写 DESIGN.md 提交为 `e7b874d7`，那是 rebase 前的对象（`git cat-file -t e7b874d7` 存在但不在本分支）；当前分支上是 `10a73204`。日志对其他提交都记了「rebased 后的哈希」，唯独这条没更新 — 下轮补一句即可。
- 「208 packages」建议写明是锁文件条目数（npm ci 报 132）。
- `engines: ">=24 <27"` 在字面上放行非 LTS 的 Node 25；reasons-canvas 已写明意图（24/26 两条 LTS 线），无碍，提一句求精确。

### R6（备忘，非缺陷）

- `useFetch` 的 `lastOk` 恒为 null（出错时丢弃上一个 ready 值），壳里「上次正常时间」永远显示「从不」。原语支持真实值，壳无业务数据、错误基本发生在首载，可接受；后续取数页面要接线真实 lastOk。
- ErrorState 的 `what`（`GET /api/health → 500 INTERNAL_ERROR`）是未翻译的协议事实串，mono 渲染、数字来自服务端，符合「诚实」原则；与「界面文字全部走语言资源」的张力留待文案裁决。
- 套接字 listen 与 chmod 0600 之间有一个微秒级窗口（先 listen 后 chmod）；单用户本机风险可忽略，记录在案。
- `demo/WP04/README.md` 尚不存在 — 活动日志已声明 C-010 演示待做，评审不因此扣分，但**演示留档完成前不得标记完成**（DoD 原文）。

## 8. 代码评审结论（其余部分）

- 路由：`matchRoute` 容尾斜杠、未知路径 → NotFound（不空白）；`useLocation` popstate+hashchange 双监听且清理；`navigate` pushState 后手动派发 popstate；`Link` 左键无修饰键才接管（键盘激活 button==0 可用）、`aria-current="page"`、`after` 在导航后运行（抽屉关闭经此接线，e2e (g) 验证）。`#dev` 哈希解析为 state=null，为 WP05 留了入口。
- 密钥 store：模块内存 + `useSyncExternalStore` 快照缓存（id/长度/引用比较，缓存命中返回同一对象）；`reportUnauthorized` 广播 unauthorized；单测覆盖未订阅退听。
- KeyGate：五类错误各有文案（401 / 503 IDENTITY_NOT_CONFIGURED / 403 主机或来源 / 403 角色 / 离线），`role="alert"`、`aria-invalid`、`aria-describedby`、输入保留、verifying 时禁用、唯一实心按钮、粘贴不禁。
- 状态原语：Loading 阶梯 300ms/2s/10s、卸载清计时器（mock timers 测试钉住）、无 spinner；Empty 三分；ErrorState 三问+重试+lastOk（Intl 格式化）；Forbidden 区分角色/部署两类；NotDelivered 无示例数字（`\d` 断言）。
- AppShell：rail/侧栏/内容/身份区四轨网格（0c586fb6 修复的四轨）；skip link + `#main` tabIndex=-1；图标链接有可访问名；折叠在 CSS 层先于 React（活体缩放不闪宽侧栏）；抽屉非模态、选页即关。
- OverviewPage：AbortController 清理、language 切换不 refetch（useFetch 依赖 [path, attempt]，reasons-canvas 已记）、能力表与 /api/health 事实逐项对齐（e2e 直接调 API 比对）。
- CSS：色彩只在 tokens.css（shell.css/base.css 有单测钉住零字面色）；a2ui-tokens.css 只做映射不做字面色；选中态中性胶囊无色条；`--shadow-float` 只给抽屉；640 以下表格转两行列表；`prefers-reduced-motion` 全局压动效。
- reasons-canvas 的 10 条 WP04 偏离逐条核实为真（Node 钉版、精确版本、无 vitest、glob、strict-allow-scripts、CSS 折叠、语言切换不 refetch、a2ui 缓做、套接字中继、.d.mts/glob 清单外说明）。

## 9. 裁决理由

规格符合度与工程质量都很高：门禁全绿（e2e 双跑）、变异检查证明测试抓得住真缺陷、密钥纪律三重验证、供应链机制是 npm 11 原生特性且实测生效（ESTRICTALLOWSCRIPTS A/B）。两处必修都在测试基建里、改动量小（R1 一行豁免 + 重跑验证；R2 删死断言），不涉及产品代码，修完即可通过，无需第三轮全量重审（只需重跑 e2e 与相关单测）。

Sources（§4 机制查证用）:
- [npm install-scripts (v11)](https://docs.npmjs.com/cli/v11/commands/npm-install-scripts)
- [npm config: strict-allow-scripts](https://docs.npmjs.com/cli/v11/using-npm/config)
