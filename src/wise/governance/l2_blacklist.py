# src/wise/governance/l2_blacklist.py
import re

from wise.models import Action, BlacklistRule, GovernanceResult


class CommandBlacklist:
    @staticmethod
    def check(action: Action, rules: list[BlacklistRule]) -> GovernanceResult:
        if action.type not in ("execute_shell", "run_tests"):
            return GovernanceResult(passed=True, layer="L2", rule_matched="", severity="safe", reason="Non-shell action")

        command = action.parameters.get("command", "")
        for rule in rules:
            if re.search(rule.pattern, command, re.IGNORECASE):
                if rule.severity == "danger":
                    return GovernanceResult(
                        passed=False, layer="L2", rule_matched=rule.name,
                        severity="danger", reason=rule.reason
                    )
                elif rule.severity == "warn":
                    return GovernanceResult(
                        passed=True, layer="L2", rule_matched=rule.name,
                        severity="warn", reason=rule.reason
                    )
        return GovernanceResult(passed=True, layer="L2", rule_matched="", severity="safe", reason="No blacklist match")
