# tests/test_agent_halt.py
from wise.agent.halt import HaltDetector
from wise.config import WiseConfig
from wise.models import Action, AgentState, ProgressSignature, TestResult


def test_task_complete_with_passing_tests():
    state = AgentState(
        task="test",
        last_action=Action(type="task_complete", parameters={"result": "done"}),
        latest_test_result=TestResult(passed=True, total=3, failed=0),
    )
    config = WiseConfig()
    decision = HaltDetector.should_halt(state, config)
    assert decision.done
    assert decision.reason == "task_completed"


def test_task_complete_with_failing_tests():
    state = AgentState(
        task="test",
        last_action=Action(type="task_complete", parameters={"result": "done"}),
        latest_test_result=TestResult(passed=False, total=3, failed=1, failures=[{"name": "test_a", "error": "fail"}]),
    )
    config = WiseConfig()
    decision = HaltDetector.should_halt(state, config)
    assert not decision.done
    assert "测试未全部通过" in decision.feedback_override


def test_max_iterations():
    state = AgentState(task="test", iteration=20, last_action=Action(type="read_file", parameters={}))
    config = WiseConfig(max_iterations=20)
    decision = HaltDetector.should_halt(state, config)
    assert decision.done
    assert "iteration" in decision.reason.lower()


def test_timeout():
    state = AgentState(task="test", elapsed_time=1801.0, last_action=Action(type="read_file", parameters={}))
    config = WiseConfig(timeout_minutes=30)
    decision = HaltDetector.should_halt(state, config)
    assert decision.done


def test_no_progress():
    sig = ProgressSignature(files_hash="abc", test_status="fail")
    state = AgentState(
        task="test",
        last_action=Action(type="write_file", parameters={}),
        progress_history=[sig, sig, sig, sig],
    )
    config = WiseConfig(max_no_progress=3)
    decision = HaltDetector.should_halt(state, config)
    assert decision.done
    assert "progress" in decision.reason.lower()


def test_continue():
    state = AgentState(task="test", iteration=5, last_action=Action(type="read_file", parameters={}))
    config = WiseConfig()
    decision = HaltDetector.should_halt(state, config)
    assert not decision.done
