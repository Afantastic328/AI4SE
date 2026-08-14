# tests/test_tools_shell.py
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
    import sys
    cmd = "ping -n 10 127.0.0.1" if sys.platform == "win32" else "sleep 10"
    result = execute_shell(cmd, timeout=1)
    assert result["exit_code"] == -1
    assert "timeout" in result["stderr"].lower() or "timed out" in result["stderr"].lower()


def test_run_tests_parses_pytest(tmp_path):
    import sys
    test_file = tmp_path / "test_sample.py"
    test_file.write_text("def test_pass():\n    assert True\n")
    python = sys.executable
    result = run_tests(f"{python} -m pytest {test_file} -v")
    assert result.passed
    assert result.total >= 1
