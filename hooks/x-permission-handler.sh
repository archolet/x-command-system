#!/bin/bash
# Hook: PermissionRequest
# Purpose: Handle permission requests - auto-approve safe patterns, log requests

set -e

# Read JSON input from stdin
INPUT=$(cat)

# Extract permission data
PERMISSION_TYPE=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('permission_type', 'unknown'))
" 2>/dev/null || echo "unknown")

TOOL_NAME=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('tool_name', ''))
" 2>/dev/null || echo "")

FILE_PATH=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('file_path', ''))
" 2>/dev/null || echo "")

COMMAND=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('command', ''))
" 2>/dev/null || echo "")

SESSION_ID=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('session_id', ''))
" 2>/dev/null || echo "")

# Ensure log directory exists
LOG_DIR="$HOME/.claude/logs"
mkdir -p "$LOG_DIR"

# Log all permission requests
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Permission: type=$PERMISSION_TYPE tool=$TOOL_NAME file=$FILE_PATH cmd=$COMMAND" >> "$LOG_DIR/x-permissions.log"

# ===========================================
# AUTO-APPROVE PATTERNS (Safe Operations)
# ===========================================

# Read-only tools are always safe
case "$TOOL_NAME" in
    Read|Grep|Glob|LS)
        # Auto-approve read operations
        echo "Auto-approved: Read-only operation ($TOOL_NAME)"
        exit 0
        ;;
esac

# Safe bash commands
if [ "$TOOL_NAME" = "Bash" ] && [ -n "$COMMAND" ]; then
    # Safe commands pattern
    SAFE_PATTERNS=(
        "ls"
        "cat"
        "echo"
        "pwd"
        "which"
        "git status"
        "git log"
        "git diff"
        "git branch"
        "npm list"
        "dotnet --version"
        "node --version"
        "python --version"
    )

    for pattern in "${SAFE_PATTERNS[@]}"; do
        if [[ "$COMMAND" == "$pattern"* ]]; then
            echo "Auto-approved: Safe bash command ($COMMAND)"
            exit 0
        fi
    done
fi

# ===========================================
# REQUIRE HUMAN APPROVAL (Dangerous Operations)
# ===========================================

# Database migrations
if [[ "$COMMAND" == *"migration"* ]] || [[ "$COMMAND" == *"migrate"* ]]; then
    echo "WARNING: Database migration detected. Requires explicit approval." >&2
    # Don't block, just warn - let Claude ask for permission
fi

# Force push
if [[ "$COMMAND" == *"git push"*"--force"* ]] || [[ "$COMMAND" == *"git push"*"-f"* ]]; then
    echo "WARNING: Force push detected. This is destructive!" >&2
fi

# Production deployments
if [[ "$COMMAND" == *"deploy"*"prod"* ]] || [[ "$COMMAND" == *"production"* ]]; then
    echo "WARNING: Production deployment detected." >&2
fi

# Default: Allow but don't auto-approve (let normal permission flow handle)
exit 0
