# src/wise/governance/pipeline.py
from wise.config import WiseConfig
from wise.governance.l1_resource import ResourceLimiter
from wise.governance.l2_blacklist import CommandBlacklist
from wise.governance.l3_path import PathFence
from wise.governance.l4_hitl import HITLApprover
from wise.models import Action, AgentState, GovernanceResult, HITLState


class GovernancePipeline:
    def __init__(self, hitl_callback=None, audit_tracker=None):
        self.hitl = HITLApprover(hitl_callback=hitl_callback)
        self.audit = audit_tracker
        self.events: list[dict] = []

    def check(self, action: Action, state: AgentState, config: WiseConfig) -> GovernanceResult:
        r1 = ResourceLimiter.check(state, config)
        self.events.append({"layer": "L1", "passed": r1.passed, "rule": r1.rule_matched})
        if self.audit:
            self.audit.record(action, r1)
        if not r1.passed:
            return r1

        r2 = CommandBlacklist.check(action, config.command_blacklist)
        self.events.append({"layer": "L2", "passed": r2.passed, "rule": r2.rule_matched})
        if self.audit:
            self.audit.record(action, r2)
        if not r2.passed:
            return r2

        r3 = PathFence.check(action, config.path_fence)
        self.events.append({"layer": "L3", "passed": r3.passed, "rule": r3.rule_matched})
        if self.audit:
            self.audit.record(action, r3)
        if not r3.passed:
            return r3

        r4 = self.hitl.check(action, config.hitl_require_approval, config.hitl_auto_approve)
        self.events.append({"layer": "L4", "passed": r4.passed, "rule": r4.rule_matched})
        if self.audit:
            hitl_dec = ""
            if self.hitl.state == HITLState.APPROVED:
                hitl_dec = "approved"
            elif self.hitl.state == HITLState.REJECTED:
                hitl_dec = "rejected"
            self.audit.record(action, r4, hitl_decision=hitl_dec)
        return r4
