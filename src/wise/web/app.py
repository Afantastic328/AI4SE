# src/wise/web/app.py
import threading

import gradio as gr

from wise.config import load_config
from wise.credentials.manager import CredentialManager

_task_state = {"running": False, "result": "", "hitl_request": None, "hitl_decision": None}


def _run_agent(task: str, rules_path: str):
    from wise.agent.loop import AgentLoop
    from wise.llm.qwen import QwenProvider

    config = load_config(rules_path)
    cred = CredentialManager()
    api_key = cred.get_key()
    if not api_key:
        return "Error: No API key configured"

    provider = QwenProvider(api_key=api_key)
    loop = AgentLoop(provider, config, hitl_callback=_hitl_callback)
    result = loop.run(task)
    return result


def _hitl_callback(action_type: str, parameters: dict, rule_name: str) -> bool:
    _task_state["hitl_request"] = {
        "action": action_type,
        "parameters": parameters,
        "rule": rule_name,
    }
    _task_state["hitl_decision"] = None
    while _task_state["hitl_decision"] is None:
        threading.Event().wait(0.5)
    decision = _task_state["hitl_decision"]
    _task_state["hitl_request"] = None
    _task_state["hitl_decision"] = None
    return decision


def submit_task(task: str, rules_path: str):
    if not task.strip():
        return "请输入任务描述"
    _task_state["running"] = True
    _task_state["result"] = ""

    def _worker():
        result = _run_agent(task, rules_path)
        _task_state["result"] = result
        _task_state["running"] = False

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    return "任务已提交，正在执行..."


def get_status():
    if _task_state.get("running"):
        return "执行中..."
    result = _task_state.get("result", "")
    if not result:
        return "无任务"
    return result


def get_hitl_status():
    req = _task_state.get("hitl_request")
    if req:
        return f"待审批:\n  动作: {req['action']}\n  参数: {req['parameters']}\n  规则: {req['rule']}"
    return "无待审批请求"


def approve_action():
    _task_state["hitl_decision"] = True
    return "已批准"


def reject_action():
    _task_state["hitl_decision"] = False
    return "已拒绝"


def create_app():
    with gr.Blocks(title="Wise Agent") as app:
        gr.Markdown("# Wise - Coding Agent Harness")

        with gr.Tab("任务"):
            task_input = gr.Textbox(label="任务描述", placeholder="输入任务...")
            rules_input = gr.Textbox(label="规则文件路径", value="wise-rules.yaml")
            submit_btn = gr.Button("提交任务")
            status_output = gr.Textbox(label="执行状态", interactive=False)
            submit_btn.click(submit_task, inputs=[task_input, rules_input], outputs=status_output)
            refresh_btn = gr.Button("刷新状态")
            refresh_btn.click(get_status, outputs=status_output)

        with gr.Tab("审批"):
            hitl_output = gr.Textbox(label="待审批操作", interactive=False)
            refresh_hitl = gr.Button("刷新")
            refresh_hitl.click(get_hitl_status, outputs=hitl_output)
            with gr.Row():
                approve_btn = gr.Button("批准", variant="primary")
                reject_btn = gr.Button("拒绝", variant="stop")
            approve_result = gr.Textbox(label="结果", interactive=False)
            approve_btn.click(approve_action, outputs=approve_result)
            reject_btn.click(reject_action, outputs=approve_result)

        with gr.Tab("日志"):
            gr.Markdown("治理审计日志和会话历史")
            gr.Markdown("通过 `.wise/session_log.jsonl` 查看")

    return app
