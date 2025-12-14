#!/bin/bash
# Hook: PostToolUse
# Matcher: Bash
# Purpose: Parse test results and trigger feedback loop on failures

set -e

# Read JSON input from stdin
INPUT=$(cat)

# Extract command and output
COMMAND=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
tool_input = data.get('tool_input', {})
print(tool_input.get('command', ''))
" 2>/dev/null || echo "")

OUTPUT=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
tool_output = data.get('tool_output', data.get('tool_response', ''))
if isinstance(tool_output, dict):
    print(tool_output.get('stdout', ''))
else:
    print(str(tool_output)[:5000])  # Limit output size
" 2>/dev/null || echo "")

EXIT_CODE=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
tool_output = data.get('tool_output', data.get('tool_response', {}))
if isinstance(tool_output, dict):
    print(tool_output.get('exit_code', 0))
else:
    print(0)
" 2>/dev/null || echo "0")

SESSION_ID=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(data.get('session_id', ''))
" 2>/dev/null || echo "")

# Ensure log directory exists
LOG_DIR="$HOME/.claude/logs"
mkdir -p "$LOG_DIR"

TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# ===========================================
# DETECT TEST COMMANDS
# ===========================================
IS_TEST_COMMAND="false"

# Common test command patterns
case "$COMMAND" in
    *"test"*|*"spec"*|*"jest"*|*"pytest"*|*"xunit"*|*"nunit"*|*"vitest"*|*"playwright"*)
        IS_TEST_COMMAND="true"
        ;;
    "npm run test"*|"npm test"*|"yarn test"*|"pnpm test"*)
        IS_TEST_COMMAND="true"
        ;;
    "dotnet test"*|"go test"*|"cargo test"*)
        IS_TEST_COMMAND="true"
        ;;
esac

# Skip if not a test command
if [ "$IS_TEST_COMMAND" = "false" ]; then
    exit 0
fi

# ===========================================
# PARSE TEST RESULTS
# ===========================================
FAILED_COUNT=$(echo "$OUTPUT" | python3 -c "
import sys
import re

output = sys.stdin.read()

# Try various test output patterns
patterns = [
    r'(\d+) failed',
    r'FAILED:\s*(\d+)',
    r'Failures:\s*(\d+)',
    r'(\d+) failing',
    r'Tests Failed:\s*(\d+)',
]

for pattern in patterns:
    match = re.search(pattern, output, re.IGNORECASE)
    if match:
        print(match.group(1))
        sys.exit(0)

# If exit code is non-zero but no failed count found, assume 1 failure
print('0')
" 2>/dev/null || echo "0")

PASSED_COUNT=$(echo "$OUTPUT" | python3 -c "
import sys
import re

output = sys.stdin.read()

patterns = [
    r'(\d+) passed',
    r'PASSED:\s*(\d+)',
    r'(\d+) passing',
    r'Tests Passed:\s*(\d+)',
]

for pattern in patterns:
    match = re.search(pattern, output, re.IGNORECASE)
    if match:
        print(match.group(1))
        sys.exit(0)

print('0')
" 2>/dev/null || echo "0")

# ===========================================
# LOG TEST RESULTS
# ===========================================
echo "[$TIMESTAMP] Test run: passed=$PASSED_COUNT failed=$FAILED_COUNT exit=$EXIT_CODE cmd='$COMMAND'" >> "$LOG_DIR/x-tests.log"

# ===========================================
# HANDLE TEST FAILURES
# ===========================================
if [ "$EXIT_CODE" != "0" ] || [ "$FAILED_COUNT" != "0" ]; then
    echo "[$TIMESTAMP] TEST FAILURE: $FAILED_COUNT tests failed" >> "$LOG_DIR/x-tests.log"

    # Output feedback for Claude
    echo "TEST FAILURE DETECTED"
    echo "Command: $COMMAND"
    echo "Passed: $PASSED_COUNT"
    echo "Failed: $FAILED_COUNT"
    echo "Exit Code: $EXIT_CODE"
    echo ""
    echo "Feedback loop triggered. Please analyze the failures and fix the issues."

    # Save failure details for analysis
    FAILURE_FILE="$LOG_DIR/last_test_failure.txt"
    echo "Timestamp: $TIMESTAMP" > "$FAILURE_FILE"
    echo "Command: $COMMAND" >> "$FAILURE_FILE"
    echo "Exit Code: $EXIT_CODE" >> "$FAILURE_FILE"
    echo "---OUTPUT---" >> "$FAILURE_FILE"
    echo "$OUTPUT" | head -n 200 >> "$FAILURE_FILE"
else
    # Success output
    echo "Tests passed: $PASSED_COUNT"
fi

exit 0
