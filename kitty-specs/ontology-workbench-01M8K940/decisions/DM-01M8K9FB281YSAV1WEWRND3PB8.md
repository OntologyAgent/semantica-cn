# Decision Moment `01M8K9FB281YSAV1WEWRND3PB8`

- **Mission:** `ontology-workbench-01M8K940`
- **Origin flow:** `plan`
- **Slot key:** `plan.packaging.ci_wheel_integration`
- **Input key:** `ci_wheel_integration`
- **Status:** `deferred`
- **Created:** `2026-11-29T09:16:43.977006+00:00`
- **Resolved:** `2026-11-29T09:16:55.349128+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

是否把工作台前端构建接入 CI/发布的 wheel 构建？这需要修改 3 个上游工作流文件。默认：本 mission 不接入，仅新增独立工作流跑测试

## Options

- 不接入，仅新增独立测试工作流（默认）
- 接入 CI 与发布构建
- 仅在本地构建，不加工作流

## Final answer

_(none)_

## Rationale

涉及修改 3 个上游工作流文件，受开闭原则约束 C-001 管辖；默认不接入，待用户单独批准

## Change log

- `2026-11-29T09:16:43.977006+00:00` — opened
- `2026-11-29T09:16:55.349128+00:00` — deferred
