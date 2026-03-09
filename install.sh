#!/usr/bin/env bash
# cc-notify installer — idempotent, backup-safe
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
HOOK_SRC="$REPO_DIR/hooks/cc-notify.sh"
HOOK_DST="$HOME/.claude/hooks/cc-notify.sh"
CONFIG_DIR="$HOME/.config/cc-notify"
CONFIG_FILE="$CONFIG_DIR/config.json"

echo "cc-notify installer"
echo "==================="
echo ""

# 1. Ensure ~/.claude/hooks/ exists
mkdir -p "$(dirname "$HOOK_DST")"

# 2. Install hook script (symlink for easy updates, --copy for copy mode)
if [[ "${1:-}" == "--copy" ]]; then
    cp "$HOOK_SRC" "$HOOK_DST"
    chmod +x "$HOOK_DST"
    echo "[OK] Copied hook to $HOOK_DST"
else
    # Remove existing (file or broken symlink) before creating new link
    if [[ -e "$HOOK_DST" || -L "$HOOK_DST" ]]; then
        rm "$HOOK_DST"
    fi
    ln -s "$HOOK_SRC" "$HOOK_DST"
    echo "[OK] Symlinked hook: $HOOK_DST -> $HOOK_SRC"
fi

# 3. Ensure PYTHONPATH includes repo so `python3 -m cc_notify` works
echo ""
echo "[INFO] Ensure this repo is in PYTHONPATH for the hook to work."
echo "       Add to your shell profile (~/.zshrc or ~/.bashrc):"
echo ""
echo "       export PYTHONPATH=\"$REPO_DIR:\${PYTHONPATH:-}\""
echo ""

# 4. Create config if not exists
if [[ ! -f "$CONFIG_FILE" ]]; then
    mkdir -p "$CONFIG_DIR"
    cp "$REPO_DIR/templates/config.example.json" "$CONFIG_FILE"
    echo "[OK] Created config: $CONFIG_FILE"
    echo "     Edit this file to enable your preferred notification sinks."
else
    echo "[OK] Config already exists: $CONFIG_FILE (not overwritten)"
fi

# 5. Remind about CC settings
echo ""
echo "[ACTION REQUIRED] Register hooks in Claude Code settings."
echo "  Option A (project-level): Copy templates/settings.local.json to your project's .claude/settings.local.json"
echo "  Option B (global): Merge hook entries into ~/.claude/settings.json"
echo ""
echo "  See templates/settings.local.json for the exact hook configuration."
echo ""
echo "[NOTE] Claude Code hooks are loaded at session start."
echo "       Restart your CC session after installing."
echo ""

# 6. Self-test hint
echo "Run self-test to verify:"
echo "  CC_NOTIFY_ENABLED=1 python3 -m cc_notify --self-test"
echo ""
echo "Done!"
