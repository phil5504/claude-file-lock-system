#!/bin/bash
# Usage: ./lock.sh <file_path> <user> <session> <task> <ttl_minutes> [level]

FILE_PATH="$1"
USER="$2"
SESSION="$3"
TASK="$4"
TTL="${5:-60}"
LEVEL="${6:-locked}"

LOCK_DIR="$HOME/new-staging/.file-locks"
REGISTRY="$LOCK_DIR/registry.json"
MUTEX="$LOCK_DIR/.lock"

if [ -z "$FILE_PATH" ] || [ -z "$USER" ]; then
    echo "Usage: ./lock.sh <file_path> <user> <session> <task> [ttl_minutes] [level]"
    exit 1
fi

(
  flock -x -w 5 200 || { echo "ERROR: Could not acquire mutex"; exit 1; }

  if [ ! -f "$REGISTRY" ]; then
    echo '{"version":1,"files":{},"critical_paths":[]}' > "$REGISTRY"
  fi

  ACQUIRED=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  EXPIRES=$(date -u -d "+${TTL} minutes" +"%Y-%m-%dT%H:%M:%SZ")

  if command -v jq &> /dev/null; then
    jq --arg path "$FILE_PATH" \
       --arg user "$USER" \
       --arg session "$SESSION" \
       --arg task "$TASK" \
       --arg level "$LEVEL" \
       --arg acquired "$ACQUIRED" \
       --arg expires "$EXPIRES" \
       --argjson ttl "$TTL" \
       '.files[$path] = {
         "user": $user,
         "session": $session,
         "task": $task,
         "level": $level,
         "acquired": $acquired,
         "expires": $expires,
         "ttl_minutes": $ttl
       }' "$REGISTRY" > "$REGISTRY.tmp" && mv "$REGISTRY.tmp" "$REGISTRY"
  else
    echo "ERROR: jq not installed"
    exit 1
  fi

  echo "OK: Locked $FILE_PATH for $USER (expires: $EXPIRES)"

) 200>"$MUTEX"
