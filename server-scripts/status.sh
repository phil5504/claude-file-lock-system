#!/bin/bash
# Usage: ./status.sh [file_path]

FILE_PATH="$1"
LOCK_DIR="$HOME/new-staging/.file-locks"
REGISTRY="$LOCK_DIR/registry.json"

if [ ! -f "$REGISTRY" ]; then
  echo "No locks found"
  exit 0
fi

if ! command -v jq &> /dev/null; then
  echo "jq not installed - showing raw registry:"
  cat "$REGISTRY"
  exit 0
fi

# Cleanup expired locks first
NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
jq --arg now "$NOW" '
  .files = (.files | to_entries | map(select(.value.expires > $now)) | from_entries) |
  .last_cleanup = $now
' "$REGISTRY" > "$REGISTRY.tmp" 2>/dev/null && mv "$REGISTRY.tmp" "$REGISTRY"

if [ -z "$FILE_PATH" ]; then
  COUNT=$(jq '.files | length' "$REGISTRY")
  if [ "$COUNT" == "0" ]; then
    echo "No active locks"
  else
    echo "=== CURRENT FILE LOCKS ($COUNT) ==="
    jq -r '.files | to_entries[] | "\(.value.level | ascii_upcase): \(.key)\n  User: \(.value.user)\n  Task: \(.value.task)\n  Expires: \(.value.expires)\n"' "$REGISTRY"
  fi
else
  jq -r --arg path "$FILE_PATH" '
    if .files[$path] then
      "LOCKED by \(.files[$path].user)\nTask: \(.files[$path].task)\nLevel: \(.files[$path].level)\nExpires: \(.files[$path].expires)"
    else
      "NOT LOCKED"
    end
  ' "$REGISTRY"
fi
