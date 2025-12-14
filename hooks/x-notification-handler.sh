#!/bin/bash
# Hook: Notification
# Purpose: Handle notifications - Slack/Discord webhooks, desktop notifications

set -e

# Read JSON input from stdin
INPUT=$(cat)

# Extract notification data
MESSAGE=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('message', ''))
" 2>/dev/null || echo "")

TITLE=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('title', '/x: Notification'))
" 2>/dev/null || echo "/x: Notification")

SESSION_ID=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('session_id', ''))
" 2>/dev/null || echo "")

# Ensure log directory exists
LOG_DIR="$HOME/.claude/logs"
mkdir -p "$LOG_DIR"

# Log notification
echo "[$(date '+%Y-%m-%d %H:%M:%S')] [$TITLE] $MESSAGE" >> "$LOG_DIR/x-notifications.log"

# ===========================================
# SLACK WEBHOOK (if configured)
# ===========================================
if [ -n "$SLACK_WEBHOOK_URL" ]; then
    curl -s -X POST -H 'Content-type: application/json' \
        --data "{\"text\":\"*${TITLE}*\n${MESSAGE}\"}" \
        "$SLACK_WEBHOOK_URL" >/dev/null 2>&1 || true
fi

# ===========================================
# DISCORD WEBHOOK (if configured)
# ===========================================
if [ -n "$DISCORD_WEBHOOK_URL" ]; then
    curl -s -X POST -H 'Content-type: application/json' \
        --data "{\"content\":\"**${TITLE}**\n${MESSAGE}\"}" \
        "$DISCORD_WEBHOOK_URL" >/dev/null 2>&1 || true
fi

# ===========================================
# DESKTOP NOTIFICATION (macOS/Linux)
# ===========================================
if [ -n "$X_DESKTOP_NOTIFICATIONS" ] && [ "$X_DESKTOP_NOTIFICATIONS" = "true" ]; then
    if command -v osascript &> /dev/null; then
        # macOS
        osascript -e "display notification \"$MESSAGE\" with title \"$TITLE\"" 2>/dev/null || true
    elif command -v notify-send &> /dev/null; then
        # Linux
        notify-send "$TITLE" "$MESSAGE" 2>/dev/null || true
    fi
fi

exit 0
