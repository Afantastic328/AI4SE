# src/wise/agent/halt.py
from wise.config import WiseConfig
from wise.models import AgentState, HaltDecision


class HaltDetector:
    @staticmethod
    def should_halt(state: AgentState, config: WiseConfig) -> HaltDecision:
        if state.last_action and state.last_action.type == "task_complete":
            if state.latest_test_result and state.latest_test_result.has_failures:
                failed = state.latest_test_result.failed_tests
                return HaltDecision(
                    done=False,
                    feedback_override=f"测试未全部通过，请继续修复。失败: {failed}",
                )
            return HaltDecision(done=True, reason="task_completed")

        if state.iteration >= config.max_iterations:
            return HaltDecision(done=True, reason="max_iterations_exceeded")

        if state.elapsed_time >= config.timeout_minutes * 60:
            return HaltDecision(done=True, reason="timeout_exceeded")

        if state.no_progress_count >= config.max_no_progress:
            return HaltDecision(done=True, reason="no_progress_detected")

        return HaltDecision(done=False)
