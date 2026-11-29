# Decision Moment `01M8K9FB281YSAV1WEWRND3PB8`

- **Mission:** `ontology-workbench-01M8K940`
- **Origin flow:** `plan`
- **Slot key:** `plan.packaging.ci_wheel_integration`
- **Input key:** `ci_wheel_integration`
- **Status:** `resolved`
- **Created:** `2026-11-29T09:16:43.977006+00:00`
- **Resolved:** `2026-11-29T13:06:14.799886+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

是否把工作台前端构建接入 CI/发布的 wheel 构建？这需要修改 3 个上游工作流文件。默认：本 mission 不接入，仅新增独立工作流跑测试

## Options

- 不接入，仅新增独立测试工作流（默认）
- 接入 CI 与发布构建
- 仅在本地构建，不加工作流

## Final answer

本 mission 不把工作台前端接入上游的 CI 与发布 wheel 构建，不动上游工作流文件；前端本地构建即可，发布出的 wheel 只含 Python 接口、不含工作台页面；只新增一个独立的工作流跑工作台自己的测试；前端页面进发布包留到确认需要分发时再做。用户 2026-11-29 确认。

## Rationale

_(none)_

## Change log

- `2026-11-29T09:16:43.977006+00:00` — opened
- `2026-11-29T13:06:14.799886+00:00` — resolved (final_answer="本 mission 不把工作台前端接入上游的 CI 与发布 wheel 构建，不动上游工作流文件；前端本地构建即可，发布出的 wheel 只含 Python 接口、不含工作台页面；只新增一个独立的工作流跑工作台自己的测试；前端页面进发布包留到确认需要分发时再做。用户 2026-11-29 确认。")
