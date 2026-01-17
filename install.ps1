# Claude Code File Lock System - Installer
# Run: .\install.ps1

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Claude Code File Lock System" -ForegroundColor Cyan
Write-Host "  Installer" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Paths
$ClaudeDir = "$env:USERPROFILE\.claude"
$HooksDir = "$ClaudeDir\hooks"
$ScriptsDir = "$ClaudeDir\scripts"
$DocsDir = "$ClaudeDir\docs"
$SettingsFile = "$ClaudeDir\settings.json"

# Create directories
Write-Host "[1/5] Creating directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path $HooksDir | Out-Null
New-Item -ItemType Directory -Force -Path $ScriptsDir | Out-Null
New-Item -ItemType Directory -Force -Path $DocsDir | Out-Null

# Copy hooks
Write-Host "[2/5] Copying hooks..." -ForegroundColor Yellow
Copy-Item -Path ".\hooks\*" -Destination $HooksDir -Force
Write-Host "  - file-lock-validator.py" -ForegroundColor Green
Write-Host "  - code-section-lock-validator.py" -ForegroundColor Green
Write-Host "  - enforce-file-lock-docs.py" -ForegroundColor Green
Write-Host "  - init-lock-session.py" -ForegroundColor Green

# Copy scripts
Write-Host "[3/5] Copying scripts..." -ForegroundColor Yellow
Copy-Item -Path ".\scripts\*" -Destination $ScriptsDir -Force
Write-Host "  - file-lock.ps1" -ForegroundColor Green

# Copy docs
Write-Host "[4/5] Copying documentation..." -ForegroundColor Yellow
Copy-Item -Path ".\docs\*" -Destination $DocsDir -Force
Write-Host "  - FILE-LOCK-SYSTEM.md" -ForegroundColor Green

# Update settings.json
Write-Host "[5/5] Checking settings.json..." -ForegroundColor Yellow

if (Test-Path $SettingsFile) {
    $settings = Get-Content $SettingsFile | ConvertFrom-Json

    # Check if hooks already exist
    $hasFileLockHook = $false
    if ($settings.hooks.PreToolUse) {
        foreach ($hook in $settings.hooks.PreToolUse) {
            if ($hook.hooks) {
                foreach ($h in $hook.hooks) {
                    if ($h.command -like "*file-lock-validator*") {
                        $hasFileLockHook = $true
                        break
                    }
                }
            }
        }
    }

    if ($hasFileLockHook) {
        Write-Host "  Hooks already configured in settings.json" -ForegroundColor Green
    } else {
        Write-Host "  WARNING: You need to manually add hooks to settings.json" -ForegroundColor Red
        Write-Host "  See README.md for configuration instructions" -ForegroundColor Yellow
    }
} else {
    Write-Host "  WARNING: settings.json not found" -ForegroundColor Red
    Write-Host "  Create it manually or run Claude Code first" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Installation Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Update settings.json with hook configuration (see README.md)"
Write-Host "2. Update SSH credentials in file-lock-validator.py"
Write-Host "3. Upload server-scripts to your server"
Write-Host "4. Restart Claude Code"
Write-Host ""
Write-Host "Server setup:" -ForegroundColor Yellow
Write-Host "  scp server-scripts/*.sh user@server:~/new-staging/.file-locks/"
Write-Host "  ssh user@server 'chmod +x ~/new-staging/.file-locks/*.sh'"
Write-Host ""
