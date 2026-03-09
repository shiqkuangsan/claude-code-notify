"""Event formatting for notification messages."""

from .events import HookEvent

# Markdown format (Telegram MarkdownV2 compatible subset)
TEMPLATES = {
    "Stop": ("done", "{reply_block}"),
    "TaskCompleted": ("task", "Task completed"),
    "SubagentStop": ("subagent", "Subagent completed{reply_block}"),
    "Notification": ("notify", "{reason}"),
    "Notification:high": ("alert", "Permission approval required\n{reason}"),
    "PostToolUseFailure": ("error", "`tool={tool_name}`{tool_cmd_block}"),
}

ICONS = {
    "done": "\u2705",       # checkmark
    "task": "\U0001f4e6",   # package
    "subagent": "\U0001f527",  # wrench
    "notify": "\U0001f514",   # bell
    "alert": "\U0001f6a8",    # rotating light
    "error": "\u274c",       # cross
    "info": "\u2139\ufe0f",  # info
}


def format_message(event: HookEvent) -> str:
    """Format event into a notification message string."""
    # Select template
    template_key = event.event
    if event.event == "Notification" and event.priority == "high":
        template_key = "Notification:high"

    if template_key in TEMPLATES:
        icon_key, body_tmpl = TEMPLATES[template_key]
    else:
        icon_key = "info"
        body_tmpl = event.event

    icon = ICONS.get(icon_key, ICONS["info"])

    # Build substitution values
    reply_block = ""
    if event.last_assistant_message:
        reply_block = f"\n```\n{event.last_assistant_message}\n```"

    tool_cmd_block = ""
    if event.tool_input_command:
        tool_cmd_block = f" cmd=`{event.tool_input_command}`"

    body = body_tmpl.format(
        reason=event.reason or "awaiting input",
        reply_block=reply_block,
        tool_name=event.tool_name or "?",
        tool_cmd_block=tool_cmd_block,
    )

    # Header
    branch_part = f" \u00b7 {event.branch}" if event.branch else ""
    header = f"*[CC] {event.project_name}{branch_part}*"
    dir_line = f"\U0001f4c2 {event.short_cwd}" if event.short_cwd else ""

    # Session ID
    session_line = f"\U0001f511 `{event.session_id}`" if event.session_id else ""

    parts = [f"{icon} {header}"]
    if dir_line:
        parts.append(dir_line)
    if body.strip():
        parts.append(body.strip())
    if session_line:
        parts.append(session_line)

    return "\n".join(parts)
