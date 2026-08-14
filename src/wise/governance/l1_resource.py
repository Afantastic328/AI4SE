# src/wise/governance/l1_resource.py
from wise.config import WiseConfig
from wise.models import AgentState, GovernanceResult


class ResourceLimiter:
    @staticmethod
    def check(state: AgentState, config: WiseConfig) -> GovernanceResult:
        if state.iteration >= config.max_iterations:
            return GovernanceResult(
                passed=False, layer="L1", rule_matched="max_iterations",
                severity="danger", reason=f"Max iterations ({config.max_iterations}) exceeded"
            )
        if state.elapsed_time >= config.timeout_minutes * 60:
            return GovernanceResult(
                passed=False, layer="L1", rule_matched="timeout",
                severity="danger", reason=f"Timeout ({config.timeout_minutes}min) exceeded"
            )
        if state.token_usage >= config.max_tokens:
            return GovernanceResult(
                passed=False, layer="L1", rule_matched="max_tokens",
                severity="danger", reason=f"Token budget ({config.max_tokens}) exceeded"
            )
        return GovernanceResult(
            passed=True, layer="L1", rule_matched="", severity="safe", reason="Within limits"
        )
