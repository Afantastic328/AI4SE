# SPEC_PROCESS.md — Wise 规约生成过程记录

---

## 一、Brainstorming 关键节点

### 1.1 智能体追问的好问题

在 brainstorming 和 PLAN 审查过程中，AI 提出了以下关键问题，帮助我澄清了原本模糊的设想：

1. **"你的 Coding Agent Harness 面向什么场景？哪个维度做深？"**
   - 这个问题迫使我从"做一个 agent"的模糊想法收敛到具体场景。最终确定：面向 Python 开发者，解决"读代码→改代码→跑测试→修bug"的重复循环问题，治理护栏做深。

2. **"HITL 不是纯函数，你怎么处理？"**
   - 我最初声称"每层管道都是纯函数"，但 AI 指出 L4 HITL 需要阻塞等待人工输入，天然不是纯函数。这促使我将治理管道拆分为：L1-L3 纯函数检查器 + L4 有状态状态机（状态转换逻辑本身是确定性的，可单测）。

3. **"停机条件是什么？LLM 说做完了就停，还是需要验证？"**
   - 我最初只想到"LLM 返回 task_complete 就停"。AI 追问后我意识到需要：(a) 完成验证器（测试未全通过则忽略 task_complete）；(b) 资源限制保护性停机；(c) 无进展检测防死循环。

4. **"Action 对象的具体结构是什么？"**
   - 我最初只写了"LLM 返回动作"，没有定义具体格式。AI 追问后明确了 `Action(type, parameters, raw_response)` 结构，以及 8 种工具类型的具体参数。这直接影响了解析层和治理层的设计。

5. **"require_approval 里三个条件是 AND 还是 OR？"**
   - 我写的 YAML 结构有歧义，AI 指出三条规则可能是"同一条规则的三个条件"也可能是"三条独立规则"。修正为明确的 `name + condition` 结构，OR 关系。

6. **"allowed_dirs 会导致 agent 无法创建新目录、读 README、读配置文件"**
   - 我在 PathFence 中设计了 `allowed_dirs` 硬拦截，AI 用 4 个具体场景证明这会导致 agent 几乎无法工作。最终删除 `allowed_dirs`，只保留 `blocked_patterns` 硬拦截。

7. **"danger_severity 和 env_files 两条 HITL 规则永远无法触发"**
   - AI 分析发现：`danger_severity` 依赖 `prev_severity == "danger"`，但 L2 的 danger 在 L4 之前拦截，所以 prev_severity 永远不是 danger；`env_files` 匹配 `.env` 路径，但 L3 的 blocked_patterns 已经拦截了 `.env`。两条死规则被删除。

8. **"ActionParser 是死代码，Provider 直接返回 Action，Parser 从未被调用"**
   - AI 发现数据流断裂：Provider 内部解析 JSON 并返回 Action 对象，ActionParser.parse() 从未被 AgentLoop 调用。修复方案：Provider 返回原始字符串，AgentLoop 调用 ActionParser 解析，解析失败时回灌错误信息给 LLM。

9. **"Token 预算控制是断的——token_usage 永远为 0"**
   - AI 审计发现：L1 检查 `token_usage >= max_tokens`，但 AgentLoop 从未累加 token_usage；Provider 不返回 token 用量；上下文截断函数从未被调用。修复了完整的 token 控制链路。

### 1.2 关键迭代（≥3 轮）

#### 迭代 1：架构设计——从 AI 的 3 个方案到我提出的多层管道

**AI 建议**：提出 3 种架构方案——(A) 分层架构、(B) 管道/中间件架构、(C) 事件驱动架构，推荐方案 A。

**我的质疑**：管道/中间件是否太分散无法调试？我提出了一个不同的结构：

```
动作进入
  → 第1层：资源限制检查（超时？超次数？）
  → 第2层：命令黑名单匹配
  → 第3层：文件路径围栏检查
  → 第4层：命中 ask_human 规则 → HITL 审批
  → 全部通过 → 放行执行
```

**AI 修正**：采纳了我的多层管道设计，将其嵌入分层架构的治理层内部。最终架构 = 整体分层 + 治理层内部多层管道。

**理由**：治理管道每一层都是独立的检查器，可以单独 mock 测试，比分散的中间件链更清晰。

#### 迭代 2：WebUI 技术选型——FastAPI → Gradio

**AI 建议**：最初设计为 FastAPI + HTML 前端 + REST 接口。

**我的质疑**：FastAPI 需要写路由、HTML 页面、后台线程状态共享，工作量不小，赶工不现实。

**AI 修正**：改为 Gradio（Python 原生 UI 框架，零前端代码），3 个 Tab（任务、审批、日志）。

**我的决策**：采纳 Gradio。

**理由**：项目重点在治理护栏，WebUI 是硬性交付要求但不需要复杂前端。Gradio 开发效率最高。

#### 迭代 3：WebSocket → 轮询

**AI 建议**：Web 界面使用 WebSocket 推送执行进度和审批请求。

**我的质疑**：WebSocket 需要处理连接管理、心跳、重连，工程量大，明天之前做不完。

**AI 修正**：改为轮询（Polling），前端 `setInterval` 每 2 秒 GET 一次状态，HITL 用 POST 响应。

**我的决策**：采纳轮询。后来进一步简化——Gradio 原生事件驱动，连轮询都不需要。

#### 迭代 4：分发方式与凭据存储的冲突

**AI 建议**：SPEC 中写了 Docker + PyPI 两种分发方式和 keyring 凭据存储。

**我的质疑**：
1. PyPI 发布流程繁琐，投入产出比不高
2. Docker 容器里没有 OS 钥匙串，keyring 不可用

**AI 修正**：分发只保留 Docker（PyPI 列为 future work）；凭据存储分场景（本地用 keyring，Docker 用环境变量）。

#### 迭代 5：PathFence allowed_dirs 的致命问题

**AI 建议**：PathFence 检查路径是否在 `allowed_dirs` 内 + 是否匹配 `blocked_patterns`。

**我的质疑**（4 个场景）：
1. Agent 想创建 `./examples/demo.py` → `./examples/` 不在 allowed_dirs → 被拦截
2. 测试写文件到 `/tmp/pytest-xxx/` → 不在 allowed_dirs → 测试直接失败
3. Agent 想读 `./README.md` → 不在 allowed_dirs → 被拦截
4. Agent 想读 `./wise-rules.yaml` → 不在 allowed_dirs → 被拦截

**AI 修正**：删除 `allowed_dirs` 硬拦截，只保留 `blocked_patterns`（`.env`、`.git/`、`~/.ssh/`、`/etc/`）。`allowed_dirs` 从 PathFenceConfig、config loader、wise-rules.yaml 全部移除。

#### 迭代 6：死规则分析与清理

**AI 分析**：`danger_severity` 和 `env_files` 两条 HITL 规则永远无法触发。

**我的决策**：删除两条死规则，并清理所有相关代码：
- `prev_severity` 参数从 HITLApprover.check()、_matches_require() 中移除
- GovernancePipeline 中 prev_severity 的计算和传递移除
- 测试中所有 `prev_severity="safe"` 参数移除
- `test_danger_severity_triggers_approval` 和 `test_env_file_triggers_approval` 删除

#### 迭代 7：空壳代码全面审计

**AI 审计发现 8 个问题**：

| # | 问题 | 修复 |
|---|------|------|
| 1 | `SessionLog` 数据类是死代码 | `save_session()` 改用 SessionLog 构造 |
| 2 | `save_session()` 从未被 AgentLoop 调用 | 所有出口改走 `_finalize()`，调用 save_session |
| 3 | `collect_lint_feedback()` 从未被调用 | AgentLoop 在 run_tests 后自动执行 lint 并回灌 |
| 4 | `raw_response` 字段无测试 | 添加 `test_parse_preserves_raw_response` |
| 5 | conftest.py 空 fixtures | 删除未使用的 fixtures |
| 6 | Web UI 6 个函数零测试 | 添加 8 个测试覆盖所有函数 |
| 7 | CLI 3 个子命令无测试 | 添加 set-key/clear-key 测试 |
| 8 | YAML 黑名单无 name 字段 | 5 条规则全部添加 name |

**我的决策**：全部修复。

#### 迭代 8：Typecheck 和 Token 预算的断裂

**AI 发现**：
1. `typecheck_command: "mypy src/"` 配置存在但 AgentLoop 从未执行 → 添加 typecheck 执行和 `collect_typecheck_feedback()` 方法
2. Token 预算控制完全断裂：token_usage 永远为 0、Provider 不返回 token 用量、上下文截断从未调用 → 修复完整链路（Provider 设置 last_token_usage、AgentLoop 累加、MemoryManager 实现 truncate_if_needed）

### 1.3 采纳 vs 推翻的 AI 建议

| AI 建议 | 我的决策 | 理由 |
|---------|---------|------|
| 记忆层做深 | 推翻 | 工作量大，不容易用 mock 测试 |
| FastAPI + HTML 前端 | 推翻 | 工作量大，改用 Gradio |
| WebSocket 实时通信 | 推翻 | 工程量太大，改用轮询，最终用 Gradio 原生事件 |
| 支持多 LLM 供应商 | 部分采纳 | 设计抽象层，但先只实现一个真实供应商 + MockProvider |
| 治理护栏做深 | 采纳 | 工作量可控、可测性好、演示直观 |
| Docker 分发 | 采纳 | 环境隔离好，单条命令启动 |
| 规则分类 + HITL 状态机 | 采纳 | 工程量适中，易于写确定性单测 |
| 多层管道式治理 | 采纳（我提出的） | 每层独立可测，defense-in-depth |
| task_complete 验证 | 采纳（我提出的） | 防止 LLM "假装完成"逃避失败测试 |
| PyPI 分发 | 推翻 | 投入产出比不高，列为 future work |
| allowed_dirs 硬拦截 | 推翻 | 会导致 agent 无法正常工作 |

### 1.4 对 Brainstorming 技能的反思

**做得好的地方**：
- 逐个追问的方式迫使我思考每个设计决策的理由，而不是凭直觉选择
- 提出 2-3 种方案并给出推荐，让我有对比的基础
- 指出 HITL 不是纯函数、停机条件未定义等逻辑漏洞，帮助我在 spec 阶段就发现问题
- 在 PLAN 审查阶段，主动审计死代码、断裂链路、空壳函数，发现了大量实现前就能修复的设计缺陷

**让我不满的地方**：
- 没有主动提醒我"WebUI 是硬性要求"，是我自己回去翻项目要求才发现的
- 对 scope 的感知不够——多次建议工作量较大的方案（FastAPI、多 LLM 供应商、记忆层做深），需要我反复强调"深度优先、聚焦核心机制"才收敛到更轻量的方案
- 初次设计时遗漏了多个功能断裂点（token 预算、typecheck、lint 反馈、session 持久化），需要多轮审计才补全
- 初始 YAML 配置设计有歧义（require_approval 的 OR/AND 问题、allowed_dirs 的过度拦截），说明 brainstorming 对配置格式的细节把控不够

---

## 二、冷启动验证

### 2.1 陌生 Agent 信息
- **Agent 类型**: Claude Code（与主开发智能体 OpenCode 不同类型）
- **Session 时间**: 2026-08-14 17:36
- **提供的文件**: SPEC.md + PLAN.md（无口头解释）
- **特殊配置**: 全新 session，不导入任何先前会话或 memory

### 2.2 指定的 Task
- **Task 编号**: Task 2（Core Data Models）和 Task 9（L1 Resource Limiter）
- **Task 描述**: 
  - Task 2: 创建核心数据模型（Action、GovernanceResult、AgentState 等 11 个 dataclass/enum）
  - Task 9: 创建 L1 资源限制器（ResourceLimiter，检查迭代次数、超时、token 预算）

### 2.3 观察记录

#### Agent 暂停并提问的地方
- **无**。Claude Code 没有暂停提问，直接开始实现
- 说明 PLAN 中的任务描述足够清晰，不需要额外澄清
- 所有函数签名、参数名、返回值都与 PLAN 一致

#### 暴露的 spec 缺陷
1. **TestResult 命名冲突**
   - **问题**: pytest 将 `TestResult` 类误认为是测试类（因为以 `Test` 开头），产生 warning
   - **原因**: pytest 默认将 `Test*` 命名的类识别为测试类
   - **影响**: 不影响功能，但会产生 warning 输出，影响测试结果的清晰度
   - **解决方案**: 在 `pyproject.toml` 中配置 `python_classes = ["Test*"]` 排除，或重命名为 `TestExecutionResult`

2. **无其他 spec 缺陷**
   - Claude Code 严格按照 PLAN 中的代码示例实现
   - 所有函数签名、参数名、返回值都与 PLAN 一致
   - 没有添加 PLAN 中未提及的功能

#### 与原意不一致的解读
- **无**。Claude Code 严格按照 PLAN 中的代码示例实现
- 所有函数签名、参数名、返回值都与 PLAN 一致
- 代码风格符合 ruff 检查标准

#### 产出与预期差距
- **代码质量**: 优秀，严格遵循 PLAN 中的代码示例
- **测试覆盖**: 完整，所有 12 个测试全部通过（Task 2: 8 个测试，Task 9: 4 个测试）
- **代码风格**: 符合 ruff 检查标准，无需手动修复
- **无额外功能**: 没有添加 PLAN 中未提及的功能
- **Commit 历史**: 清晰，每个 task 一个 commit，commit message 符合规范

### 2.4 SPEC/PLAN 修订

#### 修订 1: pyproject.toml 配置
- **修订前**: 无 `python_classes` 配置
- **修订后**: 添加 `python_classes = ["Test*"]` 配置，解决 TestResult 命名冲突
- **原因**: pytest 默认将 `Test*` 命名的类识别为测试类，导致 TestResult 被误识别

#### 修订 2: SPEC.md 补充说明
- **修订前**: 未提及 TestResult 命名约定的注意事项
- **修订后**: 在"数据模型"章节添加"注意事项"小节，提醒 TestResult 命名问题
- **原因**: 避免未来开发者遇到相同问题

#### 修订 3: PLAN.md Task 2 补充注意事项
- **修订前**: Task 2 无"注意事项"小节
- **修订后**: 添加"注意事项"小节，提醒 TestResult 命名问题和解决方案
- **原因**: 让实现者提前知道潜在问题，避免浪费时间排查

### 2.5 冷启动验证的收获

1. **PLAN 质量验证**
   - PLAN 中的代码示例足够精确，陌生 agent 可以直接实现并通过测试
   - Task 颗粒度合适（一次会话完成 2 个 task）
   - 说明 PLAN 的编写质量达到了"可执行"的标准

2. **冷启动验证的价值**
   - 即使 PLAN 看起来很完整，冷启动验证仍能发现隐藏的命名冲突问题
   - 这是 spec 审查无法发现的问题，因为审查者已经熟悉项目上下文
   - 冷启动验证是检验 spec 质量的最有效手段

3. **改进方向**
   - 应该在 PLAN 中为每个 task 添加"注意事项"小节，提醒潜在的陷阱
   - 应该为每个 task 添加"验证清单"，让实现者可以自查
   - 应该为每个 task 添加"常见问题"小节，提前解答可能的疑问
