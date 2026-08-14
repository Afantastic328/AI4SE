# src/wise/governance/l4_hitl.py
import re

from wise.models import Action, GovernanceResult, HITLRule, HITLState


class HITLApprover:
    def __init__(self, hitl_callback=None):
        self.state = HITLState.PASS_THROUGH
        self._hitl_callback = hitl_callback

    def check(
        self,
        action: Action,
        require_rules: list[HITLRule],
        auto_rules: list[HITLRule],
    ) -> GovernanceResult:
        if self._matches_auto(action, auto_rules):
            self.state = HITLState.PASS_THROUGH
            return GovernanceResult(passed=True, layer="L4", rule_matched="auto_approve", severity="safe", reason="Auto-approved")

        matched_rule = self._matches_require(action, require_rules)
        if matched_rule:
            self.state = HITLState.PENDING
            decision = self._ask_user(action, matched_rule)
            if decision:
                self.state = HITLState.APPROVED
                return GovernanceResult(passed=True, layer="L4", rule_matched=matched_rule.name, severity="safe", reason="User approved")
            else:
                self.state = HITLState.REJECTED
                return GovernanceResult(passed=False, layer="L4", rule_matched=matched_rule.name, severity="danger", reason="User rejected")

        self.state = HITLState.PASS_THROUGH
        return GovernanceResult(passed=True, layer="L4", rule_matched="", severity="safe", reason="No HITL rule matched")

    def _matches_auto(self, action: Action, rules: list[HITLRule]) -> bool:
        command = action.parameters.get("command", "")
        for rule in rules:
            cond = rule.condition
            if "command_pattern" in cond and re.search(cond["command_pattern"], command):
                return True
        return False

    def _matches_require(self, action: Action, rules: list[HITLRule]) -> HITLRule | None:
        command = action.parameters.get("command", "")
        path = action.parameters.get("path", "")
        for rule in rules:
            cond = rule.condition
            if "command_pattern" in cond and re.search(cond["command_pattern"], command):
                return rule
            if "file_pattern" in cond and re.search(cond["file_pattern"], path):
                return rule
        return None

    def _ask_user(self, action: Action, rule: HITLRule) -> bool:
        if self._hitl_callback:
            return self._hitl_callback(action.type, action.parameters, rule.name)
        print("\n[WARNING] Agent 请求执行操作:")
        print(f"  动作: {action.type}")
        print(f"  参数: {action.parameters}")
        print(f"  匹配规则: {rule.name}")
        print("\n  [y] 允许执行  [n] 拒绝")
        response = input("> ").strip().lower()
        return response in ("y", "yes")
