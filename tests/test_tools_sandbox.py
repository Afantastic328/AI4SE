# tests/test_tools_sandbox.py
import os
import sys

from wise.tools.sandbox import SandboxExecutor


def test_sandbox_basic_command(tmp_path):
    sandbox = SandboxExecutor(project_root=str(tmp_path))
    result = sandbox.execute("echo hello")
    assert result["exit_code"] == 0
    assert "hello" in result["stdout"]


def test_sandbox_restricts_working_directory(tmp_path):
    sandbox = SandboxExecutor(project_root=str(tmp_path))
    cmd = "cd" if sys.platform == "win32" else "pwd"
    result = sandbox.execute(cmd)
    assert result["exit_code"] == 0
    assert str(tmp_path) in result["stdout"].strip() or os.path.basename(str(tmp_path)) in result["stdout"].strip()


def test_sandbox_blocks_absolute_path_outside_project(tmp_path):
    sandbox = SandboxExecutor(project_root=str(tmp_path))
    result = sandbox.execute("type /etc/passwd")
    assert result["exit_code"] != 0


def test_sandbox_blocks_ls_etc(tmp_path):
    sandbox = SandboxExecutor(project_root=str(tmp_path))
    result = sandbox.execute("dir /etc/")
    assert result["exit_code"] != 0


def test_sandbox_allows_relative_paths(tmp_path):
    (tmp_path / "test.txt").write_text("hello")
    sandbox = SandboxExecutor(project_root=str(tmp_path))
    cmd = "type test.txt" if sys.platform == "win32" else "cat test.txt"
    result = sandbox.execute(cmd)
    assert result["exit_code"] == 0
    assert "hello" in result["stdout"]


def test_sandbox_strips_dangerous_env_vars(tmp_path):
    sandbox = SandboxExecutor(project_root=str(tmp_path))
    cmd = "echo %WISE_API_KEY%" if sys.platform == "win32" else "echo $WISE_API_KEY"
    result = sandbox.execute(cmd)
    assert result["exit_code"] == 0
    assert "sk-" not in result["stdout"]


def test_sandbox_preserves_extra_env_vars(tmp_path):
    sandbox = SandboxExecutor(project_root=str(tmp_path), extra_env={"MY_VAR": "hello"})
    cmd = "echo %MY_VAR%" if sys.platform == "win32" else "echo $MY_VAR"
    result = sandbox.execute(cmd)
    assert result["exit_code"] == 0
    assert "hello" in result["stdout"]


def test_sandbox_timeout(tmp_path):
    sandbox = SandboxExecutor(project_root=str(tmp_path))
    cmd = "ping -n 10 127.0.0.1" if sys.platform == "win32" else "sleep 10"
    result = sandbox.execute(cmd, timeout=1)
    assert result["exit_code"] == -1
    assert "timeout" in result["stderr"].lower() or "timed out" in result["stderr"].lower()


def test_sandbox_blocks_path_with_dotdot(tmp_path):
    sandbox = SandboxExecutor(project_root=str(tmp_path))
    result = sandbox.execute("cat ../../etc/passwd")
    assert result["exit_code"] != 0
    assert "not allowed" in result["stderr"].lower()
