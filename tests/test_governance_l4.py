# tests/test_governance_l4.py
from unittest.mock import patch

from wise.governance.l4_hitl import HITLApprover
from wise.models import Action, HITLRule, HITLState

RULES_REQUIRE = [
    HITLRule(name="rm_commands", condition={"command_pattern": r"rm\s+"}),
]

RULES_AUTO = [
    HITLRule(name="pytest", condition={"command_pattern": "pytest"}),
    HITLRule(name="ruff_check", condition={"command_pattern": "ruff check"}),
]


def test_safe_action_pass_through():
    approver = HITLApprover()
    action = Action(type="read_file", parameters={"path": "./src/foo.py"})
    result = approver.check(action, RULES_REQUIRE, RULES_AUTO)
    assert result.passed
    assert approver.state == HITLState.PASS_THROUGH


def test_auto_approve_pytest():
    approver = HITLApprover()
    action = Action(type="execute_shell", parameters={"command": "pytest tests/"})
    result = approver.check(action, RULES_REQUIRE, RULES_AUTO)
    assert result.passed


def test_rm_requires_approval_approved():
    approver = HITLApprover()
    action = Action(type="execute_shell", parameters={"command": "rm build/"})
    with patch("builtins.input", return_value="y"):
        result = approver.check(action, RULES_REQUIRE, RULES_AUTO)
    assert result.passed
    assert approver.state == HITLState.APPROVED


def test_rm_requires_approval_rejected():
    approver = HITLApprover()
    action = Action(type="execute_shell", parameters={"command": "rm build/"})
    with patch("builtins.input", return_value="n"):
        result = approver.check(action, RULES_REQUIRE, RULES_AUTO)
    assert not result.passed
    assert approver.state == HITLState.REJECTED
