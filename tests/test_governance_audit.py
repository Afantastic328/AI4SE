# tests/test_governance_audit.py
from datetime import datetime

from wise.governance.audit import AuditTracker
from wise.models import Action, GovernanceResult


def test_audit_records_event():
    tracker = AuditTracker()
    action = Action(type="execute_shell", parameters={"command": "pytest"})
    result = GovernanceResult(passed=True, layer="L2", rule_matched="", severity="safe", reason="No match")
    tracker.record(action, result)
    assert len(tracker.events) == 1
    assert tracker.events[0].action_type == "execute_shell"
    assert tracker.events[0].layer == "L2"
    assert tracker.events[0].passed is True
    assert isinstance(tracker.events[0].timestamp, datetime)


def test_audit_records_multiple_events():
    tracker = AuditTracker()
    a1 = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    r1 = GovernanceResult(passed=False, layer="L2", rule_matched="rm_root", severity="danger", reason="blocked")
    a2 = Action(type="read_file", parameters={"path": "foo.py"})
    r2 = GovernanceResult(passed=True, layer="L3", rule_matched="", severity="safe", reason="ok")
    tracker.record(a1, r1)
    tracker.record(a2, r2)
    assert len(tracker.events) == 2


def test_audit_records_hitl_decision():
    tracker = AuditTracker()
    action = Action(type="execute_shell", parameters={"command": "rm build/"})
    result = GovernanceResult(passed=False, layer="L4", rule_matched="rm_commands", severity="danger", reason="User rejected")
    tracker.record(action, result, hitl_decision="rejected")
    assert tracker.events[0].hitl_decision == "rejected"


def test_audit_report_total_counts():
    tracker = AuditTracker()
    for cmd, passed, layer in [
        ("rm -rf /", False, "L2"),
        ("pytest", True, "L4"),
        ("sudo apt", False, "L2"),
        ("echo hi", True, "L2"),
        ("rm build/", False, "L4"),
    ]:
        action = Action(type="execute_shell", parameters={"command": cmd})
        result = GovernanceResult(
            passed=passed, layer=layer,
            rule_matched="test" if not passed else "",
            severity="danger" if not passed else "safe",
            reason="test",
        )
        tracker.record(action, result)
    report = tracker.generate_report()
    assert report["total_checks"] == 5
    assert report["total_blocked"] == 3
    assert report["total_passed"] == 2


def test_audit_report_layer_distribution():
    tracker = AuditTracker()
    for layer in ["L1", "L2", "L2", "L3", "L4"]:
        action = Action(type="execute_shell", parameters={"command": "test"})
        result = GovernanceResult(passed=True, layer=layer, rule_matched="", severity="safe", reason="ok")
        tracker.record(action, result)
    report = tracker.generate_report()
    assert report["by_layer"]["L1"] == 1
    assert report["by_layer"]["L2"] == 2
    assert report["by_layer"]["L3"] == 1
    assert report["by_layer"]["L4"] == 1


def test_audit_report_most_blocked_commands():
    tracker = AuditTracker()
    for cmd in ["rm -rf /", "rm -rf /", "sudo apt", "rm -rf /", "sudo apt"]:
        action = Action(type="execute_shell", parameters={"command": cmd})
        result = GovernanceResult(passed=False, layer="L2", rule_matched="test", severity="danger", reason="blocked")
        tracker.record(action, result)
    report = tracker.generate_report()
    top = report["most_blocked_commands"]
    assert top[0][0] == "rm -rf /"
    assert top[0][1] == 3
    assert top[1][0] == "sudo apt"
    assert top[1][1] == 2


def test_audit_report_empty_tracker():
    tracker = AuditTracker()
    report = tracker.generate_report()
    assert report["total_checks"] == 0
    assert report["total_blocked"] == 0
    assert report["most_blocked_commands"] == []


def test_audit_format_report():
    tracker = AuditTracker()
    action = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    result = GovernanceResult(passed=False, layer="L2", rule_matched="rm_root", severity="danger", reason="blocked")
    tracker.record(action, result)
    text = tracker.format_report()
    assert "rm -rf /" in text
    assert "L2" in text
    assert "blocked" in text.lower() or "拦截" in text
