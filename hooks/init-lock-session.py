#!/usr/bin/env python3
"""
Initialize lock session on Claude Code startup.
Creates local session file with unique ID.

Type: SessionStart
"""
import json
import os
import uuid
from pathlib import Path
from datetime import datetime

SESSION_FILE = Path.home() / ".claude" / "file-lock-session.json"


def main():
    session_data = {
        "user": os.environ.get("USERNAME", "unknown"),
        "machine": os.environ.get("COMPUTERNAME", "unknown"),
        "session_id": f"claude-{uuid.uuid4().hex[:8]}",
        "started": datetime.utcnow().isoformat() + "Z",
        "current_task": "",
        "locked_files": []
    }

    SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    SESSION_FILE.write_text(json.dumps(session_data, indent=2))

    print(f"Session initialized: {session_data['session_id']}")


if __name__ == "__main__":
    main()
