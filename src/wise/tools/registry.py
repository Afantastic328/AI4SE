# src/wise/tools/registry.py
from wise.models import Action
from wise.tools.file_ops import list_files, read_file, write_file
from wise.tools.meta import ask_human, report_to_user, task_complete
from wise.tools.shell import execute_shell
from wise.tools.testing import run_tests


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
