# tests/test_config.py
from wise.config import WiseConfig, load_config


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
        condition: { command_pattern: "rm\\\\s+" }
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
