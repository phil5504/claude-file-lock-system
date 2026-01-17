# File Lock Manager for Claude Code
# Usage:
#   .\file-lock.ps1 status                     # Show all locks
#   .\file-lock.ps1 lock <path> <task>         # Lock a file
#   .\file-lock.ps1 unlock <path>              # Unlock a file
#   .\file-lock.ps1 cleanup                    # Remove expired locks

param(
    [Parameter(Position=0)]
    [string]$Action,

    [Parameter(Position=1)]
    [string]$FilePath,

    [Parameter(Position=2)]
    [string]$Task = "Working on file",

    [int]$TTL = 60,

    [string]$Level = "locked"
)

# Configuration - UPDATE THESE FOR YOUR SETUP
$SSH_KEY = "$env:USERPROFILE\.ssh\YOUR_SSH_KEY"
$SSH_HOST = "user@your-server.com"
$LOCK_DIR = "~/path/to/.file-locks"

# Prevent Git Bash path conversion (MSYS)
$env:MSYS_NO_PATHCONV = "1"
$env:MSYS2_ARG_CONV_EXCL = "*"

# Get session info
$SessionFile = "$env:USERPROFILE\.claude\file-lock-session.json"
if (Test-Path $SessionFile) {
    $Session = Get-Content $SessionFile | ConvertFrom-Json
} else {
    $Session = @{
        user = $env:USERNAME
        session_id = "manual-$(Get-Random)"
    }
}

switch ($Action) {
    "status" {
        if ($FilePath) {
            ssh -i $SSH_KEY -o ConnectTimeout=5 -o BatchMode=yes $SSH_HOST "$LOCK_DIR/status.sh '$FilePath'"
        } else {
            ssh -i $SSH_KEY -o ConnectTimeout=5 -o BatchMode=yes $SSH_HOST "$LOCK_DIR/status.sh"
        }
    }
    "lock" {
        if (-not $FilePath) {
            Write-Host "Usage: file-lock.ps1 lock <path> [task] [-TTL minutes] [-Level locked|caution|critical]"
            Write-Host ""
            Write-Host "Examples:"
            Write-Host "  .\file-lock.ps1 lock /var/www/site/wp-content/themes/child/functions.php 'Fixing cart bug'"
            Write-Host "  .\file-lock.ps1 lock /path/to/file.php 'My task' -TTL 120 -Level caution"
            exit 1
        }
        ssh -i $SSH_KEY -o ConnectTimeout=5 -o BatchMode=yes $SSH_HOST `
            "$LOCK_DIR/lock.sh '$FilePath' '$($Session.user)' '$($Session.session_id)' '$Task' $TTL $Level"
    }
    "unlock" {
        if (-not $FilePath) {
            Write-Host "Usage: file-lock.ps1 unlock <path>"
            exit 1
        }
        ssh -i $SSH_KEY -o ConnectTimeout=5 -o BatchMode=yes $SSH_HOST `
            "$LOCK_DIR/unlock.sh '$FilePath' '$($Session.user)'"
    }
    "force-unlock" {
        if (-not $FilePath) {
            Write-Host "Usage: file-lock.ps1 force-unlock <path>"
            exit 1
        }
        Write-Host "WARNING: Force unlocking file owned by another user!"
        ssh -i $SSH_KEY -o ConnectTimeout=5 -o BatchMode=yes $SSH_HOST `
            "$LOCK_DIR/unlock.sh '$FilePath' '' --force"
    }
    "cleanup" {
        ssh -i $SSH_KEY -o ConnectTimeout=5 -o BatchMode=yes $SSH_HOST "$LOCK_DIR/cleanup.sh"
    }
    default {
        Write-Host "============================================="
        Write-Host "  File Lock Manager for Claude Code"
        Write-Host "============================================="
        Write-Host ""
        Write-Host "Commands:"
        Write-Host "  status              - Show all current locks"
        Write-Host "  status <path>       - Check specific file"
        Write-Host "  lock <path> [task]  - Lock a file"
        Write-Host "  unlock <path>       - Unlock your file"
        Write-Host "  force-unlock <path> - Force unlock (admin)"
        Write-Host "  cleanup             - Remove expired locks"
        Write-Host ""
        Write-Host "Options:"
        Write-Host "  -TTL <minutes>      - Lock duration (default: 60)"
        Write-Host "  -Level <level>      - caution|locked|critical (default: locked)"
        Write-Host ""
        Write-Host "Examples:"
        Write-Host "  .\file-lock.ps1 status"
        Write-Host "  .\file-lock.ps1 lock /var/www/.../functions.php 'Fixing cart'"
        Write-Host "  .\file-lock.ps1 unlock /var/www/.../functions.php"
        Write-Host ""
        Write-Host "Session: $($Session.user) ($($Session.session_id))"
    }
}
