# src/wise/tools/shell.py
import subprocess


def execute_shell(command: str, timeout: int = 60) -> dict:
    try:
        proc = subprocess.run(  # noqa: PLW1510
            command, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return {"stdout": proc.stdout, "stderr": proc.stderr, "exit_code": proc.returncode}
    except subprocess.TimeoutExpired:
        return {"stdout": "", "stderr": f"Command timed out after {timeout}s", "exit_code": -1}
    except Exception as e:  # noqa: BLE001
        return {"stdout": "", "stderr": str(e), "exit_code": -1}
