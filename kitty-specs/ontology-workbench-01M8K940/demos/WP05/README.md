# WP05 演示记录 — A2UI 接入检查（C-010）

- 演示日期：2026-11-30（完成）
- 演示对象：用户（luofisher）
- 演示方式：真实构建产物 + 真实应用（`semantica-workbench --port 8767 --no-browser`，lane-e 的工作树，临时工作区），用户在自己的浏览器里操作，逐步口头确认；第 6–8 行的自动检查当着用户运行
- 用户结论：**通过**（8 行全部通过）

| # | 操作 | 预期 | 实际结果 | 用户结论 |
|---|---|---|---|---|
| 1 | 用「建模者」密钥进入后把地址改为 `/#dev` | 出现「调试入口」，导航里没有它；目录标识 `https://semantica.dev/a2ui/ontology-workbench/v1`、协议版本 `1.0`、「目录一致」 | 符合预期 | 通过 |
| 2 | 看手写卡片渲染区 | 一张卡片，标题带「示例数据」；处理器错误 0、界面区域错误 0 | 符合预期 | 通过 |
| 3 | 看 Markdown 策略样本区，点「复制」 | 原始 HTML 以文字显示、图片只剩替代文字、链接不可点且带「复制」；点复制按钮有反应 | 符合预期 | 通过 |
| 4 | 点「把本地哈希改掉一位再比对」，再点「恢复」 | 报「目录哈希不一致，拒绝渲染」、显示两侧哈希、卡片区清空；恢复后卡片回来 | 符合预期 | 通过 |
| 5 | 现场从 `registry.json` 删掉 `copyText` 一行并重新构建，用户刷新 `#dev` | 页面显示「目录声明了 copyText，渲染端没有它的实现」的错误，卡片区清空而非空白或半张卡片 | 演示者删行并重建（`npm run build` ✓），用户刷新后看到错误框与清空的卡片区 | 通过 |
| 6 | 保持删除状态，运行 `npm run test:a2ui` | 非零退出，失败信息指向缺实现 | 60 条中 7 条失败、exit code 1；失败项为 registry 与 dev-page 用例（"a catalog entry without an implementation is an error naming it" 等） | 通过 |
| 7 | 恢复被删的行，再运行 `npm run test:a2ui` | 通过；坏样本一行显示已拦截 | `60 passed`、exit code 0；输出含 `✔ a2ui golden: a declared-but-unimplemented component is intercepted — both channels once, a placeholder, and the zero-error verdict fails` | 通过 |
| 8 | 运行 `pytest tests/workbench/a2ui -q` 与 `node scripts/check-i18n.mjs` | 全部通过，含两侧哈希对拍与目录↔实现一致性 | `25 passed`（首次误用无 pytest 的 lane 虚拟环境，改用工具链解释器后通过）；`check-i18n: 144 keys in both resources, 150 keys used in src/ all present` | 通过 |

## 证据文件

- 第 1–3 行页面的截图（演示后用 `python3 scripts/shoot.py /dev --widths 1440,390` 生成，输出在 `workbench/screenshots/`）：**不入库，也不作为本记录的证据**。按用户 2026-11-30 的要求，演示截图不提交到仓库；先前复制进本目录的 `dev-1440.png`、`dev-390.png` 两张已在首次推送前删除。这三行以用户当场在浏览器里的确认为准。
- 第 6/7 行的终端输出见上表；第 5 行的错误由第 7 行同一条测试（"a catalog entry without an implementation is an error naming it"）在删除状态下变红佐证

## 本包不演示的内容

七张真实的产物卡片与「数据由服务端写入」（WP11）；断线续传（WP10、WP20）；模型组合卡片（WP19）；上行请求真正发往后端（WP20）。
