# tests/test_tools_registry.py
from wise.models import Action
from wise.tools.registry import ToolRegistry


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
