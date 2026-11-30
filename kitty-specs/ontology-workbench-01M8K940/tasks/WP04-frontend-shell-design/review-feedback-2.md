# WP04 前端壳与设计规范 — 评审反馈（第 2 轮：条件复核）

- 评审人：独立评审（review round 2）
- 日期：2026-11-30T01:46Z
- 被评对象：lane-d，分支 `kitty/mission-ontology-workbench-01M8K940-lane-d`，HEAD `3ba917df`（WP04 九笔提交 rebase 到 WP03 第 3 轮通过的 lane-c HEAD `38ceea60` 之上）。本轮 diff `30daeded..3ba917df`：`workbench/tests/setup/e2e.ts`、`workbench/e2e/shell.spec.ts` 两个文件。
- 范围：只复核第 1 轮的两项必修（R1、R2）、rebase 后门禁是否全绿、记录是否属实。未重开已接受的部分；在改动代码里没有发现新的阻塞缺陷。
- **裁决：PASS** — 两项必修均由评审本人复现确认，rebase 后全部门禁实测通过。

> 另有一条与实现无关、但协调方必须知道的环境发现：**评审开始时 lane 不是干净的**（工作区里躺着一次被中断的评审留下的 R1 反向变异）。见 §6。

---

## 1. 结论一览

| 项 | 结论 | 依据 |
|---|---|---|
| R1（304 不算失败请求） | **成立，已复现** | 同一触发条件下：修复前过滤器 4/4 红，HEAD 过滤器 5/5 绿；原始状态码探针证明绿跑里 304 确实发生了（§2） |
| R2（删除永空的 `watch.cspViolations`） | **成立，已变异验证** | 接口、返回对象、afterEach 断言三处均已删除；真实 CSP 检查在 `shell.spec.ts:48`，内联 `<style>` 与远程脚本都让它变红（§3） |
| Rebase 健康 | **全绿** | 门禁 9 项全部通过（§4）；九笔提交 rebase 前后补丁逐一相同 |
| 记录 | **两项修复的描述属实** | 两处小疵（§5），不阻塞 |

---

## 2. R1 — 复现（在 /tmp 的 lane 副本上做，lane 本体从未被变异）

### 2.1 代码

`workbench/tests/setup/e2e.ts:101–108`：

```ts
page.on('response', (response: Response) => {
  // A 304 is a cache revalidation answering a conditional request, not a
  // failure (the reload test hits it on /assets/*); 3xx redirects are fine.
  if (response.status() >= 400) {
```

`failedResponses` 的文档注释同步改成「status >= 400 and failed requests」。读码属实。

### 2.2 触发条件找到了：只有刚构建几秒内的产物才会出 304

`/assets` 由 `StaticFiles` 挂载，带 `Last-Modified`/`ETag`、没有 `Cache-Control`。Chromium 对这种响应用启发式新鲜度 =（Date − Last-Modified）× 10%。所以：

- **刚构建的产物**：Last-Modified 距今几秒，新鲜期不到 1 秒 → (h) 的 reload 时已过期 → 条件请求 → **304**。
- **放过一会儿的产物**（几十秒以上）：新鲜期有几分钟 → reload 直接用缓存 → 响应事件报的是 **200**，没有 304。

这解释了为什么它是「一次性失败」：只在 `npm run build` 之后立刻跑 e2e 的头几秒里出现；也解释了 §6 那次被中断的评审为什么探不到（当时产物已放了三分钟）。`index.html` 本身带 `Cache-Control: no-cache`，reload 时报 200，从不触发过滤器。

### 2.3 复现表（触发方式：运行前 `touch` 产物文件，令 Last-Modified 归零）

| 过滤器 | 产物 | 用例 | 结果 |
|---|---|---|---|
| 修复前 `!response.ok()` | touch 后 | 真实的 (h)，`-g reload` × 4 | **4/4 红**：`Error: failed requests`（`e2e.ts:139`），恰 2 条 304：`/assets/index-DYq3IuXv.css`、`/assets/index-C8Hy37am.js` |
| 修复前 | touch 后 | chromium 全套（「build 完直接跑」的真实流程） | 6 passed，**(h) 红**（同样 2 条 304），其后 3 条因 serial 模式未运行 |
| HEAD `>= 400` | touch 后 | 真实的 (h) × 5 | **5/5 绿** |
| HEAD | touch 后 | chromium 全套 | **10 passed** |
| HEAD | touch 后 | (h)，chromium/firefox/webkit | **3 passed** |
| HEAD | touch 后 | 原始状态码探针 × 2（独立于过滤器录下每个响应） | 线上确有 `304 …css`、`304 …js`；过滤器记录 `[]`；`assertClean` 通过 |
| 修复前 | 产物 mtime 拨回 1 小时 | 原始状态码探针 | reload 时产物报 200（走缓存），无 304；`assertClean` 通过 |

要点是第 5 行：HEAD 过滤器下 304 已不被记录、包装脚本又会丢掉服务端的例行 304 访问行，绿跑本身看不出 304 是否发生过；探针证明**同样的 304 发生了，只是不再被当成失败**。

### 2.4 lane 本体内的运行

- 构建后立刻（产物 6/12/17 秒龄）跑 `-g reload` × 3：全绿。
- 全套 e2e × 2：各 30 passed。

如实说明：这三跑大概率落在新鲜期窗口内、未必碰到 304，所以它们是「连续绿」的证据，**真正的 A/B 证据是 §2.3**。

### 2.5 顺带纠正一个数字

第 1 轮与提交说明里的「10 条 304」是误读：失败输出里是 `+ Received + 10`，那是 diff 的**行数**（2 个对象 × 4 行 + `Array [` + `]`）。每次失败实际是 **2 条**（css + js）。不影响结论。

---

## 3. R2 — 变异验证

### 3.1 读码

- `PageWatch` 接口：`cspViolations` 成员已删。
- `watchPage`：局部 `const cspViolations: string[] = []` 已删；返回对象只有 `consoleErrors / pageErrors / hosts / failedResponses / assertClean`。
- `shell.spec.ts` afterEach：`expect(watch.cspViolations…)` 一行已删；第 48 行 `expect(await cspViolations(page), 'content security policy violations').toEqual([])` 保留。
- 全树 `git grep cspViolations` 只剩 5 处，全是真实链路（init script 写 `window.__cspViolations`、`cspViolations(page)` 读它、spec 的导入与断言）。`watch\.csp` 0 命中；`tsc -b` 的 include 覆盖 `tests` 与 `e2e`，残留引用会编译失败。

### 3.2 变异（副本里只改构建产物 `static/index.html`）

| 变异 | 用例 | 结果 |
|---|---|---|
| 无（对照） | chromium 全套 | 10 passed（证明副本环境本身可用） |
| `<head>` 加 `<style>body { background: red }</style>` | chromium 全套 | **红**，位置 `shell.spec.ts:48:75`：`content security policy violations`，收到 `["style-src-elem inline"]`；其后 9 条因 serial 模式未运行 |
| 同上 | (h)，三浏览器 | **3 条全红**，同一断言、同一 `style-src-elem inline` |
| `<script src="https://example.com/review-probe.js">` | (a)，三浏览器 | **3 条全红**，收到 `["script-src-elem https://example.com/review-probe.js"]` |

即：删掉的是死断言，留下的那条确实会抓违例。变异后 `index.html` 已恢复（sha256 与基线一致）。

附带核验：红跑留下的 `error-context.md`（14.8 KB，含输入密钥后的页面快照与测试源码）里密钥形态字符串 0 命中。

---

## 4. Rebase 健康 — 门禁（全部在 lane 本体、由评审本人执行）

Node v26.5.0 / npm 11.17.0 / Python 3.13.3（主仓库 `.venv`，`PYTHONPATH` 指向 lane，已确认导入的是 lane 的 `semantica`）。

| 命令 | 结果 |
|---|---|
| `npm ci` | exit 0，132 packages，0 vulnerabilities |
| `npm run build` | exit 0（tsc -b + vite）；产物 4 个文件 sha256 与评审前磁盘上的产物**逐字节相同** |
| `node scripts/check-i18n.mjs` | `99 keys in both resources, 109 keys used in src/ all present`，exit 0 |
| `npx tsc -b` | exit 0（另跑 `--force` 亦 exit 0） |
| `npm run test:shell` | **49 passed / 0 failed** |
| `npx playwright test e2e/shell.spec.ts --project=chromium -g "reload"` × 3 | 3 passed |
| `npx playwright test e2e/shell.spec.ts` 第 1 次 | **30 passed**（22.6s） |
| 同上第 2 次 | **30 passed**（22.8s） |
| `pytest tests/workbench/guard tests/workbench/test_packaging.py -q -p no:cacheprovider` | **28 passed**，8.35s |

28 的构成：guard 24（`test_audit_tamper` 7、`test_domain_purity` 6、`test_layering` 4、`test_upstream_untouched` 7）+ packaging 4。第 1 轮是 27（23 + 4）；多出的 1 条在 `test_domain_purity.py`（5 → 6），来自 WP03 第 2/3 轮的修复（在 `f6291d48` 上重新收集核对过：27 → 28）。

补丁一致性：
- `git show d8afeb78` 与 `git show 3ba917df` 的 `git patch-id --stable` 相同（`b4218ba5…`），提交说明、作者时间相同。
- `git range-diff f6291d48..d8afeb78 38ceea60..3ba917df`：九笔提交全部 `=`。
- rebase 发生在 08:49:42（九笔的 committer 时间）；lane 的 git 目录里有一个同时间的 `AUTO_MERGE`，指向的就是 HEAD 的树 `b49768c9`——ort 后端的副产物，`git status` 干净、没有任何进行中的操作，无害，评审未动它。
- 工作树无冲突标记。

残留物：所有运行结束后 `$TMPDIR` 与 `/tmp` 下没有 `semantica-workbench-e2e-*`，没有 `/tmp/semantica-workbench-keys-*.sock`；lane 的 `workbench/test-results/` 只有 `.last-run.json`（`status: passed`），没有 `wbk_` 明文。8795 端口已释放。

---

## 5. 记录核对

- `tasks/WP04-frontend-shell-design.md` 的第 1 轮条目（2026-11-30T00:22:00Z）对两项修复的描述**属实**：R1「只记 status >= 400」、R2「闭包数组 init script 从未写入，故删；保留真实的 `cspViolations(page)`」，都与代码一致。「suite 连续三次通过」是实现方自己的运行，评审无法复核其次数；评审自己跑了 2 次全套 + 3 次 reload + 副本里的 5 次。
- 小疵 A（不阻塞）：活动日志没有 08:49:42 这次 rebase 的条目，`d8afeb78` 已不在分支上（现在分支上是补丁相同的 `3ba917df`）。日志里引用的九个哈希现在全是 rebase 前的对象。建议补一行：「WP04 九笔提交从 `f6291d48` rebase 到 lane-c `38ceea60`，`git range-diff` 全部相同，`d8afeb78` → `3ba917df`，门禁复跑全绿」。
- 小疵 B（不阻塞）：提交说明里的「hit ten 304s」实为 2 条（§2.5）。提交说明不必改写历史，在活动日志里提一句即可。

---

## 6. 环境发现：评审开始时 lane 不干净（与实现质量无关，协调方须知）

评审的第一条命令（09:30:47 本地时间，尚未写任何东西）就看到：

```
 M workbench/tests/setup/e2e.ts
?? workbench/e2e/zz-reviewer-r1-probe.spec.ts
```

- `e2e.ts` 的工作区副本被改回了 `!response.ok()`——**R1 的修复在工作区里是被撤销的**（mtime 08:58:08）。
- 未跟踪的探针 `zz-reviewer-r1-probe.spec.ts`（mtime 08:58:14），文件头自述「Reviewer scratch probe (round 2, R1 reproduction) — DELETED after the run」。
- `workbench/test-results/.last-run.json` 记着那次探针 `status: failed`（它的结果是 `304s recorded by the old filter: []`——与 §2.2 的机制吻合，当时产物已放置三分钟）。
- 时间线：修复提交 08:21:54 → 日志条目 08:22 → rebase 08:49:42 → 上述文件 08:55–08:59 → 本评审 09:30。检查时没有任何进程在用这个 lane，8795 空闲。

判断：这是**一次被中断的第 2 轮评审**留下的，不是实现方所为（提交内容本身是对的）。但它有实际风险：在那个状态下跑门禁，测的是撤销了 R1 的过滤器；若有谁执行 `git commit -a` / `git add -A`，R1 会被悄悄回退。

评审的处理（这是评审在 lane 里唯一一次超出「只读 + 获准的 npm ci / build」的写操作，特此声明）：

1. 先把两份文件、diff、test-results 完整留档到 `/tmp/wb04-r2/leftover/`；
2. `git checkout -- workbench/tests/setup/e2e.ts`，删除未跟踪的探针；
3. 确认 `git status --porcelain` 为空、跟踪树 == HEAD 之后，才开始的全部门禁运行。

另：磁盘上 08:59 那份产物是该次中断会话构建的；评审的构建与之逐字节相同，说明 8765 演示服务期间对外提供的始终是 HEAD 的忠实产物。

建议：以后评审会话若被中断后重启，重启后的第一件事是先看 lane 的 `git status`。

---

## 7. 非阻塞备注（不要求本轮处理）

- **C. 新过滤器放行的是全部 3xx，不只是 304。** 第 1 轮建议的最小写法是 `status !== 304 && !ok()`；实现方选了 `>= 400` 并在注释里写明「3xx redirects are fine」。后果：同源重定向（例如尾斜杠导致的 307）以后不会再被报出来。读码判断（未做变异）：跨源重定向要么被 CSP 的 `connect-src 'self'` 拦下并触发 CSP 检查，要么真的发出请求而被 `request origins` 断言拦住。重定向现状：评审直接观察到的只有 (h) 流程的原始状态码，全是 200/304；其余用例依据的是第 1 轮旧过滤器下的两次绿色 chromium 全套（当时任何 3xx 都会直接判红）。可以接受；若想保住原来的严格度，收窄成只豁免 304 即可。
- **D. `assertClean` 的文档注释**仍写着「zero CSP violations」，但 CSP 从来是 `cspViolations(page)` 在查，`assertClean` 自己不查。改一个词的事。
- **E. 把触发条件写下来。** §2.2 的机制（新鲜度 = 产物年龄 × 10%，所以只有构建后几秒内会出 304）值得写进 `e2e.ts` 那条注释或 README——否则下一个人在构建后立刻跑 e2e 时，还会花时间去追一个已经定性的现象。
- **F. (h) 并非唯一调用 `page.reload()` 的用例**，(b) 在巡游结尾也 reload。第 1 轮的表述与提交说明里的「the reload test」略窄，不影响修复的正确性。
- **G. DoD 提醒**（同第 1 轮 R6）：本 PASS 只解除评审条件。按 DoD 原文，C-010 演示留档完成之前，WP04 仍不得标记完成。

---

## 8. 完整性声明

- 评审结束时 lane：`git status --porcelain`（含未跟踪）为空；HEAD 仍是 `3ba917df`，分支未变；跟踪树 == HEAD，暂存区为空；`workbench/e2e/` 只有 `shell.spec.ts`。
- `semantica/workbench/static/` 4 个文件的 sha256 与评审开始前逐个相同（index.html `5b687c02…`）；只是 mtime 因获准的 `npm run build` 变成 09:35:47。
- 8765 上的演示服务（PID 63075，07:58:10 启动，用的是 lane-d 自己的 `.venv`，从磁盘提供 lane 的 `static/`）全程未被触碰、未重启，评审结束时仍在监听。所有变异都在 /tmp 的副本里做，就是为了不让它吃到被改过的 `index.html`。
- lane 内的写操作只有：§6 的还原、`npm ci`（node_modules）、`npm run build`（static/，内容相同）、Playwright 的 `test-results/.last-run.json`，以及被忽略的字节码缓存。
- 没有运行 `uv build`。
- 证据留在 `/tmp/wb04-r2/`（约 600 KB：各次运行日志、原始状态码探针 JSON、§6 的留档）；约 370 MB 的副本已删除。
