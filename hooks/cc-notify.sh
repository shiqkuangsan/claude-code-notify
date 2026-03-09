#!/usr/bin/env bash
# Claude Code hook shim — delegates to Python core.
# Place this in ~/.claude/hooks/ or reference from settings.json.
set -euo pipefail

# Fast exit: env override to disable
if [[ "${CC_NOTIFY_ENABLED:-}" == "0" ]]; then
  exit 0
fi

# Resolve the cc_notify package location (adjacent to this script's repo)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"

# Pass stdin through to the Python module
exec /usr/bin/python3 -m cc_notify "$@" < /dev/stdin

