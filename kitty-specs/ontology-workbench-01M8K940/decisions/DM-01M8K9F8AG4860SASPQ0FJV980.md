# Decision Moment `01M8K9F8AG4860SASPQ0FJV980`

- **Mission:** `ontology-workbench-01M8K940`
- **Origin flow:** `plan`
- **Slot key:** `plan.architecture.a2ui_authoring_route`
- **Input key:** `a2ui_authoring_route`
- **Status:** `deferred`
- **Created:** `2026-11-29T09:16:41.168348+00:00`
- **Resolved:** `2026-11-29T09:16:52.466631+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

A2UI 采用哪条路线？默认：两段式——先代码构建界面消息，后由服务端把模型的卡片计划编译成协议消息；不引入 agent SDK

## Options

- 两段式，服务端编译（默认）
- 直接采用 a2ui-agent-sdk/Express 流式
- 保持模型直出协议消息+白名单

## Final answer

_(none)_

## Rationale

按默认「两段式：代码构建界面消息 → 服务端编译模型卡片计划」推进规划，依据 GenUI 调研的静态优先结论；待用户确认

## Change log

- `2026-11-29T09:16:41.168348+00:00` — opened
- `2026-11-29T09:16:52.466631+00:00` — deferred
