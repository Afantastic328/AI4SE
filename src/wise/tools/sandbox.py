# src/wise/tools/sandbox.py
import os
import shlex
import subprocess

ALLOWED_ENV_KEYS = {"PATH", "HOME", "USER", "LANG", "LC_ALL", "TERM", "SHELL", "TMPDIR", "TEMP", "TMP"}


class SandboxExecutor:
    def __init__(self, project_root: str, extra_env: dict[str, str] | None = None):
        self.project_root = os.path.abspath(project_root)
        self.extra_env = extra_env or {}

    def _build_env(self) -> dict[str, str]:
        env: dict[str, str] = {}
        for key in ALLOWED_ENV_KEYS:
            val = os.environ.get(key)
            if val is not None:
                env[key] = val
        env["PATH"] = os.environ.get("PATH", "/usr/bin:/bin")
        for key, val in self.extra_env.items():
            env[key] = val
        return env

    def _check_paths(self, command: str) -> str | None:
        try:
            tokens = shlex.split(command)
        except ValueError:
            tokens = command.split()
        for token in tokens:
            if os.path.isabs(token):
                resolved = os.path.abspath(token)
                if not resolved.startswith(self.project_root):
                    return f"Path not allowed: {token} (outside project root)"
            elif ".." in token:
                resolved = os.path.abspath(os.path.join(self.project_root, token))
                if not resolved.startswith(self.project_root):
                    return f"Path not allowed: {token} (escapes project root)"
        return None

    def execute(self, command: str, timeout: int = 60) -> dict:
        path_error = self._check_paths(command)
        if path_error:
            return {"stdout": "", "stderr": path_error, "exit_code": -1}
        env = self._build_env()
        try:
            proc = subprocess.run(  # noqa: PLW1510
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=self.project_root,
                env=env,
            )
            return {"stdout": proc.stdout, "stderr": proc.stderr, "exit_code": proc.returncode}
        except subprocess.TimeoutExpired:
            return {"stdout": "", "stderr": f"Command timed out after {timeout}s", "exit_code": -1}
        except Exception as e:  # noqa: BLE001
            return {"stdout": "", "stderr": f"Sandbox error: {e}", "exit_code": -1}
