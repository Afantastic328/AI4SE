# AGENT_LOG.md — 开发日志

> 按时间顺序记录关键节点。每条包含：时间戳与 task 编号、触发的 Superpowers 技能、关键 prompt/context 配置、subagent 输出的关键片段或 commit hash、人工干预（修改了什么、为什么）、学到的教训。

---

## 2026-08-14 · Phase 1-3: Brainstorming → SPEC → PLAN → SPEC_PROCESS

- **技能**: brainstorming, writing-plans
- **Prompt/Context**: 用户要求从阶段 1 开始执行 todo.md 路线图。使用 brainstorming 技能进行多轮设计讨论，产出 SPEC.md（11 个章节）；使用 writing-plans 技能产出 PLAN.md（23 个 task）；撰写 SPEC_PROCESS.md 前半部分（9 个关键追问 + 8 轮迭代）。
- **产出**: SPEC.md, PLAN.md, SPEC_PROCESS.md, todo.md 全部完成并提交
- **Commit**: `dc89f20`, `6962fe6`
- **人工干预**:
  - 用户提出多层管道式治理架构（替代 AI 建议的 3 种方案）
  - 用户要求 WebUI 从 FastAPI 改为 Gradio
  - 用户要求 WebSocket 改为轮询
  - 用户指出 allowed_dirs 会导致 agent 无法工作（4 个反例）
  - 用户要求删除 allowed_dirs、死规则（danger_severity、env_files）
  - 用户指出 ActionParser 是死代码，要求 Provider 返回原始字符串
  - 用户指出 typecheck 未接入、token 预算控制断裂
  - 用户要求全面审计空壳代码（发现 8 个问题并全部修复）
- **教训**:
  - 设计阶段多问"这个功能真的能被触发吗"——allowed_dirs、死规则、断裂链路都是"写了但用不了"的典型
  - brainstorming 技能对 scope 控制不够好，需要人工反复强调"深度优先"
  - 配置格式设计要用具体场景验证，不能只看 YAML 结构是否"合理"

---

<!--
阶段 6 模板：每完成一个 task 复制此模板填写

## YYYY-MM-DD HH:MM · Task N: <task 名称>

- **技能**: test-driven-development / subagent-driven-development / requesting-code-review
- **Prompt/Context**: <给 subagent 的关键指令摘要>
- **产出**: <subagent 做了什么 / commit hash>
- **人工干预**: <你改了什么、为什么>
- **教训**: <学到了什么>
-->
