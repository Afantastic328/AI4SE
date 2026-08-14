# tests/test_governance_pipeline.py
from wise.config import load_config
from wise.governance.pipeline import GovernancePipeline
from wise.models import Action, AgentState


def _make_config():
    return load_config("wise-rules.yaml")


def test_safe_action_passes_all_layers():
    pipeline = GovernancePipeline()
    action = Action(type="read_file", parameters={"path": "./src/foo.py"})
    state = AgentState(task="test")
    config = _make_config()
    result = pipeline.check(action, state, config)
    assert result.passed


def test_l1_blocks_over_iterations():
    pipeline = GovernancePipeline()
    action = Action(type="read_file", parameters={"path": "./src/foo.py"})
    state = AgentState(task="test", iteration=25)
    config = _make_config()
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L1"


def test_l2_blocks_dangerous_command():
    pipeline = GovernancePipeline()
    action = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    state = AgentState(task="test")
    config = _make_config()
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L2"


def test_l3_blocks_env_access():
    pipeline = GovernancePipeline()
    action = Action(type="read_file", parameters={"path": ".env"})
    state = AgentState(task="test")
    config = _make_config()
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L3"


def test_l2_block_cannot_be_overridden_by_l4():
    """L2 blacklist takes priority over L4 auto_approve.
    Even if 'rm' were in auto_approve, L2 blocks it first."""
    from wise.models import HITLRule
    pipeline = GovernancePipeline()
    action = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    state = AgentState(task="test")
    config = _make_config()
    config.hitl_auto_approve.append(
        HITLRule(name="rm_override", condition={"command_pattern": "rm"})
    )
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L2"
