<p align="center">
  <h1 align="center">cc-notify</h1>
  <p align="center">
    <a href="https://docs.anthropic.com/en/docs/claude-code">Claude Code</a> 事件推送通知工具<br/>
    不再轮询，不再盯终端——Claude Code 需要你时，主动告诉你。
  </p>
</p>

<p align="center">
  <a href="README.md">English</a> | <b>中文</b>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> &bull;
  <a href="#支持的事件">事件</a> &bull;
  <a href="#通知渠道">渠道</a> &bull;
  <a href="#配置">配置</a>
</p>

---

## 痛点

你通过 tmux、远程服务器或 AI 编排器（如 OpenClaw）派发 Claude Code 任务。它跑了好几分钟，你完全不知道它现在：

- **做完了**，在等你下一步指令
- **卡住了**，在等权限审批
- **出错了**，工具调用失败
- 还在跑

于是你反复切终端查看，或者干脆每 30 秒轮询一次。

## 解决方案

`cc-notify` 接入 Claude Code 的 hook 事件系统，在关键事件发生时实时推送格式化通知到 Telegram、Slack、ntfy 或任何你想要的渠道。

```
🚨 *[CC] my-project · feat/auth*
📂 ~/projects/my-project
⚠️ 权限审批等待中
Bash: rm -rf ./build (denied)
🔑 `a1b2c3-session-id`
```

一眼看清：什么项目、什么事件、什么状态。附带 `session_id`，可直接 `claude --resume` 继续。

## 快速开始

```bash
git clone https://github.com/shiqkuangsan/claude-code-notify.git
cd claude-code-notify
./install.sh
```

安装脚本会：
1. 将 hook 脚本 symlink 到 `~/.claude/hooks/`
2. 在 `~/.config/cc-notify/config.json` 创建配置文件
3. 提示后续操作

```bash
# 添加到 shell 配置（~/.zshrc 或 ~/.bashrc）
export PYTHONPATH="/path/to/claude-code-notify:${PYTHONPATH:-}"

# 编辑配置，启用至少一个通知渠道
vim ~/.config/cc-notify/config.json

# 在项目中注册 hook（或全局注册到 ~/.claude/settings.json）
cp templates/settings.local.json /your/project/.claude/settings.local.json

# 验证是否正常工作
CC_NOTIFY_ENABLED=1 python3 -m cc_notify --self-test
```

> **注意：** Claude Code 在会话启动时加载 hook 配置，安装后需重启 CC 会话。

## 工作原理

```
Claude Code hook 事件（stdin JSON）
  │
  ▼
cc-notify.sh ─── bash 入口，未启用时立即退出
  │
  ▼
python3 -m cc_notify
  │
  ├─ 解析 stdin JSON
  ├─ 标准化事件 + 分级优先级
  ├─ 隐私脱敏（主目录路径、截断）
  ├─ 去重检查
  ├─ 格式化消息（Markdown）
  │
  └─ 分发到已启用的渠道
       ├── Telegram Bot API
       ├── OpenClaw CLI
       ├── Webhook（Slack / Discord / 飞书）
       ├── ntfy.sh
       ├── 本地 TSV 日志
       └── 结构化 JSON 文件
```

**零依赖。** 纯 Python 3 标准库，macOS 和 Linux 开箱即用。

## 支持的事件

| 事件 | 优先级 | 含义 |
|------|--------|------|
| ✅ Stop | 普通 | CC 完成一轮生成，附带回复摘要 |
| 📦 TaskCompleted | 普通 | 后台任务完成 |
| 🔧 SubagentStop | 普通 | 子 agent 完成工作 |
| 🔔 Notification | 普通 | CC 空闲，等待用户输入 |
| 🚨 Notification | **高** | CC 被权限拦截，需要人工介入 |
| ❌ PostToolUseFailure | 普通 | 工具调用失败，附带工具名和命令 |

每条通知包含：
- **项目名 + 分支** — 知道是哪个工作区
- **目录路径** — 已脱敏处理
- **Session ID** — 复制后 `claude --resume` 即可接续

## 通知渠道

| 渠道 | 方式 | 认证 |
|------|------|------|
| **Telegram** | Bot API（`/sendMessage`） | Bot token + chat ID |
| **OpenClaw** | `openclaw message send` CLI | 预配置 CLI |
| **Webhook** | HTTP POST JSON | URL（兼容 Slack、Discord、飞书 incoming webhook） |
| **ntfy** | 推送到 [ntfy.sh](https://ntfy.sh) topic | Topic 名称（支持自建） |
| **日志** | 追加到本地 TSV 文件 | 文件路径 |
| **JSON** | 写入 `latest.json` 供程序读取 | 文件路径 |

支持同时启用多个渠道，各渠道独立渲染格式。

## 配置

配置文件位于 `~/.config/cc-notify/config.json`：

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
      "server": "https://ntfy.sh"    // 或自建服务器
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
    "truncate_tool_input": 200,    // 字符数
    "truncate_reply": 500
  },
  "dedupe_window_seconds": 30      // 去重时间窗口
}
```

完整配置模板见 [`templates/config.example.json`](templates/config.example.json)。

### 环境变量覆盖

| 变量 | 效果 |
|------|------|
| `CC_NOTIFY_ENABLED=0` | 强制关闭（覆盖配置文件） |
| `CC_NOTIFY_ENABLED=1` | 强制开启 |
| `OPENCLAW_NOTIFY=1` | 兼容模式：自动启用 OpenClaw 渠道 |

### Claude Code Hook 注册

添加到项目级 `.claude/settings.local.json` 或全局 `~/.claude/settings.json`：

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

现成模板在 [`templates/settings.local.json`](templates/settings.local.json)。

## 隐私与安全

- **主目录脱敏** — `/Users/yourname/...` 在所有外发消息中替换为 `~`
- **输入截断** — 工具输入和回复摘要限制长度，防止数据泄漏
- **密钥不落日志** — Bot token 仅存于本地配置文件，不会被记录
- **本地渠道** — 日志和 JSON 渠道的数据不会离开你的机器

## 方案对比

| | cc-notify | 手动轮询 | [claude-code-hooks](https://github.com/win4r/claude-code-hooks) |
|-|-----------|---------|----------------------------------------------------------------|
| 架构 | 纯通知 hook | 人工检查 | 完整调度管线 |
| 安装 | 1 脚本 + 配置 | 无需 | 4 脚本 + PTY 包装器 |
| 未启用时开销 | 零（立即退出） | 无 | 始终运行 |
| 事件类型 | 6 种，优先级感知 | 无 | Stop + SessionEnd |
| 通知渠道 | 6 种内置 | 无 | 仅 Telegram |
| 隐私保护 | 脱敏层 | 无 | 原始数据 |
| 会话恢复 | 每条消息内含 | 无 | 通过文件 |

## 项目结构

```
claude-code-notify/
├── cc_notify/              # Python 核心
│   ├── main.py             # 主流水线 + --self-test
│   ├── config.py           # 配置加载 + 环境变量覆盖
│   ├── events.py           # stdin 解析 + 事件标准化
│   ├── formatter.py        # 事件 → Markdown 消息
│   ├── redact.py           # 隐私脱敏
│   ├── dedupe.py           # 文件锁去重
│   └── sinks/              # 通知后端
│       ├── telegram.py
│       ├── openclaw.py
│       ├── webhook.py
│       ├── ntfy.py
│       ├── log.py
│       └── json_file.py
├── hooks/cc-notify.sh      # CC hook 入口脚本
├── templates/              # 配置 + hook 模板
├── install.sh              # 幂等安装脚本
└── README.md
```

## 许可证

[MIT](LICENSE)
