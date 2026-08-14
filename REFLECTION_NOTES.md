# REFLECTION_NOTES.md — 反思素材

> 实现过程中随手记录，最终整理成 REFLECTION.md（1500-2500 字，本人撰写）。
> 每完成一个 task 或有重要发现时，随手记一条。

---

## Brainstorming 阶段

- brainstorming 技能逐个追问的方式有效，但对 scope 控制不够——多次建议大工作量方案
- 用户主动质询 AI 的每个含糊之处，这是 brainstorming 最有价值的部分
- 初始设计有多个"写了但用不了"的断裂点（allowed_dirs、死规则、token 预算），需要多轮审计才发现

## PLAN 审查阶段

- 用户发现 ActionParser 是死代码——Provider 直接返回 Action，Parser 从未被调用
- 用户发现 typecheck 配置存在但从未执行
- 用户发现 token 预算控制完全断裂
- 教训：PLAN 写完后要从数据流角度审计每个字段是否真的被读写

## 实现阶段

<!-- 每完成一个 task 记一条 -->
