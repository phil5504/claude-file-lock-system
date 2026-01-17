#!/usr/bin/env python3
"""
File Lock Validator Hook for Claude Code
Checks server-side lock registry AND code section locks before deploy operations.

Features:
1. Checks if file is locked by another user (registry-based)
2. Checks if server file has LOCKED code sections that would be modified

Type: PreToolUse
Matcher: mcp__deploy-mcp__deploy_upload|mcp__deploy-mcp__deploy_sync

Exit codes:
- 0: Allow operation
- 2: Block operation (file locked or code section locked)
"""
import sys
import json
import os
import re
import subprocess
from pathlib import Path
from datetime import datetime

# Configuration - UPDATE THESE FOR YOUR SETUP
SSH_KEY = os.path.expanduser("~/.ssh/YOUR_SSH_KEY")
SSH_HOST = "user@your-server.com"
REGISTRY_PATH = "~/path/to/.file-locks/registry.json"
SESSION_FILE = Path.home() / ".claude" / "file-lock-session.json"

# Patterns for locked code sections
LOCK_SECTION_PATTERN = r'(?://|#|/\*|<!--)\s*[═=]*\s*\n?\s*(?://|#)?\s*LOCKED:\s*([^\n]+)'
END_LOCK_PATTERN = r'(?://|#|/\*|<!--)\s*[═=]*\s*\n?\s*(?://|#)?\s*END\s*LOCKED'


def get_session_info():
    """Get current session info from local file."""
    if SESSION_FILE.exists():
        try:
            return json.loads(SESSION_FILE.read_text())
        except:
            pass
    return {
        "user": os.environ.get("USERNAME", "unknown"),
        "session_id": f"session-{os.getpid()}",
        "machine": os.environ.get("COMPUTERNAME", "unknown")
    }


def ssh_read_registry():
    """Read lock registry from server."""
    try:
        result = subprocess.run(
            ["ssh", "-i", SSH_KEY, "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
             SSH_HOST, f"cat {REGISTRY_PATH} 2>/dev/null || echo '{{}}'"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout.strip())
        return {}
    except Exception as e:
        return {}


def ssh_read_file(remote_path: str) -> str:
    """Read file content from server."""
    try:
        result = subprocess.run(
            ["ssh", "-i", SSH_KEY, "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
             SSH_HOST, f"cat '{remote_path}' 2>/dev/null"],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode == 0:
            return result.stdout
        return ""
    except Exception as e:
        return ""


def find_locked_sections(content: str) -> list:
    """
    Find all LOCKED sections in file content.
    Returns list of dicts with: name, content (the locked code block)
    """
    sections = []

    # Find all LOCKED: markers
    for match in re.finditer(LOCK_SECTION_PATTERN, content, re.IGNORECASE):
        lock_name = match.group(1).strip()
        start_pos = match.start()

        # Find the corresponding END LOCKED
        remaining = content[match.end():]
        end_match = re.search(END_LOCK_PATTERN, remaining, re.IGNORECASE)

        if end_match:
            # Include some context after END LOCKED (closing decorations)
            end_pos = match.end() + end_match.end()
            # Check for trailing decoration line
            after_end = content[end_pos:end_pos+100]
            trailing = re.match(r'[^\n]*\n\s*(?://|#|/\*|<!--)\s*[═=]+[^\n]*', after_end)
            if trailing:
                end_pos += trailing.end()

            locked_content = content[start_pos:end_pos]
            sections.append({
                'name': lock_name,
                'content': locked_content
            })

    return sections


def check_code_sections(remote_path: str, local_file: str) -> tuple:
    """
    Check if upload would modify locked code sections on server.
    Returns: (allowed: bool, section_name: str or None, message: str)
    """
    # Read server file
    server_content = ssh_read_file(remote_path)
    if not server_content:
        return True, None, "Server file empty or doesn't exist"

    # Find locked sections in server file
    locked_sections = find_locked_sections(server_content)
    if not locked_sections:
        return True, None, "No locked sections in server file"

    # Read local file
    try:
        local_content = Path(local_file).read_text(encoding='utf-8', errors='ignore')
    except:
        return True, None, "Could not read local file"

    # Check if each locked section is preserved in local file
    for section in locked_sections:
        if section['content'] not in local_content:
            return False, section['name'], f"Upload would modify/remove locked section: {section['name']}"

    return True, None, "All locked sections preserved"


def check_lock(remote_path: str, registry: dict, session_info: dict) -> tuple:
    """
    Check if file is locked.
    Returns: (allowed: bool, level: str, message: str)
    """
    files = registry.get("files", {})

    if remote_path not in files:
        return True, "free", "File not locked"

    lock = files[remote_path]

    # Check expiry
    expires = lock.get("expires", "")
    if expires:
        try:
            exp_time = datetime.fromisoformat(expires.replace("Z", "+00:00"))
            if datetime.now().astimezone() > exp_time:
                return True, "expired", "Lock expired"
        except:
            pass

    # Check if same user/session
    if lock.get("user") == session_info.get("user"):
        if lock.get("session") == session_info.get("session_id"):
            return True, "owned", "You own this lock"
        return True, "same_user", f"Locked by you in another session"

    # Different user
    level = lock.get("level", "locked")
    other_user = lock.get("user", "unknown")
    task = lock.get("task", "unknown task")
    expires = lock.get("expires", "unknown")

    if level == "caution":
        return True, "caution", f"WARNING: {other_user} is working on this ({task})"

    if level in ["locked", "critical"]:
        return False, level, f"LOCKED by {other_user}: {task} (expires: {expires})"

    return True, "free", "OK"


def main():
    try:
        input_data = json.load(sys.stdin)
    except:
        sys.exit(0)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    # Only check deploy upload/sync operations
    if "deploy_upload" not in tool_name and "deploy_sync" not in tool_name:
        sys.exit(0)

    # Extract paths
    remote_path = tool_input.get("remote_path", "")
    local_file = tool_input.get("local_file", "")

    if not remote_path:
        sys.exit(0)

    # Get session info
    session_info = get_session_info()

    # ========================================
    # CHECK 1: Registry-based file lock
    # ========================================
    registry = ssh_read_registry()

    if registry:
        allowed, level, message = check_lock(remote_path, registry, session_info)

        if not allowed:
            print("=" * 65, file=sys.stderr)
            print(f"  BLOCKED: File is {level.upper()}", file=sys.stderr)
            print("=" * 65, file=sys.stderr)
            print(f"  {message}", file=sys.stderr)
            print("", file=sys.stderr)
            print("  To unlock, ask the other user or run:", file=sys.stderr)
            print(f"    SSH: ~/path/.file-locks/unlock.sh '{remote_path}' --force", file=sys.stderr)
            print("=" * 65, file=sys.stderr)
            sys.exit(2)

        if level == "caution":
            print(f"CAUTION: {message}", file=sys.stderr)

    # ========================================
    # CHECK 2: Code section locks (only for upload)
    # ========================================
    if "deploy_upload" in tool_name and local_file:
        allowed, section_name, message = check_code_sections(remote_path, local_file)

        if not allowed:
            print("=" * 65, file=sys.stderr)
            print("  BLOCKED: UPLOAD WOULD MODIFY LOCKED CODE SECTION", file=sys.stderr)
            print("=" * 65, file=sys.stderr)
            print(f"  Server-filen har låste kode-sektioner!", file=sys.stderr)
            print("", file=sys.stderr)
            print(f"  Låst sektion: {section_name}", file=sys.stderr)
            print("", file=sys.stderr)
            print("  Din lokale fil mangler eller har ændret denne sektion.", file=sys.stderr)
            print("  Låste sektioner er markeret med:", file=sys.stderr)
            print("    // LOCKED: [Projekt] | [Bruger] | [Dato]", file=sys.stderr)
            print("    [beskyttet kode]", file=sys.stderr)
            print("    // END LOCKED", file=sys.stderr)
            print("", file=sys.stderr)
            print("  LØSNING:", file=sys.stderr)
            print("  1. Download server-filen først (deploy_download)", file=sys.stderr)
            print("  2. Behold de låste sektioner i din lokale fil", file=sys.stderr)
            print("  3. Tilføj din kode UDENFOR de låste sektioner", file=sys.stderr)
            print("=" * 65, file=sys.stderr)
            sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    main()
