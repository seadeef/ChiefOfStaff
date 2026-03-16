"""Run AppleScript safely via `osascript`, escaping strings properly.

macOS-only; used by the imessage MCP server and notifications. All functions are no-ops on
non-darwin platforms (they return a stubbed `{"stubbed": true}`).
"""

from __future__ import annotations

import platform
import shutil
import subprocess
from typing import Any


def is_supported() -> bool:
    return platform.system() == "Darwin" and shutil.which("osascript") is not None


def escape(s: str) -> str:
    """Escape a Python string for embedding inside double-quoted AppleScript."""
    return s.replace("\\", "\\\\").replace('"', '\\"')


def run_script(script: str, timeout: float = 15.0) -> dict[str, Any]:
    if not is_supported():
        return {"stubbed": True, "reason": "osascript unavailable"}
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    except OSError as e:
        return {"ok": False, "error": str(e)}
    if result.returncode != 0:
        return {"ok": False, "error": result.stderr.strip() or f"exit {result.returncode}"}
    return {"ok": True, "stdout": result.stdout.strip()}
