# tests/test_web.py
from wise.web.app import (
    _task_state,
    approve_action,
    create_app,
    get_hitl_status,
    get_status,
    reject_action,
)


def test_create_app_returns_gradio():
    import gradio as gr
    app = create_app()
    assert isinstance(app, gr.Blocks)


def test_get_status_no_task():
    _task_state["running"] = False
    _task_state["result"] = ""
    assert "无任务" in get_status()


def test_get_status_running():
    _task_state["running"] = True
    assert "执行中" in get_status()
    _task_state["running"] = False


def test_get_status_with_result():
    _task_state["running"] = False
    _task_state["result"] = "task done"
    assert "task done" in get_status()


def test_get_hitl_status_no_request():
    _task_state["hitl_request"] = None
    assert "无待审批" in get_hitl_status()


def test_get_hitl_status_with_request():
    _task_state["hitl_request"] = {"action": "execute_shell", "parameters": {"command": "rm build/"}, "rule": "rm_commands"}
    status = get_hitl_status()
    assert "execute_shell" in status
    assert "rm_commands" in status
    _task_state["hitl_request"] = None


def test_approve_action():
    _task_state["hitl_decision"] = None
    result = approve_action()
    assert "批准" in result
    assert _task_state["hitl_decision"] is True
    _task_state["hitl_decision"] = None


def test_reject_action():
    _task_state["hitl_decision"] = None
    result = reject_action()
    assert "拒绝" in result
    assert _task_state["hitl_decision"] is False
    _task_state["hitl_decision"] = None
