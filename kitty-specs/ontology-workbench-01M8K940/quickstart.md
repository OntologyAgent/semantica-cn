# Quickstart: 本体建模工作台

**Mission**: ontology-workbench-01M8K940 | **Branch**: `feature/ontology-workbench`

本文是各里程碑的验证脚本。命令在对应工作包实现后才可用；每个里程碑的「预期」就是该里程碑的退出标准。

## 准备

```bash
cd /Users/luofisher/ToolsChain/semantica-cn
git checkout feature/ontology-workbench
source .venv/bin/activate
uv pip install -e ".[workbench]"          # M0 之后可用
cd workbench && npm ci && npm run build && cd ..   # 构建产物进 semantica/workbench/static/
```

## M0 — 地基：启动、持久化、一张手写卡片

```bash
semantica-workbench --port 8765 --no-browser
```

首次启动会在终端打印三个预置身份（建模者、评审者、发布者）各自的密钥，**只打印一次**。预期：

- `curl -s localhost:8765/api/health` 返回 JSON，列出 SHACL 引擎、三元组库、大模型三项能力各自的可用性，以及是否已配置身份、是否有前端产物。
- 不构建前端直接启动：服务以仅接口模式运行，终端给出构建说明，页面路径返回 503 与说明。
- 不带密钥访问受保护端点返回 401；换一个 `Host` 头访问返回 403（防 DNS 重绑定）；这两类失败**不**出现在审计日志里。
- 浏览器打开 `http://127.0.0.1:8765`，粘贴任一密钥；页面无控制台错误、无远程资源加载；访问 `#dev` 调试入口可打开一张手写的界面卡片。
- 新建一个项目后**强制终止**进程（`kill -9`），再次启动，项目仍在、无残留运行。

```bash
pytest tests/workbench -q -m "not e2e"
cd workbench && npm ci && npm run test:a2ui && npm run test:shell
```

`test:a2ui` 里的「故意声明一个缺实现的组件」用例必须失败——这是目录契约不是恒真的证据。

## M1 — 数据驱动闭环（无模型）

1. 新建项目，基础 IRI 填 `https://example.org/demo/`（填成以 `#` 结尾会被拒绝）。
2. 登记一份虚构的小样本数据集（含中文名的关系类型与字段、一个 `None`、一个空字符串），探测结果显示记录数、格式与内容指纹。
3. 运行生成。预期：9 步流水线视图走完；类数大于 0；类表、属性表、质量报告三张卡片出现，数字带来源标注且与后端产物一致；中文名的关系各自成为一个独立的对象属性，标签保留中文。
4. 给一个类指定父类，下载序列化（Turtle 与 SHACL）。预期：两者都能被 rdflib 重新解析；Turtle 里有对应的 `rdfs:subClassOf`；Turtle 里每个标识符都与期望逐一相等；把 Turtle **重新导入**一个新项目，得到的快照内容哈希与原快照相同。
5. 把一个类的父类指成它自己。预期：编辑被拒绝并说明违反的断言。再改成合法修改（改标签、指定父类），保存。预期：出现新快照；两个快照之间的差异恰好列出这次的修改。
6. 重新运行一次生成。预期：得到的快照哈希与第一次相同。改动来源文件中的一个值再运行：界面提示「来源已变化」。

```bash
pytest tests/workbench/kernel -q
pytest tests/workbench/kernel/test_canonical.py -q          # 直接断言列表已排序去重，并扫不少于 16 个哈希种子
pytest tests/workbench/kernel/test_export_roundtrip.py -q   # 导出 → 重新导入 → 哈希相等；含类层级、待命名术语、多值域、非 1.0 版本
pytest tests/workbench/guard -q                             # 上游零改动（路径白名单）+ 分层导入门
cd workbench && npx playwright test                         # 只针对构建产物 + 真实应用 + 临时工作区
```

## M2 — 对话与审批

无模型脚本化模式：

1. 在项目内打开对话入口，选择「脚本化助手」。
2. 依次发出「生成」「看质量」「提交提案」。预期：每一步都有步骤行与结论；提交提案后运行正常收尾（不挂起），项目流推送出审批卡，卡上显示变更数量、影响数量、依据快照与停止时刻。
3. 换用评审者密钥批准，再换用发布者密钥发布。预期：已发布版本出现，项目的当前已发布版本指向它；审计日志能回答「谁在何时基于哪个版本批准了什么」，链校验返回「完整」。
4. 用作者的密钥尝试批准自己的提案。预期：403；审计里出现这条被拒绝的记录。

配置模型（可选）：

```bash
export DEEPSEEK_API_KEY=…                # 或在设置页填写；密钥不落库
```

5. 询问「客户类有哪些属性」。预期：属性表卡片的数据与后端快照一致；助手文本整段出现，其中每个数字都由服务端填充并在 DOM 上带来源标注。
6. 在事件流中途重启服务（`kill -9` 后再启动），浏览器自动重连。预期：以历史消息的事件水位续传，没有重复投喂；若水位早于保留窗口，界面先收到重同步信号再重建。再开第二个标签页，在第一个标签页里批准提案：第二个标签页显示「他人已处理」。

```bash
pytest tests/workbench/services tests/workbench/routes tests/workbench/agent -q   # 含敌意假模型
pytest tests/workbench/test_restart.py tests/workbench/test_transaction_discipline.py tests/workbench/test_stream_limits.py -q
cd workbench && npx playwright test && npm run test:a11y && python3 scripts/shoot.py proposals --widths 1440,768,390
```

## M3 — 现成本体审计与演化

1. 登记仓库内 `examples/fibo-lei/fibo-slice.ttl` 为本体来源并导入。预期：类、属性、导入声明与注释被保留，原 IRI 不变；导入对账成立——由规范形态反推的「已建模」三元组数加上按类别列出的「未建模」计数等于源文件总数（个体、限制、指向外部类的关系等如实列为未建模，而不是被吞掉）。
2. 对 `examples/epcis/` 的两份数据分别运行 SHACL 校验。预期：合格数据通过；`events_missing_parent.json` 报出具体的违反路径。
3. 导出交付包。预期：包内每个文件的哈希与清单一致，清单记录来源快照与来源指纹、质量报告、审批记录、审计链头与工具版本；导入的快照附带原件。

## M4 — 文档驱动与衔接

1. 以虚构的业务描述文档运行文本驱动生成（需模型）。预期：审计报告覆盖四个维度；生成者与审计者一致时自动通过。
2. 在已发布版本上点击「在 Explorer 中查看」。预期：Explorer 以该版本的导出产物启动（仅本地匿名模式）。

## 陷阱速查

- 必须先构建前端才有页面：`cd workbench && npm ci && npm run build`（产物进 `semantica/workbench/static/`，不提交）。
- 改了 `pyproject.toml` 的依赖组后要 `uv lock`，否则持续集成的锁文件检查失败。
- 跑测试按模块进行，不要全量 `pytest`（仓库已知有跨测试状态污染）。
- SHACL 校验需要 `pyshacl`（已含在 `workbench` 依赖组）；对齐与词表需要 `pyoxigraph`（同上）。
- 工作台前端需要仍受支持的 Node LTS 线（`workbench/package.json` 的 `engines` 有钉版）；仓库 CI 为 Explorer 钉的 Node 20 已过维护期。
- SSE 用带鉴权头的流式读取，不要换成原生 `EventSource`（它不能带请求头）。
- 续传游标是消息的事件水位 `through_event_seq`，不是消息自身的序号；向处理器重复投喂创建消息会抛完整性错误。
- 风险策略是文件：直接编辑 `policy/risk_policy.yaml`，服务会检测到变更、写审计并重新加载；没有修改策略的接口。
