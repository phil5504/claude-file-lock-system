#!/bin/bash
# Usage: ./unlock.sh <file_path> [user] [--force]

FILE_PATH="$1"
USER="$2"
FORCE="$3"

LOCK_DIR="$HOME/new-staging/.file-locks"
REGISTRY="$LOCK_DIR/registry.json"
MUTEX="$LOCK_DIR/.lock"

if [ -z "$FILE_PATH" ]; then
    echo "Usage: ./unlock.sh <file_path> [user] [--force]"
    exit 1
fi

(
  flock -x -w 5 200 || { echo "ERROR: Could not acquire mutex"; exit 1; }

  if [ ! -f "$REGISTRY" ]; then
    echo "ERROR: No registry found"
    exit 1
  fi

  if command -v jq &> /dev/null; then
    CURRENT_USER=$(jq -r --arg path "$FILE_PATH" '.files[$path].user // empty' "$REGISTRY")

    if [ -z "$CURRENT_USER" ]; then
      echo "OK: File was not locked"
      exit 0
    fi

    if [ "$FORCE" != "--force" ] && [ -n "$USER" ] && [ "$CURRENT_USER" != "$USER" ]; then
      echo "ERROR: File locked by $CURRENT_USER. Use --force to override."
      exit 1
    fi

    jq --arg path "$FILE_PATH" 'del(.files[$path])' "$REGISTRY" > "$REGISTRY.tmp" \
      && mv "$REGISTRY.tmp" "$REGISTRY"

    echo "OK: Unlocked $FILE_PATH"
  else
    echo "ERROR: jq not installed"
    exit 1
  fi

) 200>"$MUTEX"
