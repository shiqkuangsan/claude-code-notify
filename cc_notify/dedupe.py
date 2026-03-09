"""Simple file-based deduplication within a time window."""

import os
import time
from pathlib import Path

LOCK_DIR = Path.home() / ".local" / "share" / "cc-notify"


def is_duplicate(event_name: str, session_id: str, window_seconds: int = 30) -> bool:
    """Check if this event was already processed within the time window."""
    if window_seconds <= 0:
        return False

    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    lock_file = LOCK_DIR / ".dedupe-lock"

    try:
        if lock_file.exists():
            mtime = lock_file.stat().st_mtime
            age = time.time() - mtime
            if age < window_seconds:
                # Read lock content to check if same session
                content = lock_file.read_text().strip()
                if content == f"{session_id}:{event_name}":
                    return True
        # Write new lock
        lock_file.write_text(f"{session_id}:{event_name}")
        return False
    except OSError:
        return False
