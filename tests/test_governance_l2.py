# tests/test_governance_l2.py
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
