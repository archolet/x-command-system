#!/bin/bash
# Hook: UserPromptSubmit
# Purpose: Intercept /x: commands and route through the prompt engineering pipeline
# Exit Codes:
#   0 = Continue normally (not a /x: command)
#   2 = Block and show plan (user sees output)

set -e

# Get script directory (for finding Python scripts)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_SCRIPT="$SCRIPT_DIR/scripts/x_prompt_router.py"

# Read JSON input from stdin
INPUT=$(cat)

# Extract prompt from JSON
PROMPT=$(echo "$INPUT" | python3 -c "import sys, json; data = json.load(sys.stdin); print(data.get('prompt', data.get('message', '')))" 2>/dev/null || echo "")

# Check if empty
if [ -z "$PROMPT" ]; then
    exit 0
fi

# Check if it's a /x: command (quick check before invoking Python)
if [[ ! "$PROMPT" =~ ^/x: ]]; then
    exit 0
fi

# Log the /x: invocation (optional)
LOG_DIR="$HOME/.claude/logs"
if [ -d "$LOG_DIR" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] /x: command received: ${PROMPT:0:100}..." >> "$LOG_DIR/x-commands.log"
fi

# Check if Python script exists
if [ ! -f "$PYTHON_SCRIPT" ]; then
    echo "Error: x_prompt_router.py not found at $PYTHON_SCRIPT" >&2
    echo "Please run install.sh first." >&2
    exit 0  # Don't block, just warn
fi

# Route through Python script
echo "$INPUT" | python3 "$PYTHON_SCRIPT"
EXIT_CODE=$?

exit $EXIT_CODE
