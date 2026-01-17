#!/bin/bash
# Usage: ./cleanup.sh

LOCK_DIR="$HOME/new-staging/.file-locks"
REGISTRY="$LOCK_DIR/registry.json"
MUTEX="$LOCK_DIR/.lock"

(
  flock -x -w 5 200 || { echo "ERROR: Could not acquire mutex"; exit 1; }

  if [ ! -f "$REGISTRY" ]; then
    echo "No registry found"
    exit 0
  fi

  if ! command -v jq &> /dev/null; then
    echo "ERROR: jq not installed"
    exit 1
  fi

  NOW=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  EXPIRED=$(jq --arg now "$NOW" '[.files | to_entries[] | select(.value.expires <= $now)] | length' "$REGISTRY")

  jq --arg now "$NOW" '
    .files = (.files | to_entries | map(select(.value.expires > $now)) | from_entries) |
    .last_cleanup = $now
  ' "$REGISTRY" > "$REGISTRY.tmp" && mv "$REGISTRY.tmp" "$REGISTRY"

  echo "Cleaned up $EXPIRED expired locks"

) 200>"$MUTEX"
