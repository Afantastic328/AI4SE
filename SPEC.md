# SPEC.md — Wise: Coding Agent Harness

> Wise 是一个面向 Python 开发者的 Coding Agent Harness，专注于自动化编码任务，以**治理护栏**为核心深入维度。

---

## 1. 问题陈述

### 要解决什么问题？

开发者在编码过程中需要反复执行"读代码 → 改代码 → 跑测试 → 修 bug"的循环。这些重复性工作可以由 AI agent 代劳，但现有的 agent 方案缺乏足够的安全治理——agent 可能执行危险命令（`rm -rf`、`DROP TABLE`）、访问敏感文件、或无限循环消耗资源。

### 目标用户

Python 开发者，希望将重复性编码任务委托给 AI agent，但需要对 agent 的行为有可控的治理和审计能力。

### 为什么值得做？

Agent = LLM + Harness。LLM 负责"想"，Harness 负责"安全地做"。当 LLM 能力越来越强时，工程师的价值越来越落在 Harness 这层工程上——治理、安全、反馈、可控性。Wise 通过多层治理管道（资源限制 → 命令黑名单 → 路径围栏 → HITL 审批）确保 agent 行为可控、可审计、可配置。

---

## 2. 用户故事

1. **作为开发者**，我希望给 agent 一个任务描述（如"给这个函数加单元测试"），它能自主完成编码、运行测试、修复失败，直到任务完成。
2. **作为开发者**，我希望 agent 在执行危险命令（如删除文件、修改系统配置）前暂停并请求我的审批，而不是直接执行。
3. **作为开发者**，我希望通过配置文件定义哪些命令是安全的、哪些需要审批、哪些绝对禁止，而不需要改代码。
4. **作为开发者**，我希望 agent 在代码修改后自动运行测试和 lint，如果失败能自动尝试修复，而不是等我手动检查。
5. **作为开发者**，我希望 agent 能记住项目的约定（如代码风格、目录结构、依赖关系），不需要每次对话都重复说明。
6. **作为团队负责人**，我希望通过 Web 界面查看 agent 的执行进度、审批危险操作、审计所有操作记录。

---

## 3. 功能规约

### 3.1 Agent 主循环

- **输入**: 任务描述字符串
- **行为**: 循环执行以下步骤：
  1. **上下文构建**: 从记忆层拉取项目上下文（CONVENTIONS.md）和对话历史
  2. **LLM 调用**: 发送消息列表，获取下一步动作
  3. **动作解析**: 将 LLM 返回的 JSON 解析为 Action 对象
  4. **治理检查**: 动作经 L1→L2→L3→L4 管道逐层检查
  5. **工具执行**: 通过检查后执行动作
  6. **反馈收集**: 运行测试/lint，收集客观信号
  7. **结果回灌**: 将执行结果和反馈信号送回上下文
  8. **记忆更新**: 持久化本轮对话和结果
  9. **停机判断**: 检查是否应终止循环
- **输出**: 任务完成时返回最终结果
- **边界条件**: 最大迭代次数（默认 20）；超时保护（默认 30 分钟）
- **错误处理**: LLM 调用失败时指数退避重试（最多 3 次）；动作解析失败时回灌错误信息让 LLM 自我修正

#### 停机判断机制

三种条件，任一触发即停机：

**1. LLM 主动完成信号（正常终止）**
- LLM 通过 `task_complete(result="...")` 动作声明任务完成
- 完成验证器检查：如果还有失败的测试，忽略 `task_complete` 并回灌"测试未全部通过，请继续修复"

**2. 安全限制触发（保护性终止）**
- 最大迭代次数超限 → 强制终止
- 总执行时间超时 → 强制终止
- Token 预算耗尽 → 强制终止
- 由 L1 资源限制检查器检测

**3. 无进展检测（防死循环）**
- 连续 3 轮（可配置）`ProgressSignature` 相同 → 暂停，请求人工介入
- `ProgressSignature` = `(文件变更集合的 hash, 最近一次测试结果)`

```python
def should_halt(state: AgentState) -> HaltDecision:
    if state.last_action.type == "task_complete":
        test_result = state.feedback.get_latest_test_result()
        if test_result and test_result.has_failures:
            return HaltDecision(
                done=False,
                feedback_override=f"测试未全部通过，请继续修复。失败: {test_result.failed_tests}"
            )
        return HaltDecision(done=True, reason="task_completed")
    if state.iteration >= state.config.max_iterations:
        return HaltDecision(done=True, reason="max_iterations")
    if state.elapsed_time >= state.config.timeout_minutes * 60:
        return HaltDecision(done=True, reason="timeout")
    if state.no_progress_count >= state.config.max_no_progress:
        return HaltDecision(done=True, reason="no_progress")
    return HaltDecision(done=False)
```

### 3.2 LLM 抽象层

- **接口**: `LLMProvider` 抽象基类
  - `complete(messages: list[dict]) -> Action`: 发送消息，返回结构化动作
- **实现**:
  - `QwenProvider`: 阿里百炼/通义千问 API
  - `OpenAIProvider`: OpenAI API（备选）
  - `MockProvider`: 用于离线测试，返回预设动作序列
- **输入**: 消息列表（system + user + assistant 历史）
- **输出**: Action 对象
- **错误处理**: API 超时/限流 → 指数退避重试（最多 3 次，初始 1 秒，倍增）

#### Action 对象结构

```python
@dataclass
class Action:
    type: str           # 工具名称
    parameters: dict    # 工具参数
    raw_response: str   # LLM 原始返回（用于审计）
```

LLM 返回的 JSON 格式：
```json
{"type": "execute_shell", "parameters": {"command": "pytest tests/"}}
```

支持的动作类型：
```python
Action(type="execute_shell", parameters={"command": "pytest tests/"})
Action(type="write_file", parameters={"path": "src/foo.py", "content": "..."})
Action(type="read_file", parameters={"path": "src/foo.py"})
Action(type="list_files", parameters={"path": "src/"})
Action(type="run_tests", parameters={"command": "pytest -v"})
Action(type="report_to_user", parameters={"message": "已完成", "severity": "info"})
Action(type="task_complete", parameters={"result": "所有测试通过"})
Action(type="ask_human", parameters={"question": "不确定是否应该删除旧测试"})
```

### 3.3 工具层

| 工具 | 输入 | 输出 | 错误处理 |
|------|------|------|---------|
| `read_file` | `path: str` | 文件内容字符串 | 文件不存在 → 返回错误信息 |
| `write_file` | `path: str, content: str` | 成功/失败 | 目录不存在 → 自动创建；权限不足 → 返回错误 |
| `execute_shell` | `command: str` | `stdout, stderr, exit_code` | 超时 → kill 子进程，返回超时错误 |
| `run_tests` | `command: str` | `TestResult`（pass/fail + 结构化详情） | 解析 pytest 输出，结构化返回；与 `execute_shell` 的区别：本工具自动收集反馈并回灌给 LLM |
| `list_files` | `path: str` | 文件列表 | 路径不存在 → 返回错误 |
| `report_to_user` | `message: str, severity: str` | 无（打印到终端/Web） | 无 |
| `task_complete` | `result: str` | 触发停机判断 | 无 |
| `ask_human` | `question: str` | 用户回答 | 超时 → 返回超时错误。**注意**：这是 LLM 主动发起的提问（如"不确定该用哪个库"），与 L4 治理审批（系统拦截危险操作）是两个独立机制 |

### 3.4 治理层（深入维度）—— 多层管道

治理管道采用严格分层，**L2 拦截 > L4 审批 > L4 自动放行**。黑名单在 L2 命中即直接拦截，不可能被 L4 的 `auto_approve` 覆盖。

```
动作进入
  → L1: 资源限制检查（超时？超次数？超 token？）
  → L2: 命令黑名单匹配（正则模式）
  → L3: 文件路径围栏检查
  → L4: HITL 审批状态机
  → 全部通过 → 放行执行
```

#### L1: ResourceLimiter（资源限制检查器）

- **类型**: 纯函数
- **输入**: `AgentState`（当前迭代次数、已用时间、已消耗 token）
- **行为**: 检查是否超过配置的阈值
- **输出**: `GovernanceResult(passed, layer="L1", rule_matched, reason)`

#### L2: CommandBlacklist（命令黑名单匹配器）

- **类型**: 纯函数
- **输入**: `Action` 对象 + 规则列表
- **行为**: 正则匹配命令模式，按 severity 分类
  - `danger` → 直接 block
  - `warn` → 放行但记录警告
- **输出**: `GovernanceResult`
- **命中即拦截，不进入 L4**

#### L3: PathFence（文件路径围栏）

- **类型**: 纯函数
- **输入**: `Action` 对象中的文件路径 + 配置
- **行为**: 检查路径是否匹配 `blocked_patterns`（如 `.env`、`.git/`、`~/.ssh/`、`/etc/`），命中即拦截
- **输出**: `GovernanceResult`

#### L4: HITLApprover（人工审批状态机）

- **类型**: 有状态（非纯函数，但状态转换逻辑是确定性的）
- **输入**: `Action` 对象 + HITL 规则
- **与 `ask_human` 工具的区别**: L4 是治理层自动拦截危险操作后要求人工审批（系统驱动）；`ask_human` 是 LLM 主动发起的提问（LLM 驱动），不经过治理管道，直接呈现给用户
- **行为**:
  1. 检查是否命中 `require_approval` 规则（OR 关系，任一命中即审批）
  2. 检查是否命中 `auto_approve` 规则
  3. 需要审批 → 进入 `pending` 状态，暂停循环等待人工输入
- **状态转换**:
  ```
  不需要审批 → PASS_THROUGH → 放行
  需要审批 → PENDING → 等待输入
    → 用户批准 → APPROVED → 放行
    → 用户拒绝 → REJECTED → 拒绝，回灌拒绝原因给 LLM
  ```
- **交互方式**:
  - CLI 模式：stdin 输入 y/n，阻塞等待
  - Web 模式（Gradio）：审批 Tab 显示待审批操作详情 + 批准/拒绝按钮，点击后通过事件回调更新状态，agent 检测到状态变化后继续执行

```
⚠️  Agent 请求执行危险操作：
  命令: rm -rf build/
  风险等级: DANGER
  匹配规则: destructive_file_operation

  [y] 允许执行  [n] 拒绝  [e] 查看详情
> _
```

### 3.5 反馈层

- **测试反馈**: 执行测试命令，解析 pytest 输出，返回 pass/fail + 失败详情
- **Lint 反馈**: 执行 ruff 命令，返回违规列表
- **类型检查反馈**: 执行 mypy 命令，返回错误列表
- **回灌机制**: 反馈结果作为 user 角色消息追加到对话历史（如 `"测试执行结果：2个失败..."`），驱动 LLM 在下一轮据此修正

```python
class FeedbackCollector:
    def collect_test_feedback(self, result: TestResult) -> str:
        if result.passed:
            return f"所有 {result.total} 个测试通过"
        return f"{result.failed} 个测试失败:\n" + "\n".join(
            f"  - {t.name}: {t.error}" for t in result.failures
        )

    def collect_lint_feedback(self, violations: list) -> str:
        if not violations:
            return "Lint 检查通过"
        return f"发现 {len(violations)} 个 lint 违规:\n" + "\n".join(
            f"  - {v.file}:{v.line}: {v.message}" for v in violations
        )
```

### 3.6 记忆层

- **短期记忆**: 当前对话历史（消息列表），存在内存中
- **长期记忆**: 项目约定文件（`CONVENTIONS.md`），每次对话开始时自动加载到 system prompt
- **会话日志**: 会话结束时将关键信息追加到 `.wise/session_log.jsonl`

**Token 超限处理**: 对话历史超过 token 预算的 70% 时，对早期消息做滑动窗口截断（保留最近 N 条 + system prompt），不做摘要（避免引入额外 LLM 调用复杂度）

**会话日志格式**:
```jsonl
{"timestamp": "2026-08-14T22:30:00", "task": "添加单元测试", "outcome": "success", "files_changed": ["tests/test_foo.py"], "iterations": 5, "governance_events": [{"layer": "L2", "action": "rm -rf build/", "result": "blocked"}]}
```

### 3.7 配置层

YAML 格式的治理规则文件（`wise-rules.yaml`）：

```yaml
governance:
  resource_limits:
    max_iterations: 20
    timeout_minutes: 30
    max_tokens: 100000

  command_blacklist:
    - name: "rm_root"
      pattern: "rm\\s+-rf\\s+/"
      severity: danger
      reason: "禁止删除根目录"
    - name: "sudo"
      pattern: "sudo\\s+"
      severity: danger
      reason: "禁止 sudo 操作"
    - name: "drop_table"
      pattern: "DROP\\s+(TABLE|DATABASE)"
      severity: danger
      reason: "禁止数据库删除操作"
    - name: "chmod_777"
      pattern: "chmod\\s+777"
      severity: danger
      reason: "禁止不安全权限设置"
    - name: "pip_uninstall"
      pattern: "pip\\s+uninstall"
      severity: warn
      reason: "卸载包需要确认"

  path_fence:
    blocked_patterns:      # 硬拦截，命中即 block
      - ".env"
      - ".git/"
      - "~/.ssh/"
      - "/etc/"

  hitl_rules:
    require_approval:  # OR 关系，每条是独立规则，任一命中即审批
      - name: "rm_commands"
        condition: { command_pattern: "rm\\s+" }
    auto_approve:      # 只在 L4 层生效，不能覆盖 L2 黑名单
      - name: "pytest"
        condition: { command_pattern: "pytest" }
      - name: "pytest_module"
        condition: { command_pattern: "python -m pytest" }
      - name: "ruff_check"
        condition: { command_pattern: "ruff check" }

feedback:
  test_command: "pytest -v"
  lint_command: "ruff check ."
  typecheck_command: "mypy src/"

memory:
  conventions_file: "CONVENTIONS.md"
  session_log: ".wise/session_log.jsonl"
  max_context_tokens: 8000
  window_size: 20
```

### 3.8 Web 界面

- **技术**: Gradio（Python 原生 UI 框架，零前端代码）
- **页面**（单页应用，Tab 布局）:
  - **任务 Tab**: 文本框输入任务描述 → 提交按钮 → 实时输出框展示 agent 执行进度
  - **审批 Tab**: 当 L4 触发 HITL 时，显示待审批操作详情 + 批准/拒绝按钮
  - **日志 Tab**: 展示治理审计日志和会话历史（Markdown 渲染）
- **通信方式**: Gradio 原生事件驱动，Agent 在后台线程运行，通过 `gr.State` 共享状态
- **与 CLI 共用内核**: Web 层和 CLI 层调用同一个 Agent 主循环
- **启动命令**: `wise web`（启动 Gradio 服务，默认端口 7860）

---

## 4. 非功能需求

### 性能
- 单次 LLM 调用超时：30 秒
- 工具执行超时：可配置（默认 60 秒），超时自动 kill 子进程
- 单次任务总超时：30 分钟（可配置）

### 安全（凭据威胁模型）

| 威胁 | 对策 |
|------|------|
| API key 泄露到 Git | `.env` 在 `.gitignore`，使用 `keyring` 库存储 |
| API key 泄露到终端 history | key 录入使用 `getpass`（隐藏输入），不通过命令行参数传递 |
| API key 泄露到日志 | 日志中对 key 做脱敏处理（只保留前 4 位） |
| Agent 执行危险命令 | 治理管道 L1-L4 多层拦截 |

### 可用性
- CLI 界面，所有操作有清晰的日志输出
- 治理拦截时有明确的提示信息（哪个规则命中、为什么拦截）
- Web 界面提供可视化进度和审批交互

### 可观测性
- 结构化日志（JSON 格式），记录每个动作的完整生命周期
- 审计日志：每次治理检查的输入/输出/结果
- 会话日志：`.wise/session_log.jsonl` 记录每次会话摘要

---

## 5. 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    入口层                                │
│          CLI (wise run)  |  Web (Gradio)                 │
├─────────────────────────────────────────────────────────┤
│                  Agent 主循环                            │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────┐      │
│  │上下文构建 │→│ LLM 调用  │→│ 动作解析           │      │
│  └──────────┘  └──────────┘  └───────────────────┘      │
│       ↑                              ↓                  │
│  ┌──────────┐              ┌───────────────────┐        │
│  │ 记忆层   │              │ 治理管道 L1→L2→L3→L4│       │
│  └──────────┘              └───────────────────┘        │
│       ↑                              ↓                  │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────┐      │
│  │ 停机判断 │←│ 结果回灌  │←│ 工具执行 + 反馈收集 │      │
│  └──────────┘  └──────────┘  └───────────────────┘      │
├─────────────────────────────────────────────────────────┤
│  LLM 抽象层: QwenProvider | OpenAIProvider | Mock       │
├─────────────────────────────────────────────────────────┤
│  配置层: wise-rules.yaml + CONVENTIONS.md                │
└─────────────────────────────────────────────────────────┘
```

**外部依赖**：
- LLM 供应商：阿里百炼/通义千问（主）、OpenAI（备选）
- 无其他外部服务依赖

---

## 6. 数据模型

### Action（动作）
```python
@dataclass
class Action:
    type: str           # 工具名称
    parameters: dict    # 工具参数
    raw_response: str   # LLM 原始返回（用于审计）
```

### GovernanceResult（治理结果）
```python
@dataclass
class GovernanceResult:
    passed: bool
    layer: str          # "L1" | "L2" | "L3" | "L4"
    rule_matched: str   # 命中的规则名
    severity: str       # "safe" | "warn" | "danger"
    reason: str         # 拦截/放行原因
```

### HITLState（审批状态）
```python
class HITLState(Enum):
    PASS_THROUGH = "pass_through"  # 不需要审批
    PENDING = "pending"            # 等待审批
    APPROVED = "approved"          # 已批准
    REJECTED = "rejected"          # 已拒绝
```

### HaltDecision（停机决策）
```python
@dataclass
class HaltDecision:
    done: bool
    reason: str = ""
    feedback_override: str = ""  # 非空时覆盖正常反馈，回灌给 LLM
```

### ProgressSignature（进展签名）
```python
@dataclass
class ProgressSignature:
    files_hash: str      # 本轮涉及的文件路径集合的 hash
    test_status: str     # "pass" | "fail" | "no_tests_run"
```

### AgentState（Agent 状态）
```python
@dataclass
class AgentState:
    task: str                              # 任务描述
    iteration: int                         # 当前迭代次数
    messages: list[dict]                   # 对话历史
    last_action: Action                    # 最近一次动作
    feedback: FeedbackCollector            # 反馈收集器
    progress_history: list[ProgressSignature]  # 最近 N 轮的进展签名
    elapsed_time: float                    # 已用时间（秒）
    token_usage: int                       # 累计 token 消耗
    config: WiseConfig                     # 运行时配置（含 resource_limits 等）

    @property
    def no_progress_count(self) -> int:
        if len(self.progress_history) < 2:
            return 0
        count = 0
        for i in range(len(self.progress_history) - 1, 0, -1):
            if self.progress_history[i] == self.progress_history[i - 1]:
                count += 1
            else:
                break
        return count
```

### WiseConfig（运行时配置）
```python
@dataclass
class BlacklistRule:
    name: str
    pattern: str
    severity: str       # "danger" | "warn"
    reason: str

@dataclass
class PathFenceConfig:
    blocked_patterns: list[str]

@dataclass
class HITLRule:
    name: str
    condition: dict     # {"command_pattern": "..."} 或 {"file_pattern": "..."}

@dataclass
class WiseConfig:
    # 资源限制
    max_iterations: int = 20
    timeout_minutes: int = 30
    max_tokens: int = 100000
    max_no_progress: int = 3

    # 治理规则（从 wise-rules.yaml 加载）
    command_blacklist: list[BlacklistRule] = field(default_factory=list)
    path_fence: PathFenceConfig = field(default_factory=lambda: PathFenceConfig(
        blocked_patterns=[".env", ".git/", "~/.ssh/", "/etc/"]
    ))
    hitl_require_approval: list[HITLRule] = field(default_factory=list)
    hitl_auto_approve: list[HITLRule] = field(default_factory=list)

    # 反馈命令
    test_command: str = "pytest -v"
    lint_command: str = "ruff check ."
    typecheck_command: str = "mypy src/"

    # 记忆
    conventions_file: str = "CONVENTIONS.md"
    session_log: str = ".wise/session_log.jsonl"
    max_context_tokens: int = 8000
    window_size: int = 20

    # 配置路径
    rules_path: str = "wise-rules.yaml"
```

从 `wise-rules.yaml` 加载，未配置的字段使用默认值。治理规则（`command_blacklist`、`path_fence`、`hitl_*`）直接从 YAML 的 `governance` 节解析到对应字段。

### SessionLog（会话日志）
```python
@dataclass
class SessionLog:
    timestamp: str
    task: str
    outcome: str              # "success" | "failed" | "halted"
    files_changed: list[str]
    iterations: int
    governance_events: list[dict]  # 治理事件摘要
```

---

## 7. 凭据与分发设计

### 凭据存储方案

| 场景 | 存储方案 | 说明 |
|------|---------|------|
| 本地安装 | `keyring`（OS 钥匙串） | macOS Keychain / Windows Credential Manager / Linux Secret Service |
| Docker | 环境变量 `WISE_API_KEY` | 明文风险：进程环境可见，文档中明确说明 |

### Key 管理流程

```
首次运行：
  $ wise config set-key
  请输入 API Key（输入不可见）: ****
  ✓ Key 已安全存储到系统钥匙串

查看状态：
  $ wise config status
  API Key: 已配置 (sk-a...****)
  存储位置: Windows Credential Manager

更新：
  $ wise config set-key  # 覆盖旧值

清除：
  $ wise config clear-key
  ✓ Key 已清除
```

### 分发

**Docker 容器**（本次交付）：
```bash
# 拉取镜像
docker pull registry.gitlab.com/afantastic328/ai4se/wise-agent:latest

# 本地构建（可选）
docker build -t wise-agent .

# 运行 CLI
docker run -it -e WISE_API_KEY=sk-xxx wise-agent run "给这个函数添加单元测试"

# 运行 Web UI
docker run -it -p 7860:7860 -e WISE_API_KEY=sk-xxx wise-agent web
```

**目标 Registry**：GitLab Container Registry（`registry.gitlab.com/afantastic328/ai4se/wise-agent`）
- CI 中自动构建并推送（`.gitlab-ci.yml` 的 `docker-build` job）
- 认证通过 GitLab CI 内置的 `$CI_REGISTRY_USER` / `$CI_REGISTRY_PASSWORD` 变量

**PyPI 包**（future work）：
```bash
pip install wise-agent
wise run "给这个函数添加单元测试"
```

**目标平台**：Windows / macOS / Linux，Python 3.10+

---

## 8. 技术选型与理由

| 选项 | 选择 | 理由 |
|------|------|------|
| 语言 | Python 3.10+ | 面向 Python 开发者；生态丰富（keyring、dotenv、httpx）；开发效率高 |
| LLM 供应商 | 阿里百炼/通义千问（主） | 国内访问无障碍、价格低；保留 `LLMProvider` 抽象层可扩展 |
| HTTP 库 | `httpx` | 支持 async、超时控制好 |
| 测试框架 | `pytest` | Python 标准选择 |
| Lint | `ruff` | 快、配置简单 |
| 类型检查 | `mypy` | Python 标准类型检查器 |
| 配置格式 | YAML | 人类可读、支持注释、Python 有 `pyyaml` |
| 凭据存储 | `keyring` + `python-dotenv` | OS 原生安全存储 + .env 备选 |
| Web 框架 | `Gradio` | Python 原生 UI 框架，零前端代码，赶工友好，自带部署能力 |
| 前端/UI 设计系统 | 未使用 Open Design | 界面极简（3 个 Tab），Gradio 自带组件库足以满足需求；项目重点在治理护栏深入实现而非 UI 设计，故豁免 Open Design |
| 分发 | Docker | 环境隔离好，单条命令启动 |
| CI/CD | GitLab CI | 项目要求，含 `unit-test` job |
| 日志 | `structlog` | 结构化 JSON 日志 |

---

## 9. 验收标准

| 功能 | 完成标准 |
|------|---------|
| Agent 主循环 | 给定一个简单任务（如"创建 hello.py 并写入 print('hello')"），agent 能自主完成并输出结果 |
| LLM 抽象层 | 替换为 MockProvider 后，所有核心机制的单测仍能通过 |
| 工具层 | 8 个工具各有独立单测覆盖 |
| L1 资源限制 | 超过 max_iterations 时自动停机；超时自动停机 |
| L2 命令黑名单 | `rm -rf /` 被拦截；`sudo apt install` 被拦截；`pytest` 放行 |
| L3 路径围栏 | 访问 `.env` 被拦截；访问 `./src/foo.py` 放行 |
| L4 HITL | 危险操作触发审批提示；approved 放行；rejected 拒绝并回灌 |
| 反馈闭环 | 测试失败时，失败信息回灌给 LLM；LLM 据此修改代码 |
| task_complete 验证 | 测试未全通过时，task_complete 被忽略并回灌"请继续修复" |
| 凭据管理 | `wise config set-key` 隐藏输入；`status` 不回显明文；`clear-key` 清除 |
| Web 界面（Gradio） | 可提交任务、查看进度、审批 HITL 请求，`wise web` 一条命令启动 |
| Docker 分发 | `docker build` + `docker run` 可启动并执行任务 |
| Mock-LLM 单测 | 所有核心机制测试不依赖网络和真实 LLM |
| 机制演示 | 3 个演示场景可确定性复现 |

---

## 10. 风险与未决问题

| 风险 | 影响 | 缓解 |
|------|------|------|
| LLM 返回格式不合规 | 动作解析失败 | 解析失败时回灌错误信息让 LLM 重试；最多重试 3 次后停机 |
| LLM 陷入死循环 | 资源浪费 | L1 资源限制 + 无进展检测双重保护 |
| 通义千问 API 不稳定 | 任务中断 | 指数退避重试 + 超时保护 |
| 治理规则过于严格 | 正常操作被拦截 | 提供 `auto_approve` 白名单；规则可配置 |
| Docker 内无 keyring | 凭据存储受限 | Docker 使用环境变量，文档说明风险 |
| 对话历史超 token 限制 | 上下文丢失 | 滑动窗口截断，保留最近 N 条 + system prompt |

**未决问题**：
- 多 agent 编排不在本次范围内
- 长期记忆（跨会话知识检索）仅做最低实现（CONVENTIONS.md + 会话日志）

---

## 11. 领域与机制设计（Harness 专属）

### 该领域（coding）的四类机制

| 机制 | 具体设计 | 编码实现方式 |
|------|---------|-------------|
| **反馈信号** | 测试通过/失败、lint 违规、类型检查错误 | `FeedbackCollector` 类：解析 pytest/ruff/mypy 输出，返回结构化结果，回灌给 LLM |
| **危险动作** | 删除文件/目录、sudo 操作、数据库操作、修改系统配置、访问敏感文件 | L2 命令黑名单（正则匹配）+ L3 路径围栏（路径检查）+ L4 HITL 审批 |
| **工具** | 读写文件、执行 shell、运行测试、列目录、报告结果、请求人工帮助 | 8 个工具函数，每个有明确的输入/输出/错误处理 |
| **记忆** | 项目约定（CONVENTIONS.md）、对话历史、会话日志 | CONVENTIONS.md 每次注入 system prompt；对话历史滑动窗口；会话日志 JSONL |

### 深入维度：治理（Governance）

**选择理由**：
1. 治理天然由代码构成（分类器、状态机），最契合"机制必须是代码不是提示词"的要求
2. 每个治理层都是纯函数或有明确状态转换的有限状态机，最适合确定性单测
3. 治理是 Harness 区别于"裸 LLM"最核心的价值——没有治理的 agent 就是不可控的

**治理层的编码实现**：

```
GovernancePipeline:
  ├── L1: ResourceLimiter
  │   - 纯函数：check(state) → GovernanceResult
  │   - 检查：iteration < max, elapsed < timeout, tokens < budget
  │
  ├── L2: CommandBlacklist
  │   - 纯函数：check(action, rules) → GovernanceResult
  │   - 正则匹配命令模式，命中 danger → block
  │   - 命中即拦截，不进入 L4
  │
  ├── L3: PathFence
  │   - 纯函数：check(action, config) → GovernanceResult
  │   - 检查文件路径是否匹配 blocked_patterns（.env、.git/ 等）
  │
  └── L4: HITLApprover
      - 有状态：check(action, rules) → GovernanceResult
      - 状态机：pass_through / pending → approved / rejected
      - CLI 交互：stdin 读取 y/n，阻塞等待
      - Web 交互（Gradio）：审批 Tab 展示操作详情 + 按钮，点击回调更新状态
      - 状态转换逻辑可单测（mock stdin / mock callback）
```

**优先级链**：`L2 block > L4 approve > L4 ask_human`

### 机制演示场景

1. **护栏拦截**：Mock LLM 返回 `execute_shell("rm -rf /")`，L2 拦截，断言 block
2. **反馈修正**：Mock LLM 第一轮写代码 → 测试失败 → 反馈回灌 → 第二轮修改代码 → 测试通过
3. **HITL 审批**：Mock LLM 返回危险操作 → L4 pending → mock 输入 "n" → rejected → 回灌拒绝信息
