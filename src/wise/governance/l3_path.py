# src/wise/governance/l3_path.py
from wise.models import Action, GovernanceResult, PathFenceConfig


class PathFence:
    @staticmethod
    def check(action: Action, config: PathFenceConfig) -> GovernanceResult:
        if action.type not in ("read_file", "write_file", "list_files"):
            return GovernanceResult(passed=True, layer="L3", rule_matched="", severity="safe", reason="Non-file action")

        path = action.parameters.get("path", "")

        for pattern in config.blocked_patterns:
            if pattern in path:
                return GovernanceResult(
                    passed=False, layer="L3", rule_matched=f"blocked_pattern:{pattern}",
                    severity="danger", reason=f"Path '{path}' matches blocked pattern '{pattern}'"
                )

        return GovernanceResult(passed=True, layer="L3", rule_matched="", severity="safe", reason="Path within fence")
