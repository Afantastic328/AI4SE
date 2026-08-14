# src/wise/tools/meta.py
def report_to_user(message: str, severity: str = "info") -> str:
    print(f"[{severity.upper()}] {message}")
    return "reported"


def task_complete(result: str) -> str:
    return result


def ask_human(question: str) -> str:
    return input(f"[QUESTION] {question}\n> ")
