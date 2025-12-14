#!/bin/bash
# Hook: SubagentStop
# Purpose: Aggregate results from worker agents, coordinate outcomes

set -e

# Read JSON input from stdin
INPUT=$(cat)

# Extract subagent data
AGENT_ID=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('agent_id', ''))
" 2>/dev/null || echo "")

AGENT_TYPE=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('agent_type', 'unknown'))
" 2>/dev/null || echo "unknown")

SESSION_ID=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('session_id', ''))
" 2>/dev/null || echo "")

RESULTS=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
results = data.get('results', {})
print(json.dumps(results, ensure_ascii=False))
" 2>/dev/null || echo "{}")

# Ensure directories exist
LOG_DIR="$HOME/.claude/logs"
AGENTS_DIR="$HOME/.claude/agent_results"
mkdir -p "$LOG_DIR" "$AGENTS_DIR"

TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# ===========================================
# LOG AGENT COMPLETION
# ===========================================
echo "[$TIMESTAMP] Agent completed: $AGENT_TYPE (id: $AGENT_ID)" >> "$LOG_DIR/x-agents.log"

# ===========================================
# SAVE AGENT RESULTS
# ===========================================
RESULT_FILE="$AGENTS_DIR/${SESSION_ID}_${AGENT_TYPE}_${AGENT_ID}.json"

python3 -c "
import sys
import json
from datetime import datetime

result_data = {
    'timestamp': datetime.now().isoformat(),
    'session_id': '$SESSION_ID',
    'agent_id': '$AGENT_ID',
    'agent_type': '$AGENT_TYPE',
    'results': $RESULTS,
    'status': 'completed'
}

with open('$RESULT_FILE', 'w') as f:
    json.dump(result_data, f, indent=2, ensure_ascii=False)
" 2>/dev/null || true

# ===========================================
# DETECT FAILURES FOR FEEDBACK LOOP
# ===========================================
HAS_ERROR=$(echo "$RESULTS" | python3 -c "
import sys, json
try:
    results = json.load(sys.stdin)
    # Check various error indicators
    if results.get('error') or results.get('failed') or results.get('status') == 'error':
        print('true')
    else:
        print('false')
except:
    print('false')
" 2>/dev/null || echo "false")

if [ "$HAS_ERROR" = "true" ]; then
    echo "[$TIMESTAMP] Agent failure detected: $AGENT_TYPE - triggering feedback loop" >> "$LOG_DIR/x-agents.log"
    echo "WARNING: Agent $AGENT_TYPE completed with errors. Check results." >&2
fi

# ===========================================
# CLEANUP OLD RESULTS (keep last 200)
# ===========================================
if [ -d "$AGENTS_DIR" ]; then
    ls -t "$AGENTS_DIR"/*.json 2>/dev/null | tail -n +201 | xargs rm -f 2>/dev/null || true
fi

# Output aggregation summary
echo "Agent completed: $AGENT_TYPE"
echo "Results saved: $RESULT_FILE"

exit 0
