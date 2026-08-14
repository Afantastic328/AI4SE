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
            timestamp=datetime.now().isoformat(),  # noqa: DTZ005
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
