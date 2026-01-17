#!/usr/bin/env python3
"""
PreToolUse hook to enforce FILE-LOCK-SYSTEM.md reading before deploy operations.

This ensures users understand the multi-user coordination system before
uploading/downloading files to prevent accidental overwrites.

Type: PreToolUse
Matcher: mcp__deploy-mcp__deploy_upload|mcp__deploy-mcp__deploy_sync

Exit codes:
- 0: Allow operation
- 2: Block operation (docs not read)
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime

# Flag file for file-lock documentation
FLAG_DIR = Path(os.path.expanduser("~/.claude/flags"))
FLAG_FILE = FLAG_DIR / "file_lock_docs_read.flag"

# The documentation file that must be read - UPDATE PATH FOR YOUR SETUP
DOC_NAME = "FILE-LOCK-SYSTEM.md"
DOC_PATH = "~/.claude/docs/FILE-LOCK-SYSTEM.md"


def ensure_flag_dir():
    """Ensure flag directory exists."""
    FLAG_DIR.mkdir(parents=True, exist_ok=True)


def is_doc_read() -> bool:
    """Check if file lock documentation has been read this session."""
    return FLAG_FILE.exists()


def set_doc_read():
    """Mark documentation as read."""
    ensure_flag_dir()
    with open(FLAG_FILE, 'w') as f:
        f.write(f"Read at: {datetime.now().isoformat()}\n")


def check_file_matches_doc(file_path: str) -> bool:
    """Check if file path is the FILE-LOCK-SYSTEM.md doc."""
    file_name = Path(file_path).name.upper()
    return file_name == DOC_NAME.upper()


def main():
    try:
        input_data = json.load(sys.stdin)

        tool_name = input_data.get('tool_name', '')
        tool_input = input_data.get('tool_input', {})

        # If reading the file-lock docs, set the flag
        if tool_name == 'Read':
            file_path = tool_input.get('file_path', '')
            if check_file_matches_doc(file_path):
                set_doc_read()
            sys.exit(0)  # Always allow Read

        # Only check for deploy operations
        if 'deploy_upload' not in tool_name and 'deploy_sync' not in tool_name:
            sys.exit(0)

        # Check if docs have been read
        if not is_doc_read():
            error_msg = f"""
╔══════════════════════════════════════════════════════════════════╗
║  BLOCKED: FILE LOCK DOCUMENTATION NOT READ                       ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  Du SKAL læse file-lock dokumentation FØR upload/download!       ║
║                                                                  ║
║  Dette sikrer at du ikke overskriver andres arbejde.             ║
║                                                                  ║
║  LÆS DENNE FIL FØRST:                                            ║
║  {DOC_PATH:<62} ║
║                                                                  ║
║  QUICK WORKFLOW:                                                 ║
║  1. Tjek status: ~/path/.file-locks/status.sh                    ║
║  2. Lås filen før du starter arbejde                             ║
║  3. Frigiv låsen når du er færdig                                ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""
            print(error_msg, file=sys.stderr)
            sys.exit(2)  # HARD BLOCK

        sys.exit(0)  # Allow - docs have been read

    except Exception as e:
        # On error, allow but log
        print(f"Hook error (allowing): {e}", file=sys.stderr)
        sys.exit(0)


if __name__ == "__main__":
    main()
