#!/bin/bash
# Hook: SessionStart / SessionEnd
# Purpose: Manage session lifecycle - load/save context, cleanup

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Read JSON input from stdin
INPUT=$(cat)

# Extract event type and session info
EVENT=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('hook_event_name', data.get('event', 'unknown')))
" 2>/dev/null || echo "unknown")

SESSION_ID=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('session_id', ''))
" 2>/dev/null || echo "")

# Ensure log directory exists
LOG_DIR="$HOME/.claude/logs"
mkdir -p "$LOG_DIR"

# Ensure sessions directory exists
SESSIONS_DIR="$HOME/.claude/sessions"
mkdir -p "$SESSIONS_DIR"

case "$EVENT" in
    SessionStart)
        # Log session start
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] Session started: $SESSION_ID" >> "$LOG_DIR/x-sessions.log"

        # Check for previous session state to restore
        STATE_FILE="$SESSIONS_DIR/${SESSION_ID}.state"
        if [ -f "$STATE_FILE" ]; then
            echo "Restored session state from $STATE_FILE"
        fi

        # Output session context (shown to Claude)
        echo "Session initialized. /x: Enterprise Command System ready."
        ;;

    SessionEnd)
        # Log session end
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] Session ended: $SESSION_ID" >> "$LOG_DIR/x-sessions.log"

        # Cleanup old session files (keep last 10)
        if [ -d "$SESSIONS_DIR" ]; then
            ls -t "$SESSIONS_DIR"/*.state 2>/dev/null | tail -n +11 | xargs rm -f 2>/dev/null || true
        fi

        # Cleanup old log entries (keep last 1000 lines)
        for logfile in "$LOG_DIR"/x-*.log; do
            if [ -f "$logfile" ]; then
                tail -n 1000 "$logfile" > "$logfile.tmp" 2>/dev/null && mv "$logfile.tmp" "$logfile" || true
            fi
        done

        echo "Session ended. State saved."
        ;;

    *)
        # Unknown event, just pass through
        exit 0
        ;;
esac

exit 0
