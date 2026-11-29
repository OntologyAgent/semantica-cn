---
affected_files: []
cycle_number: 1
mission_slug: ontology-workbench-01M8K940
reproduction_command:
reviewed_at: '2026-11-29T16:38:52Z'
reviewer_agent: user
wp_id: WP01
---

# WP01 评审反馈（第 1 轮）

评审者：reviewer-renata（独立评审代理，只读）。评审对象：lane-a 分支 `23be0abd`。结论：**需要修改**。

「你需要处理的反馈」：下面「阻塞」四项必须全部修复；「非阻塞」各项逐条给出处理结论（已修 / 不修并写明理由），写进活动日志。

## 阻塞（必须修复）

1. **框架产生的 404/405 不走统一错误形态**（`semantica/workbench/app.py` 的异常处理器）。
   - 现象：`GET /api/nope` 返回 `{"detail":"Not Found"}`，`POST /api/health` 返回 `{"detail":"Method Not Allowed"}`，前端模式下缺失的 `/assets/*.js` 同样如此。
   - 原因：处理器注册在 `fastapi.HTTPException`（子类）上，而路由层的 404/405 与 StaticFiles 抛出的是基类 `starlette.exceptions.HTTPException`。
   - 要求：改为注册在 `starlette.exceptions.HTTPException` 上；补 405 的默认错误码；为 `/api/nope`、405、缺失静态文件补上对响应体的断言。
2. **`SEMANTICA_WORKBENCH_ROOT` 经入口命令失效**（`settings.py` 的 `_root`，`cli.py` 的 `main`）。
   - 现象：设置该环境变量后运行 `semantica-workbench --no-browser`，实际使用的是默认工作区。
   - 原因：`overrides.get("root", env.get(ROOT_ENV))` 在键存在但值为 `None` 时返回 `None`，而命令行总是传入 `"root": root`。
   - 要求：修正取值；补一条经 `cli.main` 的测试。
3. **T005 步骤 3 的 conftest 三项缺两项且未记入偏差**：缺 autouse 的环境变量隔离夹具（清除 `SEMANTICA_WORKBENCH_*`）与子进程重启辅助。WP02 的提示词依赖这两项并约定不改 `conftest.py`。
   - 要求：补上两项。
4. **死代码 `Settings.workspace_file`**：全树零引用。删除，或让 `load_settings` 使用它。

## 非阻塞（逐条给出处理结论）

1. 非 HTTP 作用域（websocket）不经主机校验直接放行，测试还把这个行为钉死。
2. 中间件拒绝的 403 响应不带 CSP 与 `X-Content-Type-Options`。
3. 主机头解析偏宽：`[::1]:8765:evil`、`[::1]evil`、`[::1]:8765@evil.com`、`[::1`、`127.0.0.1 :8765` 都返回 200；重复 Host 取第一个。
4. 决策模型探测只捕获 `OSError`/`ValueError`：对端返回非 HTTP 内容时 `/api/health` 变 500；探测会跟随重定向。
5. `uvicorn.run` 未传 `proxy_headers=False`。
6. 前端模式只挂载 `/assets`，静态根目录里其它已存在的文件（如 favicon）回退成 index.html。
7. CSP 测试与模块常量比较，属于部分恒真。
8. `test_packaging.py` 的 `_builder` 有编辑残留：无条件覆盖 `command`，`python -m build` 分支成为死代码，装了 `build` 而 PATH 上没有 uv 时抛 `UnboundLocalError`。
9. 打包变异同时删两处声明；单独删任一行文件仍然齐全——如实记录这处冗余。
10. `uv lock --check` 被换成文本检查、`packaging` 标记没打：记入偏差。
11. 非回环测试没有给 `web_stack` 打桩；`SHUTDOWN_HOOKS` 与浏览器开关没有测试。
12. 类型与文档字符串：若干 `Any` 返回；冻结数据类含可变字典字段；conftest 夹具类型是 `object`；多数公开函数缺 Google 风格 Args/Returns/Raises；`pyproject.toml` 的注释「runs API-only without it」不对。
13. 零碎项：JSON 响应的 content-type 没有 `charset=utf-8`；构建说明在 `app.py` 与 `cli.py` 重复；仅接口模式仍会打开浏览器；`cli.web_stack` 吞掉所有 `ImportError`；`baseline.json` 的 `kitty-specs/` 比计划 I-7 宽；`uv.lock` 的偏差记录漏了 `tomlkit 0.15.1 → 0.14.0`。

## 评审者确认无问题的方面（摘要）

- 两道守卫在副本上做变异均变红；真实树 0 违规；基线是 HEAD 的祖先。
- 57 个 Host 变体、24 个 Origin 变体：伪造形式全部 403。
- 非回环监听 16 个用例一律退出码 2；未知键退出码 2；缺依赖组退出码 1 加安装提示。
- `uv lock --check` 在基线提交上本就失败（锁文件过期属实）；`workbench` 组自身纯新增、无新包；`requirements-ci.txt` 新鲜度无差异。
- 改动范围只在允许清单内；核心依赖仍是 22 个。
