"""ntfy.sh push notification sink."""

import urllib.request
from typing import Any

from ..events import HookEvent

PRIORITY_MAP = {"high": "urgent", "normal": "default"}


def send(message: str, event: HookEvent, sink_config: dict[str, Any]) -> bool:
    """Send message via ntfy.sh. Returns True on success."""
    topic = sink_config.get("topic", "")
    server = sink_config.get("server", "https://ntfy.sh")

    if not topic:
        return False

    url = f"{server.rstrip('/')}/{topic}"
    title = f"[CC] {event.project_name}"
    priority = PRIORITY_MAP.get(event.priority, "default")

    req = urllib.request.Request(
        url,
        data=message.encode(),
        headers={
            "Title": title,
            "Priority": priority,
            "Tags": f"cc,{event.event.lower()}",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False
