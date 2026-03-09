"""Configuration loading with env override."""

import json
import os
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "cc-notify"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": True,
    "sinks": {
        "telegram": {"enabled": False, "bot_token": "", "chat_id": ""},
        "openclaw": {
            "enabled": False,
            "channel": "telegram",
            "account_id": "dev",
            "target": "",
        },
        "webhook": {"enabled": False, "url": "", "method": "POST"},
        "ntfy": {"enabled": False, "topic": "", "server": "https://ntfy.sh"},
        "log": {"enabled": False, "path": "~/.local/share/cc-notify/events.log"},
        "json_file": {"enabled": False, "path": "~/.local/share/cc-notify/latest.json"},
    },
    "redact": {
        "home_dir": True,
        "truncate_tool_input": 200,
        "truncate_reply": 500,
    },
    "dedupe_window_seconds": 30,
}


def load_config() -> dict[str, Any]:
    """Load config: file defaults < config.json < env overrides."""
    config = DEFAULT_CONFIG.copy()

    if DEFAULT_CONFIG_FILE.exists():
        try:
            with open(DEFAULT_CONFIG_FILE) as f:
                user_config = json.load(f)
            config = _deep_merge(config, user_config)
        except (json.JSONDecodeError, OSError):
            pass

    # Env overrides for common settings
    if os.environ.get("CC_NOTIFY_ENABLED") == "0":
        config["enabled"] = False
    elif os.environ.get("CC_NOTIFY_ENABLED") == "1":
        config["enabled"] = True

    # Legacy compat: OPENCLAW_NOTIFY=1 enables openclaw sink
    if os.environ.get("OPENCLAW_NOTIFY") == "1":
        config["enabled"] = True
        config["sinks"]["openclaw"]["enabled"] = True
        if os.environ.get("OPENCLAW_TG_TARGET"):
            config["sinks"]["openclaw"]["target"] = os.environ["OPENCLAW_TG_TARGET"]
        if os.environ.get("OPENCLAW_CHANNEL"):
            config["sinks"]["openclaw"]["channel"] = os.environ["OPENCLAW_CHANNEL"]
        if os.environ.get("OPENCLAW_ACCOUNT_ID"):
            config["sinks"]["openclaw"]["account_id"] = os.environ["OPENCLAW_ACCOUNT_ID"]

    return config


def _deep_merge(base: dict, override: dict) -> dict:
    """Deep merge override into base."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result
