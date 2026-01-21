import platform
import subprocess

from langchain.tools import tool

from logger import setup_logging

logger = setup_logging()


ALLOWED_COMMANDS = {
    "windows": ["dir", "type", "echo"],
    "posix": ["ls", "cat", "echo"],
}


@tool("terminal_exec")
def terminal_exec(command: str) -> str:
    """Run a safe terminal command from an allowlist."""
    logger.info("Tool selected: terminal_exec | command=%s", command)
    system = "windows" if platform.system().lower().startswith("win") else "posix"
    allowed = ALLOWED_COMMANDS[system]

    command = command.strip()
    if not any(command.lower().startswith(cmd) for cmd in allowed):
        return f"Command not allowed. Allowed: {', '.join(allowed)}"

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        output = (result.stdout or "") + (result.stderr or "")
        return output.strip() or "Command executed with no output."
    except Exception as exc:  # noqa: BLE001
        logger.exception("Terminal exec error")
        return f"Terminal exec error: {exc}"
