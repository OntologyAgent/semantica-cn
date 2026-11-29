---
affected_files: []
cycle_number: 2
mission_slug: ontology-workbench-01M8K940
reproduction_command:
reviewed_at: '2026-11-29T17:11:19Z'
reviewer_agent: user
wp_id: WP01
---

# WP01 评审反馈（第 2 轮）

评审者：reviewer-renata（独立评审代理，只读）。评审对象：lane-a 分支 `5a8763b0`。结论：**有条件通过（不阻塞）**——第 1 轮的 4 项阻塞全部修复并经独立复现。以下建议在关闭 WP01 前处理（`app.py` 以后约定不再改）。

## 建议在关闭前处理（中）

1. **新回归：前端模式下畸形或超长的页面路径返回 500**（`spa_fallback`）。`/%00`、`/nested%00/x.txt` 抛 `ValueError`；单个路径段超过 255 字节或总长超过约 1024 字节抛 `OSError`。修法：把 `resolve()` 与 `is_file()` 包进 `try/except (OSError, ValueError)`，失败时回退到 index；补 `%00` 与超长路径的测试。
2. **契约缺口：成功响应的 JSON 没有 `charset=utf-8`**（`GET /api/health` 返回 `application/json`）。修法：`default_response_class` 指定带 charset 的 JSON 响应类。
3. **断言空转：CLI 测试里「不打开浏览器」的断言对有缺陷的代码同样通过**（浏览器由 1 秒后的定时器打开，断言先结束）。修法：测试里把定时器换成同步记录器，并补正向用例（有前端且未带 `--no-browser` 时打开；带 `--no-browser` 时不打开）。

## 低与提示

4. `tests/workbench/conftest.py` 模块级 `importorskip("fastapi.testclient")` 会在缺 web 栈时让整个 `tests/workbench`（含两道只用标准库的守卫）被整体跳过。移回夹具或依赖 web 栈的测试模块。
5. `Settings` 使用 `MappingProxyType` 后不能 `deepcopy`、`pickle`、`dataclasses.asdict`。实现 `__deepcopy__`/`__reduce__`，或改回可在进程间传递的表示并在文档里写明只读。
6. 未处理异常的 500 响应不带 CSP 与 nosniff（`ServerErrorMiddleware` 在外层）；文档声称「每个响应都带」不准确。在 `_unhandled` 里显式传头并补断言。
7. `pyproject.toml` 的注释「runs API-only without it」仍然错误（第 1 轮第 12 项遗留）。
8. `wait_for_line` 失败前不排空 stderr 管道：子进程在打标记前写了大量 stderr 就永远到不了标记。加排空线程。
9. 活动日志对未做的子项没有逐条结论（第 12 项注释、第 13 项成功响应 charset、第 11 项浏览器正向用例）。
10. `SEMANTICA_WORKBENCH_ROOT` 为纯空白时被当成相对路径。先 `strip()`，空则用默认值。
11. `test_cli.py` 里清环境变量的循环与 autouse 夹具重复；两条 CLI 测试放在 `test_app_skeleton.py`，应挪到 `test_cli.py`。
12. 缺「页面响应不带 `Access-Control-Allow-Origin`」的断言（T002 步骤 3）。
13. 缺失静态文件的断言只查 `"error" in body`，偏弱；应断言错误码。`web_stack()` 的返回仍含 `Any`。
