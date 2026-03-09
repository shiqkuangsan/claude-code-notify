<p align="center">
  <h1 align="center">cc-notify</h1>
  <p align="center">
    Push notifications for <a href="https://docs.anthropic.com/en/docs/claude-code">Claude Code</a> hook events.<br/>
    Know when Claude Code needs you — without polling or staring at the terminal.
  </p>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> &bull;
  <a href="#supported-events">Events</a> &bull;
  <a href="#notification-sinks">Sinks</a> &bull;
  <a href="#configuration">Config</a> &bull;
  <a href="#中文说明">中文</a>
</p>

---

## The Problem

You dispatch Claude Code via tmux, remote SSH, or an AI orchestrator. It runs for minutes. You have no idea if it's:

- **Done** and waiting for you
- **Blocked** on a permission prompt
- **Failed** on a tool call
- Still working

You end up polling. Or worse — context-switching every 30 seconds to check.

## The Solution

`cc-notify` hooks into Claude Code's event system and pushes real-time, formatted notifications to Telegram, Slack, ntfy, or anywhere you want.

```
🚨 *[CC] my-project · feat/auth*
📂 ~/projects/my-project
⚠️ Permission approval required
Bash: rm -rf ./build (denied)
🔑 `a1b2c3-session-id`
```

One glance. You know exactly what happened, where, and you can `claude --resume` with the session ID.

## Quick Start

```bash
git clone https://github.com/YourUser/claude-code-notify.git
cd claude-code-notify
./install.sh
```

The installer will:
1. Symlink the hook script to `~/.claude/hooks/`
2. Create a config file at `~/.config/cc-notify/config.json`
3. Tell you what to do next

```bash
# Add to shell profile (~/.zshrc or ~/.bashrc)
export PYTHONPATH="/path/to/claude-code-notify:${PYTHONPATH:-}"

# Enable at least one sink in config
vim ~/.config/cc-notify/config.json

# Register hooks in your project (or globally in ~/.claude/settings.json)
cp templates/settings.local.json /your/project/.claude/settings.local.json

# Verify everything works
CC_NOTIFY_ENABLED=1 python3 -m cc_notify --self-test
```

> **Note:** Claude Code loads hooks at session start. Restart your CC session after installing.

## How It Works

```
Claude Code hook event (stdin JSON)
  │
  ▼
cc-notify.sh ─── bash shim, early exit if disabled
  │
  ▼
python3 -m cc_notify
  │
  ├─ parse stdin JSON payload
  ├─ normalize event + classify priority
  ├─ redact sensitive data (home paths, truncation)
  ├─ check dedup window
  ├─ format message (Markdown)
  │
  └─ fan-out to enabled sinks
       ├── Telegram Bot API
       ├── OpenClaw CLI
       ├── Webhook (Slack / Discord / Feishu)
       ├── ntfy.sh
       ├── Local TSV log
       └── Structured JSON file
```

**Zero dependencies.** Pure Python 3 standard library. Works on macOS and Linux.

## Supported Events

| Event | Priority | What Happened |
|-------|----------|---------------|
| ✅ Stop | Normal | CC finished generating. Includes reply summary in code block. |
| 📦 TaskCompleted | Normal | A background task completed. |
| 🔧 SubagentStop | Normal | A subagent finished its work. |
| 🔔 Notification | Normal | CC is idle, waiting for user input. |
| 🚨 Notification | **High** | CC is blocked on a permission prompt. Needs you. |
| ❌ PostToolUseFailure | Normal | A tool call failed. Includes tool name and command. |

Every notification includes:
- **Project name + branch** — know which workspace
- **Directory path** — redacted for privacy
- **Session ID** — copy-paste to `claude --resume`

## Notification Sinks

| Sink | How | Auth |
|------|-----|------|
| **Telegram** | Bot API (`/sendMessage`) | Bot token + chat ID |
| **OpenClaw** | `openclaw message send` CLI | Pre-configured CLI |
| **Webhook** | HTTP POST JSON | URL (works with Slack, Discord, Feishu incoming webhooks) |
| **ntfy** | Push to [ntfy.sh](https://ntfy.sh) topic | Topic name (can be self-hosted) |
| **Log** | Append to local TSV file | File path |
| **JSON** | Write `latest.json` for programmatic access | File path |

Enable multiple sinks simultaneously. Each renders its own format.

## Configuration

Config lives at `~/.config/cc-notify/config.json`:

```jsonc
{
  "enabled": true,
  "sinks": {
    "telegram": {
      "enabled": true,
      "bot_token": "123456:ABC-DEF...",
      "chat_id": "your_chat_id"
    },
    "ntfy": {
      "enabled": true,
      "topic": "my-cc-alerts",
      "server": "https://ntfy.sh"    // or self-hosted
    },
    "webhook": {
      "enabled": false,
      "url": "https://hooks.slack.com/services/..."
    },
    "log": {
      "enabled": true,
      "path": "~/.local/share/cc-notify/events.log"
    }
  },
  "redact": {
    "home_dir": true,              // /Users/you → ~
    "truncate_tool_input": 200,    // chars
    "truncate_reply": 500
  },
  "dedupe_window_seconds": 30      // suppress duplicate events
}
```

See [`templates/config.example.json`](templates/config.example.json) for all options.

### Environment Overrides

| Variable | Effect |
|----------|--------|
| `CC_NOTIFY_ENABLED=0` | Force disable (overrides config file) |
| `CC_NOTIFY_ENABLED=1` | Force enable |
| `OPENCLAW_NOTIFY=1` | Legacy: auto-enables OpenClaw sink |

### Claude Code Hook Registration

Add to your project's `.claude/settings.local.json` or global `~/.claude/settings.json`:

```json
{
  "hooks": {
    "Stop": [{ "hooks": [{ "type": "command", "async": true, "command": "~/.claude/hooks/cc-notify.sh" }] }],
    "TaskCompleted": [{ "hooks": [{ "type": "command", "async": true, "command": "~/.claude/hooks/cc-notify.sh" }] }],
    "SubagentStop": [{ "hooks": [{ "type": "command", "async": true, "command": "~/.claude/hooks/cc-notify.sh" }] }],
    "Notification": [{ "matcher": "idle_prompt|permission_prompt", "hooks": [{ "type": "command", "async": true, "command": "~/.claude/hooks/cc-notify.sh" }] }]
  }
}
```

A ready-to-use template is at [`templates/settings.local.json`](templates/settings.local.json).

## Privacy & Security

- **Home directory redaction** — `/Users/yourname/...` becomes `~` in all outbound messages
- **Input truncation** — tool inputs and reply summaries are capped to prevent data leaks
- **No secrets in config** — bot tokens stay in your local config file, never logged
- **Local-only sinks** — log and JSON sinks never leave your machine

## Compared to Alternatives

| | cc-notify | Polling | [claude-code-hooks](https://github.com/win4r/claude-code-hooks) |
|-|-----------|---------|----------------------------------------------------------------|
| Architecture | Pure notification hook | Manual | Full dispatch pipeline |
| Setup | 1 script + config | None | 4 scripts + PTY wrapper |
| Overhead when off | Zero (early exit) | N/A | Always running |
| Events | 6 types, priority-aware | N/A | Stop + SessionEnd |
| Sinks | 6 built-in | N/A | Telegram only |
| Privacy | Redaction layer | N/A | Raw payloads |
| Session resume | Included in every message | N/A | Via file |

## Project Structure

```
claude-code-notify/
├── cc_notify/              # Python core
│   ├── main.py             # Pipeline + --self-test
│   ├── config.py           # Config loading + env overrides
│   ├── events.py           # Stdin parsing + normalization
│   ├── formatter.py        # Event → Markdown message
│   ├── redact.py           # Privacy sanitization
│   ├── dedupe.py           # File-lock deduplication
│   └── sinks/              # Notification backends
│       ├── telegram.py
│       ├── openclaw.py
│       ├── webhook.py
│       ├── ntfy.py
│       ├── log.py
│       └── json_file.py
├── hooks/cc-notify.sh      # Bash shim for CC hooks
├── templates/              # Config + hook templates
├── install.sh              # Idempotent installer
└── README.md
```

---

## 中文说明

`cc-notify` 是 Claude Code 的推送通知工具。当你通过 tmux、远程服务器或 AI 编排器运行 Claude Code 时，它会在关键事件发生时推送通知到你的手机或桌面。

**解决的痛点：** 不再需要轮询或反复切换终端查看 CC 状态。任务完成、权限等待、工具失败——一条通知全知道。

**核心特性：**
- 6 种事件类型，权限请求自动标记为高优先级
- 6 种通知渠道：Telegram / Webhook（Slack、Discord、飞书）/ ntfy / OpenClaw / 本地日志
- 每条通知带 `session_id`，可直接 `claude --resume` 继续
- 隐私脱敏，主目录路径自动替换为 `~`
- 纯 Python 3 标准库，macOS / Linux 即装即用

## License

[MIT](LICENSE)
