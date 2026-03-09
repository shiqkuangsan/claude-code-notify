"""Local TSV log file sink."""

import os
from datetime import datetime
from pathlib import Path
from typing import Any

from ..events import HookEvent


def send(message: str, event: HookEvent, sink_config: dict[str, Any]) -> bool:
    """Append event to local TSV log. Returns True on success."""
    log_path = sink_config.get("path", "~/.local/share/cc-notify/events.log")
    log_path = os.path.expanduser(log_path)

    try:
        Path(log_path).parent.mkdir(parents=True, exist_ok=True)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S %z").strip()
        line = "\t".join([
            now,
            event.event,
            f"session={event.session_id}",
            f"perm={event.permission_mode}",
            message.replace("\n", " "),
        ])
        with open(log_path, "a") as f:
            f.write(line + "\n")
        return True
    except OSError:
        return False
