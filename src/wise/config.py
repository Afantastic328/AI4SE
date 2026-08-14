# src/wise/config.py
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from wise.models import BlacklistRule, HITLRule, PathFenceConfig


@dataclass
class WiseConfig:
    # Resource limits
    max_iterations: int = 20
    timeout_minutes: int = 30
    max_tokens: int = 100000
    max_no_progress: int = 3

    # Governance rules
    command_blacklist: list[BlacklistRule] = field(default_factory=list)
    path_fence: PathFenceConfig = field(default_factory=PathFenceConfig)
    hitl_require_approval: list[HITLRule] = field(default_factory=list)
    hitl_auto_approve: list[HITLRule] = field(default_factory=list)

    # Feedback commands
    test_command: str = "pytest -v"
    lint_command: str = "ruff check ."
    typecheck_command: str = "mypy src/"

    # Memory
    conventions_file: str = "CONVENTIONS.md"
    session_log: str = ".wise/session_log.jsonl"
    max_context_tokens: int = 8000
    window_size: int = 20

    # Config path
    rules_path: str = "wise-rules.yaml"


def load_config(path: str) -> WiseConfig:
    p = Path(path)
    if not p.exists():
        return WiseConfig()
    with open(p, encoding="utf-8") as f:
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
