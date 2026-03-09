"""Main entry: stdin -> parse -> redact -> format -> dispatch to sinks."""

import importlib
import sys
from typing import Any

from .config import load_config
from .dedupe import is_duplicate
from .events import HookEvent, parse_stdin
from .formatter import format_message
from .redact import redact_event

SINK_MODULES = {
    "telegram": "cc_notify.sinks.telegram",
    "openclaw": "cc_notify.sinks.openclaw",
    "webhook": "cc_notify.sinks.webhook",
    "ntfy": "cc_notify.sinks.ntfy",
    "log": "cc_notify.sinks.log",
    "json_file": "cc_notify.sinks.json_file",
}


def run() -> int:
    """Main pipeline. Returns 0 on success."""
    config = load_config()

    if not config.get("enabled", False):
        return 0

    event = parse_stdin()

    if event.event == "unknown":
        return 0

    # Dedupe check
    window = config.get("dedupe_window_seconds", 30)
    if is_duplicate(event.event, event.session_id, window):
        return 0

    # Redact sensitive data
    event = redact_event(event, config)

    # Format message
    message = format_message(event)

    # Dispatch to all enabled sinks
    sinks_config = config.get("sinks", {})
    results: dict[str, bool] = {}

    for sink_name, module_path in SINK_MODULES.items():
        sink_cfg = sinks_config.get(sink_name, {})
        if not sink_cfg.get("enabled", False):
            continue

        try:
            mod = importlib.import_module(module_path)
            ok = mod.send(message, event, sink_cfg)
            results[sink_name] = ok
        except Exception:
            results[sink_name] = False

    return 0


def self_test() -> int:
    """Send a test notification through all enabled sinks."""
    config = load_config()

    if not config.get("enabled", False):
        print("cc-notify is disabled. Set enabled=true in config or CC_NOTIFY_ENABLED=1")
        return 1

    test_event = HookEvent(
        event="Stop",
        cwd="/tmp/cc-notify-test",
        session_id="test-session-000",
        permission_mode="default",
        last_assistant_message="This is a test notification from cc-notify --self-test",
        project_name="cc-notify-test",
        branch="main",
        short_cwd="~/test",
        priority="normal",
    )

    message = format_message(test_event)
    print(f"Formatted message:\n{message}\n")

    sinks_config = config.get("sinks", {})
    any_enabled = False

    for sink_name, module_path in SINK_MODULES.items():
        sink_cfg = sinks_config.get(sink_name, {})
        if not sink_cfg.get("enabled", False):
            continue

        any_enabled = True
        try:
            mod = importlib.import_module(module_path)
            ok = mod.send(message, test_event, sink_cfg)
            status = "OK" if ok else "FAILED"
            print(f"  [{status}] {sink_name}")
        except Exception as e:
            print(f"  [ERROR] {sink_name}: {e}")

    if not any_enabled:
        print("No sinks enabled. Configure at least one sink in ~/.config/cc-notify/config.json")
        return 1

    return 0


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(self_test())
    sys.exit(run())
