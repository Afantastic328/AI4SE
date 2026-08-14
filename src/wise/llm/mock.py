# src/wise/llm/mock.py
import json

from wise.llm.base import LLMProvider


class MockProvider(LLMProvider):
    def __init__(self, actions: list[dict | str], tokens_per_call: int = 100):
        self._actions = actions
        self._index = 0
        self._tokens_per_call = tokens_per_call

    def complete(self, messages: list[dict]) -> str:
        self.last_token_usage = self._tokens_per_call
        if not self._actions:
            return json.dumps({"type": "task_complete", "parameters": {"result": "no actions"}})
        action = self._actions[self._index % len(self._actions)]
        self._index += 1
        if isinstance(action, str):
            return action
        return json.dumps(action)
