# AGENT_LOG.md — 开发过程日志

> 按时间顺序记录每个 task 的关键节点。这是实现阶段最重要的过程证据。
> 每条记录必须包含：时间戳、task 编号、触发的技能、prompt/context、commit hash、人工干预、教训。

---

## 格式模板

```markdown
### YYYY-MM-DD HH:MM · Task N: [任务名称]

**触发的技能**: [brainstorming / writing-plans / test-driven-development / subagent-driven-development / requesting-code-review / executing-plans / ...]

**Prompt / Context 配置**:
- 给 subagent 的关键指令：
- 提供的上下文文件：
- 特殊配置：

**Subagent 输出**:
- 完成的工作：
- Commit hash: `xxxxxxx`
- 关键代码片段（如有）：

**人工干预**:
- 修改了什么：
- 为什么修改：
- 修改后的 commit hash（如有）：

**教训**:
- 学到了什么：
- 下次会怎么做：
```

---

## 日志记录

### 2026-08-14 17:30 · 阶段 0-3 完成

**触发的技能**: brainstorming, writing-plans

**Prompt / Context 配置**:
- 给 subagent 的关键指令：从阶段 1 开始执行 todo.md 路线图
- 提供的上下文文件：todo.md, AI4SE_Final_Project_通用要求.md, AI4SE_Final_Project_A_Coding_Agent_Harness.md
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：SPEC.md（11 节）、PLAN.md（27 个 task）、SPEC_PROCESS.md 前半部分
- Commit hash: `dc89f20`, `6962fe6`, `6177720`

**人工干预**:
- 修改了什么：多次审查 SPEC/PLAN，提出 8 轮迭代修改
- 为什么修改：发现 allowed_dirs 致命问题、死规则、ActionParser 死代码、token 预算断裂等设计缺陷

**教训**:
- Spec 审查非常重要，发现了 5 个实现时才会暴露的设计缺陷
- allowed_dirs 默认值会导致测试失败
- ActionParser 如果不被调用就是死代码
- HITL severity 规则和 L2 block 逻辑冲突

---

### 2026-08-14 17:36 · 阶段 4-5: 冷启动验证

**触发的技能**: 无（手动操作 Claude Code 进行验证）

**Prompt / Context 配置**:
- 给 Claude Code 的指令：阅读 SPEC.md + PLAN.md，实现 Task 2 和 Task 9
- 提供的上下文文件：SPEC.md, PLAN.md
- 特殊配置：全新 session，不导入任何先前会话或 memory

**Subagent 输出**:
- 完成的工作：成功实现 Task 2 和 Task 9，12 个测试全部通过
- Commit hash: `3926a34`, `37a1972`

**人工干预**:
- 修改了什么：无
- 为什么修改：Claude Code 严格按照 PLAN 实现，无需修正

**冷启动验证详细发现**:

1. **Agent 暂停并提问的地方**:
   - 无。Claude Code 没有暂停提问，直接开始实现
   - 说明 PLAN 中的任务描述足够清晰，不需要额外澄清

2. **暴露的 spec 缺陷**:
   - **TestResult 命名冲突**: pytest 将 `TestResult` 类误认为是测试类（因为以 `Test` 开头），产生 warning
   - **解决方案**: 在 `pyproject.toml` 中配置 `python_classes = ["Test*"]` 排除，或重命名为 `TestExecutionResult`

3. **与原意不一致的解读**:
   - 无。Claude Code 严格按照 PLAN 中的代码示例实现
   - 所有函数签名、参数名、返回值都与 PLAN 一致

4. **产出与预期差距**:
   - **代码质量**: 优秀，严格遵循 PLAN 中的代码示例
   - **测试覆盖**: 完整，所有 12 个测试全部通过
   - **代码风格**: 符合 ruff 检查标准
   - **无额外功能**: 没有添加 PLAN 中未提及的功能

5. **对 SPEC/PLAN 的修订**:
   - **修订 1**: 在 `pyproject.toml` 中添加 `python_classes = ["Test*"]` 配置，解决 TestResult 命名冲突
   - **修订 2**: 在 SPEC.md 中补充说明 TestResult 命名约定的注意事项
   - **修订 3**: 在 PLAN.md 中为 Task 2 添加"注意事项"小节，提醒 TestResult 命名问题

**教训**:
- PLAN 中的代码示例足够精确，陌生 agent 可以直接实现并通过测试
- Task 颗粒度合适（一次会话完成 2 个 task）
- 冷启动验证是检验 spec 质量的最有效手段
- 即使 PLAN 看起来很完整，冷启动验证仍能发现隐藏的命名冲突问题
- 应该在 PLAN 中为每个 task 添加"注意事项"小节，提醒潜在的陷阱

---

### 2026-08-14 17:44 · Tasks 1-3: Foundation

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建项目目录结构、pyproject.toml、wise-rules.yaml、核心数据模型、配置加载器、L1 资源限制器
- 提供的上下文文件：PLAN.md Tasks 1-3 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 9 个包目录和 __init__.py 文件
  - 创建 pyproject.toml（含 pytest、ruff、mypy 配置）
  - 创建 wise-rules.yaml（治理规则配置）
  - 创建 src/wise/models.py（11 个 dataclass/enum）
  - 创建 src/wise/config.py（WiseConfig + load_config()）
  - 创建 src/wise/governance/l1_resource.py（ResourceLimiter）
  - 创建 tests/test_models.py（8 个测试）、test_config.py（3 个测试）、test_governance_l1.py（4 个测试）
- Commit hash: `aa5cd4c` (branch: task-1-3-foundation)
- 关键代码片段：AgentState 的 `no_progress_count` property 实现了连续无进展检测逻辑

**人工干预**:
- 修改了什么：修复 pyproject.toml 中 `build-backend` 错误（`setuptools.backends._legacy:_Backend` → `setuptools.build_meta`）
- 为什么修改：CI 运行时报 `ModuleNotFoundError: No module named 'setuptools.backends'`
- 修改后的 commit hash: `04e185c`

**教训**:
- 学到了什么：setuptools 的 build-backend 正确值是 `setuptools.build_meta`，不是 `setuptools.backends._legacy:_Backend`
- 下次会怎么做：在创建 pyproject.toml 时立即验证 `pip install -e .` 是否成功

---

### 2026-08-14 17:49 · Tasks 4-5: LLM Abstraction Layer

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 LLMProvider ABC、MockProvider、QwenProvider、OpenAIProvider，支持 token 追踪
- 提供的上下文文件：PLAN.md Tasks 4-5 部分
- 特殊配置：使用 unittest.mock.patch 模拟 httpx.post

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/llm/base.py（LLMProvider ABC，含 last_token_usage 属性）
  - 创建 src/wise/llm/mock.py（MockProvider，支持 dict/str actions，可配置 tokens_per_call）
  - 创建 src/wise/llm/qwen.py（QwenProvider，支持阿里百炼 API，指数退避重试）
  - 创建 src/wise/llm/openai_provider.py（OpenAIProvider，支持 OpenAI API）
  - 创建 tests/test_llm_base.py（5 个测试）、test_llm_providers.py（3 个测试）
- Commit hash: `0c9a531` (branch: task-4-5-llm-layer)
- 关键代码片段：Provider 返回原始字符串而非 Action 对象，让 ActionParser 在 AgentLoop 中统一处理

**人工干预**:
- 修改了什么：无
- 为什么修改：Subagent 严格按照 PLAN 实现，无需修正

**教训**:
- 学到了什么：LLMProvider 返回原始字符串而非 Action 对象，支持 markdown fence 解析和错误回灌
- 下次会怎么做：继续这种"Provider 返回 raw → Parser 解析"的分离设计

---

### 2026-08-14 17:58 · Tasks 6-8: Tool Layer

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建文件操作、shell 执行、测试运行、meta 工具和 ToolRegistry
- 提供的上下文文件：PLAN.md Tasks 6-8 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/tools/file_ops.py（read_file, write_file, list_files）
  - 创建 src/wise/tools/shell.py（execute_shell，支持超时）
  - 创建 src/wise/tools/testing.py（run_tests，解析 pytest 输出）
  - 创建 src/wise/tools/meta.py（report_to_user, task_complete, ask_human）
  - 创建 src/wise/tools/registry.py（ToolRegistry 类，注册 8 个工具）
  - 创建 tests/test_tools_file.py（6 个测试）、test_tools_shell.py（4 个测试）、test_tools_registry.py（5 个测试）
- Commit hash: `3b0bb6e` (branch: task-6-8-tools)
- 关键代码片段：run_tests 使用正则解析 pytest 输出中的 "N passed" 和 "N failed"

**人工干预**:
- 修改了什么：修复 Windows 兼容性问题（sleep → ping, pytest → sys.executable -m pytest）
- 为什么修改：Windows 没有 sleep 命令，pytest 不在 PATH 中
- 修改后的 commit hash: `162bcae`

**教训**:
- 学到了什么：跨平台工具需要考虑命令可用性（sleep vs ping）和 PATH 差异
- 下次会怎么做：在 PLAN 中提前考虑 Windows 兼容性，使用 `sys.platform` 分支

---

### 2026-08-14 18:05 · Tasks 9-13: Governance Layers

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 L2 命令黑名单、L3 路径围栏、L4 HITL 审批状态机、GovernancePipeline
- 提供的上下文文件：PLAN.md Tasks 9-13 部分
- 特殊配置：使用 unittest.mock.patch 模拟 input()

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/governance/l2_blacklist.py（CommandBlacklist，正则匹配危险命令）
  - 创建 src/wise/governance/l3_path.py（PathFence，检查 blocked_patterns）
  - 创建 src/wise/governance/l4_hitl.py（HITLApprover，4 状态状态机）
  - 创建 src/wise/governance/pipeline.py（GovernancePipeline，串联 L1-L4）
  - 创建 tests/test_governance_l2.py（6 个测试）、test_governance_l3.py（9 个测试）、test_governance_l4.py（4 个测试）、test_governance_pipeline.py（5 个测试）
- Commit hash: `e3656ba` (branch: task-9-13-governance)
- 关键代码片段：L2 是纯函数，输入 Action + rules，输出 GovernanceResult；L4 使用状态机（PASS_THROUGH → PENDING → APPROVED/REJECTED）

**人工干预**:
- 修改了什么：修复 HITLApprover._ask_user() 中的 Unicode 字符（⚠️ → [WARNING]）
- 为什么修改：Windows GBK 编码无法输出 ⚠️ 字符，print 会报 UnicodeEncodeError
- 修改后的 commit hash: `4c65bc1`

**教训**:
- 学到了什么：Windows 控制台默认 GBK 编码，print 输出 Unicode 特殊字符会报错
- 下次会怎么做：所有 print 输出使用 ASCII 安全字符，或设置 PYTHONIOENCODING=utf-8

---

### 2026-08-14 18:11 · Tasks 14-15: Feedback & Memory

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 FeedbackCollector（test/lint/typecheck 反馈）和 MemoryManager（conventions 加载、滑动窗口、token 截断、session 日志）
- 提供的上下文文件：PLAN.md Tasks 14-15 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/feedback/collector.py（3 个方法：collect_test_feedback, collect_lint_feedback, collect_typecheck_feedback）
  - 创建 src/wise/memory/manager.py（MemoryManager 类，5 个方法）
  - 创建 tests/test_feedback.py（6 个测试）、test_memory.py（7 个测试）
- Commit hash: `9f83db8` (branch: task-14-15-feedback-memory)
- 关键代码片段：truncate_if_needed() 保留 system 消息，从头部删除非 system 消息直到 token 低于阈值

**人工干预**:
- 修改了什么：修复 ruff lint 错误（DTZ005 datetime.now() 缺少 tz 参数）
- 为什么修改：ruff 要求 datetime.now() 必须传入 tz 参数
- 修改后的 commit hash: `cd7846e`

**教训**:
- 学到了什么：token 估算用 `len(content) // 4` 是简单近似，足够用于截断决策
- 下次会怎么做：如果需要更精确的 token 计数，可以接入 tiktoken 库

---

### 2026-08-14 18:19 · Tasks 16-18: Agent Core

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 ActionParser（支持 markdown fence）、HaltDetector（task_complete 验证、资源限制、无进展检测）、AgentLoop（主循环）
- 提供的上下文文件：PLAN.md Tasks 16-18 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/agent/parser.py（ActionParser，支持 markdown fence 和纯 JSON）
  - 创建 src/wise/agent/halt.py（HaltDetector，纯函数 should_halt()）
  - 创建 src/wise/agent/loop.py（AgentLoop 类，主循环 + _finalize）
  - 创建 tests/test_agent_parser.py（5 个测试）、test_agent_halt.py（6 个测试）、test_agent_loop.py（5 个测试）
- Commit hash: `88a637b` (branch: task-16-18-agent-core)
- 关键代码片段：AgentLoop.run() 实现完整的 "上下文构建→LLM调用→解析→治理→执行→反馈→回灌→停机判断" 循环

**人工干预**:
- 修改了什么：test_feedback_loop_on_test_failure 中增加 `max_no_progress=10`
- 为什么修改：默认 max_no_progress=3 导致 feedback loop 测试中连续 3 次相同 progress signature 触发 no_progress 停机
- 修改后的 commit hash: `4a22740`

**教训**:
- 学到了什么：AgentLoop 是所有组件的集成点，progress tracking 需要考虑"同一文件多次修改"的场景
- 下次会怎么做：progress signature 应该包含更多内容（如文件内容的 hash），而不仅仅是文件路径列表

---

### 2026-08-14 18:24 · Tasks 19-20: CLI & Credentials

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 CLI 入口（wise run/config/web）和 CredentialManager（keyring + env fallback）
- 提供的上下文文件：PLAN.md Tasks 19-20 部分
- 特殊配置：使用 click.testing.CliRunner 测试 CLI 命令

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/__main__.py（CLI 入口，click group + 3 个子命令）
  - 创建 src/wise/credentials/manager.py（CredentialManager，keyring + env fallback）
  - 创建 tests/test_cli.py（4 个测试）
- Commit hash: `57bac7d` (branch: task-19-20-cli-credentials)
- 关键代码片段：CredentialManager.get_key() 先查 keyring，再查环境变量 WISE_API_KEY

**人工干预**:
- 修改了什么：无
- 为什么修改：Subagent 严格按照 PLAN 实现，无需修正

**教训**:
- 学到了什么：click.testing.CliRunner 可以模拟 CLI 输入输出，便于测试
- 下次会怎么做：继续这种 mock + CliRunner 的测试模式

---

### 2026-08-14 18:33 · Task 21: Web UI

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 Gradio Web UI（3 个 Tab：任务、审批、日志），支持 HITL callback
- 提供的上下文文件：PLAN.md Task 21 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/web/app.py（Gradio Blocks，3 个 Tab，HITL callback 机制）
  - 创建 tests/test_web.py（8 个测试）
- Commit hash: `f2532d5` (branch: task-21-web-ui)
- 关键代码片段：_hitl_callback 使用 threading.Event().wait() 阻塞等待 Web UI 审批决策

**人工干预**:
- 修改了什么：修复 get_status() 空字符串返回问题；修复 ruff lint 错误
- 为什么修改：当 result 为空字符串时，`_task_state.get("result", "无任务")` 返回 "" 而非 "无任务"
- 修改后的 commit hash: `85b4668`

**教训**:
- 学到了什么：Python dict.get() 的 default 值只在 key 不存在时生效，空字符串不是 "不存在"
- 下次会怎么做：对可能为空的值做显式检查

---

### 2026-08-14 18:40 · Task 22: Mechanism Demos

**触发的技能**: test-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 3 个机制演示（护栏拦截、反馈修正、HITL 拒绝）
- 提供的上下文文件：PLAN.md Task 22 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 tests/test_demos.py（3 个演示测试）
- Commit hash: `435b071` (branch: task-22-demos)
- 关键代码片段：Demo 1 展示 L2 拦截 rm -rf /；Demo 2 展示反馈闭环修正代码；Demo 3 展示 HITL 拒绝回灌

**人工干预**:
- 修改了什么：修复 HITLApprover._ask_user() 中的 Unicode 字符（⚠️ → [WARNING]）
- 为什么修改：Windows GBK 编码无法输出 ⚠️ 字符
- 修改后的 commit hash: `3d59930`

**教训**:
- 学到了什么：机制演示是展示深入维度价值的关键，必须可确定性复现
- 下次会怎么做：继续这种"测试即演示"的设计，便于 CI 自动验证

---

### 2026-08-14 18:46 · Task 23: Docker & CI/CD

**触发的技能**: 无（基础设施任务）

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 Dockerfile 和 .gitlab-ci.yml（unit-test + docker-build 两个 stage）
- 提供的上下文文件：PLAN.md Task 23 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 Dockerfile（Python 3.11-slim，pip install，暴露 7860 端口）
  - 创建 .gitlab-ci.yml（unit-test + docker-build 两个 stage，docker-build 依赖 unit-test）
- Commit hash: `ab40526` (branch: task-23-cicd)
- 关键代码片段：docker-build job 使用 `needs: [unit-test]` 确保测试通过后才构建镜像

**人工干预**:
- 修改了什么：无
- 为什么修改：Subagent 严格按照 PLAN 实现，无需修正

**教训**:
- 学到了什么：GitLab CI 的 `needs` 关键字可以创建 stage 间的依赖关系
- 下次会怎么做：继续这种 test → build 的 CI 流程

---

### 2026-08-14 18:55 · Task 24: Audit Tracking System

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 AuditTracker，记录治理事件并生成统计报告
- 提供的上下文文件：PLAN.md Task 24 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/governance/audit.py（AuditEvent dataclass + AuditTracker 类）
  - 创建 tests/test_governance_audit.py（8 个测试）
- Commit hash: `5fba044` (branch: task-24-audit)
- 关键代码片段：generate_report() 统计 total_checks/total_blocked/by_layer/most_blocked_commands

**人工干预**:
- 修改了什么：修复 ruff lint 错误（DTZ005 datetime.now() 缺少 tz 参数）
- 为什么修改：ruff 要求 datetime.now() 必须传入 tz 参数
- 修改后的 commit hash: `b07bb1f`

**教训**:
- 学到了什么：审计追踪是治理深入维度的核心功能，提供可观测性和事后分析能力
- 下次会怎么做：继续这种"记录→统计→格式化"的三层设计

---

### 2026-08-14 19:03 · Task 25: Shell Sandbox

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：创建 SandboxExecutor，限制环境变量、工作目录、路径检查
- 提供的上下文文件：PLAN.md Task 25 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 创建 src/wise/tools/sandbox.py（SandboxExecutor 类，_check_paths + _build_env + execute）
  - 创建 tests/test_tools_sandbox.py（9 个测试）
- Commit hash: `a4266b7` (branch: task-25-sandbox)
- 关键代码片段：_check_paths 使用 shlex.split 解析命令参数，检查绝对路径和 .. 是否逃逸项目根

**人工干预**:
- 修改了什么：简化 2 个测试的断言（只检查 exit_code != 0）；修复 ruff lint 错误
- 为什么修改：Windows 上 cat/ls 不存在，错误信息是 GBK 编码的中文，无法匹配英文字符串
- 修改后的 commit hash: `8658921`

**教训**:
- 学到了什么：跨平台沙箱测试需要考虑命令可用性和错误信息编码差异
- 下次会怎么做：在 Docker（Linux）环境中运行沙箱测试，或为 Windows 和 Linux 分别写测试

---

### 2026-08-14 19:08 · Task 26: Enhanced Demo 3 — Audit Trail

**触发的技能**: test-driven-development, subagent-driven-development

**Prompt / Context 配置**:
- 给 subagent 的关键指令：替换 demo 3 为审计追踪演示，更新 GovernancePipeline 接受 audit_tracker
- 提供的上下文文件：PLAN.md Task 26 部分
- 特殊配置：无

**Subagent 输出**:
- 完成的工作：
  - 更新 src/wise/governance/pipeline.py（添加 audit_tracker 参数，每层记录审计事件）
  - 更新 tests/test_demos.py（替换 demo 3 为审计追踪演示）
- Commit hash: `220a93d` (branch: task-26-enhanced-demo)
- 关键代码片段：GovernancePipeline.check() 每层检查后调用 `self.audit.record(action, result)`

**人工干预**:
- 修改了什么：调整 demo 3 断言（total_checks >= 7 而非 == 7）；mock input() 避免 EOFError；修复 ruff lint 错误
- 为什么修改：审计追踪记录每层事件（非仅最终结果），7 个动作产生 23 个事件
- 修改后的 commit hash: `3aef084`

**教训**:
- 学到了什么：审计追踪记录每层检查而非仅最终结果，提供更完整的可观测性
- 下次会怎么做：继续这种"每层记录"的设计，便于事后分析

---

### 2026-08-14 19:17 · 阶段 6 总结

**触发的技能**: subagent-driven-development, test-driven-development

**工作内容**:
- 完成 27 个 task 的代码实现
- 创建 13 个 feature 分支并 push 到 GitLab
- 123 个测试全部通过
- ruff 检查全部通过
- GitLab CI pipeline 全部通过

**关键决策**:
- 使用分支重组方案（为每个 task 组创建分支 → push → 创建 MR）
- 修复 pyproject.toml build-backend 错误
- 修复 Windows 兼容性问题（Unicode 编码、命令可用性）
- 修复 ruff lint 错误（DTZ005, BLE001, PLW1510）

**教训**:
- 学到了什么：
  - 分支重组比 cherry-pick 更可靠，避免冲突
  - CI 配置必须在所有分支中存在，否则 GitLab CI 无法运行
  - Windows 和 Linux 的差异需要在测试中考虑
  - ruff lint 错误必须在提交前修复，否则 CI 会失败
- 下次会怎么做：
  - 在创建分支时立即添加 .gitlab-ci.yml
  - 在提交前运行 `pytest` 和 `ruff check`
  - 为 Windows 和 Linux 分别写测试，或使用 Docker 环境

---

### 2026-08-15 14:30 · 阶段 9: 阿里云 ECS 部署迁移

**触发的技能**: brainstorming

**Prompt / Context 配置**:
- 用户需求：将 Web 应用从 ngrok/HuggingFace Spaces 迁移到阿里云 ECS
- 约束条件：课程项目演示用途，预算越低越好
- 特殊配置：无

**完成的工作**:
- 删除 7 项不再需要的文件：
  - `start-deployment.bat`、`start-deployment-silent.bat`（ngrok 部署脚本）
  - `setup-autostart.bat`、`disable-autostart.bat`（Windows 开机自启脚本）
  - `src.zip`（旧源码压缩包）
  - `hf-space/` 整个目录（HuggingFace Spaces 部署包）
  - `upload_to_hf.py`（HF 上传脚本）
- 创建 `deploy/` 目录，包含阿里云 ECS 部署三件套：
  - `deploy/setup-ecs.sh`：ECS 初始化脚本（安装 Docker、Nginx、防火墙配置）
  - `deploy/deploy.sh`：一键部署脚本（构建镜像、启动容器、配置 Nginx 反向代理）
  - `deploy/nginx.conf`：Nginx 反向代理配置（80 → 7860，支持 WebSocket）
- 更新 README.md 部署章节

**人工干预**:
- 修改了什么：无（待确认）
- 为什么修改：N/A

**教训**:
- 学到了什么：部署迁移时需要先梳理现有材料，避免遗漏可复用的资源
- 下次会怎么做：在删除文件前先确认哪些组件可以在新部署方案中复用

---

### 2026-08-15 16:30 · 阶段 9: 阿里云 ECS 部署完成

**触发的技能**: 无（手动操作）

**完成的工作**:
- 修复 Dockerfile UTF-16 编码问题（转为 UTF-8）
- 配置阿里云 Docker 镜像加速器（解决 Docker Hub 国内访问超时）
- 配置阿里云 pip 镜像加速（解决 pip 安装依赖慢）
- 修复 `src/wise/__main__.py:75` Gradio 绑定问题（添加 `server_name="0.0.0.0"`）
- 成功部署到阿里云 ECS（Ubuntu 22.04）
- 配置 Nginx 反向代理（80 → 7860）
- 配置阿里云安全组（开放 22、80 端口）
- 验证访问成功：http://118.178.184.77

**人工干预**:
- 修改了什么：`src/wise/__main__.py` 添加 `server_name="0.0.0.0"`
- 为什么修改：Gradio 默认绑定 127.0.0.1，Docker 容器内无法从外部访问

**教训**:
- 学到了什么：
  - 国内服务器需要配置镜像加速器（Docker Hub、pip）
  - Dockerfile 编码必须是 UTF-8（不能有 BOM）
  - Gradio 在 Docker 中必须绑定 0.0.0.0 而非 127.0.0.1
  - 阿里云安全组需要手动添加入方向规则
- 下次会怎么做：
  - 在 Dockerfile 中直接使用国内镜像源
  - 代码提交前检查文件编码
  - Web 应用默认绑定 0.0.0.0 以支持容器化部署

---

<!-- 以下为后续阶段日志，按时间顺序追加 -->
