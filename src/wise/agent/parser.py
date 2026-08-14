# src/wise/agent/parser.py
import json
import re

from wise.models import Action


class ActionParser:
    @staticmethod
    def parse(raw: str) -> Action:
        cleaned = raw.strip()
        fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", cleaned, re.DOTALL)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}") from e
        if "type" not in data:
            raise ValueError("Missing 'type' field in action")
        return Action(
            type=data["type"],
            parameters=data.get("parameters", {}),
            raw_response=raw,
        )
