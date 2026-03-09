"""OpenClaw CLI sink — sends via `openclaw message send`."""

import shutil
import subprocess
from typing import Any

from ..events import HookEvent


def send(message: str, event: HookEvent, sink_config: dict[str, Any]) -> bool:
    """Send message via OpenClaw CLI. Returns True on success."""
    channel = sink_config.get("channel", "telegram")
    account_id = sink_config.get("account_id", "dev")
    target = sink_config.get("target", "")

    if not target:
        return False

    openclaw_bin = shutil.which("openclaw")
    if not openclaw_bin:
        return False

    try:
        result = subprocess.run(
            [
                openclaw_bin, "message", "send",
                "--channel", channel,
                "--account", account_id,
                "--target", target,
                "--message", message,
            ],
            capture_output=True,
            timeout=8,
        )
        return result.returncode == 0
    except Exception:
        return False
