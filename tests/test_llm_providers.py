# tests/test_llm_providers.py
import json
from unittest.mock import MagicMock, patch

from wise.llm.openai_provider import OpenAIProvider
from wise.llm.qwen import QwenProvider


def _mock_response(content: str):
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "choices": [{"message": {"content": content}}]
    }
    return resp


def test_qwen_provider_returns_raw_string():
    provider = QwenProvider(api_key="test-key", model="qwen-max")
    action_json = json.dumps({"type": "read_file", "parameters": {"path": "foo.py"}})
    with patch("wise.llm.qwen.httpx.post", return_value=_mock_response(action_json)):
        raw = provider.complete([{"role": "user", "content": "read foo"}])
    assert isinstance(raw, str)
    data = json.loads(raw)
    assert data["type"] == "read_file"
    assert data["parameters"]["path"] == "foo.py"


def test_openai_provider_returns_raw_string():
    provider = OpenAIProvider(api_key="test-key", model="gpt-4o")
    action_json = json.dumps({"type": "execute_shell", "parameters": {"command": "ls"}})
    with patch("wise.llm.openai_provider.httpx.post", return_value=_mock_response(action_json)):
        raw = provider.complete([{"role": "user", "content": "list files"}])
    assert isinstance(raw, str)
    data = json.loads(raw)
    assert data["type"] == "execute_shell"
    assert data["parameters"]["command"] == "ls"


def test_qwen_provider_retries_on_failure():
    provider = QwenProvider(api_key="test-key", model="qwen-max", max_retries=2)
    fail_resp = MagicMock()
    fail_resp.status_code = 500
    fail_resp.raise_for_status.side_effect = Exception("server error")
    action_json = json.dumps({"type": "task_complete", "parameters": {"result": "ok"}})
    with patch("wise.llm.qwen.httpx.post", side_effect=[fail_resp, _mock_response(action_json)]):
        raw = provider.complete([{"role": "user", "content": "hi"}])
    data = json.loads(raw)
    assert data["type"] == "task_complete"
