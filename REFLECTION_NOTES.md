# REFLECTION_NOTES.md — 反思素材记录

> 实现过程中随手记录，最终整理成 REFLECTION.md（1500-2500 字）。
> 每条记录标注日期和 task 编号，方便后续引用。

---

## 一、Superpowers 技能的实际效果

> 哪些技能发挥了最大作用？哪些"形式大于实质"？

### brainstorming
- 效果：强制我思考每个设计决策的理由，而不是凭直觉选择。提出 2-3 种方案并给出推荐，让我有对比基础。
- 具体案例：
  - 追问"HITL 不是纯函数，你怎么处理？"——暴露了我对治理管道纯函数假设的漏洞
  - 追问"停机条件是什么？"——迫使我设计三种停机机制（正常完成+安全限制+无进展检测）
  - 追问"Action 对象的具体结构是什么？"——明确了 8 种工具类型的参数结构
- 评价：**有用**。逐个追问的方式有效防止了"想当然"的设计，但对 scope 控制不够——多次建议大工作量方案（FastAPI、多 LLM 供应商、记忆层做深），需要我反复强调"深度优先"才收敛

### writing-plans
- 效果：将 SPEC 拆解为 23 个可执行的 task，每个 task 有明确的文件、测试、验证步骤。依赖关系和并行标记清晰。
- 具体案例：
  - Task 9-13（治理层 L1-L4 + Pipeline）的依赖关系明确：L1→L2→L3→L4→Pipeline
  - Task 6-8（工具层）可以并行开发，不依赖治理层
  - Task 18（AgentLoop）依赖前面所有组件，放在最后
- 评价：**有用**。PLAN 的颗粒度适中，每个 task 一个 subagent 一次会话能完成。但初版 PLAN 有多个断裂点（ActionParser 死代码、token 预算未连接、typecheck 未接入），需要多轮审查才发现

### test-driven-development
- 效果：尚未进入实现阶段，但从 PLAN 结构看，每个 task 都强制"先写失败测试→验证失败→实现→验证通过"的流程
- 具体案例：PLAN 中每个 task 的 Step 1 都是"Write failing tests"，Step 2 是"Run tests to verify they fail"
- 评价：**待验证**。从设计角度看，TDD 结构能防止"先写实现再补测试"的坏习惯，但可能会增加实现时间（每个 task 多一轮红→绿的循环）

### subagent-driven-development
- 效果：尚未进入实现阶段
- 具体案例：N/A
- 评价：**待验证**

### requesting-code-review
- 效果：尚未进入实现阶段
- 具体案例：N/A
- 评价：**待验证**

### 其他技能
- 技能名：
- 效果：

---

## 二、TDD 在 AI 协作中的角色

> TDD 强制在 AI 协作下是阻碍还是放大器？

### 正面案例（TDD 帮助了实现）
- Task 编号：
- 场景：
- 如果不用 TDD 会怎样：

### 负面案例（TDD 阻碍了实现）
- Task 编号：
- 场景：
- 为什么觉得是阻碍：

### 总结判断
- 我的结论：

---

## 三、Subagent 工作流的实际表现

> subagent-driven 工作流让智能体能自主运行多久而不偏离主题？什么样的 task 颗粒度最优？

### 自主运行最长的 task
- Task 编号：
- 运行了多久/多少轮：
- 为什么能自主运行这么久：

### 跑偏最严重的 task
- Task 编号：
- 跑偏了什么：
- 我干预了几次：
- 原因分析：

### 最优颗粒度
- 太粗的案例（agent 不知道从哪下手）：
- 太细的案例（过度约束）：
- 刚好的案例：
- 我的结论：

---

## 四、Spec 质量与实现质量

> SPEC/PLAN 质量如何影响实现质量？举一个"规约不清导致 subagent 偏离"的具体案例。

### 案例 1：规约不清导致偏离
- Task 编号：PLAN Task 11（PathFence）
- SPEC/PLAN 里怎么写的：PathFence 检查路径是否在 `allowed_dirs` 内 + 是否匹配 `blocked_patterns`
- subagent 怎么偏离了：N/A（这是设计阶段发现的问题，不是实现阶段）
- 是 spec 写错还是 agent 读错：**spec 写错**。我在 SPEC 中设计了 `allowed_dirs` 硬拦截，但没有用具体场景验证
- 我如何修正的：我提出 4 个反例（agent 创建新目录、测试写临时文件、读 README、读配置文件），证明 `allowed_dirs` 会导致 agent 几乎无法工作。最终删除 `allowed_dirs`，只保留 `blocked_patterns` 硬拦截

### 案例 2：规约清晰带来的好处
- Task 编号：PLAN Task 12（HITLApprover）
- SPEC/PLAN 里怎么写的：明确了 HITL 状态机的 4 个状态（PASS_THROUGH、PENDING、APPROVED、REJECTED）和状态转换逻辑；明确了 `hitl_callback` 参数用于 Web UI 注入
- subagent 如何准确实现：状态机逻辑清晰，每个状态转换都有对应的测试用例；`hitl_callback` 的设计让 CLI 和 Web 两种模式可以共用同一个状态机
- 评价：规约清晰时，实现就是"翻译"——把 spec 翻译成代码，不需要额外思考

### 冷启动验证的发现
- 陌生 agent 暴露了哪些 spec 缺陷：
- 我据此做了什么修订：

---

## 五、Prompt/Context 策略

> 你最有效的 prompt/context 策略是什么？为什么有效？

### 最有效的策略 1
- 策略描述：**用具体场景验证设计，而不是抽象讨论**
- 使用场景（Task 编号）：SPEC 设计阶段（PathFence allowed_dirs 问题）
- 为什么有效：当我提出 4 个具体场景（agent 创建 `./examples/demo.py`、测试写 `/tmp/` 文件、读 `./README.md`、读 `./wise-rules.yaml`），问题立刻暴露。抽象讨论"allowed_dirs 是否合理"没有结论，但具体场景让问题无可辩驳

### 最有效的策略 2
- 策略描述：**追问"这个功能真的能被触发吗？"**
- 使用场景：PLAN 审查阶段（死规则分析、ActionParser 死代码、token 预算断裂）
- 为什么有效：这个追问暴露了多个"写了但用不了"的断裂点。例如 `danger_severity` 规则依赖 `prev_severity == "danger"`，但 L2 的 danger 在 L4 之前拦截，所以 prev_severity 永远不是 danger。这种逻辑漏洞只有从数据流角度审计才能发现

### 失败的策略
- 策略描述：让 AI 一次性生成完整的 SPEC/PLAN，然后我审查
- 为什么失败：AI 生成的初版有多个断裂点（ActionParser 死代码、token 预算未连接、typecheck 未接入、lint 反馈未调用），需要 3-4 轮审查才全部发现。一次性生成的质量不够，需要逐节审查+具体场景验证
- 我如何调整：改为逐节展示设计、逐节确认，每节确认后再继续下一节。这样问题在早期就能发现，而不是最后才发现一堆断裂点

---

## 六、凭据与分发的工程价值

> 凭据与分发这两条工程要求，迫使你想清楚了哪些原本会忽略的问题？

### 凭据方面
- 原本会忽略的问题：Docker 容器里没有 OS 钥匙串，keyring 不可用
- 被迫想清楚的：凭据存储必须分场景——本地安装用 keyring（OS 原生安全存储），Docker 用环境变量（明文风险需要在文档中说明）
- 具体例子：最初 SPEC 只写了 keyring 一种方案，没有考虑 Docker 场景。后来意识到 Docker 里没有 Keychain/Credential Manager，必须用环境变量 `WISE_API_KEY`，并在 README 中明确说明"环境变量是明文的，进程环境可见"

### 分发方面
- 原本会忽略的问题：PyPI 发布流程繁琐（注册账号、配置 token、版本号管理、审核等待），投入产出比不高
- 被迫想清楚的：分发只是交付形式，不是核心价值。项目要求"深度优先"，应该把精力放在核心机制实现上
- 具体例子：最初 SPEC 写了 Docker + PyPI 两种分发方式。后来决定只保留 Docker（`docker build` + `docker run` 一条命令启动），PyPI 列为 future work。这个决策节省了大量时间

---

## 七、如果重做

> 如果重做你会改变什么？

### 设计层面
- 更早用具体场景验证设计。PathFence 的 `allowed_dirs` 问题如果在 brainstorming 阶段就用 4 个反例验证，可以节省一轮迭代
- 更早从数据流角度审计设计。ActionParser 死代码、token 预算断裂、typecheck 未接入——这些"写了但用不了"的断裂点应该在初版 PLAN 时就发现，而不是审查阶段才发现

### 工作流层面
- 逐节确认设计比一次性生成更有效。初版 SPEC 一次性生成后需要多轮审查才发现问题，改为逐节展示+逐节确认后，问题在早期就能暴露
- 每完成一个设计决策，立即用代码示例验证可行性，而不是等到 PLAN 阶段才发现设计不可实现

### 技术选型层面
- 一开始就选 Gradio 而不是 FastAPI。FastAPI 需要写路由、HTML 页面、管理异步状态，工作量大。Gradio 零前端代码，开发效率高
- 一开始就决定只保留 Docker 分发，不写 PyPI。PyPI 发布流程繁琐，投入产出比不高

### 时间分配层面
- 设计阶段花了太多时间在"审查→发现问题→修复→再审查"的循环上。如果初版设计就用具体场景验证+数据流审计，可以节省 2-3 轮迭代
- 冷启动验证（阶段 4）应该更早做，而不是等到 SPEC/PLAN 全部完成后再做。可以在 SPEC 完成 80% 时就开始冷启动验证，早期发现 spec 缺陷

---

## 八、对 Superpowers 方法论的批判

> 它假设了什么？这些假设在你的项目里成立吗？

### 假设 1
- Superpowers 假设：**brainstorming 技能能引导用户产出足够清晰的 spec**
- 在我的项目里成立吗：**部分成立**。brainstorming 确实引导我思考了每个设计决策的理由，但对 scope 控制不够——多次建议大工作量方案（FastAPI、多 LLM 供应商、记忆层做深），需要我反复强调"深度优先"才收敛。另外，brainstorming 不会主动提醒项目硬性要求（如"WebUI 是硬性要求"），是我自己翻项目要求才发现的
- 证据：brainstorming 过程中 AI 建议了 FastAPI + HTML 前端、多 LLM 供应商、记忆层做深等大工作量方案，都被我推翻

### 假设 2
- Superpowers 假设：**writing-plans 技能能产出可直接执行的 task 列表**
- 在我的项目里成立吗：**部分成立**。PLAN 的颗粒度和依赖关系设计合理，但初版 PLAN 有多个断裂点（ActionParser 死代码、token 预算未连接、typecheck 未接入、lint 反馈未调用、session 持久化未调用），需要 3-4 轮审查才全部发现。说明 writing-plans 对"数据流完整性"的把控不够
- 证据：PLAN 初版中 `ActionParser.parse()` 从未被 AgentLoop 调用；`token_usage` 永远为 0；`collect_lint_feedback()` 从未被调用

### 假设 3
- Superpowers 假设：**TDD 强制能防止"先写实现再补测试"**
- 在我的项目里成立吗：**待验证**。尚未进入实现阶段，但从 PLAN 结构看，每个 task 都强制"先写失败测试→验证失败→实现→验证通过"的流程。这个结构能防止坏习惯，但可能会增加实现时间
- 证据：N/A（待实现阶段验证）

### 总体评价
- Superpowers 的最大价值：**强制工程纪律**。brainstorming 防止"想当然"的设计，writing-plans 防止"一口气写完再测试"，TDD 防止"先实现再补测试"。这些纪律在 AI 协作中容易松懈，Superpowers 守住了底线
- Superpowers 的最大不足：**对 scope 和数据流完整性的把控不够**。brainstorming 多次建议大工作量方案，writing-plans 初版有多个断裂点。需要人工反复审查和具体场景验证才能发现问题
- 我建议的改进：
  1. brainstorming 技能应该主动询问"项目有时间限制吗？"并根据时间约束推荐方案
  2. writing-plans 技能应该在生成 PLAN 后自动做一次"数据流审计"——检查每个字段是否真的被读写、每个函数是否真的被调用
  3. 增加一个"scope check"步骤——在 brainstorming 结束时，列出所有功能点并让用户标注"必做/可选/future work"

---

## 随手记录区

> 实现过程中有任何感悟、困惑、发现，随时写在这里。

### 记录模板
```
日期：
Task 编号：
感悟/发现：
```
