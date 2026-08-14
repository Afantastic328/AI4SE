# tests/test_memory.py
import json

from wise.config import WiseConfig
from wise.memory.manager import MemoryManager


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
