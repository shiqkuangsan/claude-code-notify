"""Event parsing and normalization from CC hook stdin."""

import json
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Any


@dataclass
class HookEvent:
    """Normalized hook event."""

    event: str = "unknown"
    cwd: str = ""
    session_id: str = ""
    permission_mode: str = ""
    reason: str = ""
    tool_name: str = ""
    tool_input_command: str = ""
    last_assistant_message: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    # Derived fields
    project_name: str = ""
    branch: str = ""
    short_cwd: str = ""
    priority: str = "normal"  # normal | high

    def __post_init__(self) -> None:
        import os

        home = os.environ.get("HOME", "")

        if not self.project_name and self.cwd:
            self.project_name = self.cwd.rstrip("/").rsplit("/", 1)[-1] if "/" in self.cwd else self.cwd

        if not self.short_cwd and self.cwd and home:
            self.short_cwd = self.cwd.replace(home, "~", 1)

        if not self.branch and self.cwd:
            self.branch = _detect_branch(self.cwd)

        # Priority classification
        if self.event == "Notification" and "permission" in self.reason.lower():
            self.priority = "high"


def parse_stdin() -> HookEvent:
    """Parse CC hook JSON from stdin."""
    raw_input = ""
    if not sys.stdin.isatty():
        try:
            raw_input = sys.stdin.read()
        except Exception:
            pass

    if not raw_input:
        return HookEvent()

    try:
        data = json.loads(raw_input)
    except json.JSONDecodeError:
        return HookEvent()

    return HookEvent(
        event=_get(data, ["hook_event_name"], "unknown"),
        cwd=_get(data, ["cwd"], ""),
        session_id=_get(data, ["session_id"], ""),
        permission_mode=_get(data, ["permission_mode"], ""),
        reason=_get(data, ["message"]) or _get(data, ["notification"]) or _get(data, ["reason"], ""),
        tool_name=_get(data, ["tool_name"], ""),
        tool_input_command=_get(data, ["tool_input", "command"], ""),
        last_assistant_message=_get(data, ["last_assistant_message"], ""),
        raw=data,
    )


def _get(data: dict, path: list[str], default: str = "") -> str:
    """Safe nested dict access."""
    cur: Any = data
    for key in path:
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        else:
            return default
    return str(cur) if cur is not None else default


def _detect_branch(cwd: str) -> str:
    """Detect git branch, empty string on failure."""
    try:
        result = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        return result.stdout.strip() if result.returncode == 0 else ""
    except Exception:
        return ""
