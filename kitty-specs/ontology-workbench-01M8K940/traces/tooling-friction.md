# Tooling Friction Log

> Log every place the tooling fought you so it can feed the tooling-gap backlog.

**Prompting questions**
- What tooling or command did you have to work around?
- What blocked you unexpectedly, and how long did it take to unblock?
- Was this a known issue or something discovered fresh?

---

## Context

Mission: ontology-workbench-01M8K940（本体建模工作台，ChatUI + A2UI）。
Tooling touched: spec-kitty-cli 3.2.7（项目 `.kittify` 仍为 3.2.5 模式）、git、uv（`.venv`，Python 3.13.3）、rg/fd、Node 26.5.0（本机）。

## Entries

- 2026-11-29 — `spec-kitty specify` 被拒绝：项目没有任何已激活的 mission type（`CHARTER_PACK_CONFIG_INVALID`）。项目的 `.kittify` 停在 3.2.5 模式，而新 CLI 对「键缺失」按关闭处理。`spec-kitty upgrade --dry-run` 显示完整升级会触发十余项迁移（装 git merge driver、切换 11 个历史 mission 的运行态、重建 charter bundle），范围远超建一个 mission 的需要。处理：按错误信息给出的替代路径手工写入 `mission_type_activations`（四个内置类型，与官方迁移脚本写入的集合一致）。耗时约 10 分钟。属新发现问题；**完整的 `spec-kitty upgrade` 仍未执行**，是留给项目所有者的待办。
- 2026-11-29 — `spec-kitty plan` 的入口门要求 spec 已提交（#846 提交边界）。在规划前就必须先 `spec-commit`。属已知设计，但首次遇到时会以为是规格内容不够。
- 2026-11-29 — `spec-kitty mission show software-dev` 报「No registered mission types are available」，而 `spec-kitty mission list` 列出 4 个内置类型。两条命令口径不一致，以 `specify --mission-type software-dev` 实际可用为准。
- 2026-11-29 — 定位 Spec Kitty 自带的追踪文件模板时踩坑：CLI 是 uv tool 安装，包名不是 `spec_kitty`，需在 `…/uv/tools/spec-kitty-cli/lib/python3.13/site-packages/` 下找 `charter/offering/templates/mission-tracer-files/`。
- 2026-11-29 — 调研笔记把返利工作台写成仓库内路径（`marimo/...`），实际相对的是仓库外的 `ToolsChain/`。先按仓库内搜索落空，再扩大范围才找到。跨仓库引用在笔记里应写绝对路径或标明根目录。
- 2026-11-29 — `CLAUDE.md` 写「本仓库没有 `uv.lock`」，但仓库里已有 `uv.lock`（随 2026-11-16 的上游合并进入），CI 也有 `uv lock --check`。按旧说明操作会让持续集成失败。不在本 mission 范围内修正，已在汇报中提醒。
- 2026-11-29 — 仓库 CI 为 Explorer 构建钉的 Node 20 已过维护期（挑战者指出，各线当前状态离线未能核实）；本机是 Node 26.5.0。工作台前端自带 `engines` 钉受支持的 LTS 线，接入 CI 时需一并处理上游的 Node 版本。
- 2026-11-29 — 文本编辑工具按字符串匹配替换时，无法命中一个形近字（文件里是 U+8657「虗」，本意是「虽」），连续两次「未找到」。改用按 Unicode 码点定位后一次成功。遇到 CJK 文本的单字替换，先用码点确认。
- 2026-11-29 — 内置的阶段契约把「对抗性挑战」写在计划阶段的规程里，但计划的出口门（提交边界）只检查技术上下文是否有实质内容，不会提醒先做挑战。这次是计划提交后才挑战，返工面扩大到规格、计划、数据模型与五份契约。
- 2026-11-29 — 复核轮的四位挑战者各自运行了只读探针（`python -B` 从标准输入读脚本），结论比只读代码可靠得多：三条新 HIGH 全部来自探针。规划阶段的探针应当和实施阶段一样有固定入口（例如任务阶段的第一个工作包把探针入库为回归测试），否则每轮评审都要重跑。
- 2026-11-29 — 文本编辑工具在文件被外部方式修改（这里是按码点修正一个形近字）之后会拒绝继续编辑，需要重新读取整个文件；后续对同一文件的多处修改改用带断言的脚本一次完成（每处替换断言恰好命中一次）。
- 2026-11-29 — 任务拆分用了「单一清单文件 + 每工作包卡片 + 并行代理撰写」的方式：清单（归属、依赖、子任务编号）由脚本生成 frontmatter，代理只写正文。六路并行撰写暴露出规划文档里约四十处缺口，远多于只读复核时看到的；但六位撰写者彼此看不到对方引入的内部函数名，跨包接缝只能靠「以被调方文件为准」的约定，实现阶段开始前需要一次统一核对。
- 2026-11-29 — 同一个小错误连犯三次：补丁脚本的辅助函数按二元组解包，而编辑项写成三元组（旧、新、期望命中数）。三次都在第一处断言/解包时抛错、没有写坏文件，但每次都白跑一轮。此后补丁脚本一律先写辅助函数、再列编辑项，并在第一条上试跑。
- 2026-11-29 — 实施期间主检出被切到了 `main`（本地 02:04，不是本代理的操作；`feature/ontology-workbench` 先合并了上游又复位，随后在 `main` 上合并），任务目录因此不在工作树里。规划产物的记账改在独立工作树 `.worktrees/ontology-workbench-01M8K940-feature`（检出 `feature/ontology-workbench`）里进行，不碰用户正在使用的检出。副作用：spec-kitty 的提交钩子在 lane 里会警告找不到任务目录，无害。
- 2026-11-29 — 用脚本把超长字面量拆成相邻字面量时出过两个错：只有一块时被重复输出（SQL 里凭空多出一段），以及 f-string 的 `{…}` 表达式内被切开。两者都是测试与「改写前后比对 AST 字符串常量序列」发现的。机械改写源码后一律做这项比对。
