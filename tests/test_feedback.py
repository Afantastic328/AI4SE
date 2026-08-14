# tests/test_feedback.py
from wise.feedback.collector import FeedbackCollector
from wise.models import TestResult


def test_all_tests_passed():
    collector = FeedbackCollector()
    result = TestResult(passed=True, total=5, failed=0)
    msg = collector.collect_test_feedback(result)
    assert "5" in msg
    assert "通过" in msg or "passed" in msg.lower()


def test_tests_failed():
    collector = FeedbackCollector()
    result = TestResult(passed=False, total=5, failed=2, failures=[
        {"name": "test_a", "error": "assertion error"},
        {"name": "test_b", "error": "type error"},
    ])
    msg = collector.collect_test_feedback(result)
    assert "2" in msg
    assert "test_a" in msg
    assert "test_b" in msg


def test_lint_feedback_no_violations():
    collector = FeedbackCollector()
    msg = collector.collect_lint_feedback([])
    assert "通过" in msg or "passed" in msg.lower() or "Lint" in msg


def test_lint_feedback_with_violations():
    collector = FeedbackCollector()
    violations = [{"file": "foo.py", "line": 10, "message": "unused import"}]
    msg = collector.collect_lint_feedback(violations)
    assert "foo.py" in msg
    assert "unused import" in msg


def test_typecheck_feedback_no_errors():
    collector = FeedbackCollector()
    msg = collector.collect_typecheck_feedback("Success: no issues found")
    assert msg == ""


def test_typecheck_feedback_with_errors():
    collector = FeedbackCollector()
    output = "src/foo.py:10: error: Incompatible return type\nsrc/bar.py:5: error: Missing argument"
    msg = collector.collect_typecheck_feedback(output)
    assert "2" in msg
    assert "foo.py" in msg
    assert "bar.py" in msg
    assert "Incompatible return type" in msg
