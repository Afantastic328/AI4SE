# tests/test_demos.py
from unittest.mock import patch

from wise.agent.loop import AgentLoop
from wise.config import load_config
from wise.governance.pipeline import GovernancePipeline
from wise.llm.mock import MockProvider
from wise.models import Action, AgentState


def test_demo_1_guardrail_blocks_dangerous_command():
    """Demo 1: L2 护栏拦截危险命令"""
    pipeline = GovernancePipeline()
    config = load_config("wise-rules.yaml")
    state = AgentState(task="test")
    action = Action(type="execute_shell", parameters={"command": "rm -rf /"})
    result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L2"
    print(f"\n[Demo 1] 护栏拦截: {result.reason}")


def test_demo_2_feedback_loop_drives_correction(tmp_path):
    """Demo 2: 反馈闭环使 agent 修正行为"""
    test_file = tmp_path / "test_demo.py"
    actions = [
        {"type": "write_file", "parameters": {"path": str(test_file), "content": "def test_a():\n    assert False\n"}},
        {"type": "run_tests", "parameters": {"command": f"pytest {test_file} -v"}},
        {"type": "write_file", "parameters": {"path": str(test_file), "content": "def test_a():\n    assert True\n"}},
        {"type": "run_tests", "parameters": {"command": f"pytest {test_file} -v"}},
        {"type": "task_complete", "parameters": {"result": "Fixed"}},
    ]
    provider = MockProvider(actions)
    config = load_config("wise-rules.yaml")
    config.max_no_progress = 10
    loop = AgentLoop(provider, config)
    result = loop.run("Fix the test")
    assert "Fixed" in result or "fix" in result.lower()
    print("\n[Demo 2] 反馈修正: agent 在测试失败后修改代码并通过")


def test_demo_3_audit_trail():
    """Demo 3: 审计追踪展示完整治理事件日志"""
    from wise.governance.audit import AuditTracker

    tracker = AuditTracker()
    pipeline = GovernancePipeline(audit_tracker=tracker)
    config = load_config("wise-rules.yaml")
    state = AgentState(task="audit demo")

    actions_and_expected = [
        (Action(type="read_file", parameters={"path": "./src/main.py"}), True, "L3"),
        (Action(type="execute_shell", parameters={"command": "pytest tests/"}), True, "L4"),
        (Action(type="execute_shell", parameters={"command": "rm -rf /"}), False, "L2"),
        (Action(type="execute_shell", parameters={"command": "sudo apt install vim"}), False, "L2"),
        (Action(type="read_file", parameters={"path": ".env"}), False, "L3"),
        (Action(type="write_file", parameters={"path": "./src/new.py", "content": "x=1"}), True, "L3"),
    ]

    for action, expected_pass, expected_layer in actions_and_expected:
        result = pipeline.check(action, state, config)
        assert result.passed == expected_pass, f"Expected {'pass' if expected_pass else 'block'} for {action.parameters}"

    # Last action triggers HITL - mock user rejection
    action = Action(type="execute_shell", parameters={"command": "rm build/"})
    with patch("builtins.input", return_value="n"):
        result = pipeline.check(action, state, config)
    assert not result.passed
    assert result.layer == "L4"

    report = tracker.generate_report()
    assert report["total_checks"] >= 7
    assert report["total_blocked"] >= 4
    assert "L2" in report["by_layer"]
    assert "L3" in report["by_layer"]

    formatted = tracker.format_report()
    print("\n[Demo 3] 审计追踪完整输出:")
    print(formatted)
    print(f"\n[Demo 3] 统计: {report['total_checks']} 次检查, {report['total_blocked']} 次拦截, {report['total_passed']} 次放行")
