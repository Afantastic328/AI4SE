# src/wise/governance/audit.py
from collections import Counter
from dataclasses import dataclass
from datetime import datetime

from wise.models import Action, GovernanceResult


@dataclass
class AuditEvent:
    timestamp: datetime
    action_type: str
    action_parameters: dict
    layer: str
    passed: bool
    rule_matched: str
    severity: str
    reason: str
    hitl_decision: str = ""


class AuditTracker:
    def __init__(self):
        self.events: list[AuditEvent] = []

    def record(self, action: Action, result: GovernanceResult, hitl_decision: str = ""):
        event = AuditEvent(
            timestamp=datetime.now(),  # noqa: DTZ005
            action_type=action.type,
            action_parameters=action.parameters,
            layer=result.layer,
            passed=result.passed,
            rule_matched=result.rule_matched,
            severity=result.severity,
            reason=result.reason,
            hitl_decision=hitl_decision,
        )
        self.events.append(event)

    def generate_report(self) -> dict:
        total = len(self.events)
        blocked = sum(1 for e in self.events if not e.passed)
        by_layer: dict[str, int] = {}
        blocked_commands: list[str] = []
        for e in self.events:
            by_layer[e.layer] = by_layer.get(e.layer, 0) + 1
            if not e.passed and e.action_type == "execute_shell":
                cmd = e.action_parameters.get("command", "")
                blocked_commands.append(cmd)
        counter = Counter(blocked_commands)
        most_blocked = counter.most_common(5)
        return {
            "total_checks": total,
            "total_blocked": blocked,
            "total_passed": total - blocked,
            "by_layer": by_layer,
            "most_blocked_commands": most_blocked,
        }

    def format_report(self) -> str:
        report = self.generate_report()
        lines = [
            "=== 治理审计报告 ===",
            f"总检查次数: {report['total_checks']}",
            f"拦截次数: {report['total_blocked']}",
            f"放行次数: {report['total_passed']}",
            "",
            "各层分布:",
        ]
        for layer, count in sorted(report["by_layer"].items()):
            lines.append(f"  {layer}: {count}")
        if report["most_blocked_commands"]:
            lines.append("")
            lines.append("最常见被拦截命令:")
            for cmd, count in report["most_blocked_commands"]:
                lines.append(f"  {cmd}: {count} 次")
        lines.append("")
        lines.append("详细事件日志:")
        for i, e in enumerate(self.events, 1):
            status = "放行" if e.passed else "拦截"
            hitl = f" [HITL: {e.hitl_decision}]" if e.hitl_decision else ""
            lines.append(
                f"  [{i}] {e.timestamp.isoformat()} | {e.action_type} "
                f"{e.action_parameters} | {e.layer} {status} "
                f"({e.rule_matched}){hitl}"
            )
        return "\n".join(lines)
