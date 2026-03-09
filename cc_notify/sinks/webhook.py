"""Generic webhook sink — POST JSON to any URL (Slack, Discord, Feishu, etc.)."""

import json
import urllib.request
from typing import Any

from ..events import HookEvent


def send(message: str, event: HookEvent, sink_config: dict[str, Any]) -> bool:
    """Send message via HTTP webhook. Returns True on success."""
    url = sink_config.get("url", "")
    method = sink_config.get("method", "POST").upper()

    if not url:
        return False

    # Build payload — compatible with Slack/Discord/Feishu incoming webhooks
    body = sink_config.get("body_template")
    if body:
        # User-defined template with {message} placeholder
        payload = body.replace("{message}", message).replace("{event}", event.event)
    else:
        payload = json.dumps({"text": message, "content": message})

    payload_bytes = payload.encode() if isinstance(payload, str) else payload

    req = urllib.request.Request(
        url,
        data=payload_bytes,
        headers={"Content-Type": "application/json"},
        method=method,
    )

    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False
