# src/wise/tools/file_ops.py
from pathlib import Path


def read_file(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        return f"Error reading {path}: {e}"


def write_file(path: str, content: str) -> dict:
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return {"success": True, "path": path}
    except Exception as e:  # noqa: BLE001
        return {"success": False, "error": str(e)}


def list_files(path: str) -> list[str] | str:
    try:
        return [entry.name for entry in Path(path).iterdir()]
    except Exception as e:  # noqa: BLE001
        return f"Error listing {path}: {e}"
