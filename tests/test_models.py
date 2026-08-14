# tests/test_models.py
from wise.models import (
    Action,
    BlacklistRule,
    GovernanceResult,
    HaltDecision,
    HITLRule,
    HITLState,
    ProgressSignature,
    TestResult,
)


def test_action_creation():
    a = Action(type="read_file", parameters={"path": "foo.py"}, raw_response='{"type":"read_file"}')
    assert a.type == "read_file"
    assert a.parameters["path"] == "foo.py"


def test_governance_result_blocked():
    r = GovernanceResult(passed=False, layer="L2", rule_matched="rm_rf", severity="danger", reason="blocked")
    assert not r.passed
    assert r.layer == "L2"


def test_hitl_state_enum():
    assert HITLState.PASS_THROUGH.value == "pass_through"
    assert HITLState.PENDING.value == "pending"
    assert HITLState.APPROVED.value == "approved"
    assert HITLState.REJECTED.value == "rejected"


def test_halt_decision_with_feedback():
    h = HaltDecision(done=False, feedback_override="测试未通过")
    assert not h.done
    assert h.feedback_override == "测试未通过"


def test_progress_signature_equality():
    p1 = ProgressSignature(files_hash="abc", test_status="pass")
    p2 = ProgressSignature(files_hash="abc", test_status="pass")
    assert p1 == p2


def test_blacklist_rule():
    r = BlacklistRule(name="rm_root", pattern=r"rm\s+-rf\s+/", severity="danger", reason="禁止删除根目录")
    assert r.severity == "danger"


def test_hitl_rule():
    r = HITLRule(name="rm_commands", condition={"command_pattern": r"rm\s+"})
    assert r.condition["command_pattern"] == r"rm\s+"


def test_test_result():
    t = TestResult(passed=False, total=5, failed=2, failures=[{"name": "test_a", "error": "assertion"}])
    assert t.has_failures
    assert t.failed_tests == ["test_a"]
