"""Privacy redaction for hook event data before sending to external sinks."""

import os
import re
from typing import Any

from .events import HookEvent


def redact_event(event: HookEvent, config: dict[str, Any]) -> HookEvent:
    """Apply redaction rules to event fields. Returns a new event (non-mutating)."""
    redact_cfg = config.get("redact", {})
    home = os.environ.get("HOME", "")

    reason = event.reason
    reply = event.last_assistant_message
    tool_cmd = event.tool_input_command

    # Truncate
    max_tool = redact_cfg.get("truncate_tool_input", 200)
    max_reply = redact_cfg.get("truncate_reply", 500)
    if max_tool and len(tool_cmd) > max_tool:
        tool_cmd = tool_cmd[:max_tool] + "..."
    if max_reply and len(reply) > max_reply:
        reply = reply[:max_reply] + "..."

    # Collapse whitespace
    reason = _collapse(reason, 160)
    reply = _collapse(reply, max_reply or 500)
    tool_cmd = _collapse(tool_cmd, max_tool or 200)

    # Home dir redaction
    if redact_cfg.get("home_dir", True) and home:
        reason = reason.replace(home, "~")
        reply = reply.replace(home, "~")
        tool_cmd = tool_cmd.replace(home, "~")

    return HookEvent(
        event=event.event,
        cwd=event.cwd,
        session_id=event.session_id,
        permission_mode=event.permission_mode,
        reason=reason,
        tool_name=event.tool_name,
        tool_input_command=tool_cmd,
        last_assistant_message=reply,
        raw=event.raw,
        project_name=event.project_name,
        branch=event.branch,
        short_cwd=event.short_cwd,
        priority=event.priority,
    )


def _collapse(text: str, max_len: int) -> str:
    """Collapse newlines/whitespace into single spaces, truncate."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[:max_len] + "..."
    return text
