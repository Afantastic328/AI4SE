# tests/test_governance_l1.py
from wise.config import WiseConfig
from wise.governance.l1_resource import ResourceLimiter
from wise.models import AgentState


def test_within_limits():
    state = AgentState(task="test", iteration=5, elapsed_time=60.0, token_usage=1000)
    config = WiseConfig(max_iterations=20, timeout_minutes=30, max_tokens=100000)
    result = ResourceLimiter.check(state, config)
    assert result.passed


def test_max_iterations_exceeded():
    state = AgentState(task="test", iteration=20, elapsed_time=60.0, token_usage=1000)
    config = WiseConfig(max_iterations=20)
    result = ResourceLimiter.check(state, config)
    assert not result.passed
    assert result.layer == "L1"
    assert "iteration" in result.reason.lower()


def test_timeout_exceeded():
    state = AgentState(task="test", iteration=5, elapsed_time=1801.0, token_usage=1000)
    config = WiseConfig(timeout_minutes=30)
    result = ResourceLimiter.check(state, config)
    assert not result.passed
    assert result.layer == "L1"


def test_token_budget_exceeded():
    state = AgentState(task="test", iteration=5, elapsed_time=60.0, token_usage=100001)
    config = WiseConfig(max_tokens=100000)
    result = ResourceLimiter.check(state, config)
    assert not result.passed
