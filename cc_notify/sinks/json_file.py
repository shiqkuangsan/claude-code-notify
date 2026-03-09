"""Structured JSON file sink — writes latest event for programmatic access."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from ..events import HookEvent


def send(message: str, event: HookEvent, sink_config: dict[str, Any]) -> bool:
    """Write event to JSON file. Returns True on success."""
    json_path = sink_config.get("path", "~/.local/share/cc-notify/latest.json")
    json_path = os.path.expanduser(json_path)

    try:
        Path(json_path).parent.mkdir(parents=True, exist_ok=True)
        data = {
            "event": event.event,
            "session_id": event.session_id,
            "project": event.project_name,
            "branch": event.branch,
            "timestamp": datetime.now().isoformat(),
            "message": message[:2000],
        }
        with open(json_path, "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False
