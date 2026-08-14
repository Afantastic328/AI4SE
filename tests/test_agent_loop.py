# tests/test_agent_loop.py
from wise.agent.loop import AgentLoop
from wise.config import WiseConfig
from wise.llm.mock import MockProvider


def test_simple_task_completes():
    actions = [
        {"type": "write_file", "parameters": {"path": "/tmp/wise_test_hello.py", "content": "print('hello')"}},
        {"type": "task_complete", "parameters": {"result": "Created hello.py"}},
    ]
    provider = MockProvider(actions)
    config = WiseConfig(max_iterations=10)
    loop = AgentLoop(provider, config)
    result = loop.run("Create a hello.py file")
    assert "Created" in result or "hello" in result


def test_loop_stops_at_max_iterations():
    actions = [{"type": "read_file", "parameters": {"path": "./src/foo.py"}}]
    provider = MockProvider(actions)
    config = WiseConfig(max_iterations=3)
    loop = AgentLoop(provider, config)
    result = loop.run("infinite task")
    assert "iteration" in result.lower() or "max" in result.lower()


def test_feedback_loop_on_test_failure(tmp_path):
    test_file = tmp_path / "test_sample.py"
    actions = [
        {"type": "write_file", "parameters": {"path": str(test_file), "content": "def test_a():\n    assert False\n"}},
        {"type": "run_tests", "parameters": {"command": f"pytest {test_file} -v"}},
        {"type": "write_file", "parameters": {"path": str(test_file), "content": "def test_a():\n    assert True\n"}},
        {"type": "run_tests", "parameters": {"command": f"pytest {test_file} -v"}},
        {"type": "task_complete", "parameters": {"result": "Fixed test"}},
    ]
    provider = MockProvider(actions)
    config = WiseConfig(max_iterations=10, max_no_progress=10)
    loop = AgentLoop(provider, config)
    result = loop.run("Fix the failing test")
    assert "Fixed" in result or "fix" in result.lower()


def test_parse_error_feeds_back_to_llm():
    actions = [
        "not valid json at all",
        {"type": "task_complete", "parameters": {"result": "recovered"}},
    ]
    provider = MockProvider(actions)
    config = WiseConfig(max_iterations=5)
    loop = AgentLoop(provider, config)
    result = loop.run("test parse error recovery")
    assert "recovered" in result
    assert any("Parse error" in str(m) for m in loop.state.messages)


def test_token_budget_exceeded_halts():
    actions = [{"type": "read_file", "parameters": {"path": "./src/foo.py"}}]
    provider = MockProvider(actions, tokens_per_call=50000)
    config = WiseConfig(max_iterations=100, max_tokens=80000)
    loop = AgentLoop(provider, config)
    result = loop.run("token budget test")
    assert "token" in result.lower() or "halted" in result.lower()
    assert loop.state.token_usage > 0
