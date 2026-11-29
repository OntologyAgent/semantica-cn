# Decision Moment `01M8K9FA5WFJZBNM2E3HW1KXP1`

- **Mission:** `ontology-workbench-01M8K940`
- **Origin flow:** `plan`
- **Slot key:** `plan.llm.default_provider`
- **Input key:** `default_llm_provider`
- **Status:** `deferred`
- **Created:** `2026-11-29T09:16:43.068039+00:00`
- **Resolved:** `2026-11-29T09:16:54.331107+00:00`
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

_(none)_

## Rationale

不影响架构，只影响 M2 的配置默认值；按先例默认 DeepSeek，待用户确认

## Change log

- `2026-11-29T09:16:43.068039+00:00` — opened
- `2026-11-29T09:16:54.331107+00:00` — deferred
