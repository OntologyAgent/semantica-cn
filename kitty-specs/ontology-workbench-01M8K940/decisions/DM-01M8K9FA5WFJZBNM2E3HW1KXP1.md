# Decision Moment `01M8K9FA5WFJZBNM2E3HW1KXP1`

- **Mission:** `ontology-workbench-01M8K940`
- **Origin flow:** `plan`
- **Slot key:** `plan.llm.default_provider`
- **Input key:** `default_llm_provider`
- **Status:** `resolved`
- **Created:** `2026-11-29T09:16:43.068039+00:00`
- **Resolved:** `2026-11-29T13:04:31.127964+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

对话与文本驱动生成的默认大模型提供商与模型？默认：沿用返利工作台的 DeepSeek json 模式

## Options

- DeepSeek（默认）
- 智谱 GLM（OpenAI 兼容）
- Ollama 本地模型
- 不设默认，必须显式配置

## Final answer

两类模型分工：写东西（起草、解释、组织卡片、定计划、回答开放问题）用对话模型，默认 DeepSeek、可配置更换；做判断（输入分流、术语映射建议、生长建议的选择、概念重复判断、审计判断、质量分诊）用本地决策模型（StartLux-Decision，与 JEV 同类，经 http://127.0.0.1:8090/v1/systemone），默认关闭长思考；不确定或不可用时判断交给人。决策模型不生成文本，也不判定风险级别与动作类。用户 2026-11-29 提供并恢复本地决策服务后确认。

## Rationale

_(none)_

## Change log

- `2026-11-29T09:16:43.068039+00:00` — opened
- `2026-11-29T13:04:31.127964+00:00` — resolved (final_answer="两类模型分工：写东西（起草、解释、组织卡片、定计划、回答开放问题）用对话模型，默认 DeepSeek、可配置更换；做判断（输入分流、术语映射建议、生长建议的选择、概念重复判断、审计判断、质量分诊）用本地决策模型（StartLux-Decision，与 JEV 同类，经 http://127.0.0.1:8090/v1/systemone），默认关闭长思考；不确定或不可用时判断交给人。决策模型不生成文本，也不判定风险级别与动作类。用户 2026-11-29 提供并恢复本地决策服务后确认。")
