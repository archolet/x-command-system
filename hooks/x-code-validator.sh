#!/bin/bash
# Hook: PreToolUse
# Matcher: Write|Edit
# Purpose: Validate code changes before execution - protect sensitive files

set -e

# Read JSON input from stdin
INPUT=$(cat)

# Extract file path from tool_input
FILE_PATH=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
tool_input = data.get('tool_input', {})
print(tool_input.get('file_path', tool_input.get('path', '')))
" 2>/dev/null || echo "")

# If no file path, allow operation
if [ -z "$FILE_PATH" ]; then
    exit 0
fi

# Get filename and extension
FILENAME=$(basename "$FILE_PATH")
DIRNAME=$(dirname "$FILE_PATH")

# ===========================================
# BLOCKED FILES - Exit 2 to block operation
# ===========================================

# Environment files (contains secrets)
case "$FILENAME" in
    .env|.env.*|*.env)
        echo "BLOCKED: Environment files contain sensitive data. Use environment variables instead." >&2
        exit 2
        ;;
esac

# Credential files
case "$FILENAME" in
    credentials.json|secrets.json|*.secret|*.secrets|*.pem|*.key|*.p12|*.pfx)
        echo "BLOCKED: Credential/secret files should not be modified directly." >&2
        exit 2
        ;;
esac

# Lock files (integrity)
case "$FILENAME" in
    package-lock.json|yarn.lock|pnpm-lock.yaml|composer.lock|Gemfile.lock|Cargo.lock)
        echo "BLOCKED: Lock files should be updated via package manager, not directly." >&2
        exit 2
        ;;
esac

# Git internal files
if [[ "$FILE_PATH" == *".git/"* ]]; then
    echo "BLOCKED: Cannot modify .git directory files directly." >&2
    exit 2
fi

# Claude managed files
case "$FILENAME" in
    managed-mcp.json)
        echo "BLOCKED: managed-mcp.json is enterprise-managed." >&2
        exit 2
        ;;
esac

# ===========================================
# WARNED FILES - Allow but warn
# ===========================================

case "$FILENAME" in
    *.config.js|*.config.ts|appsettings.*.json|settings.json)
        echo "WARNING: Modifying configuration file. Please verify changes." >&2
        ;;
    Dockerfile|docker-compose.yml|docker-compose.yaml)
        echo "WARNING: Modifying Docker configuration. Ensure build/deploy tested." >&2
        ;;
esac

# Production files warning
if [[ "$FILE_PATH" == *"prod"* ]] || [[ "$FILE_PATH" == *"production"* ]]; then
    echo "WARNING: Modifying production-related file. Extra caution advised." >&2
fi

# All checks passed
exit 0
