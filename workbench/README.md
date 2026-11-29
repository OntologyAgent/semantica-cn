# Semantica 本体建模工作台 · 前端

React 19 + Vite + TypeScript。这里只有应用壳与设计规范；项目、本体、任务台等业务页面由后续工作包以 `src/features/<域>/**` 追加，并在 `src/router.tsx` 登记。

设计规范是 `DESIGN.md`：预设、语义 token、五态七态、退让顺序、每个界面回答的问题，以及任务台的预留裁决。动笔前先读它。

## 安装与构建

```bash
cd workbench
npm ci              # 按锁文件安装；不运行任何包的安装脚本（见下）
npm run build       # tsc -b && vite build → ../semantica/workbench/static/
```

要求 Node.js 24 或 26（仍在维护期的 LTS 线，`engines` 已钉，`.npmrc` 开启 `engine-strict`）。构建产物落在 Python 包内的 `semantica/workbench/static/`，由 `semantica-workbench` 启动后挂载到 `/`；产物不入库。

## 三条硬规则

1. **端到端只打构建产物 + 真实应用 + 临时工作区。** `playwright.config.ts` 的 `webServer` 用 `semantica-workbench` 启动真实应用到临时工作区（`reuseExistingServer: false`）；不用 Vite 开发服务器，不用伪造接口。开发服务器（`npx vite`，把 `/api` 代理到 `127.0.0.1:8765`）只用于本地开发。
2. **密钥只存内存。** 身份只由每请求的 `X-API-Key` 确定；密钥不进地址、`localStorage`、`sessionStorage`、Cookie、日志或错误对象。只有语言偏好一项可以进本地存储（键 `semantica.workbench.lang`）。「切换身份」就是换一把密钥。
3. **产物目录是包内的 `semantica/workbench/static/`。** 不是 Explorer 使用的 `../semantica/static`——那个目录会被 Explorer 的构建清空。`vite.config.ts` 里写死了包内路径。

## 安装脚本纪律

`.npmrc` 开启 `strict-allow-scripts=true`：锁文件里带安装脚本的包必须在 `package.json` 的 `allowScripts` 里有明确裁决，否则 `npm ci` 直接失败——这是评审的自动绊线，新的带脚本包不可能悄悄进来。目前带脚本的两个包都被拒绝（`false`），构建不依赖它们的脚本：

| 包 | 脚本用途 | 为什么拒绝 |
|---|---|---|
| `esbuild`（两份：顶层与 `vite` 的依赖） | 安装后校验或下载平台二进制 | 平台二进制由可选依赖 `@esbuild/<平台>` 直接提供，脚本只做校验；没有它构建照常工作 |
| `fsevents` | macOS 原生文件监听 | 只影响开发服务器的热更新；没有它 Vite 回退到轮询 |

## 测试与检查

```bash
npm run check:i18n   # 两份语言资源键集完全相同、无空值，代码里用到的键都存在
npx tsc -b           # 类型检查；写错的文案键名在这里失败
npm run test:shell   # 单元测试（Node 内置 test runner + tsx + jsdom + testing-library）
npm run build && npm run e2e   # Playwright：构建产物 + 真实应用 + 临时工作区，三个浏览器
npm run test:a11y    # axe：页面 × 可直达状态 × 四档宽度，serious/critical 即失败（同时跑测量断言）
node scripts/measure.js / --widths 1440,768,375 --assert   # 视口、横向溢出、逐个可聚焦元素是否被遮挡、data-m 尺寸
python3 scripts/shoot.py shell --widths 1440,768,390 --measure   # 截图审查（输出到 screenshots/，不入库）
```

单元测试用 `tests/setup/**` 里的 `fetch` 桩与测试身份，不依赖后端；文件用 `tests/shell/*.test.ts(x)` 的 glob 传给 Node（Node 24+ 把目录参数当成模块路径，不再递归找测试）。

端到端与审查脚本都启动真实应用到临时工作区（`tests/setup/e2e-server.mjs`，`semantica-workbench --host 127.0.0.1 --port <固定端口> --no-browser --workspace <临时目录>`）。预置密钥只在应用首次启动时打印一次：包装进程从它的标准输出里读走，通过一个仅属主可读的 Unix 套接字交给测试进程，不落文件、不进 Playwright 的输出、报告与追踪（追踪、录像、失败截图都关着）。`reuseExistingServer: false`；结束时用 SIGTERM 让包装进程停掉应用并删除临时工作区。应用入口的查找顺序：环境变量 `SEMANTICA_WORKBENCH`、仓库根目录的 `.venv/bin/semantica-workbench`、`PATH`。

`scripts/a11y-scan.mjs` 的矩阵（页面 × 可直达状态 × 宽度）写在该脚本的 `MATRIX` 里，后续工作包在那里追加自己的页面。

## 目录

```
DESIGN.md              设计规范（先于任何组件提交）
src/main.tsx           挂载
src/App.tsx            没有密钥 → KeyGate；有密钥 → AppShell；最外层错误边界
src/router.tsx         手写路由表；后续工作包在这里登记页面
src/shell/**           应用壳、页面框架、状态原语
src/api/**            带鉴权的接口客户端（唯一带 X-API-Key 的地方）
src/security/keys.ts   只存内存的密钥与本会话验证过的身份
src/i18n/**            两份语言资源与初始化（键集对等 + 类型增强）
src/styles/**          语义 token、基础样式、A2UI 主题映射
tests/setup/**         DOM 引导、国际化、fetch 桩、媒体查询控制、真实应用启动与密钥中继、端到端辅助
tests/shell/**         单元测试
e2e/shell.spec.ts      端到端
playwright.config.ts   webServer = 真实应用（经启动包装），三个浏览器项目
scripts/**             i18n 检查、尺寸测量、可访问性扫描矩阵、截图（shoot.py 转调 shoot.mjs）
```
