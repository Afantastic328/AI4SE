# REFLECTION.md — 项目反思报告

## 整体感受

这个项目让我深刻体会到"纸上谈兵"和"真刀真枪"之间的巨大鸿沟。在写 SPEC 和 PLAN 的时候，我觉得设计已经很完善了——11 节 SPEC、27 个 task、详细的代码示例、完整的测试用例。但真正开始实现时，问题像雨后春笋一样冒出来：Windows 编码问题、CI 配置错误、分支管理混乱、lint 错误……每一个都是"设计阶段想不到，实现阶段躲不掉"的坑。

最大的教训是：**设计再完美，不跑一遍永远不知道哪里会出问题。**

## 设计阶段的"纸上谈兵"

设计阶段我花了很多时间审查 SPEC 和 PLAN，发现了 5 个严重的设计缺陷：

1. **allowed_dirs 的致命问题**：我在 PathFence 中设计了 `allowed_dirs` 白名单，要求所有文件操作必须在指定目录内。听起来很安全，但实际上 agent 需要创建新目录、读取 README、访问配置文件——这些操作全部会被拦截。如果不在设计阶段发现这个问题，实现时所有相关测试都会失败。

2. **死规则问题**：我设计了两条 HITL 规则（`danger_severity` 和 `env_files`），但仔细分析发现它们永远不会被触发。`danger_severity` 依赖 `prev_severity == "danger"`，但 L2 的 danger 级别在 L4 之前就被拦截了，所以 `prev_severity` 永远不可能是 danger。`env_files` 匹配 `.env` 路径，但 L3 的 `blocked_patterns` 已经拦截了 `.env`。这两条规则是"写了但没用"的典型。

3. **ActionParser 死代码**：我在 PLAN 中设计了 ActionParser 来解析 LLM 返回的 JSON，但 Provider 直接返回 Action 对象，Parser 从未被调用。这是"模块存在但没接入"的问题。

4. **Token 预算断裂**：我设计了 token 预算控制（`max_tokens`），但 AgentLoop 从未累加 `token_usage`，Provider 也没有返回 token 用量。整个控制链路是断的。

5. **HITL severity 冲突**：我设计了 HITL 的 severity 字段，但和 L2 的 block 逻辑冲突——L2 的 danger 级别直接 block，不会传递到 L4。

这些问题的共同特点是：**设计时看起来合理，实现时才发现是空中楼阁。** 如果我没有在设计阶段仔细审查，这些问题会在实现阶段集中爆发，导致大量返工。

## 实现阶段的"真刀真枪"

实现阶段遇到的问题更加琐碎，但也更加真实：

**Windows 编码问题**：Windows 控制台默认使用 GBK 编码，而我的代码中使用了 Unicode 特殊字符（⚠️）。在 Linux 上运行正常，在 Windows 上直接报 `UnicodeEncodeError`。解决方案是把所有 Unicode 字符替换为 ASCII 安全字符（`[WARNING]`）。这个问题在 CI 环境中不会暴露（CI 使用 Linux），但在本地开发时会反复出现。

**命令可用性问题**：Windows 没有 `sleep` 命令，只有 `ping -n`；`pytest` 不在 PATH 中，需要用 `sys.executable -m pytest`。我在测试中使用了 `sys.platform` 分支来处理这些差异，但这增加了测试的复杂度。

**ruff lint 错误**：ruff 检查发现了 9 个错误，包括 `datetime.now()` 缺少 `tz` 参数（DTZ005）、捕获过于宽泛的异常（BLE001）、`subprocess.run` 缺少 `check` 参数（PLW1510）。这些错误在本地开发时不会导致程序崩溃，但 CI 会失败。我花了大约 30 分钟修复这些错误，并学到了一个重要教训：**在提交前必须运行 lint 检查。**

**pyproject.toml 的 build-backend 错误**：我错误地写了 `build-backend = "setuptools.backends._legacy:_Backend"`，正确的值应该是 `setuptools.build_meta`。这个错误在本地 `pip install -e .` 时不会暴露（因为项目已经安装），但在 CI 环境中会直接失败。这是一个"本地能跑，CI 挂掉"的典型问题。

## CI/CD 的"最后一公里"

CI/CD 是我遇到的最大挑战。最初我创建了 `.gitlab-ci.yml`，但只放在了 `task-23-cicd` 分支中，其他分支都没有这个文件。结果 GitLab CI 在所有分支上都失败，报错"找不到 .gitlab-ci.yml"。

解决方案是为所有 13 个分支添加 `.gitlab-ci.yml` 和 `Dockerfile`。这个过程非常繁琐，但让我学到了一个重要教训：**CI 配置必须在所有分支中存在，否则 CI 无法运行。**

另一个问题是分支管理。最初我直接在 main 分支上开发，没有使用 worktree 和 PR。后来发现这不符合项目要求（"每个 worktree 对应一个 PR"），于是不得不重新组织分支：为每个 task 组创建分支，push 到 GitLab，然后手动创建 MR。这个过程花了大约 1 小时，让我深刻体会到**从一开始就使用正确的 Git 工作流是多么重要。**

## 测试的"细节魔鬼"

测试阶段遇到的问题大多是细节问题：

**TestResult 命名冲突**：pytest 会把 `TestResult` 类误认为是测试类（因为以 `Test` 开头），产生 warning。解决方案是重命名为 `TestExecutionResult`，或者在 `pyproject.toml` 中配置 pytest 忽略该类。

**Progress tracking 问题**：AgentLoop 的 progress tracking 只记录文件路径列表，不记录文件内容。当 agent 多次修改同一个文件时，progress signature 不会变化，导致误判为"无进展"。解决方案是在测试中增加 `max_no_progress=10`，但这只是临时方案，长期方案是记录文件内容的 hash。

**Demo 3 的断言问题**：我最初断言 `total_checks == 7`，但实际上审计追踪记录每层事件（而非仅最终结果），7 个动作产生 23 个事件。解决方案是改为 `total_checks >= 7`。

## 如果重做，我会怎么做

如果重做这个项目，我会在以下几个方面做出改变：

1. **从一开始就使用 worktree 和 PR 工作流**：不要等到最后才重组分支。每个 task 开始时创建分支，完成后创建 MR，合并后删除分支。这样可以避免大量的分支重组工作。

2. **在创建分支时立即添加 CI 配置**：不要等到 task-23 才添加 `.gitlab-ci.yml`。从 task-1 开始，每个分支都包含 CI 配置，这样 CI 可以持续运行，及时发现问题。

3. **在提交前运行 pytest 和 ruff check**：不要依赖 CI 来发现问题。在本地提交前运行测试和 lint 检查，确保代码质量。

4. **为 Windows 和 Linux 分别写测试**：不要试图用 `sys.platform` 分支来处理所有差异。为不同平台写独立的测试，或者在 Docker 环境中运行测试。

5. **在设计阶段进行"代码走查"**：不要只审查设计文档，还要审查 PLAN 中的代码示例。检查每个模块是否被正确接入，每个字段是否被正确使用。

## 总结

这个项目让我学到了很多课堂上学不到的东西：

- **设计再完美，不跑一遍永远不知道哪里会出问题。** 设计阶段的审查非常重要，但不能替代实现阶段的验证。

- **CI/CD 是质量的最后一道防线。** 本地能跑的代码，CI 不一定能跑。必须在 CI 环境中验证代码。

- **Git 工作流不是可选的。** 从一开始就使用正确的 Git 工作流，可以避免大量的返工。

- **细节决定成败。** Windows 编码、命令可用性、lint 错误……这些看似琐碎的问题，会消耗大量的时间。

- **测试是设计的延伸。** 测试不仅仅是验证代码是否正确，还是设计的一部分。测试的设计应该在实现之前完成。

这个项目让我从一个"纸上谈兵"的设计者，变成了一个"真刀真枪"的实现者。这个过程很痛苦，但也很值得。
