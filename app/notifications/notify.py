"""macOS notifications via osascript. No-ops silently on other platforms."""

from __future__ import annotations

from ..logging import get_logger
from ..utils import osascript

log = get_logger(__name__)


def notify(title: str, message: str, subtitle: str | None = None) -> None:
    if not osascript.is_supported():
        log.debug("notify (stubbed): %s — %s", title, message)
        return
    esc_title = osascript.escape(title)
    esc_msg = osascript.escape(message)
    script = f'display notification "{esc_msg}" with title "{esc_title}"'
    if subtitle:
        script += f' subtitle "{osascript.escape(subtitle)}"'
    osascript.run_script(script, timeout=3)
