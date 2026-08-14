# tests/test_llm_base.py
import json

import pytest

from wise.llm.base import LLMProvider
from wise.llm.mock import MockProvider


def test_mock_provider_returns_raw_string():
    actions = [
        {"type": "write_file", "parameters": {"path": "a.py", "content": "x=1"}},
        {"type": "task_complete", "parameters": {"result": "done"}},
    ]
    provider = MockProvider(actions)
    raw1 = provider.complete([{"role": "user", "content": "hi"}])
    assert isinstance(raw1, str)
    data1 = json.loads(raw1)
    assert data1["type"] == "write_file"

    raw2 = provider.complete([{"role": "user", "content": "hi"}])
    data2 = json.loads(raw2)
    assert data2["type"] == "task_complete"


def test_mock_provider_loops_when_exhausted():
    actions = [{"type": "task_complete", "parameters": {"result": "done"}}]
    provider = MockProvider(actions)
    provider.complete([])
    raw = provider.complete([])  # should loop back to first action
    data = json.loads(raw)
    assert data["type"] == "task_complete"


def test_llm_provider_is_abstract():
    with pytest.raises(TypeError):
        LLMProvider()  # type: ignore


def test_mock_provider_reports_token_usage():
    actions = [{"type": "task_complete", "parameters": {"result": "done"}}]
    provider = MockProvider(actions, tokens_per_call=500)
    provider.complete([])
    assert provider.last_token_usage == 500


def test_mock_provider_default_tokens():
    actions = [{"type": "task_complete", "parameters": {"result": "done"}}]
    provider = MockProvider(actions)
    provider.complete([])
    assert provider.last_token_usage == 100
