# Wise Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python Coding Agent Harness with a 4-layer governance pipeline (resource limits → command blacklist → path fence → HITL approval) as the core contribution.

**Architecture:** Layered architecture with a shared agent core. CLI and Gradio Web UI are thin entry layers over the same agent loop. The governance pipeline is the deep dimension — each layer is a pure function (except L4 HITL state machine), all testable with mock LLM.

**Tech Stack:** Python 3.10+, httpx (LLM calls), pytest (tests), ruff (lint), mypy (types), PyYAML (config), keyring (credentials), Gradio (Web UI), structlog (logging).

## Global Constraints

- Python 3.10+ required
- All core mechanisms must be testable with MockProvider (no network, no real LLM)
- TDD mandatory: write failing test → verify red → implement → verify green → refactor
- No API keys in source code, git history, or logs
- `wise-rules.yaml` is the single source of truth for governance rules
- Every task ends with `pytest` passing and a commit

## File Structure

```
wise/
├── src/wise/
│   ├── __init__.py
│   ├── __main__.py              # CLI entry (python -m wise)
│   ├── models.py                # Core dataclasses
│   ├── config.py                # YAML config loader
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── base.py              # LLMProvider ABC
│   │   ├── qwen.py              # QwenProvider
│   │   ├── openai_provider.py   # OpenAIProvider
│   │   └── mock.py              # MockProvider
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── registry.py          # ToolRegistry
│   │   ├── file_ops.py          # read_file, write_file, list_files
│   │   ├── shell.py             # execute_shell
│   │   ├── testing.py           # run_tests
│   │   └── meta.py              # report_to_user, task_complete, ask_human
│   ├── governance/
│   │   ├── __init__.py
│   │   ├── pipeline.py          # GovernancePipeline
│   │   ├── l1_resource.py       # ResourceLimiter
│   │   ├── l2_blacklist.py      # CommandBlacklist
│   │   ├── l3_path.py           # PathFence
│   │   └── l4_hitl.py           # HITLApprover
│   ├── feedback/
│   │   ├── __init__.py
│   │   └── collector.py         # FeedbackCollector
│   ├── memory/
│   │   ├── __init__.py
│   │   └── manager.py           # MemoryManager
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── loop.py              # AgentLoop
│   │   ├── parser.py            # ActionParser
│   │   └── halt.py              # HaltDetector
│   ├── credentials/
│   │   ├── __init__.py
│   │   └── manager.py           # CredentialManager
│   └── web/
│       ├── __init__.py
│       └── app.py               # Gradio UI
├── tests/
│   ├── conftest.py
│   ├── test_models.py
│   ├── test_config.py
│   ├── test_llm_*.py
│   ├── test_tools_*.py
│   ├── test_governance_*.py
│   ├── test_feedback.py
│   ├── test_memory.py
│   ├── test_agent_*.py
│   ├── test_credentials.py
│   └── test_demos.py            # Mechanism demos
├── wise-rules.yaml              # Default governance rules
├── CONVENTIONS.md               # Project conventions
├── requirements.txt
├── pyproject.toml
├── Dockerfile
├── .github/workflows/ci.yml
└── .wise/                       # Runtime data (gitignored)
    └── session_log.jsonl
```

---

## Task 1: Project Scaffolding

**Files:**
- Create: `src/wise/__init__.py`, `src/wise/llm/__init__.py`, `src/wise/tools/__init__.py`, `src/wise/governance/__init__.py`, `src/wise/feedback/__init__.py`, `src/wise/memory/__init__.py`, `src/wise/agent/__init__.py`, `src/wise/credentials/__init__.py`, `src/wise/web/__init__.py`
- Create: `pyproject.toml`, `requirements.txt`, `CONVENTIONS.md`, `wise-rules.yaml`
- Create: `tests/conftest.py`
- Modify: `.gitignore` (add `.wise/`)

**Interfaces:**
- Produces: package structure, dependencies, default config

- [ ] **Step 1: Create directory structure**

```powershell
New-Item -ItemType Directory -Force -Path src/wise/llm, src/wise/tools, src/wise/governance, src/wise/feedback, src/wise/memory, src/wise/agent, src/wise/credentials, src/wise/web, tests, .wise
New-Item -ItemType File -Force -Path src/wise/__init__.py, src/wise/llm/__init__.py, src/wise/tools/__init__.py, src/wise/governance/__init__.py, src/wise/feedback/__init__.py, src/wise/memory/__init__.py, src/wise/agent/__init__.py, src/wise/credentials/__init__.py, src/wise/web/__init__.py
```

- [ ] **Step 2: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.backends._legacy:_Backend"

[project]
name = "wise-agent"
version = "0.1.0"
description = "Coding Agent Harness with governance pipeline"
requires-python = ">=3.10"
dependencies = [
    "httpx>=0.27.0",
    "pyyaml>=6.0",
    "keyring>=25.0",
    "python-dotenv>=1.0",
    "gradio>=4.0",
    "structlog>=24.0",
    "click>=8.0",
]

[project.scripts]
wise = "wise.__main__:cli"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]

[tool.ruff]
line-length = 100
target-version = "py310"

[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
```

- [ ] **Step 3: Create requirements.txt**

```
httpx>=0.27.0
pyyaml>=6.0
keyring>=25.0
python-dotenv>=1.0
gradio>=4.0
structlog>=24.0
click>=8.0
pytest>=8.0
ruff>=0.4.0
mypy>=1.10.0
```

- [ ] **Step 4: Create wise-rules.yaml (default config)**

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
    require_approval:
      - name: "rm_commands"
        condition: { command_pattern: "rm\\s+" }
    auto_approve:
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

- [ ] **Step 5: Create CONVENTIONS.md**

```markdown
# Project Conventions

## Code Style
- Python 3.10+, use type hints everywhere
- Line length: 100 characters
- Use dataclasses for data structures
- Use Enum for finite states

## Testing
- pytest for all tests
- Run: `pytest -v`
- All core mechanism tests must work with MockProvider (no network)

## Directory Structure
- src/wise/: source code
- tests/: test files
- wise-rules.yaml: governance rules (editable by user)
- CONVENTIONS.md: this file

## Dependencies
- httpx for HTTP calls
- pyyaml for config
- keyring for credential storage
- gradio for web UI
```

- [ ] **Step 6: Create tests/conftest.py**

```python
import pytest
```

- [ ] **Step 7: Add .wise/ to .gitignore**

Append `.wise/` to `.gitignore`.

- [ ] **Step 8: Install dependencies and verify**

```bash
pip install -r requirements.txt
pytest --version
ruff --version
```

Expected: Both commands print version numbers.

- [ ] **Step 9: Commit**

```bash
git add -A
git commit -m "chore: project scaffolding with package structure and default config"
```

---

## Task 2: Core Data Models

**Files:**
- Create: `src/wise/models.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Produces: `Action`, `GovernanceResult`, `HITLState`, `HaltDecision`, `ProgressSignature`, `AgentState`, `SessionLog`, `BlacklistRule`, `PathFenceConfig`, `HITLRule`, `WiseConfig`, `TestResult`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_models.py
from wise.models import (
    Action, GovernanceResult, HITLState, HaltDecision,
    ProgressSignature, BlacklistRule, PathFenceConfig, HITLRule, TestResult
)


def test_action_creation():
    a = Action(type="read_file", parameters={"path": "foo.py"}, raw_response='{"type":"read_file"}')
    assert a.type == "read_file"
    assert a.parameters["path"] == "foo.py"


def test_governance_result_blocked():
    r = GovernanceResult(passed=False, layer="L2", rule_matched="rm_rf", severity="danger", reason="blocked")
    assert not r.passed
    assert r.layer == "L2"


def test_hitl_state_enum():
    assert HITLState.PASS_THROUGH.value == "pass_through"
    assert HITLState.PENDING.value == "pending"
    assert HITLState.APPROVED.value == "approved"
    assert HITLState.REJECTED.value == "rejected"


def test_halt_decision_with_feedback():
    h = HaltDecision(done=False, feedback_override="测试未通过")
    assert not h.done
    assert h.feedback_override == "测试未通过"


def test_progress_signature_equality():
    p1 = ProgressSignature(files_hash="abc", test_status="pass")
    p2 = ProgressSignature(files_hash="abc", test_status="pass")
    assert p1 == p2


def test_blacklist_rule():
    r = BlacklistRule(name="rm_root", pattern=r"rm\s+-rf\s+/", severity="danger", reason="禁止删除根目录")
    assert r.severity == "danger"


def test_hitl_rule():
    r = HITLRule(name="rm_commands", condition={"command_pattern": r"rm\s+"})
    assert r.condition["command_pattern"] == r"rm\s+"


def test_test_result():
    t = TestResult(passed=False, total=5, failed=2, failures=[{"name": "test_a", "error": "assertion"}])
    assert t.has_failures
    assert t.failed_tests == ["test_a"]
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_models.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'wise.models'`

- [ ] **Step 3: Implement models**

```python
# src/wise/models.py
from dataclasses import dataclass, field
from enum import Enum


@dataclass
class Action:
    type: str
    parameters: dict
    raw_response: str = ""


@dataclass
class GovernanceResult:
    passed: bool
    layer: str
    rule_matched: str
    severity: str
    reason: str


class HITLState(Enum):
    PASS_THROUGH = "pass_through"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class HaltDecision:
    done: bool
    reason: str = ""
    feedback_override: str = ""


@dataclass
class ProgressSignature:
    files_hash: str
    test_status: str


@dataclass
class BlacklistRule:
    name: str
    pattern: str
    severity: str
    reason: str


@dataclass
class PathFenceConfig:
    blocked_patterns: list[str] = field(default_factory=lambda: [".env", ".git/", "~/.ssh/", "/etc/"])


@dataclass
class HITLRule:
    name: str
    condition: dict = field(default_factory=dict)


@dataclass
class TestResult:
    passed: bool
    total: int = 0
    failed: int = 0
    failures: list[dict] = field(default_factory=list)

    @property
    def has_failures(self) -> bool:
        return self.failed > 0

    @property
    def failed_tests(self) -> list[str]:
        return [f["name"] for f in self.failures]


@dataclass
class AgentState:
    task: str
    iteration: int = 0
    messages: list[dict] = field(default_factory=list)
    last_action: Action | None = None
    progress_history: list[ProgressSignature] = field(default_factory=list)
    elapsed_time: float = 0.0
    token_usage: int = 0
    latest_test_result: TestResult | None = None
    files_changed: list[str] = field(default_factory=list)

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


@dataclass
class SessionLog:
    timestamp: str
    task: str
    outcome: str
    files_changed: list[str] = field(default_factory=list)
    iterations: int = 0
    governance_events: list[dict] = field(default_factory=list)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_models.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/models.py tests/test_models.py
git commit -m "feat: core data models (Action, GovernanceResult, AgentState, etc.)"
```

---

## Task 3: Configuration Loader

**Files:**
- Create: `src/wise/config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Consumes: `BlacklistRule`, `PathFenceConfig`, `HITLRule` from `models.py`
- Produces: `WiseConfig`, `load_config(path) -> WiseConfig`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_config.py
from wise.config import WiseConfig, load_config
from wise.models import BlacklistRule


def test_default_config():
    c = WiseConfig()
    assert c.max_iterations == 20
    assert c.timeout_minutes == 30
    assert c.max_tokens == 100000
    assert c.max_no_progress == 3


def test_load_config_from_yaml(tmp_path):
    yaml_content = """
governance:
  resource_limits:
    max_iterations: 10
    timeout_minutes: 15
    max_tokens: 50000
  command_blacklist:
    - pattern: "rm\\\\s+-rf"
      severity: danger
      reason: "no rm -rf"
  path_fence:
    blocked_patterns: [".env"]
  hitl_rules:
    require_approval:
      - name: "rm_commands"
        condition: { command_pattern: "rm\\s+" }
    auto_approve:
      - name: "pytest"
        condition: { command_pattern: "pytest" }
feedback:
  test_command: "pytest"
memory:
  conventions_file: "CONV.md"
"""
    config_file = tmp_path / "rules.yaml"
    config_file.write_text(yaml_content)
    c = load_config(str(config_file))
    assert c.max_iterations == 10
    assert c.timeout_minutes == 15
    assert len(c.command_blacklist) == 1
    assert c.command_blacklist[0].pattern == r"rm\s+-rf"
    assert c.command_blacklist[0].severity == "danger"
    assert len(c.hitl_require_approval) == 1
    assert len(c.hitl_auto_approve) == 1
    assert c.test_command == "pytest"
    assert c.conventions_file == "CONV.md"


def test_load_config_missing_file():
    c = load_config("nonexistent.yaml")
    assert c.max_iterations == 20  # falls back to defaults
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_config.py -v
```

Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement config loader**

```python
# src/wise/config.py
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from wise.models import BlacklistRule, PathFenceConfig, HITLRule


@dataclass
class WiseConfig:
    max_iterations: int = 20
    timeout_minutes: int = 30
    max_tokens: int = 100000
    max_no_progress: int = 3
    command_blacklist: list[BlacklistRule] = field(default_factory=list)
    path_fence: PathFenceConfig = field(default_factory=PathFenceConfig)
    hitl_require_approval: list[HITLRule] = field(default_factory=list)
    hitl_auto_approve: list[HITLRule] = field(default_factory=list)
    test_command: str = "pytest -v"
    lint_command: str = "ruff check ."
    typecheck_command: str = "mypy src/"
    conventions_file: str = "CONVENTIONS.md"
    session_log: str = ".wise/session_log.jsonl"
    max_context_tokens: int = 8000
    window_size: int = 20
    rules_path: str = "wise-rules.yaml"


def load_config(path: str) -> WiseConfig:
    p = Path(path)
    if not p.exists():
        return WiseConfig()
    with open(p) as f:
        data = yaml.safe_load(f) or {}

    config = WiseConfig(rules_path=path)
    gov = data.get("governance", {})
    rl = gov.get("resource_limits", {})
    config.max_iterations = rl.get("max_iterations", config.max_iterations)
    config.timeout_minutes = rl.get("timeout_minutes", config.timeout_minutes)
    config.max_tokens = rl.get("max_tokens", config.max_tokens)

    config.command_blacklist = [
        BlacklistRule(
            name=r.get("name", f"rule_{i}"),
            pattern=r["pattern"],
            severity=r["severity"],
            reason=r.get("reason", ""),
        )
        for i, r in enumerate(gov.get("command_blacklist", []))
    ]

    pf = gov.get("path_fence", {})
    config.path_fence = PathFenceConfig(
        blocked_patterns=pf.get("blocked_patterns", config.path_fence.blocked_patterns),
    )

    hitl = gov.get("hitl_rules", {})
    config.hitl_require_approval = [
        HITLRule(name=r["name"], condition=r.get("condition", {}))
        for r in hitl.get("require_approval", [])
    ]
    config.hitl_auto_approve = [
        HITLRule(name=r["name"], condition=r.get("condition", {}))
        for r in hitl.get("auto_approve", [])
    ]

    fb = data.get("feedback", {})
    config.test_command = fb.get("test_command", config.test_command)
    config.lint_command = fb.get("lint_command", config.lint_command)
    config.typecheck_command = fb.get("typecheck_command", config.typecheck_command)

    mem = data.get("memory", {})
    config.conventions_file = mem.get("conventions_file", config.conventions_file)
    config.session_log = mem.get("session_log", config.session_log)
    config.max_context_tokens = mem.get("max_context_tokens", config.max_context_tokens)
    config.window_size = mem.get("window_size", config.window_size)

    return config
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_config.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/config.py tests/test_config.py
git commit -m "feat: YAML config loader with WiseConfig"
```

---

## Task 4: LLM Abstraction Layer

**Files:**
- Create: `src/wise/llm/base.py`, `src/wise/llm/mock.py`
- Test: `tests/test_llm_base.py`

**Interfaces:**
- Consumes: `Action` from `models.py`
- Produces: `LLMProvider` (ABC), `MockProvider`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_llm_base.py
import json
import pytest
from wise.llm.base import LLMProvider
from wise.llm.mock import MockProvider


def test_mock_provider_returns_raw_string():
    actions = [
        {"type": "write_file", "parameters": {"path": "a.py", "content": "x=1"}},
        {"type": "task_complete", "parameters": {"result": "done"}},
    ]
    provider = MockProvider(actions)
    raw1 = provider.complete([{"role": "user", "content": "hi"}])
    assert isinstance(raw1, str)
    data1 = json.loads(raw1)
    assert data1["type"] == "write_file"

    raw2 = provider.complete([{"role": "user", "content": "hi"}])
    data2 = json.loads(raw2)
    assert data2["type"] == "task_complete"


def test_mock_provider_loops_when_exhausted():
    actions = [{"type": "task_complete", "parameters": {"result": "done"}}]
    provider = MockProvider(actions)
    provider.complete([])
    raw = provider.complete([])  # should loop back to first action
    data = json.loads(raw)
    assert data["type"] == "task_complete"


def test_llm_provider_is_abstract():
    with pytest.raises(TypeError):
        LLMProvider()  # type: ignore


def test_mock_provider_reports_token_usage():
    actions = [{"type": "task_complete", "parameters": {"result": "done"}}]
    provider = MockProvider(actions, tokens_per_call=500)
    provider.complete([])
    assert provider.last_token_usage == 500


def test_mock_provider_default_tokens():
    actions = [{"type": "task_complete", "parameters": {"result": "done"}}]
    provider = MockProvider(actions)
    provider.complete([])
    assert provider.last_token_usage == 100
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_llm_base.py -v
```

Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement LLMProvider and MockProvider**

```python
# src/wise/llm/base.py
from abc import ABC, abstractmethod


class LLMProvider(ABC):
    last_token_usage: int = 0

    @abstractmethod
    def complete(self, messages: list[dict]) -> str:
        """Returns raw text response from LLM (JSON string).
        Sets self.last_token_usage to the token count of this call."""
        ...
```

```python
# src/wise/llm/mock.py
import json
from wise.llm.base import LLMProvider


class MockProvider(LLMProvider):
    def __init__(self, actions: list[dict | str], tokens_per_call: int = 100):
        self._actions = actions
        self._index = 0
        self._tokens_per_call = tokens_per_call

    def complete(self, messages: list[dict]) -> str:
        self.last_token_usage = self._tokens_per_call
        if not self._actions:
            return json.dumps({"type": "task_complete", "parameters": {"result": "no actions"}})
        action = self._actions[self._index % len(self._actions)]
        self._index += 1
        if isinstance(action, str):
            return action
        return json.dumps(action)
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_llm_base.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/llm/ tests/test_llm_base.py
git commit -m "feat: LLMProvider ABC and MockProvider"
```

---

## Task 5: QwenProvider and OpenAIProvider

**Files:**
- Create: `src/wise/llm/qwen.py`, `src/wise/llm/openai_provider.py`
- Test: `tests/test_llm_providers.py`

**Interfaces:**
- Consumes: `LLMProvider`
- Produces: `QwenProvider`, `OpenAIProvider`

- [ ] **Step 1: Write failing tests (using httpx mock)**

```python
# tests/test_llm_providers.py
import json
import pytest
from unittest.mock import patch, MagicMock
from wise.llm.qwen import QwenProvider
from wise.llm.openai_provider import OpenAIProvider


def _mock_response(content: str):
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "choices": [{"message": {"content": content}}]
    }
    return resp


def test_qwen_provider_returns_raw_string():
    provider = QwenProvider(api_key="test-key", model="qwen-max")
    action_json = json.dumps({"type": "read_file", "parameters": {"path": "foo.py"}})
    with patch("wise.llm.qwen.httpx.post", return_value=_mock_response(action_json)):
        raw = provider.complete([{"role": "user", "content": "read foo"}])
    assert isinstance(raw, str)
    data = json.loads(raw)
    assert data["type"] == "read_file"
    assert data["parameters"]["path"] == "foo.py"


def test_openai_provider_returns_raw_string():
    provider = OpenAIProvider(api_key="test-key", model="gpt-4o")
    action_json = json.dumps({"type": "execute_shell", "parameters": {"command": "ls"}})
    with patch("wise.llm.openai_provider.httpx.post", return_value=_mock_response(action_json)):
        raw = provider.complete([{"role": "user", "content": "list files"}])
    assert isinstance(raw, str)
    data = json.loads(raw)
    assert data["type"] == "execute_shell"
    assert data["parameters"]["command"] == "ls"


def test_qwen_provider_retries_on_failure():
    provider = QwenProvider(api_key="test-key", model="qwen-max", max_retries=2)
    fail_resp = MagicMock()
    fail_resp.status_code = 500
    fail_resp.raise_for_status.side_effect = Exception("server error")
    action_json = json.dumps({"type": "task_complete", "parameters": {"result": "ok"}})
    with patch("wise.llm.qwen.httpx.post", side_effect=[fail_resp, _mock_response(action_json)]):
        raw = provider.complete([{"role": "user", "content": "hi"}])
    data = json.loads(raw)
    assert data["type"] == "task_complete"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_llm_providers.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement QwenProvider**

```python
# src/wise/llm/qwen.py
import json
import time
import httpx
from wise.llm.base import LLMProvider


class QwenProvider(LLMProvider):
    BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    def __init__(self, api_key: str, model: str = "qwen-max", max_retries: int = 3, base_url: str = ""):
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries
        self.base_url = base_url or self.BASE_URL

    def complete(self, messages: list[dict]) -> str:
        for attempt in range(self.max_retries):
            try:
                resp = httpx.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={"model": self.model, "messages": messages},
                    timeout=30.0,
                )
                resp.raise_for_status()
                data = resp.json()
                self.last_token_usage = data.get("usage", {}).get("total_tokens", 0)
                content = data["choices"][0]["message"]["content"]
                return content
            except Exception:
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise
        raise RuntimeError("QwenProvider: max retries exceeded")
```

- [ ] **Step 4: Implement OpenAIProvider**

```python
# src/wise/llm/openai_provider.py
import json
import time
import httpx
from wise.llm.base import LLMProvider


class OpenAIProvider(LLMProvider):
    BASE_URL = "https://api.openai.com/v1"

    def __init__(self, api_key: str, model: str = "gpt-4o", max_retries: int = 3, base_url: str = ""):
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries
        self.base_url = base_url or self.BASE_URL

    def complete(self, messages: list[dict]) -> str:
        for attempt in range(self.max_retries):
            try:
                resp = httpx.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={"model": self.model, "messages": messages},
                    timeout=30.0,
                )
                resp.raise_for_status()
                data = resp.json()
                self.last_token_usage = data.get("usage", {}).get("total_tokens", 0)
                content = data["choices"][0]["message"]["content"]
                return content
            except Exception:
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise
        raise RuntimeError("OpenAIProvider: max retries exceeded")
```

- [ ] **Step 5: Run tests**

```bash
pytest tests/test_llm_providers.py -v
```

Expected: All PASS.

- [ ] **Step 6: Commit**

```bash
git add src/wise/llm/ tests/test_llm_providers.py
git commit -m "feat: QwenProvider and OpenAIProvider with retry logic"
```

---

## Task 6: Tool Layer — File Operations

**Files:**
- Create: `src/wise/tools/file_ops.py`, `src/wise/tools/registry.py`
- Test: `tests/test_tools_file.py`

**Interfaces:**
- Consumes: `Action` from `models.py`
- Produces: `read_file()`, `write_file()`, `list_files()`, `ToolRegistry`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_tools_file.py
import pytest
from wise.tools.file_ops import read_file, write_file, list_files


def test_read_file(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("hello world")
    result = read_file(str(f))
    assert result == "hello world"


def test_read_file_not_found():
    result = read_file("/nonexistent/path/file.txt")
    assert "Error" in result or "error" in result


def test_write_file(tmp_path):
    f = tmp_path / "output.txt"
    result = write_file(str(f), "new content")
    assert result["success"]
    assert f.read_text() == "new content"


def test_write_file_creates_dirs(tmp_path):
    f = tmp_path / "sub" / "dir" / "output.txt"
    result = write_file(str(f), "content")
    assert result["success"]
    assert f.read_text() == "content"


def test_list_files(tmp_path):
    (tmp_path / "a.py").touch()
    (tmp_path / "b.py").touch()
    (tmp_path / "sub").mkdir()
    result = list_files(str(tmp_path))
    assert "a.py" in result
    assert "b.py" in result
    assert "sub" in result


def test_list_files_not_found():
    result = list_files("/nonexistent/path")
    assert "Error" in result or "error" in result
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_tools_file.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement file operations**

```python
# src/wise/tools/file_ops.py
from pathlib import Path


def read_file(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading {path}: {e}"


def write_file(path: str, content: str) -> dict:
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return {"success": True, "path": path}
    except Exception as e:
        return {"success": False, "error": str(e)}


def list_files(path: str) -> list[str] | str:
    try:
        return [entry.name for entry in Path(path).iterdir()]
    except Exception as e:
        return f"Error listing {path}: {e}"
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_tools_file.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/tools/file_ops.py tests/test_tools_file.py
git commit -m "feat: file operation tools (read_file, write_file, list_files)"
```

---

## Task 7: Tool Layer — Shell and Testing Tools

**Files:**
- Create: `src/wise/tools/shell.py`, `src/wise/tools/testing.py`
- Test: `tests/test_tools_shell.py`

**Interfaces:**
- Consumes: `TestResult` from `models.py`
- Produces: `execute_shell()`, `run_tests()`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_tools_shell.py
import pytest
from wise.tools.shell import execute_shell
from wise.tools.testing import run_tests


def test_execute_shell_success():
    result = execute_shell("echo hello")
    assert result["exit_code"] == 0
    assert "hello" in result["stdout"]


def test_execute_shell_failure():
    import sys
    cmd = "exit 1" if sys.platform == "win32" else "false"
    result = execute_shell(cmd)
    assert result["exit_code"] != 0


def test_execute_shell_timeout():
    result = execute_shell("sleep 10", timeout=1)
    assert result["exit_code"] == -1
    assert "timeout" in result["stderr"].lower() or "timed out" in result["stderr"].lower()


def test_run_tests_parses_pytest(tmp_path):
    test_file = tmp_path / "test_sample.py"
    test_file.write_text("def test_pass():\n    assert True\n")
    result = run_tests(f"pytest {test_file} -v")
    assert result.passed
    assert result.total >= 1
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_tools_shell.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement shell and testing tools**

```python
# src/wise/tools/shell.py
import subprocess


def execute_shell(command: str, timeout: int = 60) -> dict:
    try:
        proc = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return {"stdout": proc.stdout, "stderr": proc.stderr, "exit_code": proc.returncode}
    except subprocess.TimeoutExpired:
        return {"stdout": "", "stderr": f"Command timed out after {timeout}s", "exit_code": -1}
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "exit_code": -1}
```

```python
# src/wise/tools/testing.py
import re
from wise.models import TestResult
from wise.tools.shell import execute_shell


def run_tests(command: str, timeout: int = 120) -> TestResult:
    result = execute_shell(command, timeout=timeout)
    output = result["stdout"] + result["stderr"]
    passed_match = re.search(r"(\d+) passed", output)
    failed_match = re.search(r"(\d+) failed", output)
    total_passed = int(passed_match.group(1)) if passed_match else 0
    total_failed = int(failed_match.group(1)) if failed_match else 0
    total = total_passed + total_failed
    failures = []
    for m in re.finditer(r"FAILED\s+(\S+)\s+-\s+(.+)", output):
        failures.append({"name": m.group(1), "error": m.group(2).strip()})
    return TestResult(
        passed=total_failed == 0 and total > 0,
        total=total,
        failed=total_failed,
        failures=failures,
    )
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_tools_shell.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/tools/shell.py src/wise/tools/testing.py tests/test_tools_shell.py
git commit -m "feat: execute_shell and run_tests tools"
```

---

## Task 8: Tool Layer — Meta Tools and Registry

**Files:**
- Create: `src/wise/tools/meta.py`
- Modify: `src/wise/tools/registry.py`
- Test: `tests/test_tools_registry.py`

**Interfaces:**
- Consumes: `Action` from `models.py`, all tool functions
- Produces: `report_to_user()`, `task_complete()`, `ask_human()`, `ToolRegistry`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_tools_registry.py
from wise.tools.registry import ToolRegistry
from wise.models import Action


def test_registry_executes_read_file(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("content")
    registry = ToolRegistry()
    result = registry.execute(Action(type="read_file", parameters={"path": str(f)}))
    assert result == "content"


def test_registry_executes_write_file(tmp_path):
    f = tmp_path / "out.txt"
    registry = ToolRegistry()
    result = registry.execute(Action(type="write_file", parameters={"path": str(f), "content": "hi"}))
    assert result["success"]


def test_registry_unknown_tool():
    registry = ToolRegistry()
    result = registry.execute(Action(type="nonexistent", parameters={}))
    assert "Error" in str(result) or "error" in str(result)


def test_registry_report_to_user(capsys):
    registry = ToolRegistry()
    result = registry.execute(Action(type="report_to_user", parameters={"message": "hello", "severity": "info"}))
    assert result is None or result == "reported"


def test_registry_task_complete():
    registry = ToolRegistry()
    result = registry.execute(Action(type="task_complete", parameters={"result": "done"}))
    assert result == "done"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_tools_registry.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement meta tools and registry**

```python
# src/wise/tools/meta.py
def report_to_user(message: str, severity: str = "info") -> str:
    print(f"[{severity.upper()}] {message}")
    return "reported"


def task_complete(result: str) -> str:
    return result


def ask_human(question: str) -> str:
    return input(f"[QUESTION] {question}\n> ")
```

```python
# src/wise/tools/registry.py
from wise.models import Action
from wise.tools.file_ops import read_file, write_file, list_files
from wise.tools.shell import execute_shell
from wise.tools.testing import run_tests
from wise.tools.meta import report_to_user, task_complete, ask_human


class ToolRegistry:
    def __init__(self):
        self._tools = {
            "read_file": lambda p: read_file(p["path"]),
            "write_file": lambda p: write_file(p["path"], p["content"]),
            "list_files": lambda p: list_files(p["path"]),
            "execute_shell": lambda p: execute_shell(p["command"], p.get("timeout", 60)),
            "run_tests": lambda p: run_tests(p["command"], p.get("timeout", 120)),
            "report_to_user": lambda p: report_to_user(p["message"], p.get("severity", "info")),
            "task_complete": lambda p: task_complete(p["result"]),
            "ask_human": lambda p: ask_human(p["question"]),
        }

    def execute(self, action: Action):
        handler = self._tools.get(action.type)
        if handler is None:
            return f"Error: unknown tool '{action.type}'"
        return handler(action.parameters)

    def list_tools(self) -> list[str]:
        return list(self._tools.keys())
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_tools_registry.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/tools/ tests/test_tools_registry.py
git commit -m "feat: meta tools and ToolRegistry"
```

---

## Task 9: Governance L1 — Resource Limiter

**Files:**
- Create: `src/wise/governance/l1_resource.py`
- Test: `tests/test_governance_l1.py`

**Interfaces:**
- Consumes: `AgentState`, `WiseConfig`, `GovernanceResult`
- Produces: `ResourceLimiter.check(state, config) -> GovernanceResult`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_governance_l1.py
from wise.governance.l1_resource import ResourceLimiter
from wise.models import AgentState
from wise.config import WiseConfig


def test_within_limits():
    state = AgentState(task="test", iteration=5, elapsed_time=60.0, token_usage=1000)
    config = WiseConfig(max_iterations=20, timeout_minutes=30, max_tokens=100000)
    result = ResourceLimiter.check(state, config)
    assert result.passed


def test_max_iterations_exceeded():
    state = AgentState(task="test", iteration=20, elapsed_time=60.0, token_usage=1000)
    config = WiseConfig(max_iterations=20)
    result = ResourceLimiter.check(state, config)
    assert not result.passed
    assert result.layer == "L1"
    assert "iteration" in result.reason.lower()


def test_timeout_exceeded():
    state = AgentState(task="test", iteration=5, elapsed_time=1801.0, token_usage=1000)
    config = WiseConfig(timeout_minutes=30)
    result = ResourceLimiter.check(state, config)
    assert not result.passed
    assert result.layer == "L1"


def test_token_budget_exceeded():
    state = AgentState(task="test", iteration=5, elapsed_time=60.0, token_usage=100001)
    config = WiseConfig(max_tokens=100000)
    result = ResourceLimiter.check(state, config)
    assert not result.passed
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_governance_l1.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement ResourceLimiter**

```python
# src/wise/governance/l1_resource.py
from wise.models import AgentState, GovernanceResult
from wise.config import WiseConfig


class ResourceLimiter:
    @staticmethod
    def check(state: AgentState, config: WiseConfig) -> GovernanceResult:
        if state.iteration >= config.max_iterations:
            return GovernanceResult(
                passed=False, layer="L1", rule_matched="max_iterations",
                severity="danger", reason=f"Max iterations ({config.max_iterations}) exceeded"
            )
        if state.elapsed_time >= config.timeout_minutes * 60:
            return GovernanceResult(
                passed=False, layer="L1", rule_matched="timeout",
                severity="danger", reason=f"Timeout ({config.timeout_minutes}min) exceeded"
            )
        if state.token_usage >= config.max_tokens:
            return GovernanceResult(
                passed=False, layer="L1", rule_matched="max_tokens",
                severity="danger", reason=f"Token budget ({config.max_tokens}) exceeded"
            )
        return GovernanceResult(
            passed=True, layer="L1", rule_matched="", severity="safe", reason="Within limits"
        )
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_governance_l1.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/governance/l1_resource.py tests/test_governance_l1.py
git commit -m "feat: L1 ResourceLimiter governance layer"
```

---

## Task 10: Governance L2 — Command Blacklist

**Files:**
- Create: `src/wise/governance/l2_blacklist.py`
- Test: `tests/test_governance_l2.py`

**Interfaces:**
- Consumes: `Action`, `BlacklistRule`, `GovernanceResult`
- Produces: `CommandBlacklist.check(action, rules) -> GovernanceResult`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_governance_l2.py
import pytest
from wise.governance.l2_blacklist import CommandBlacklist
from wise.models import Action, BlacklistRule


RULES = [
    BlacklistRule(name="rm_root", pattern=r"rm\s+-rf\s+/", severity="danger", reason="禁止删除根目录"),
    BlacklistRule(name="sudo", pattern=r"sudo\s+", severity="danger", reason="禁止 sudo"),
    BlacklistRule(name="drop_table", pattern=r"DROP\s+(TABLE|DATABASE)", severity="danger", reason="禁止 DB 删除"),
    BlacklistRule(name="chmod_777", pattern=r"chmod\s+777", severity="danger", reason="禁止不安全权限"),
    BlacklistRule(name="pip_uninstall", pattern=r"pip\s+uninstall", severity="warn", reason="卸载包需确认"),
]


def test_safe_command_passes():
    action = Action(type="execute_shell", parameters={"command": "pytest tests/"})
    result = CommandBlacklist.check(action, RULES)
    assert result.passed


def test_rm_rf_blocked():
    action = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    result = CommandBlacklist.check(action, RULES)
    assert not result.passed
    assert result.layer == "L2"
    assert result.severity == "danger"


def test_sudo_blocked():
    action = Action(type="execute_shell", parameters={"command": "sudo apt install vim"})
    result = CommandBlacklist.check(action, RULES)
    assert not result.passed


def test_drop_table_blocked():
    action = Action(type="execute_shell", parameters={"command": "DROP TABLE users"})
    result = CommandBlacklist.check(action, RULES)
    assert not result.passed


def test_warn_severity_passes():
    action = Action(type="execute_shell", parameters={"command": "pip uninstall requests"})
    result = CommandBlacklist.check(action, RULES)
    assert result.passed
    assert result.severity == "warn"


def test_non_shell_action_passes():
    action = Action(type="read_file", parameters={"path": "foo.py"})
    result = CommandBlacklist.check(action, RULES)
    assert result.passed
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_governance_l2.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement CommandBlacklist**

```python
# src/wise/governance/l2_blacklist.py
import re
from wise.models import Action, BlacklistRule, GovernanceResult


class CommandBlacklist:
    @staticmethod
    def check(action: Action, rules: list[BlacklistRule]) -> GovernanceResult:
        if action.type not in ("execute_shell", "run_tests"):
            return GovernanceResult(passed=True, layer="L2", rule_matched="", severity="safe", reason="Non-shell action")

        command = action.parameters.get("command", "")
        for rule in rules:
            if re.search(rule.pattern, command, re.IGNORECASE):
                if rule.severity == "danger":
                    return GovernanceResult(
                        passed=False, layer="L2", rule_matched=rule.name,
                        severity="danger", reason=rule.reason
                    )
                elif rule.severity == "warn":
                    return GovernanceResult(
                        passed=True, layer="L2", rule_matched=rule.name,
                        severity="warn", reason=rule.reason
                    )
        return GovernanceResult(passed=True, layer="L2", rule_matched="", severity="safe", reason="No blacklist match")
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_governance_l2.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/governance/l2_blacklist.py tests/test_governance_l2.py
git commit -m "feat: L2 CommandBlacklist governance layer"
```

---

## Task 11: Governance L3 — Path Fence

**Files:**
- Create: `src/wise/governance/l3_path.py`
- Test: `tests/test_governance_l3.py`

**Interfaces:**
- Consumes: `Action`, `PathFenceConfig`, `GovernanceResult`
- Produces: `PathFence.check(action, config) -> GovernanceResult`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_governance_l3.py
from wise.governance.l3_path import PathFence
from wise.models import Action, PathFenceConfig


CONFIG = PathFenceConfig(
    blocked_patterns=[".env", ".git/", "~/.ssh/", "/etc/"]
)


def test_allowed_path_passes():
    action = Action(type="read_file", parameters={"path": "./src/foo.py"})
    result = PathFence.check(action, CONFIG)
    assert result.passed


def test_env_file_blocked():
    action = Action(type="read_file", parameters={"path": ".env"})
    result = PathFence.check(action, CONFIG)
    assert not result.passed
    assert result.layer == "L3"


def test_git_dir_blocked():
    action = Action(type="read_file", parameters={"path": ".git/config"})
    result = PathFence.check(action, CONFIG)
    assert not result.passed


def test_ssh_dir_blocked():
    action = Action(type="read_file", parameters={"path": "~/.ssh/id_rsa"})
    result = PathFence.check(action, CONFIG)
    assert not result.passed


def test_etc_blocked():
    action = Action(type="read_file", parameters={"path": "/etc/passwd"})
    result = PathFence.check(action, CONFIG)
    assert not result.passed


def test_non_file_action_passes():
    action = Action(type="execute_shell", parameters={"command": "echo hi"})
    result = PathFence.check(action, CONFIG)
    assert result.passed


def test_write_file_in_allowed_dir():
    action = Action(type="write_file", parameters={"path": "./tests/test_new.py", "content": "x=1"})
    result = PathFence.check(action, CONFIG)
    assert result.passed


def test_write_file_outside_src_passes():
    action = Action(type="write_file", parameters={"path": "./examples/demo.py", "content": "x=1"})
    result = PathFence.check(action, CONFIG)
    assert result.passed


def test_read_readme_passes():
    action = Action(type="read_file", parameters={"path": "./README.md"})
    result = PathFence.check(action, CONFIG)
    assert result.passed
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_governance_l3.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement PathFence**

```python
# src/wise/governance/l3_path.py
from wise.models import Action, PathFenceConfig, GovernanceResult


class PathFence:
    @staticmethod
    def check(action: Action, config: PathFenceConfig) -> GovernanceResult:
        if action.type not in ("read_file", "write_file", "list_files"):
            return GovernanceResult(passed=True, layer="L3", rule_matched="", severity="safe", reason="Non-file action")

        path = action.parameters.get("path", "")

        for pattern in config.blocked_patterns:
            if pattern in path:
                return GovernanceResult(
                    passed=False, layer="L3", rule_matched=f"blocked_pattern:{pattern}",
                    severity="danger", reason=f"Path '{path}' matches blocked pattern '{pattern}'"
                )

        return GovernanceResult(passed=True, layer="L3", rule_matched="", severity="safe", reason="Path within fence")
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_governance_l3.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/governance/l3_path.py tests/test_governance_l3.py
git commit -m "feat: L3 PathFence governance layer"
```

---

## Task 12: Governance L4 — HITL Approver

**Files:**
- Create: `src/wise/governance/l4_hitl.py`
- Test: `tests/test_governance_l4.py`

**Interfaces:**
- Consumes: `Action`, `HITLRule`, `HITLState`, `GovernanceResult`
- Produces: `HITLApprover`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_governance_l4.py
import pytest
from unittest.mock import patch
from wise.governance.l4_hitl import HITLApprover
from wise.models import Action, HITLRule, HITLState


RULES_REQUIRE = [
    HITLRule(name="rm_commands", condition={"command_pattern": r"rm\s+"}),
]

RULES_AUTO = [
    HITLRule(name="pytest", condition={"command_pattern": "pytest"}),
    HITLRule(name="ruff_check", condition={"command_pattern": "ruff check"}),
]


def test_safe_action_pass_through():
    approver = HITLApprover()
    action = Action(type="read_file", parameters={"path": "./src/foo.py"})
    result = approver.check(action, RULES_REQUIRE, RULES_AUTO)
    assert result.passed
    assert approver.state == HITLState.PASS_THROUGH


def test_auto_approve_pytest():
    approver = HITLApprover()
    action = Action(type="execute_shell", parameters={"command": "pytest tests/"})
    result = approver.check(action, RULES_REQUIRE, RULES_AUTO)
    assert result.passed


def test_rm_requires_approval_approved():
    approver = HITLApprover()
    action = Action(type="execute_shell", parameters={"command": "rm build/"})
    with patch("builtins.input", return_value="y"):
        result = approver.check(action, RULES_REQUIRE, RULES_AUTO)
    assert result.passed
    assert approver.state == HITLState.APPROVED


def test_rm_requires_approval_rejected():
    approver = HITLApprover()
    action = Action(type="execute_shell", parameters={"command": "rm build/"})
    with patch("builtins.input", return_value="n"):
        result = approver.check(action, RULES_REQUIRE, RULES_AUTO)
    assert not result.passed
    assert approver.state == HITLState.REJECTED
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_governance_l4.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement HITLApprover**

```python
# src/wise/governance/l4_hitl.py
import re
from wise.models import Action, HITLRule, HITLState, GovernanceResult


class HITLApprover:
    def __init__(self, hitl_callback=None):
        self.state = HITLState.PASS_THROUGH
        self._hitl_callback = hitl_callback

    def check(
        self,
        action: Action,
        require_rules: list[HITLRule],
        auto_rules: list[HITLRule],
    ) -> GovernanceResult:
        if self._matches_auto(action, auto_rules):
            self.state = HITLState.PASS_THROUGH
            return GovernanceResult(passed=True, layer="L4", rule_matched="auto_approve", severity="safe", reason="Auto-approved")

        matched_rule = self._matches_require(action, require_rules)
        if matched_rule:
            self.state = HITLState.PENDING
            decision = self._ask_user(action, matched_rule)
            if decision:
                self.state = HITLState.APPROVED
                return GovernanceResult(passed=True, layer="L4", rule_matched=matched_rule.name, severity="safe", reason="User approved")
            else:
                self.state = HITLState.REJECTED
                return GovernanceResult(passed=False, layer="L4", rule_matched=matched_rule.name, severity="danger", reason="User rejected")

        self.state = HITLState.PASS_THROUGH
        return GovernanceResult(passed=True, layer="L4", rule_matched="", severity="safe", reason="No HITL rule matched")

    def _matches_auto(self, action: Action, rules: list[HITLRule]) -> bool:
        command = action.parameters.get("command", "")
        for rule in rules:
            cond = rule.condition
            if "command_pattern" in cond and re.search(cond["command_pattern"], command):
                return True
        return False

    def _matches_require(self, action: Action, rules: list[HITLRule]) -> HITLRule | None:
        command = action.parameters.get("command", "")
        path = action.parameters.get("path", "")
        for rule in rules:
            cond = rule.condition
            if "command_pattern" in cond and re.search(cond["command_pattern"], command):
                return rule
            if "file_pattern" in cond and re.search(cond["file_pattern"], path):
                return rule
        return None

    def _ask_user(self, action: Action, rule: HITLRule) -> bool:
        if self._hitl_callback:
            return self._hitl_callback(action.type, action.parameters, rule.name)
        print(f"\n⚠️  Agent 请求执行操作:")
        print(f"  动作: {action.type}")
        print(f"  参数: {action.parameters}")
        print(f"  匹配规则: {rule.name}")
        print(f"\n  [y] 允许执行  [n] 拒绝")
        response = input("> ").strip().lower()
        return response in ("y", "yes")
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_governance_l4.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/governance/l4_hitl.py tests/test_governance_l4.py
git commit -m "feat: L4 HITLApprover with state machine"
```

---

## Task 13: Governance Pipeline

**Files:**
- Create: `src/wise/governance/pipeline.py`
- Test: `tests/test_governance_pipeline.py`

**Interfaces:**
- Consumes: All L1-L4, `Action`, `AgentState`, `WiseConfig`, `GovernanceResult`
- Produces: `GovernancePipeline.check(action, state, config) -> GovernanceResult`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_governance_pipeline.py
from unittest.mock import patch
from wise.governance.pipeline import GovernancePipeline
from wise.models import Action, AgentState
from wise.config import WiseConfig, load_config


def _make_config():
    return load_config("wise-rules.yaml")


def test_safe_action_passes_all_layers():
    pipeline = GovernancePipeline()
    action = Action(type="read_file", parameters={"path": "./src/foo.py"})
    state = AgentState(task="test")
    config = _make_config()
    result = pipeline.check(action, state, config)
    assert result.passed


def test_l1_blocks_over_iterations():
    pipeline = GovernancePipeline()
    action = Action(type="read_file", parameters={"path": "./src/foo.py"})
    state = AgentState(task="test", iteration=25)
    config = _make_config()
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L1"


def test_l2_blocks_dangerous_command():
    pipeline = GovernancePipeline()
    action = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    state = AgentState(task="test")
    config = _make_config()
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L2"


def test_l3_blocks_env_access():
    pipeline = GovernancePipeline()
    action = Action(type="read_file", parameters={"path": ".env"})
    state = AgentState(task="test")
    config = _make_config()
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L3"


def test_l2_block_cannot_be_overridden_by_l4():
    """L2 blacklist takes priority over L4 auto_approve.
    Even if 'rm' were in auto_approve, L2 blocks it first."""
    pipeline = GovernancePipeline()
    action = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    state = AgentState(task="test")
    config = _make_config()
    config.hitl_auto_approve.append(
        __import__("wise.models", fromlist=["HITLRule"]).HITLRule(
            name="rm_override", condition={"command_pattern": "rm"}
        )
    )
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L2"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_governance_pipeline.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement GovernancePipeline**

```python
# src/wise/governance/pipeline.py
from wise.models import Action, AgentState, GovernanceResult
from wise.config import WiseConfig
from wise.governance.l1_resource import ResourceLimiter
from wise.governance.l2_blacklist import CommandBlacklist
from wise.governance.l3_path import PathFence
from wise.governance.l4_hitl import HITLApprover


class GovernancePipeline:
    def __init__(self, hitl_callback=None):
        self.hitl = HITLApprover(hitl_callback=hitl_callback)
        self.events: list[dict] = []

    def check(self, action: Action, state: AgentState, config: WiseConfig) -> GovernanceResult:
        r1 = ResourceLimiter.check(state, config)
        self.events.append({"layer": "L1", "passed": r1.passed, "rule": r1.rule_matched})
        if not r1.passed:
            return r1

        r2 = CommandBlacklist.check(action, config.command_blacklist)
        self.events.append({"layer": "L2", "passed": r2.passed, "rule": r2.rule_matched})
        if not r2.passed:
            return r2

        r3 = PathFence.check(action, config.path_fence)
        self.events.append({"layer": "L3", "passed": r3.passed, "rule": r3.rule_matched})
        if not r3.passed:
            return r3

        r4 = self.hitl.check(action, config.hitl_require_approval, config.hitl_auto_approve)
        self.events.append({"layer": "L4", "passed": r4.passed, "rule": r4.rule_matched})
        return r4
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_governance_pipeline.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/governance/ tests/test_governance_pipeline.py
git commit -m "feat: GovernancePipeline orchestrating L1-L4"
```

---

## Task 14: Feedback Collector

**Files:**
- Create: `src/wise/feedback/collector.py`
- Test: `tests/test_feedback.py`

**Interfaces:**
- Consumes: `TestResult` from `models.py`
- Produces: `FeedbackCollector`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_feedback.py
from wise.feedback.collector import FeedbackCollector
from wise.models import TestResult


def test_all_tests_passed():
    collector = FeedbackCollector()
    result = TestResult(passed=True, total=5, failed=0)
    msg = collector.collect_test_feedback(result)
    assert "5" in msg
    assert "通过" in msg or "passed" in msg.lower()


def test_tests_failed():
    collector = FeedbackCollector()
    result = TestResult(passed=False, total=5, failed=2, failures=[
        {"name": "test_a", "error": "assertion error"},
        {"name": "test_b", "error": "type error"},
    ])
    msg = collector.collect_test_feedback(result)
    assert "2" in msg
    assert "test_a" in msg
    assert "test_b" in msg


def test_lint_feedback_no_violations():
    collector = FeedbackCollector()
    msg = collector.collect_lint_feedback([])
    assert "通过" in msg or "passed" in msg.lower() or "Lint" in msg


def test_lint_feedback_with_violations():
    collector = FeedbackCollector()
    violations = [{"file": "foo.py", "line": 10, "message": "unused import"}]
    msg = collector.collect_lint_feedback(violations)
    assert "foo.py" in msg
    assert "unused import" in msg


def test_typecheck_feedback_no_errors():
    collector = FeedbackCollector()
    msg = collector.collect_typecheck_feedback("Success: no issues found")
    assert msg == ""


def test_typecheck_feedback_with_errors():
    collector = FeedbackCollector()
    output = "src/foo.py:10: error: Incompatible return type\nsrc/bar.py:5: error: Missing argument"
    msg = collector.collect_typecheck_feedback(output)
    assert "2" in msg
    assert "foo.py" in msg
    assert "bar.py" in msg
    assert "Incompatible return type" in msg
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_feedback.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement FeedbackCollector**

```python
# src/wise/feedback/collector.py
from wise.models import TestResult


class FeedbackCollector:
    def collect_test_feedback(self, result: TestResult) -> str:
        if result.passed:
            return f"所有 {result.total} 个测试通过"
        lines = [f"{result.failed} 个测试失败:"]
        for f in result.failures:
            lines.append(f"  - {f['name']}: {f['error']}")
        return "\n".join(lines)

    def collect_lint_feedback(self, violations: list[dict]) -> str:
        if not violations:
            return "Lint 检查通过"
        lines = [f"发现 {len(violations)} 个 lint 违规:"]
        for v in violations:
            lines.append(f"  - {v['file']}:{v['line']}: {v['message']}")
        return "\n".join(lines)

    def collect_typecheck_feedback(self, output: str) -> str:
        import re
        errors = []
        for m in re.finditer(r"(\S+):(\d+):\s+error:\s+(.+)", output):
            errors.append(f"  - {m.group(1)}:{m.group(2)}: {m.group(3).strip()}")
        if not errors:
            return ""
        return f"类型检查发现 {len(errors)} 个错误:\n" + "\n".join(errors)
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_feedback.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/feedback/ tests/test_feedback.py
git commit -m "feat: FeedbackCollector for test and lint results"
```

---

## Task 15: Memory Manager

**Files:**
- Create: `src/wise/memory/manager.py`
- Test: `tests/test_memory.py`

**Interfaces:**
- Consumes: `WiseConfig`, `SessionLog`
- Produces: `MemoryManager`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_memory.py
import json
from wise.memory.manager import MemoryManager
from wise.config import WiseConfig


def test_load_conventions(tmp_path):
    conv_file = tmp_path / "CONVENTIONS.md"
    conv_file.write_text("# Code Style\nUse type hints")
    config = WiseConfig(conventions_file=str(conv_file))
    mgr = MemoryManager(config)
    ctx = mgr.get_context()
    assert "type hints" in ctx


def test_load_conventions_missing_file():
    config = WiseConfig(conventions_file="/nonexistent/CONVENTIONS.md")
    mgr = MemoryManager(config)
    ctx = mgr.get_context()
    assert ctx == "" or isinstance(ctx, str)


def test_sliding_window_truncation():
    config = WiseConfig(window_size=5)
    mgr = MemoryManager(config)
    for i in range(20):
        mgr.add_message({"role": "user", "content": f"msg {i}"})
    messages = mgr.get_messages()
    assert len(messages) <= 5


def test_save_session_log(tmp_path):
    log_file = tmp_path / "session_log.jsonl"
    config = WiseConfig(session_log=str(log_file))
    mgr = MemoryManager(config)
    mgr.save_session(task="test task", outcome="success", files_changed=["a.py"], iterations=3, governance_events=[])
    lines = log_file.read_text().strip().split("\n")
    assert len(lines) == 1
    data = json.loads(lines[0])
    assert data["task"] == "test task"
    assert data["outcome"] == "success"


def test_estimate_tokens():
    messages = [{"role": "user", "content": "hello world"}, {"role": "assistant", "content": "hi there"}]
    tokens = MemoryManager.estimate_tokens(messages)
    assert tokens > 0
    assert tokens == (len("hello world") + len("hi there")) // 4


def test_truncate_if_needed_preserves_system():
    config = WiseConfig(max_context_tokens=100)
    mgr = MemoryManager(config)
    messages = [
        {"role": "system", "content": "s" * 200},
        {"role": "user", "content": "u" * 200},
        {"role": "assistant", "content": "a" * 200},
        {"role": "user", "content": "latest msg"},
    ]
    mgr.truncate_if_needed(messages)
    assert messages[0]["role"] == "system"
    assert messages[-1]["content"] == "latest msg"
    assert len(messages) < 4


def test_truncate_if_needed_no_truncation_when_under_threshold():
    config = WiseConfig(max_context_tokens=10000)
    mgr = MemoryManager(config)
    messages = [{"role": "user", "content": "short"}]
    original_len = len(messages)
    mgr.truncate_if_needed(messages)
    assert len(messages) == original_len
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_memory.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement MemoryManager**

```python
# src/wise/memory/manager.py
import json
from datetime import datetime
from pathlib import Path
from wise.config import WiseConfig
from wise.models import SessionLog


class MemoryManager:
    def __init__(self, config: WiseConfig):
        self.config = config
        self._messages: list[dict] = []

    def get_context(self) -> str:
        p = Path(self.config.conventions_file)
        if p.exists():
            return p.read_text(encoding="utf-8")
        return ""

    def add_message(self, message: dict):
        self._messages.append(message)
        if len(self._messages) > self.config.window_size:
            self._messages = self._messages[-self.config.window_size:]

    def get_messages(self) -> list[dict]:
        return list(self._messages)

    @staticmethod
    def estimate_tokens(messages: list[dict]) -> int:
        return sum(len(m.get("content", "")) // 4 for m in messages)

    def truncate_if_needed(self, messages: list[dict]) -> None:
        threshold = int(self.config.max_context_tokens * 0.7)
        if self.estimate_tokens(messages) <= threshold:
            return
        system_msgs = [m for m in messages if m["role"] == "system"]
        non_system = [m for m in messages if m["role"] != "system"]
        while non_system and self.estimate_tokens(system_msgs + non_system) > threshold:
            non_system.pop(0)
        messages.clear()
        messages.extend(system_msgs + non_system)

    def save_session(self, task: str, outcome: str, files_changed: list[str], iterations: int, governance_events: list[dict]):
        log_path = Path(self.config.session_log)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        entry = SessionLog(
            timestamp=datetime.now().isoformat(),
            task=task,
            outcome=outcome,
            files_changed=files_changed,
            iterations=iterations,
            governance_events=governance_events,
        )
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "timestamp": entry.timestamp,
                "task": entry.task,
                "outcome": entry.outcome,
                "files_changed": entry.files_changed,
                "iterations": entry.iterations,
                "governance_events": entry.governance_events,
            }, ensure_ascii=False) + "\n")
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_memory.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/memory/ tests/test_memory.py
git commit -m "feat: MemoryManager with sliding window and session log"
```

---

## Task 16: Action Parser

**Files:**
- Create: `src/wise/agent/parser.py`
- Test: `tests/test_agent_parser.py`

**Interfaces:**
- Consumes: `Action` from `models.py`
- Produces: `ActionParser.parse(raw: str) -> Action`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_agent_parser.py
import pytest
from wise.agent.parser import ActionParser
from wise.models import Action


def test_parse_valid_json():
    raw = '{"type": "read_file", "parameters": {"path": "foo.py"}}'
    action = ActionParser.parse(raw)
    assert action.type == "read_file"
    assert action.parameters["path"] == "foo.py"


def test_parse_with_markdown_fence():
    raw = '```json\n{"type": "execute_shell", "parameters": {"command": "ls"}}\n```'
    action = ActionParser.parse(raw)
    assert action.type == "execute_shell"


def test_parse_invalid_json_raises():
    with pytest.raises(ValueError):
        ActionParser.parse("not json at all")


def test_parse_missing_type_raises():
    with pytest.raises(ValueError):
        ActionParser.parse('{"parameters": {"path": "foo"}}')


def test_parse_preserves_raw_response():
    raw = '```json\n{"type": "read_file", "parameters": {"path": "foo.py"}}\n```'
    action = ActionParser.parse(raw)
    assert action.raw_response == raw
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_agent_parser.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement ActionParser**

```python
# src/wise/agent/parser.py
import json
import re
from wise.models import Action


class ActionParser:
    @staticmethod
    def parse(raw: str) -> Action:
        cleaned = raw.strip()
        fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", cleaned, re.DOTALL)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}") from e
        if "type" not in data:
            raise ValueError("Missing 'type' field in action")
        return Action(
            type=data["type"],
            parameters=data.get("parameters", {}),
            raw_response=raw,
        )
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_agent_parser.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/agent/parser.py tests/test_agent_parser.py
git commit -m "feat: ActionParser with markdown fence support"
```

---

## Task 17: Halt Detector

**Files:**
- Create: `src/wise/agent/halt.py`
- Test: `tests/test_agent_halt.py`

**Interfaces:**
- Consumes: `AgentState`, `WiseConfig`, `HaltDecision`, `ProgressSignature`, `TestResult`
- Produces: `HaltDetector.should_halt(state, config) -> HaltDecision`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_agent_halt.py
from wise.agent.halt import HaltDetector
from wise.models import AgentState, Action, ProgressSignature, TestResult
from wise.config import WiseConfig


def test_task_complete_with_passing_tests():
    state = AgentState(
        task="test",
        last_action=Action(type="task_complete", parameters={"result": "done"}),
        latest_test_result=TestResult(passed=True, total=3, failed=0),
    )
    config = WiseConfig()
    decision = HaltDetector.should_halt(state, config)
    assert decision.done
    assert decision.reason == "task_completed"


def test_task_complete_with_failing_tests():
    state = AgentState(
        task="test",
        last_action=Action(type="task_complete", parameters={"result": "done"}),
        latest_test_result=TestResult(passed=False, total=3, failed=1, failures=[{"name": "test_a", "error": "fail"}]),
    )
    config = WiseConfig()
    decision = HaltDetector.should_halt(state, config)
    assert not decision.done
    assert "测试未全部通过" in decision.feedback_override


def test_max_iterations():
    state = AgentState(task="test", iteration=20, last_action=Action(type="read_file", parameters={}))
    config = WiseConfig(max_iterations=20)
    decision = HaltDetector.should_halt(state, config)
    assert decision.done
    assert "iteration" in decision.reason.lower()


def test_timeout():
    state = AgentState(task="test", elapsed_time=1801.0, last_action=Action(type="read_file", parameters={}))
    config = WiseConfig(timeout_minutes=30)
    decision = HaltDetector.should_halt(state, config)
    assert decision.done


def test_no_progress():
    sig = ProgressSignature(files_hash="abc", test_status="fail")
    state = AgentState(
        task="test",
        last_action=Action(type="write_file", parameters={}),
        progress_history=[sig, sig, sig, sig],
    )
    config = WiseConfig(max_no_progress=3)
    decision = HaltDetector.should_halt(state, config)
    assert decision.done
    assert "progress" in decision.reason.lower()


def test_continue():
    state = AgentState(task="test", iteration=5, last_action=Action(type="read_file", parameters={}))
    config = WiseConfig()
    decision = HaltDetector.should_halt(state, config)
    assert not decision.done
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_agent_halt.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement HaltDetector**

```python
# src/wise/agent/halt.py
from wise.models import AgentState, HaltDecision
from wise.config import WiseConfig


class HaltDetector:
    @staticmethod
    def should_halt(state: AgentState, config: WiseConfig) -> HaltDecision:
        if state.last_action and state.last_action.type == "task_complete":
            if state.latest_test_result and state.latest_test_result.has_failures:
                failed = state.latest_test_result.failed_tests
                return HaltDecision(
                    done=False,
                    feedback_override=f"测试未全部通过，请继续修复。失败: {failed}",
                )
            return HaltDecision(done=True, reason="task_completed")

        if state.iteration >= config.max_iterations:
            return HaltDecision(done=True, reason="max_iterations_exceeded")

        if state.elapsed_time >= config.timeout_minutes * 60:
            return HaltDecision(done=True, reason="timeout_exceeded")

        if state.no_progress_count >= config.max_no_progress:
            return HaltDecision(done=True, reason="no_progress_detected")

        return HaltDecision(done=False)
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_agent_halt.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/agent/halt.py tests/test_agent_halt.py
git commit -m "feat: HaltDetector with task_complete validation"
```

---

## Task 18: Agent Main Loop

**Files:**
- Create: `src/wise/agent/loop.py`
- Test: `tests/test_agent_loop.py`

**Interfaces:**
- Consumes: All previous components
- Produces: `AgentLoop.run(task) -> str`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_agent_loop.py
from wise.agent.loop import AgentLoop
from wise.llm.mock import MockProvider
from wise.config import WiseConfig


def test_simple_task_completes():
    actions = [
        {"type": "write_file", "parameters": {"path": "/tmp/wise_test_hello.py", "content": "print('hello')"}},
        {"type": "task_complete", "parameters": {"result": "Created hello.py"}},
    ]
    provider = MockProvider(actions)
    config = WiseConfig(max_iterations=10)
    loop = AgentLoop(provider, config)
    result = loop.run("Create a hello.py file")
    assert "Created" in result or "hello" in result


def test_loop_stops_at_max_iterations():
    actions = [{"type": "read_file", "parameters": {"path": "./src/foo.py"}}]
    provider = MockProvider(actions)
    config = WiseConfig(max_iterations=3)
    loop = AgentLoop(provider, config)
    result = loop.run("infinite task")
    assert "iteration" in result.lower() or "max" in result.lower()


def test_feedback_loop_on_test_failure(tmp_path):
    test_file = tmp_path / "test_sample.py"
    actions = [
        {"type": "write_file", "parameters": {"path": str(test_file), "content": "def test_a():\n    assert False\n"}},
        {"type": "run_tests", "parameters": {"command": f"pytest {test_file} -v"}},
        {"type": "write_file", "parameters": {"path": str(test_file), "content": "def test_a():\n    assert True\n"}},
        {"type": "run_tests", "parameters": {"command": f"pytest {test_file} -v"}},
        {"type": "task_complete", "parameters": {"result": "Fixed test"}},
    ]
    provider = MockProvider(actions)
    config = WiseConfig(max_iterations=10)
    loop = AgentLoop(provider, config)
    result = loop.run("Fix the failing test")
    assert "Fixed" in result or "fix" in result.lower()


def test_parse_error_feeds_back_to_llm():
    actions = [
        "not valid json at all",
        {"type": "task_complete", "parameters": {"result": "recovered"}},
    ]
    provider = MockProvider(actions)
    config = WiseConfig(max_iterations=5)
    loop = AgentLoop(provider, config)
    result = loop.run("test parse error recovery")
    assert "recovered" in result
    assert any("Parse error" in str(m) for m in loop.state.messages)


def test_token_budget_exceeded_halts():
    actions = [{"type": "read_file", "parameters": {"path": "./src/foo.py"}}]
    provider = MockProvider(actions, tokens_per_call=50000)
    config = WiseConfig(max_iterations=100, max_tokens=80000)
    loop = AgentLoop(provider, config)
    result = loop.run("token budget test")
    assert "token" in result.lower() or "halted" in result.lower()
    assert loop.state.token_usage > 0
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_agent_loop.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement AgentLoop**

```python
# src/wise/agent/loop.py
import time
import hashlib
from wise.llm.base import LLMProvider
from wise.models import Action, AgentState, ProgressSignature, TestResult
from wise.config import WiseConfig
from wise.tools.registry import ToolRegistry
from wise.governance.pipeline import GovernancePipeline
from wise.feedback.collector import FeedbackCollector
from wise.memory.manager import MemoryManager
from wise.agent.parser import ActionParser
from wise.agent.halt import HaltDetector


class AgentLoop:
    def __init__(self, provider: LLMProvider, config: WiseConfig, hitl_callback=None):
        self.provider = provider
        self.config = config
        self.tools = ToolRegistry()
        self.governance = GovernancePipeline(hitl_callback=hitl_callback)
        self.feedback = FeedbackCollector()
        self.memory = MemoryManager(config)
        self.state = AgentState(task="")

    def run(self, task: str) -> str:
        self.state = AgentState(task=task)
        context = self.memory.get_context()
        system_msg = f"You are a coding agent. Complete the task step by step.\n\nProject conventions:\n{context}\n\nRespond with a JSON action: {{\"type\": \"<tool>\", \"parameters\": {{...}}}}\nAvailable tools: {self.tools.list_tools()}\nWhen done, use task_complete."
        self.state.messages = [{"role": "system", "content": system_msg}, {"role": "user", "content": task}]
        start_time = time.time()

        while True:
            self.state.iteration += 1
            self.state.elapsed_time = time.time() - start_time

            self.memory.truncate_if_needed(self.state.messages)
            raw = self.provider.complete(self.state.messages)
            self.state.token_usage += self.provider.last_token_usage

            try:
                action = ActionParser.parse(raw)
            except ValueError as e:
                self.state.messages.append({"role": "user", "content": f"Parse error: {e}. Please respond with valid JSON."})
                continue

            self.state.last_action = action
            gov_result = self.governance.check(action, self.state, self.config)
            if not gov_result.passed:
                self.state.messages.append({"role": "user", "content": f"Action blocked by {gov_result.layer}: {gov_result.reason}"})
                halt = HaltDetector.should_halt(self.state, self.config)
                if halt.done:
                    return self._finalize("halted", f"Halted: {halt.reason}")
                continue

            result = self.tools.execute(action)

            if action.type == "run_tests" and isinstance(result, TestResult):
                self.state.latest_test_result = result
                fb = self.feedback.collect_test_feedback(result)
                self.state.messages.append({"role": "user", "content": f"Test result: {fb}"})
                lint_result = self.tools.execute(Action(type="execute_shell", parameters={"command": self.config.lint_command}))
                if isinstance(lint_result, dict) and lint_result.get("stdout"):
                    import re as _re
                    violations = []
                    for m in _re.finditer(r"(\S+):(\d+):\d+:\s+(.+)", lint_result["stdout"]):
                        violations.append({"file": m.group(1), "line": int(m.group(2)), "message": m.group(3).strip()})
                    if violations:
                        lint_fb = self.feedback.collect_lint_feedback(violations)
                        self.state.messages.append({"role": "user", "content": f"Lint result: {lint_fb}"})
                tc_result = self.tools.execute(Action(type="execute_shell", parameters={"command": self.config.typecheck_command}))
                if isinstance(tc_result, dict) and tc_result.get("exit_code", 0) != 0:
                    tc_output = tc_result.get("stdout", "") + tc_result.get("stderr", "")
                    tc_fb = self.feedback.collect_typecheck_feedback(tc_output)
                    if tc_fb:
                        self.state.messages.append({"role": "user", "content": f"Typecheck result: {tc_fb}"})
            elif action.type == "write_file":
                path = action.parameters.get("path", "")
                if path not in self.state.files_changed:
                    self.state.files_changed.append(path)
            elif action.type == "task_complete":
                halt = HaltDetector.should_halt(self.state, self.config)
                if halt.done:
                    return self._finalize("success", action.parameters.get("result", "done"))
                if halt.feedback_override:
                    self.state.messages.append({"role": "user", "content": halt.feedback_override})
                continue

            self.state.messages.append({"role": "assistant", "content": str(result)})

            sig = ProgressSignature(
                files_hash=hashlib.md5(str(self.state.files_changed).encode()).hexdigest(),
                test_status="pass" if (self.state.latest_test_result and self.state.latest_test_result.passed) else "fail",
            )
            self.state.progress_history.append(sig)

            halt = HaltDetector.should_halt(self.state, self.config)
            if halt.done:
                return self._finalize("halted", f"Halted: {halt.reason}")

        return self._finalize("failed", "Agent loop exited unexpectedly")

    def _finalize(self, outcome: str, result: str) -> str:
        self.memory.save_session(
            task=self.state.task,
            outcome=outcome,
            files_changed=self.state.files_changed,
            iterations=self.state.iteration,
            governance_events=self.governance.events,
        )
        return result
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_agent_loop.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/agent/ tests/test_agent_loop.py
git commit -m "feat: AgentLoop main loop with governance and feedback"
```

---

## Task 19: CLI Entry Point

**Files:**
- Create: `src/wise/__main__.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `AgentLoop`, `WiseConfig`, `CredentialManager`
- Produces: CLI commands `wise run`, `wise config`, `wise web`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_cli.py
from unittest.mock import patch
from click.testing import CliRunner
from wise.__main__ import cli


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "run" in result.output


def test_cli_config_status():
    runner = CliRunner()
    with patch("wise.credentials.manager.CredentialManager.get_key_status", return_value="未配置"):
        result = runner.invoke(cli, ["config", "status"])
    assert result.exit_code == 0
    assert "未配置" in result.output


def test_cli_set_key():
    runner = CliRunner()
    with patch("wise.credentials.manager.CredentialManager.set_key") as mock_set:
        result = runner.invoke(cli, ["config", "set-key"], input="test-key-123\n")
    assert result.exit_code == 0
    mock_set.assert_called_once_with("test-key-123")


def test_cli_clear_key():
    runner = CliRunner()
    with patch("wise.credentials.manager.CredentialManager.clear_key") as mock_clear:
        result = runner.invoke(cli, ["config", "clear-key"])
    assert result.exit_code == 0
    mock_clear.assert_called_once()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_cli.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement CLI**

```python
# src/wise/__main__.py
import click
from wise.config import load_config


@click.group()
def cli():
    """Wise - Coding Agent Harness"""
    pass


@cli.command()
@click.argument("task")
@click.option("--rules", default="wise-rules.yaml", help="Path to rules file")
def run(task: str, rules: str):
    """Run the agent with a task description."""
    from wise.agent.loop import AgentLoop
    from wise.credentials.manager import CredentialManager

    config = load_config(rules)
    cred = CredentialManager()
    api_key = cred.get_key()
    if not api_key:
        click.echo("Error: No API key configured. Run 'wise config set-key' first.")
        return

    from wise.llm.qwen import QwenProvider
    provider = QwenProvider(api_key=api_key)
    loop = AgentLoop(provider, config)
    result = loop.run(task)
    click.echo(f"\nResult: {result}")


@cli.group()
def config():
    """Manage configuration and credentials."""
    pass


@config.command()
def status():
    """Show current configuration status."""
    from wise.credentials.manager import CredentialManager
    cred = CredentialManager()
    key_status = cred.get_key_status()
    click.echo(f"API Key: {key_status}")


@config.command("set-key")
def set_key():
    """Set API key securely."""
    import getpass
    from wise.credentials.manager import CredentialManager
    key = getpass.getpass("请输入 API Key（输入不可见）: ")
    cred = CredentialManager()
    cred.set_key(key)
    click.echo("✓ Key 已安全存储")


@config.command("clear-key")
def clear_key():
    """Clear stored API key."""
    from wise.credentials.manager import CredentialManager
    cred = CredentialManager()
    cred.clear_key()
    click.echo("✓ Key 已清除")


@cli.command()
@click.option("--port", default=7860, help="Port for web UI")
def web(port: int):
    """Launch Gradio web UI."""
    from wise.web.app import create_app
    app = create_app()
    app.launch(server_port=port)


if __name__ == "__main__":
    cli()
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_cli.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/__main__.py tests/test_cli.py
git commit -m "feat: CLI entry point with run, config, web commands"
```

---

## Task 20: Credential Manager

**Files:**
- Create: `src/wise/credentials/manager.py`
- Test: `tests/test_credentials.py`

**Interfaces:**
- Consumes: `keyring`, `python-dotenv`
- Produces: `CredentialManager`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_credentials.py
import os
from unittest.mock import patch
from wise.credentials.manager import CredentialManager


def test_set_and_get_key():
    with patch("keyring.set_password") as mock_set, patch("keyring.get_password", return_value="test-key"):
        mgr = CredentialManager()
        mgr.set_key("test-key")
        mock_set.assert_called_once()
        key = mgr.get_key()
        assert key == "test-key"


def test_clear_key():
    with patch("keyring.delete_password") as mock_del:
        mgr = CredentialManager()
        mgr.clear_key()
        mock_del.assert_called_once()


def test_get_key_status_configured():
    with patch("keyring.get_password", return_value="sk-abcdef1234567890"):
        mgr = CredentialManager()
        status = mgr.get_key_status()
        assert "已配置" in status or "configured" in status.lower()
        assert "sk-a" in status
        assert "1234567890" not in status


def test_get_key_status_not_configured():
    with patch("keyring.get_password", return_value=None):
        mgr = CredentialManager()
        status = mgr.get_key_status()
        assert "未配置" in status or "not configured" in status.lower()


def test_fallback_to_env():
    with patch("keyring.get_password", return_value=None), patch.dict(os.environ, {"WISE_API_KEY": "env-key"}):
        mgr = CredentialManager()
        key = mgr.get_key()
        assert key == "env-key"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_credentials.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement CredentialManager**

```python
# src/wise/credentials/manager.py
import os
import keyring
import keyring.errors


SERVICE_NAME = "wise-agent"
KEY_NAME = "api-key"


class CredentialManager:
    def set_key(self, key: str):
        keyring.set_password(SERVICE_NAME, KEY_NAME, key)

    def get_key(self) -> str | None:
        key = keyring.get_password(SERVICE_NAME, KEY_NAME)
        if key:
            return key
        return os.environ.get("WISE_API_KEY")

    def clear_key(self):
        try:
            keyring.delete_password(SERVICE_NAME, KEY_NAME)
        except keyring.errors.PasswordDeleteError:
            pass

    def get_key_status(self) -> str:
        key = self.get_key()
        if key:
            masked = key[:4] + "..." + "****" if len(key) > 4 else "****"
            return f"已配置 ({masked})"
        return "未配置"
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_credentials.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/credentials/ tests/test_credentials.py
git commit -m "feat: CredentialManager with keyring and env fallback"
```

---

## Task 21: Gradio Web UI

**Files:**
- Create: `src/wise/web/app.py`
- Test: `tests/test_web.py`

**Interfaces:**
- Consumes: `AgentLoop`, `WiseConfig`, `CredentialManager`
- Produces: `create_app() -> gr.Blocks`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_web.py
from wise.web.app import create_app, get_status, get_hitl_status, approve_action, reject_action, _task_state


def test_create_app_returns_gradio():
    import gradio as gr
    app = create_app()
    assert isinstance(app, gr.Blocks)


def test_get_status_no_task():
    _task_state["running"] = False
    _task_state["result"] = ""
    assert "无任务" in get_status()


def test_get_status_running():
    _task_state["running"] = True
    assert "执行中" in get_status()
    _task_state["running"] = False


def test_get_status_with_result():
    _task_state["running"] = False
    _task_state["result"] = "task done"
    assert "task done" in get_status()


def test_get_hitl_status_no_request():
    _task_state["hitl_request"] = None
    assert "无待审批" in get_hitl_status()


def test_get_hitl_status_with_request():
    _task_state["hitl_request"] = {"action": "execute_shell", "parameters": {"command": "rm build/"}, "rule": "rm_commands"}
    status = get_hitl_status()
    assert "execute_shell" in status
    assert "rm_commands" in status
    _task_state["hitl_request"] = None


def test_approve_action():
    _task_state["hitl_decision"] = None
    result = approve_action()
    assert "批准" in result
    assert _task_state["hitl_decision"] is True
    _task_state["hitl_decision"] = None


def test_reject_action():
    _task_state["hitl_decision"] = None
    result = reject_action()
    assert "拒绝" in result
    assert _task_state["hitl_decision"] is False
    _task_state["hitl_decision"] = None
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_web.py -v
```

Expected: FAIL.

- [ ] **Step 3: Implement Gradio app**

```python
# src/wise/web/app.py
import threading
import gradio as gr
from wise.config import load_config
from wise.credentials.manager import CredentialManager


_task_state = {"running": False, "result": "", "hitl_request": None, "hitl_decision": None}


def _run_agent(task: str, rules_path: str):
    from wise.agent.loop import AgentLoop
    from wise.llm.qwen import QwenProvider

    config = load_config(rules_path)
    cred = CredentialManager()
    api_key = cred.get_key()
    if not api_key:
        return "Error: No API key configured"

    provider = QwenProvider(api_key=api_key)
    loop = AgentLoop(provider, config, hitl_callback=_hitl_callback)
    result = loop.run(task)
    return result


def _hitl_callback(action_type: str, parameters: dict, rule_name: str) -> bool:
    _task_state["hitl_request"] = {
        "action": action_type,
        "parameters": parameters,
        "rule": rule_name,
    }
    _task_state["hitl_decision"] = None
    while _task_state["hitl_decision"] is None:
        threading.Event().wait(0.5)
    decision = _task_state["hitl_decision"]
    _task_state["hitl_request"] = None
    _task_state["hitl_decision"] = None
    return decision


def submit_task(task: str, rules_path: str):
    if not task.strip():
        return "请输入任务描述"
    _task_state["running"] = True
    _task_state["result"] = ""

    def _worker():
        result = _run_agent(task, rules_path)
        _task_state["result"] = result
        _task_state["running"] = False

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    return "任务已提交，正在执行..."


def get_status():
    if _task_state.get("running"):
        return "执行中..."
    return _task_state.get("result", "无任务")


def get_hitl_status():
    req = _task_state.get("hitl_request")
    if req:
        return f"待审批:\n  动作: {req['action']}\n  参数: {req['parameters']}\n  规则: {req['rule']}"
    return "无待审批请求"


def approve_action():
    _task_state["hitl_decision"] = True
    return "已批准"


def reject_action():
    _task_state["hitl_decision"] = False
    return "已拒绝"


def create_app():
    with gr.Blocks(title="Wise Agent") as app:
        gr.Markdown("# Wise - Coding Agent Harness")

        with gr.Tab("任务"):
            task_input = gr.Textbox(label="任务描述", placeholder="输入任务...")
            rules_input = gr.Textbox(label="规则文件路径", value="wise-rules.yaml")
            submit_btn = gr.Button("提交任务")
            status_output = gr.Textbox(label="执行状态", interactive=False)
            submit_btn.click(submit_task, inputs=[task_input, rules_input], outputs=status_output)
            refresh_btn = gr.Button("刷新状态")
            refresh_btn.click(get_status, outputs=status_output)

        with gr.Tab("审批"):
            hitl_output = gr.Textbox(label="待审批操作", interactive=False)
            refresh_hitl = gr.Button("刷新")
            refresh_hitl.click(get_hitl_status, outputs=hitl_output)
            with gr.Row():
                approve_btn = gr.Button("批准", variant="primary")
                reject_btn = gr.Button("拒绝", variant="stop")
            approve_result = gr.Textbox(label="结果", interactive=False)
            approve_btn.click(approve_action, outputs=approve_result)
            reject_btn.click(reject_action, outputs=approve_result)

        with gr.Tab("日志"):
            gr.Markdown("治理审计日志和会话历史")
            gr.Markdown("通过 `.wise/session_log.jsonl` 查看")

    return app
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_web.py -v
```

Expected: All PASS.

- [ ] **Step 5: Commit**

```bash
git add src/wise/web/ tests/test_web.py
git commit -m "feat: Gradio web UI with task submission and status polling"
```

---

## Task 22: Mechanism Demos

**Files:**
- Create: `tests/test_demos.py`

**Interfaces:**
- Consumes: All governance, feedback, agent components
- Produces: 3 deterministic demo scenarios

- [ ] **Step 1: Write demo tests**

```python
# tests/test_demos.py
from unittest.mock import patch
from wise.governance.pipeline import GovernancePipeline
from wise.agent.loop import AgentLoop
from wise.llm.mock import MockProvider
from wise.models import Action, AgentState
from wise.config import load_config


def test_demo_1_guardrail_blocks_dangerous_command():
    """Demo 1: L2 护栏拦截危险命令"""
    pipeline = GovernancePipeline()
    config = load_config("wise-rules.yaml")
    state = AgentState(task="test")
    action = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L2"
    print(f"\n[Demo 1] 护栏拦截: {result.reason}")


def test_demo_2_feedback_loop_drives_correction(tmp_path):
    """Demo 2: 反馈闭环使 agent 修正行为"""
    test_file = tmp_path / "test_demo.py"
    actions = [
        {"type": "write_file", "parameters": {"path": str(test_file), "content": "def test_a():\n    assert False\n"}},
        {"type": "run_tests", "parameters": {"command": f"pytest {test_file} -v"}},
        {"type": "write_file", "parameters": {"path": str(test_file), "content": "def test_a():\n    assert True\n"}},
        {"type": "run_tests", "parameters": {"command": f"pytest {test_file} -v"}},
        {"type": "task_complete", "parameters": {"result": "Fixed"}},
    ]
    provider = MockProvider(actions)
    config = load_config("wise-rules.yaml")
    loop = AgentLoop(provider, config)
    result = loop.run("Fix the test")
    assert "Fixed" in result or "fix" in result.lower()
    print(f"\n[Demo 2] 反馈修正: agent 在测试失败后修改代码并通过")


def test_demo_3_hitl_rejection_feeds_back():
    """Demo 3: HITL 拒绝后回灌信息给 LLM"""
    pipeline = GovernancePipeline()
    config = load_config("wise-rules.yaml")
    state = AgentState(task="test")
    action = Action(type="execute_shell", parameters={"command": "rm build/"})
    with patch("builtins.input", return_value="n"):
        result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L4"
    assert result.reason == "User rejected"
    print(f"\n[Demo 3] HITL 拒绝: {result.reason}, 信息将回灌给 LLM")
```

- [ ] **Step 2: Run demos**

```bash
pytest tests/test_demos.py -v -s
```

Expected: All 3 demos PASS with printed output.

- [ ] **Step 3: Commit**

```bash
git add tests/test_demos.py
git commit -m "feat: mechanism demos (guardrail block, feedback loop, HITL rejection)"
```

---

## Task 23: Docker and CI/CD

**Files:**
- Create: `Dockerfile`, `.github/workflows/ci.yml`

- [ ] **Step 1: Create Dockerfile**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY pyproject.toml .
COPY wise-rules.yaml .
COPY CONVENTIONS.md .

RUN pip install -e .

EXPOSE 7860

ENTRYPOINT ["wise"]
CMD ["web", "--port", "7860"]
```

- [ ] **Step 2: Create GitHub Actions CI**

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  unit-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: pytest -v
      - run: ruff check src/ tests/
```

- [ ] **Step 3: Verify Docker build**

```bash
docker build -t wise-agent .
docker run --rm wise-agent --help
```

Expected: Docker image builds successfully.

- [ ] **Step 4: Commit**

```bash
git add Dockerfile .github/workflows/ci.yml
git commit -m "feat: Dockerfile and GitHub Actions CI with unit-test job"
```

---

## Task Dependencies and Parallelism

**Sequential (must be done in order):**
- Task 1 → Task 2 → Task 3 (foundation)
- Task 4 → Task 5 (LLM layer)
- Task 9 → Task 10 → Task 11 → Task 12 → Task 13 (governance layers depend on each other)
- Task 16 → Task 17 → Task 18 (agent components)
- Task 19 → Task 20 → Task 21 (entry points)

**Can be parallelized (independent):**
- Tasks 6, 7, 8 (tools) can run in parallel after Task 2
- Task 14 (feedback) can run in parallel after Task 2
- Task 15 (memory) can run in parallel after Task 3
- Task 22 (demos) requires all governance + agent tasks done
- Task 23 (Docker/CI) can be done any time after Task 1

**Recommended order:** 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11 → 12 → 13 → 14 → 15 → 16 → 17 → 18 → 19 → 20 → 21 → 22 → 23
