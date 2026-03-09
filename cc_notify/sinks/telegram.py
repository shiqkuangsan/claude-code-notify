"""Telegram Bot API sink."""

import json
import urllib.request
import urllib.parse
from typing import Any

from ..events import HookEvent


def send(message: str, event: HookEvent, sink_config: dict[str, Any]) -> bool:
    """Send message via Telegram Bot API. Returns True on success."""
    bot_token = sink_config.get("bot_token", "")
    chat_id = sink_config.get("chat_id", "")

    if not bot_token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = json.dumps({
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }).encode()

    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})

    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status == 200
    except Exception:
        return False
