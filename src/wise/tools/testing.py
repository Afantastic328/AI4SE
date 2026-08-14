# src/wise/tools/testing.py
import re

from wise.models import TestResult
from wise.tools.shell import execute_shell


def run_tests(command: str, timeout: int = 120) -> TestResult:
    result = execute_shell(command, timeout=timeout)
    output = result["stdout"] + result["stderr"]
    passed_match = re.search(r"(\d+) passed", output)
    failed_match = re.search(r"(\d+) failed", output)
    total_passed = int(passed_match.group(1)) if passed_match else 0
    total_failed = int(failed_match.group(1)) if failed_match else 0
    total = total_passed + total_failed
    failures = []
    for m in re.finditer(r"FAILED\s+(\S+)\s+-\s+(.+)", output):
        failures.append({"name": m.group(1), "error": m.group(2).strip()})
    return TestResult(
        passed=total_failed == 0 and total > 0,
        total=total,
        failed=total_failed,
        failures=failures,
    )
