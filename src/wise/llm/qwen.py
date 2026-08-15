# src/wise/llm/qwen.py
import os
import time

import httpx

from wise.llm.base import LLMProvider


class QwenProvider(LLMProvider):
    BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    def __init__(self, api_key: str, model: str = "qwen-max", max_retries: int = 3, base_url: str = ""):
        self.api_key = api_key
        self.model = os.environ.get("WISE_LLM_MODEL", model)
        self.max_retries = max_retries
        self.base_url = base_url or os.environ.get("WISE_LLM_BASE_URL", self.BASE_URL)

    def complete(self, messages: list[dict]) -> str:
        for attempt in range(self.max_retries):
            try:
                resp = httpx.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={"model": self.model, "messages": messages},
                    timeout=30.0,
                )
                resp.raise_for_status()
                data = resp.json()
                self.last_token_usage = data.get("usage", {}).get("total_tokens", 0)
                content = data["choices"][0]["message"]["content"]
                return content
            except Exception:
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise
        raise RuntimeError("QwenProvider: max retries exceeded")
