# src/wise/llm/base.py
from abc import ABC, abstractmethod


class LLMProvider(ABC):
    last_token_usage: int = 0

    @abstractmethod
    def complete(self, messages: list[dict]) -> str:
        """Returns raw text response from LLM (JSON string).
        Sets self.last_token_usage to the token count of this call."""
        ...
