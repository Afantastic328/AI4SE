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
