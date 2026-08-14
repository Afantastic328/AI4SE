# src/wise/feedback/collector.py
import re

from wise.models import TestResult


class FeedbackCollector:
    def collect_test_feedback(self, result: TestResult) -> str:
        if result.passed:
            return f"所有 {result.total} 个测试通过"
        lines = [f"{result.failed} 个测试失败:"]
        for f in result.failures:
            lines.append(f"  - {f['name']}: {f['error']}")
        return "\n".join(lines)

    def collect_lint_feedback(self, violations: list[dict]) -> str:
        if not violations:
            return "Lint 检查通过"
        lines = [f"发现 {len(violations)} 个 lint 违规:"]
        for v in violations:
            lines.append(f"  - {v['file']}:{v['line']}: {v['message']}")
        return "\n".join(lines)

    def collect_typecheck_feedback(self, output: str) -> str:
        errors = []
        for m in re.finditer(r"(\S+):(\d+):\s+error:\s+(.+)", output):
            errors.append(f"  - {m.group(1)}:{m.group(2)}: {m.group(3).strip()}")
        if not errors:
            return ""
        return f"类型检查发现 {len(errors)} 个错误:\n" + "\n".join(errors)
