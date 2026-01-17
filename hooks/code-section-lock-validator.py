#!/usr/bin/env python3
"""
PreToolUse hook to prevent modifications to locked code sections.

Locked sections are marked with comments:
    // ═══════════════════════════════════════════════════════════════
    // LOCKED: [Project Name] | [User] | [Date]
    // DO NOT MODIFY - Project completed
    // ═══════════════════════════════════════════════════════════════
    [protected code]
    // ═══════════════════════════════════════════════════════════════
    // END LOCKED: [Project Name]
    // ═══════════════════════════════════════════════════════════════

Also supports:
    # LOCKED: ... (Python/Bash)
    /* LOCKED: ... */ (CSS)
    <!-- LOCKED: ... --> (HTML)

Type: PreToolUse
Matcher: Edit|Write

Exit codes:
- 0: Allow operation
- 2: Block operation (would modify locked section)
"""

import json
import sys
import re
from pathlib import Path


def find_locked_sections(content: str) -> list:
    """
    Find all locked sections in file content.
    Returns list of dicts with: name, start_pos, end_pos, content
    """
    sections = []

    # Combined pattern to find LOCKED markers
    lock_pattern = r'(?://|#|/\*|<!--)\s*[═=]*\s*\n?\s*(?://|#)?\s*LOCKED:\s*([^\n]+)'
    end_pattern = r'(?://|#|/\*|<!--)\s*[═=]*\s*\n?\s*(?://|#)?\s*END\s*LOCKED[^\n]*(?:\n\s*(?://|#|/\*|<!--)\s*[═=]+)?'

    # Find all LOCKED: markers
    for match in re.finditer(lock_pattern, content, re.IGNORECASE):
        lock_name = match.group(1).strip()
        start_pos = match.start()

        # Find the corresponding END LOCKED
        remaining = content[match.end():]
        end_match = re.search(end_pattern, remaining, re.IGNORECASE)

        if end_match:
            end_pos = match.end() + end_match.end()
            locked_content = content[start_pos:end_pos]

            sections.append({
                'name': lock_name,
                'start': start_pos,
                'end': end_pos,
                'content': locked_content
            })

    return sections


def check_overlap(edit_text: str, locked_sections: list, file_content: str) -> tuple:
    """
    Check if edit_text overlaps with any locked section.
    Returns: (overlaps: bool, section_name: str or None)
    """
    if not edit_text or not locked_sections:
        return False, None

    # Find where edit_text appears in file
    edit_pos = file_content.find(edit_text)
    if edit_pos == -1:
        return False, None

    edit_end = edit_pos + len(edit_text)

    # Check overlap with each locked section
    for section in locked_sections:
        # Check if ranges overlap
        if edit_pos < section['end'] and edit_end > section['start']:
            return True, section['name']

    return False, None


def read_file_content(file_path: str) -> str:
    """Read file content, return empty string if file doesn't exist."""
    try:
        path = Path(file_path)
        if path.exists():
            return path.read_text(encoding='utf-8', errors='ignore')
    except:
        pass
    return ""


def main():
    try:
        input_data = json.load(sys.stdin)
    except:
        sys.exit(0)

    tool_name = input_data.get('tool_name', '')
    tool_input = input_data.get('tool_input', {})

    # Only check Edit and Write operations
    if tool_name not in ['Edit', 'Write']:
        sys.exit(0)

    file_path = tool_input.get('file_path', '')
    if not file_path:
        sys.exit(0)

    # Read current file content
    current_content = read_file_content(file_path)
    if not current_content:
        sys.exit(0)  # New file or can't read - allow

    # Find locked sections
    locked_sections = find_locked_sections(current_content)
    if not locked_sections:
        sys.exit(0)  # No locked sections - allow

    # For Edit: check if old_string overlaps with locked section
    if tool_name == 'Edit':
        old_string = tool_input.get('old_string', '')
        overlaps, section_name = check_overlap(old_string, locked_sections, current_content)

        if overlaps:
            error_msg = f"""
╔══════════════════════════════════════════════════════════════════╗
║  BLOCKED: ATTEMPTING TO MODIFY LOCKED CODE SECTION               ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  Denne kode-sektion er LÅST og må ikke ændres!                   ║
║                                                                  ║
║  Låst sektion: {section_name[:45]:<45} ║
║                                                                  ║
║  Filen indeholder låst kode markeret med:                        ║
║    // LOCKED: [Project] | [User] | [Date]                        ║
║    [beskyttet kode]                                              ║
║    // END LOCKED                                                 ║
║                                                                  ║
║  MULIGHEDER:                                                     ║
║  1. Tilføj din kode UDENFOR den låste sektion                    ║
║  2. Kontakt ejeren hvis ændring er nødvendig                     ║
║  3. Brug --force-unlock (kun i nødstilfælde)                     ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""
            print(error_msg, file=sys.stderr)
            sys.exit(2)

    # For Write: check if new content would remove/modify locked sections
    if tool_name == 'Write':
        new_content = tool_input.get('content', '')

        # Check if all locked sections from original are preserved in new content
        for section in locked_sections:
            if section['content'] not in new_content:
                error_msg = f"""
╔══════════════════════════════════════════════════════════════════╗
║  BLOCKED: WRITE WOULD REMOVE/MODIFY LOCKED CODE                  ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  Din Write operation ville fjerne eller ændre låst kode!         ║
║                                                                  ║
║  Låst sektion: {section['name'][:45]:<45} ║
║                                                                  ║
║  Brug Edit tool i stedet for at tilføje kode uden at             ║
║  påvirke de låste sektioner.                                     ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""
                print(error_msg, file=sys.stderr)
                sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    main()
