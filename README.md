# Wise - Coding Agent Harness

> AI4SE 课程期末项目：一个具有四层治理管道的编码代理框架

## 项目简介

Wise 是一个面向 Python 开发者的编码代理框架（Coding Agent Harness），旨在通过多层治理管道（Governance Pipeline）确保 AI 代理在执行编码任务时的安全性和可控性。

### 核心问题

随着大语言模型（LLM）在代码生成和自动化任务中的应用日益广泛，如何让 AI 代理在"自由发挥"和"安全可控"之间取得平衡成为一个关键问题。Wise 通过实现一个完整的 Harness 框架，为 AI 代理提供了四层治理机制，确保其行为可预测、可审计、可干预。

### 核心特性

#### 四层治理管道（Governance Pipeline）

Wise 的核心是一个四层治理管道，每一层都提供不同维度的安全保障：

- **L1 - 资源限制（Resource Limits）**
  - 最大迭代次数限制（默认 20 次）
  - 执行超时控制（默认 30 分钟）
  - Token 预算控制（默认 100,000 tokens）
  - 防止代理陷入无限循环或消耗过多资源

- **L2 - 命令黑名单（Command Blacklist）**
  - 基于正则表达式的危险命令检测
  - 拦截 `rm -rf`、`sudo`、`DROP TABLE` 等危险操作
  - 支持自定义规则配置

- **L3 - 路径围栏（Path Fence）**
  - 文件路径验证
  - 阻止访问 `/etc/passwd`、`.env`、`.git/`、`~/.ssh/` 等敏感路径
  - 确保代理只能在允许的目录范围内操作

- **L4 - 人机协作（Human-in-the-Loop, HITL）**
  - 对敏感操作要求人工审批
  - 通过 Web UI 实时显示待审批操作
  - 支持批准/拒绝决策
  - 审批状态机：PASS_THROUGH → PENDING → APPROVED/REJECTED

#### 审计追踪（Audit Tracking）

- 记录所有治理决策的完整历史
- 统计通过率、拦截率、各层拦截分布
- 支持生成审计报告
- 便于事后分析和问题追溯

#### 代理循环（Agent Loop）

- 完整的 LLM → 解析 → 治理 → 执行 → 反馈循环
- 支持 Mock LLM 用于演示和测试
- 自动检测任务完成状态
- 无进展检测（防止死循环）

## 技术架构

### 技术栈

- **语言**: Python 3.10+
- **Web UI**: Gradio 4.0+
- **CLI**: Click 8.0+
- **测试**: pytest
- **部署**: Docker + 阿里云 ECS
- **CI/CD**: GitLab CI
- **LLM**: 通义千问（Qwen）

### 项目结构

```
wise/
├── src/wise/                    # 源代码
│   ├── agent/                   # 代理循环核心
│   │   ├── loop.py              # AgentLoop 主循环
│   │   ├── parser.py            # ActionParser JSON 解析
│   │   └── halt.py              # HaltDetector 停机检测
│   ├── governance/              # 治理管道
│   │   ├── pipeline.py          # GovernancePipeline 四层管道
│   │   ├── l1_resource.py       # L1 资源限制
│   │   ├── l2_blacklist.py      # L2 命令黑名单
│   │   ├── l3_path.py           # L3 路径围栏
│   │   ├── l4_hitl.py           # L4 人机协作
│   │   └── audit.py             # 审计追踪
│   ├── tools/                   # 工具注册表
│   │   ├── registry.py          # ToolRegistry
│   │   ├── file_ops.py          # 文件操作工具
│   │   ├── shell.py             # Shell 执行工具
│   │   └── sandbox.py           # 沙箱执行工具
│   ├── feedback/                # 反馈收集
│   │   └── collector.py         # FeedbackCollector
│   ├── memory/                  # 记忆管理
│   │   └── manager.py           # MemoryManager
│   ├── llm/                     # LLM 提供者
│   │   ├── base.py              # LLMProvider 抽象基类
│   │   ├── mock.py              # MockProvider（演示用）
│   │   └── qwen.py              # 通义千问 Provider
│   ├── credentials/             # 凭据管理
│   │   └── manager.py           # CredentialManager
│   ├── web/                     # Web UI
│   │   └── app.py               # Gradio 应用
│   ├── models.py                # 数据模型
│   ├── config.py                # 配置管理
│   └── __main__.py              # CLI 入口
├── tests/                       # 测试套件（123 个测试）
├── deploy/                      # 阿里云 ECS 部署脚本
│   ├── setup-ecs.sh             # ECS 初始化脚本
│   ├── deploy.sh                # 一键部署脚本
│   └── nginx.conf               # Nginx 反向代理配置
├── wise-rules.yaml              # 治理规则配置
├── Dockerfile                   # Docker 配置
├── .gitlab-ci.yml               # GitLab CI 配置
├── requirements.txt             # Python 依赖
├── pyproject.toml               # 项目配置
├── SPEC.md                      # 设计规格说明书
├── PLAN.md                      # 实现计划
├── SPEC_PROCESS.md              # 设计过程记录
├── AGENT_LOG.md                 # 开发日志
├── REFLECTION.md                # 反思报告
└── README.md                    # 本文件
```

## 安装

### 环境要求

- Python 3.10 或更高版本
- pip（Python 包管理器）
- Git（版本控制）

### 安装步骤

#### 1. 克隆仓库

```bash
git clone https://git.nju.edu.cn/Afan/ai4harness.git
cd ai4harness
```

#### 2. 创建虚拟环境

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux/macOS
python -m venv .venv
source .venv/bin/activate
```

#### 3. 安装依赖

```bash
pip install -r requirements.txt
```

#### 4. 安装项目（开发模式）

```bash
pip install -e .
```

## 运行

### CLI 模式

#### 基本用法

```bash
# 运行代理执行任务
python -m wise run "创建一个 hello world 程序"

# 查看配置状态
python -m wise config status

# 设置 API Key
python -m wise config set-key

# 清除 API Key
python -m wise config clear-key
```

#### CLI 命令说明

- `wise run <task>`: 运行代理执行指定任务
- `wise config status`: 显示当前配置状态
- `wise config set-key`: 交互式设置 API Key（使用 keyring 安全存储）
- `wise config clear-key`: 清除已保存的 API Key

### Web UI 模式

#### 启动 Web UI

```bash
# 启动 Gradio Web UI
python -m wise web
```

#### 访问 Web UI

启动后，在浏览器中访问：
```
http://localhost:7860
```

#### Web UI 功能

- **Governance Pipeline Demo**: 测试治理管道对各种操作的拦截情况
- **Agent Loop Demo**: 观看代理循环的执行过程
- **HITL Demo**: 人机协作审批演示

### 在线演示

**在线演示地址**（阿里云 ECS 部署）：
```
http://118.178.184.77
```

**说明**：
- 部署在阿里云 ECS 云服务器（Ubuntu 22.04）上，稳定运行
- 通过 Nginx 反向代理提供 HTTP 访问（80 → 7860）
- 已配置 `WISE_API_KEY` 环境变量，可调用通义千问 LLM
- Docker 容器部署，支持自动重启

## 分发

### Docker 部署

#### 构建 Docker 镜像

```bash
docker build -t wise-agent .
```

#### 运行 Docker 容器

```bash
# 基本运行
docker run -p 7860:7860 wise-agent

# 带 API Key 运行
docker run -p 7860:7860 -e WISE_API_KEY="your-api-key" wise-agent

# 后台运行
docker run -d -p 7860:7860 -e WISE_API_KEY="your-api-key" wise-agent
```

#### 访问 Docker 部署的应用

```
http://localhost:7860
```

### 阿里云 ECS 部署

#### 前置条件

- 阿里云 ECS 实例（推荐 Ubuntu 22.04，2vCPU/2GB 以上）
- 安全组已开放 22（SSH）和 80（HTTP）端口
- 已获取 ECS 公网 IP

#### 步骤 1：初始化 ECS

```bash
# SSH 登录 ECS
ssh root@<ECS公网IP>

# 上传项目代码到服务器（在本地执行）
scp -r ./wise root@<ECS公网IP>:/opt/wise

# 运行初始化脚本
cd /opt/wise
chmod +x deploy/setup-ecs.sh
sudo ./deploy/setup-ecs.sh
```

#### 步骤 2：部署应用

```bash
# 设置 API Key（必须）
export WISE_API_KEY="your-api-key"

# 如果使用百炼工作空间的独立 API Key，还需设置 Base URL（可选）
export WISE_LLM_BASE_URL="https://ws-xxx.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"

# 可选：覆盖默认模型（默认 qwen-max）
# export WISE_LLM_MODEL="qwen-max"

# 运行部署脚本
chmod +x deploy/deploy.sh
sudo ./deploy/deploy.sh
```

#### 步骤 3：访问应用

在浏览器中访问：
```
http://<ECS公网IP>
```

#### 常用运维命令

```bash
# 查看容器日志
docker logs -f wise-agent

# 重启容器
docker restart wise-agent

# 停止容器
docker stop wise-agent

# 重新部署（更新代码后）
sudo ./deploy/deploy.sh
```

## API Key 配置

### 本地开发环境

#### 方法 1：使用环境变量（推荐）

```bash
# Windows (PowerShell)
$env:WISE_API_KEY = "your-api-key"

# Windows (CMD)
set WISE_API_KEY=your-api-key

# Linux/macOS
export WISE_API_KEY="your-api-key"
```

#### 方法 2：使用 keyring（更安全）

```bash
# 交互式设置（使用 keyring 安全存储）
python -m wise config set-key

# 查看状态
python -m wise config status

# 清除
python -m wise config clear-key
```

#### 方法 3：使用 .env 文件

在项目根目录创建 `.env` 文件（已添加到 .gitignore）：

```env
WISE_API_KEY=your-api-key
WISE_LLM_BASE_URL=https://ws-xxx.cn-beijing.maas.aliyuncs.com/compatible-mode/v1
```

程序启动时会自动加载 `.env` 文件中的环境变量。

### Docker 部署

```bash
# 标准 Key
docker run -p 7860:7860 -e WISE_API_KEY="your-api-key" wise-agent

# 百炼工作空间独立 Key
docker run -p 7860:7860 \
  -e WISE_API_KEY="sk-ws-xxx..." \
  -e WISE_LLM_BASE_URL="https://ws-xxx.cn-beijing.maas.aliyuncs.com/compatible-mode/v1" \
  wise-agent
```

### 环境变量一览

| 变量名 | 必填 | 默认值 | 说明 |
|--------|------|--------|------|
| `WISE_API_KEY` | 是 | 无 | 通义千问 API Key |
| `WISE_LLM_BASE_URL` | 否 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | LLM API 端点，使用百炼工作空间独立 Key 时必须设置 |
| `WISE_LLM_MODEL` | 否 | `qwen-max` | 使用的模型名称 |
| `WISE_LLM_PROVIDER` | 否 | `qwen` | LLM 提供者（`qwen` 或 `openai`） |

### 阿里云 ECS

部署脚本会自动从 `WISE_API_KEY` 环境变量读取 API Key：

```bash
export WISE_API_KEY="your-api-key"
sudo ./deploy/deploy.sh
```

### 获取通义千问 API Key

#### 方式 1：DashScope 控制台（标准 Key）

1. 访问 https://dashscope.console.aliyun.com/
2. 登录阿里云账号
3. 进入 "API-KEY 管理"
4. 点击 "创建新的 API-KEY"
5. 选择 "通义千问" 模型
6. 复制生成的 Key（以 `sk-` 开头）

使用标准 Key 时，无需设置 `WISE_LLM_BASE_URL`，默认调用 DashScope 公共端点。

#### 方式 2：百炼工作空间（独立 Key）

1. 访问 https://bailian.console.aliyun.com/
2. 进入你的工作空间
3. 点击 "API-KEY" 菜单
4. 创建 API Key
5. 下载 CSV 文件，其中包含：
   - `apiKey`：你的 API Key（以 `sk-ws-` 开头）
   - `openAiCompatible`：你的专属 Base URL

使用独立 Key 时，**必须同时设置** `WISE_LLM_BASE_URL`：

```bash
export WISE_API_KEY="sk-ws-xxx..."
export WISE_LLM_BASE_URL="https://ws-xxx.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
```

## 安全边界说明

### 治理管道安全机制

Wise 通过四层治理管道确保代理行为的安全性：

#### L1 - 资源限制

- **最大迭代次数**: 防止代理陷入无限循环（默认 20 次）
- **执行超时**: 防止长时间运行的任务（默认 30 分钟）
- **Token 预算**: 控制 LLM 调用成本（默认 100,000 tokens）

#### L2 - 命令黑名单

- **危险命令拦截**: 使用正则表达式检测危险命令
- **默认拦截规则**:
  - `rm -rf /` 及其变体
  - `sudo` 命令
  - `DROP TABLE` / `DROP DATABASE`
  - `chmod 777`
  - `pip uninstall`（需要确认）
- **自定义规则**: 可在 `wise-rules.yaml` 中添加自定义规则

#### L3 - 路径围栏

- **敏感路径拦截**: 阻止访问敏感文件和目录
- **默认拦截路径**:
  - `/etc/passwd` 等系统文件
  - `.env` 环境变量文件
  - `.git/` 版本控制目录
  - `~/.ssh/` SSH 密钥目录
- **自定义规则**: 可在 `wise-rules.yaml` 中添加自定义路径

#### L4 - 人机协作（HITL）

- **敏感操作审批**: 对匹配规则的敏感操作要求人工审批
- **审批流程**:
  1. 代理请求执行敏感操作
  2. 系统暂停执行，等待人工审批
  3. 用户通过 Web UI 或 CLI 批准/拒绝
  4. 代理根据决策继续执行
- **状态机**: PASS_THROUGH → PENDING → APPROVED/REJECTED

### 审计追踪

- **完整记录**: 所有治理决策都被记录
- **统计分析**: 提供通过率、拦截率等统计信息
- **事后分析**: 支持生成审计报告，便于问题追溯

### 凭据安全

- **keyring 存储**: 使用操作系统安全的 keyring 存储 API Key
- **环境变量**: 支持通过环境变量传递（适用于 Docker）
- **.env 文件**: 支持 .env 文件（已添加到 .gitignore）
- **不硬编码**: 代码中不包含任何硬编码的凭据

## CI/CD

CI 配置（`.gitlab-ci.yml`）包含两个 job：

- **unit-test** ✅：运行全部测试和代码检查（`pytest -v` + `ruff check src/ tests/`），在 NJU GitLab runner 上正常通过
- **docker-build** ⚠️：构建 Docker 镜像，因 NJU GitLab shared runner 不支持完整的 Docker-in-Docker 特权模式而失败。Docker 镜像已在本地验证构建成功。

## 已知限制

### 平台限制

- **Windows**: 完全支持
- **Linux**: 完全支持
- **macOS**: 完全支持

### 架构限制

- **Python 版本**: 需要 Python 3.10+（使用了新语法特性）
- **32 位系统**: 不支持（仅支持 64 位）

### 依赖限制

- **Gradio**: 需要 Gradio 4.0+（Web UI）
- **Click**: 需要 Click 8.0+（CLI）
- **网络**: 需要网络连接以调用 LLM API（除非使用 MockProvider）

### 功能限制

- **LLM 支持**: 目前仅支持通义千问（Qwen），可扩展支持其他 LLM
- **工具集**: 内置工具有限（文件操作、Shell 执行），可扩展
- **记忆管理**: 简单的上下文窗口管理，无长期记忆
- **并发**: 单任务执行，不支持多任务并发

### 部署限制

- **阿里云 ECS**: 需要阿里云账号和 ECS 实例（推荐 Ubuntu 22.04，2vCPU/2GB）
- **Docker**: 需要 Docker 环境（部署脚本会自动安装）
- **网络**: 需要公网 IP 和开放 80 端口的安全组规则

### 性能限制

- **响应时间**: 取决于 LLM API 的响应速度
- **并发用户**: 单用户设计，不支持多用户并发
- **资源消耗**: 长时间运行的任务可能消耗较多资源

## 第三方代码与许可证

### 主要依赖

| 库名 | 版本 | 许可证 | 用途 |
|------|------|--------|------|
| gradio | >=4.0.0 | Apache 2.0 | Web UI 框架 |
| click | >=8.0.0 | BSD-3-Clause | CLI 框架 |
| pyyaml | >=6.0 | MIT | YAML 配置解析 |
| keyring | >=24.0.0 | MIT | 凭据安全存储 |
| httpx | >=0.24.0 | BSD-3-Clause | HTTP 客户端 |
| pytest | >=7.0.0 | MIT | 测试框架 |
| ruff | >=0.1.0 | MIT | 代码检查 |

### 许可证

本项目使用 MIT 许可证。

```
MIT License

Copyright (c) 2026 Afantastic

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 开发

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_governance_pipeline.py

# 运行并显示详细输出
pytest -v

# 运行并生成覆盖率报告
pytest --cov=src/wise
```

### 代码检查

```bash
# 运行 ruff 检查
ruff check src/ tests/

# 自动修复
ruff check --fix src/ tests/
```

### 开发日志

查看开发日志：
```bash
cat AGENT_LOG.md
```

## 相关链接

- **代码仓库**: https://git.nju.edu.cn/Afan/ai4harness
- **GitHub 镜像**: https://github.com/Afantastic328/wise-agent
- **课程**: AI4SE (AI for Software Engineering)
- **通义千问**: https://dashscope.console.aliyun.com/

## 作者

- **Afantastic** - AI4SE 课程期末项目

## 致谢

- 感谢 AI4SE 课程提供的指导和支持
- 感谢 Superpowers 框架提供的方法论指导
- 感谢所有开源库的贡献者

---

## 部署历史

| 日期 | 部署方式 | 状态 |
|------|----------|------|
| 2026-08-14 | ngrok 本地部署 | 已废弃 |
| 2026-08-14 | HuggingFace Spaces | 已废弃 |
| 2026-08-15 | 阿里云 ECS | **当前使用** |

---

**最后更新**: 2026-08-15
