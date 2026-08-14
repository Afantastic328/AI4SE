# src/wise/agent/loop.py
import hashlib
import re as _re
import time

from wise.agent.halt import HaltDetector
from wise.agent.parser import ActionParser
from wise.config import WiseConfig
from wise.feedback.collector import FeedbackCollector
from wise.governance.pipeline import GovernancePipeline
from wise.llm.base import LLMProvider
from wise.memory.manager import MemoryManager
from wise.models import Action, AgentState, ProgressSignature, TestResult
from wise.tools.registry import ToolRegistry


class AgentLoop:
    def __init__(self, provider: LLMProvider, config: WiseConfig, hitl_callback=None):
        self.provider = provider
        self.config = config
        self.tools = ToolRegistry()
        self.governance = GovernancePipeline(hitl_callback=hitl_callback)
        self.feedback = FeedbackCollector()
        self.memory = MemoryManager(config)
        self.state = AgentState(task="")

    def run(self, task: str) -> str:
        self.state = AgentState(task=task)
        context = self.memory.get_context()
        system_msg = f"You are a coding agent. Complete the task step by step.\n\nProject conventions:\n{context}\n\nRespond with a JSON action: {{\"type\": \"<tool>\", \"parameters\": {{...}}}}\nAvailable tools: {self.tools.list_tools()}\nWhen done, use task_complete."
        self.state.messages = [{"role": "system", "content": system_msg}, {"role": "user", "content": task}]
        start_time = time.time()

        while True:
            self.state.iteration += 1
            self.state.elapsed_time = time.time() - start_time

            self.memory.truncate_if_needed(self.state.messages)
            raw = self.provider.complete(self.state.messages)
            self.state.token_usage += self.provider.last_token_usage

            try:
                action = ActionParser.parse(raw)
            except ValueError as e:
                self.state.messages.append({"role": "user", "content": f"Parse error: {e}. Please respond with valid JSON."})
                continue

            self.state.last_action = action
            gov_result = self.governance.check(action, self.state, self.config)
            if not gov_result.passed:
                self.state.messages.append({"role": "user", "content": f"Action blocked by {gov_result.layer}: {gov_result.reason}"})
                halt = HaltDetector.should_halt(self.state, self.config)
                if halt.done:
                    return self._finalize("halted", f"Halted: {halt.reason}")
                continue

            result = self.tools.execute(action)

            if action.type == "run_tests" and isinstance(result, TestResult):
                self.state.latest_test_result = result
                fb = self.feedback.collect_test_feedback(result)
                self.state.messages.append({"role": "user", "content": f"Test result: {fb}"})
                lint_result = self.tools.execute(Action(type="execute_shell", parameters={"command": self.config.lint_command}))
                if isinstance(lint_result, dict) and lint_result.get("stdout"):
                    violations = []
                    for m in _re.finditer(r"(\S+):(\d+):\d+:\s+(.+)", lint_result["stdout"]):
                        violations.append({"file": m.group(1), "line": int(m.group(2)), "message": m.group(3).strip()})
                    if violations:
                        lint_fb = self.feedback.collect_lint_feedback(violations)
                        self.state.messages.append({"role": "user", "content": f"Lint result: {lint_fb}"})
                tc_result = self.tools.execute(Action(type="execute_shell", parameters={"command": self.config.typecheck_command}))
                if isinstance(tc_result, dict) and tc_result.get("exit_code", 0) != 0:
                    tc_output = tc_result.get("stdout", "") + tc_result.get("stderr", "")
                    tc_fb = self.feedback.collect_typecheck_feedback(tc_output)
                    if tc_fb:
                        self.state.messages.append({"role": "user", "content": f"Typecheck result: {tc_fb}"})
            elif action.type == "write_file":
                path = action.parameters.get("path", "")
                if path not in self.state.files_changed:
                    self.state.files_changed.append(path)
            elif action.type == "task_complete":
                halt = HaltDetector.should_halt(self.state, self.config)
                if halt.done:
                    return self._finalize("success", action.parameters.get("result", "done"))
                if halt.feedback_override:
                    self.state.messages.append({"role": "user", "content": halt.feedback_override})
                continue

            self.state.messages.append({"role": "assistant", "content": str(result)})

            sig = ProgressSignature(
                files_hash=hashlib.md5(str(self.state.files_changed).encode()).hexdigest(),
                test_status="pass" if (self.state.latest_test_result and self.state.latest_test_result.passed) else "fail",
            )
            self.state.progress_history.append(sig)

            halt = HaltDetector.should_halt(self.state, self.config)
            if halt.done:
                return self._finalize("halted", f"Halted: {halt.reason}")

        return self._finalize("failed", "Agent loop exited unexpectedly")

    def _finalize(self, outcome: str, result: str) -> str:
        self.memory.save_session(
            task=self.state.task,
            outcome=outcome,
            files_changed=self.state.files_changed,
            iterations=self.state.iteration,
            governance_events=self.governance.events,
        )
        return result
