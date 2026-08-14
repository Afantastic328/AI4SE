# CONVENTIONS.md — Wise 项目约定

> 本文件由 agent 在每次任务开始时自动加载。所有代码必须遵循以下约定。

---

## 代码风格

- **Python 版本**: 3.10+
- **类型提示**: 所有函数参数和返回值必须使用 type hints
- **行宽**: 100 字符
- **数据结构**: 使用 `dataclass` 定义数据模型
- **枚举**: 使用 `Enum` 定义有限状态
- **导入顺序**: 标准库 → 第三方库 → 本地模块，每组之间空一行
- **命名规范**:
  - 类名: `PascalCase`
  - 函数/变量: `snake_case`
  - 常量: `UPPER_SNAKE_CASE`
  - 私有成员: `_leading_underscore`

## 测试规范

- **测试框架**: pytest
- **运行命令**: `pytest -v`
- **测试位置**: `tests/` 目录，文件名 `test_*.py`
- **Mock LLM**: 所有核心机制测试必须使用 `MockProvider`，不依赖网络和真实 LLM
- **TDD 流程**: 红 → 绿 → 重构（先写失败测试 → 确认失败 → 实现 → 确认通过 → 重构）
- **覆盖率**: 核心机制（治理管道、反馈闭环、停机判断）必须 100% 覆盖

## 目录结构

```
wise/
├── src/wise/              # 源代码
│   ├── agent/             # Agent 主循环、解析器、停机检测
│   ├── governance/        # 治理管道（L1-L4）
│   ├── tools/             # 工具层（文件操作、shell、测试）
│   ├── feedback/          # 反馈收集器
│   ├── memory/            # 记忆管理
│   ├── llm/               # LLM 抽象层
│   ├── credentials/       # 凭据管理
│   └── web/               # Gradio Web UI
├── tests/                 # 测试代码
├── wise-rules.yaml        # 治理规则配置（用户可编辑）
├── CONVENTIONS.md         # 本文件
└── .wise/                 # 运行时数据（gitignore）
```

## 依赖说明

- **httpx**: HTTP 客户端（调用 LLM API）
- **pyyaml**: YAML 配置解析
- **keyring**: 凭据安全存储（OS 钥匙串）
- **gradio**: Web UI 框架
- **structlog**: 结构化日志
- **pytest**: 测试框架
- **ruff**: Lint 工具
- **mypy**: 类型检查

## 治理规则

- 治理规则定义在 `wise-rules.yaml`，用户可编辑
- 治理管道分 4 层：L1（资源限制）→ L2（命令黑名单）→ L3（路径围栏）→ L4（HITL 审批）
- L2 黑名单命中 danger → 直接拦截，不进入 L4
- 优先级链：`L2 block > L4 approve > L4 ask_human`

## 错误处理

- LLM 调用失败：指数退避重试（最多 3 次）
- 动作解析失败：回灌错误信息给 LLM，让其自我修正
- 工具执行失败：返回错误信息给 LLM，让其调整策略
- 治理拦截：记录审计日志，回灌拦截原因给 LLM

## 日志规范

- 使用 `structlog` 输出 JSON 格式日志
- API Key 在日志中必须脱敏（只保留前 4 位）
- 治理事件必须记录审计日志（层、规则、结果）

## Git 规范

- Commit message 格式: `feat/fix/refactor: <描述> [subagent: <名称>] [human: <改了什么>]`
- 每个 task 开一个 git worktree，完成后提 PR merge 到 main
- 禁止直接 push 到 main
- 禁止提交真实凭据（.env 已在 .gitignore）
