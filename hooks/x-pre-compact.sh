#!/bin/bash
# Hook: PreCompact
# Purpose: Save critical context before context compaction

set -e

# Read JSON input from stdin
INPUT=$(cat)

# Extract data
TRIGGER=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('trigger', 'auto'))
" 2>/dev/null || echo "auto")

SESSION_ID=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('session_id', ''))
" 2>/dev/null || echo "")

CUSTOM_INSTRUCTIONS=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
instructions = data.get('custom_instructions')
print(instructions if instructions else '')
" 2>/dev/null || echo "")

# Ensure directories exist
LOG_DIR="$HOME/.claude/logs"
CHECKPOINT_DIR="$HOME/.claude/checkpoints"
mkdir -p "$LOG_DIR" "$CHECKPOINT_DIR"

TIMESTAMP=$(date '+%Y%m%d_%H%M%S')

# Log compact event
echo "[$(date '+%Y-%m-%d %H:%M:%S')] PreCompact: trigger=$TRIGGER session=$SESSION_ID" >> "$LOG_DIR/x-compacts.log"

# ===========================================
# SAVE CHECKPOINT DATA
# ===========================================

CHECKPOINT_FILE="$CHECKPOINT_DIR/checkpoint_${SESSION_ID}_${TIMESTAMP}.json"

# Create checkpoint with available context
python3 -c "
import sys
import json
from datetime import datetime

checkpoint = {
    'timestamp': datetime.now().isoformat(),
    'session_id': '$SESSION_ID',
    'trigger': '$TRIGGER',
    'custom_instructions': '''$CUSTOM_INSTRUCTIONS''',
    'preserved_context': {
        'note': 'Context checkpoint before compaction',
        'recovery_hint': 'Use /sc:load to restore session context'
    }
}

with open('$CHECKPOINT_FILE', 'w') as f:
    json.dump(checkpoint, f, indent=2, ensure_ascii=False)

print(f'Checkpoint saved: $CHECKPOINT_FILE')
" 2>/dev/null || echo "Checkpoint save failed (non-critical)"

# ===========================================
# CLEANUP OLD CHECKPOINTS (keep last 20)
# ===========================================
if [ -d "$CHECKPOINT_DIR" ]; then
    ls -t "$CHECKPOINT_DIR"/checkpoint_*.json 2>/dev/null | tail -n +21 | xargs rm -f 2>/dev/null || true
fi

# Output context preservation info
echo "Context checkpoint saved before compaction."
echo "Session: $SESSION_ID"
echo "Trigger: $TRIGGER"

exit 0
