# Decision Moment `01M8K9F8AG4860SASPQ0FJV980`

- **Mission:** `ontology-workbench-01M8K940`
- **Origin flow:** `plan`
- **Slot key:** `plan.architecture.a2ui_authoring_route`
- **Input key:** `a2ui_authoring_route`
- **Status:** `resolved`
- **Created:** `2026-11-29T09:16:41.168348+00:00`
- **Resolved:** `2026-11-29T11:37:21.125589+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

A2UI 采用哪条路线？默认：两段式——先代码构建界面消息，后由服务端把模型的卡片计划编译成协议消息；不引入 agent SDK

## Options

- 两段式，服务端编译（默认）
- 直接采用 a2ui-agent-sdk/Express 流式
- 保持模型直出协议消息+白名单

## Final answer

两段式：M0–M1 由代码构建界面消息；M2 起由模型按上下文自由组合卡片计划（种类、数量、顺序、说明、动作，可混用通用布局组件），服务端编译为协议消息并写入数据；不引入 agent SDK。用户强调：不能只有静态，静态只是第一阶段与无模型时的兜底，不是上限。用户 2026-11-29 确认。

## Rationale

_(none)_

## Change log

- `2026-11-29T09:16:41.168348+00:00` — opened
- `2026-11-29T11:37:21.125589+00:00` — resolved (final_answer="两段式：M0–M1 由代码构建界面消息；M2 起由模型按上下文自由组合卡片计划（种类、数量、顺序、说明、动作，可混用通用布局组件），服务端编译为协议消息并写入数据；不引入 agent SDK。用户强调：不能只有静态，静态只是第一阶段与无模型时的兜底，不是上限。用户 2026-11-29 确认。")
