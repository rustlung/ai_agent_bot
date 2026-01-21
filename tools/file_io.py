from pathlib import Path

from langchain.tools import tool

from config import BASE_DIR
from logger import setup_logging

logger = setup_logging()


def _safe_path(path: str) -> Path:
    candidate = (BASE_DIR / path).resolve()
    if not str(candidate).startswith(str(BASE_DIR)):
        raise ValueError("Path outside project directory is not allowed.")
    return candidate


@tool("read_file")
def read_file(path: str) -> str:
    """Read a file from the project directory."""
    logger.info("Tool selected: read_file | path=%s", path)
    try:
        file_path = _safe_path(path)
        return file_path.read_text(encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        logger.exception("File read error")
        return f"File read error: {exc}"


@tool("write_file")
def write_file(payload: str) -> str:
    """Write a file. Input: 'path|content'."""
    logger.info("Tool selected: write_file")
    if "|" not in payload:
        return "Invalid format. Use 'path|content'."
    path, content = payload.split("|", 1)
    try:
        file_path = _safe_path(path.strip())
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"File written: {file_path}"
    except Exception as exc:  # noqa: BLE001
        logger.exception("File write error")
        return f"File write error: {exc}"
