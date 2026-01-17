# Claude Code File Lock System

Multi-user fil-koordinering for Claude Code. Forhindrer at flere brugere overskriver hinandens arbejde.

## Features

- **Fil-låsning** - Lås hele filer mens du arbejder
- **Kode-sektion låsning** - Lås specifikke kode-blokke permanent
- **Automatisk blokering** - Hooks blokerer upload til låste filer
- **Server-side registry** - Alle ser samme låse-status
- **TTL-baseret expiry** - Låse udløber automatisk

## Installation

### 1. Klon repository

```bash
git clone https://github.com/YOUR-USERNAME/claude-file-lock-system.git
cd claude-file-lock-system
```

### 2. Kør install script

**Windows (PowerShell):**
```powershell
.\install.ps1
```

**Eller manuel installation:**
```powershell
# Kopier hooks
Copy-Item -Path ".\hooks\*" -Destination "$env:USERPROFILE\.claude\hooks\" -Force

# Kopier scripts
Copy-Item -Path ".\scripts\*" -Destination "$env:USERPROFILE\.claude\scripts\" -Force

# Kopier dokumentation
Copy-Item -Path ".\docs\*" -Destination "$env:USERPROFILE\.claude\docs\" -Force
```

### 3. Opdater settings.json

Tilføj følgende til din `~/.claude/settings.json` under `hooks.PreToolUse`:

```json
{
  "matcher": "mcp__deploy-mcp__",
  "hooks": [
    {
      "type": "command",
      "command": "python C:/Users/YOUR-USERNAME/.claude/hooks/enforce-file-lock-docs.py",
      "timeout": 5
    },
    {
      "type": "command",
      "command": "python C:/Users/YOUR-USERNAME/.claude/hooks/file-lock-validator.py",
      "timeout": 15
    }
  ]
},
{
  "matcher": "Edit|Write",
  "hooks": [
    {
      "type": "command",
      "command": "python C:/Users/YOUR-USERNAME/.claude/hooks/code-section-lock-validator.py"
    }
  ]
}
```

Og under `hooks.SessionStart`:

```json
{
  "hooks": [
    {
      "type": "command",
      "command": "python C:/Users/YOUR-USERNAME/.claude/hooks/init-lock-session.py"
    }
  ]
}
```

### 4. Server Setup

Upload server scripts til din server:

```bash
# SSH til server
ssh user@your-server.com

# Opret mappe
mkdir -p ~/new-staging/.file-locks

# Upload scripts (fra lokal)
scp server-scripts/*.sh user@your-server.com:~/new-staging/.file-locks/

# Gør executable
ssh user@your-server.com "chmod +x ~/new-staging/.file-locks/*.sh"

# Opret tom registry
ssh user@your-server.com 'echo "{\"version\":1,\"files\":{},\"critical_paths\":[]}" > ~/new-staging/.file-locks/registry.json'
```

### 5. Genstart Claude Code

```bash
claude --resume
```

## Brug

### Fil-låsning (temporær)

```bash
# Tjek status
~/new-staging/.file-locks/status.sh

# Lås fil
~/new-staging/.file-locks/lock.sh "/path/to/file.php" "username" "session" "Task" 60 locked

# Frigiv
~/new-staging/.file-locks/unlock.sh "/path/to/file.php"
```

### Kode-sektion låsning (permanent)

Tilføj markører i din kode:

```php
// ═══════════════════════════════════════════════════════════════
// LOCKED: Project Name | username | 2026-01-17
// DO NOT MODIFY - Project completed
// ═══════════════════════════════════════════════════════════════
function my_locked_function() {
    // Denne kode kan ikke ændres
}
// ═══════════════════════════════════════════════════════════════
// END LOCKED: Project Name
// ═══════════════════════════════════════════════════════════════
```

## Konfiguration

### SSH Konfiguration

Opdater `file-lock-validator.py` med dine SSH credentials:

```python
SSH_KEY = os.path.expanduser("~/.ssh/YOUR_KEY")
SSH_HOST = "user@your-server.com"
REGISTRY_PATH = "~/path/to/.file-locks/registry.json"
```

### Lock Niveauer

| Niveau | Opførsel |
|--------|----------|
| `caution` | Advarsel, tillader override |
| `locked` | Blokerer upload (standard) |
| `critical` | Blokerer + kræver bekræftelse |

## Filer

```
claude-file-lock-system/
├── README.md
├── install.ps1                 # Windows install script
├── settings-snippet.json       # Hook konfiguration til settings.json
├── hooks/
│   ├── file-lock-validator.py      # Deploy hook (registry + kode-sektioner)
│   ├── code-section-lock-validator.py  # Lokal Edit/Write hook
│   ├── enforce-file-lock-docs.py   # Tvinger læsning af docs
│   └── init-lock-session.py        # Session ID generator
├── scripts/
│   └── file-lock.ps1               # CLI wrapper
├── server-scripts/
│   ├── lock.sh                     # Lås fil
│   ├── unlock.sh                   # Frigiv lås
│   ├── status.sh                   # Vis låse
│   └── cleanup.sh                  # Fjern udløbne
└── docs/
    └── FILE-LOCK-SYSTEM.md         # Fuld dokumentation
```

## Licens

MIT
