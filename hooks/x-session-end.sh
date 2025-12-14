#!/bin/bash
# Hook: SessionEnd
# Purpose: Final cleanup, memory persistence, metrics logging

set -e

# Read JSON input from stdin
INPUT=$(cat)

# Extract session data
REASON=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('reason', 'other'))
" 2>/dev/null || echo "other")

SESSION_ID=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('session_id', ''))
" 2>/dev/null || echo "")

# Ensure directories exist
LOG_DIR="$HOME/.claude/logs"
SESSIONS_DIR="$HOME/.claude/sessions"
METRICS_DIR="$HOME/.claude/metrics"
mkdir -p "$LOG_DIR" "$SESSIONS_DIR" "$METRICS_DIR"

TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# ===========================================
# LOG SESSION END
# ===========================================
echo "[$TIMESTAMP] Session ended: $SESSION_ID (reason: $REASON)" >> "$LOG_DIR/x-sessions.log"

# ===========================================
# SAVE SESSION METRICS
# ===========================================
METRICS_FILE="$METRICS_DIR/session_${SESSION_ID}.json"

python3 -c "
import sys
import json
from datetime import datetime

metrics = {
    'session_id': '$SESSION_ID',
    'end_time': datetime.now().isoformat(),
    'end_reason': '$REASON',
    'status': 'completed'
}

with open('$METRICS_FILE', 'w') as f:
    json.dump(metrics, f, indent=2)
" 2>/dev/null || true

# ===========================================
# CLEANUP TEMPORARY FILES
# ===========================================
TEMP_DIR="$HOME/.claude/tmp"
if [ -d "$TEMP_DIR" ]; then
    # Remove temp files older than 1 hour
    find "$TEMP_DIR" -type f -mmin +60 -delete 2>/dev/null || true
fi

# ===========================================
# CLEANUP OLD SESSION FILES (keep last 50)
# ===========================================
if [ -d "$SESSIONS_DIR" ]; then
    ls -t "$SESSIONS_DIR"/*.state 2>/dev/null | tail -n +51 | xargs rm -f 2>/dev/null || true
fi

# ===========================================
# ARCHIVE OLD LOGS (keep last 5000 lines per log)
# ===========================================
for logfile in "$LOG_DIR"/x-*.log; do
    if [ -f "$logfile" ]; then
        tail -n 5000 "$logfile" > "$logfile.tmp" 2>/dev/null && mv "$logfile.tmp" "$logfile" || true
    fi
done

# ===========================================
# CLEANUP OLD METRICS (keep last 100)
# ===========================================
if [ -d "$METRICS_DIR" ]; then
    ls -t "$METRICS_DIR"/session_*.json 2>/dev/null | tail -n +101 | xargs rm -f 2>/dev/null || true
fi

# Output summary
echo "Session ended cleanly."
echo "Reason: $REASON"

exit 0
