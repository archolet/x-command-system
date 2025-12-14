#!/bin/bash
# /x: Enterprise Command System - Installation Script
# Installs the /x: command system to ~/.claude/

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get script directory (source location)
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Target directories
CLAUDE_DIR="$HOME/.claude"
COMMANDS_DIR="$CLAUDE_DIR/commands/x"
SCRIPTS_DIR="$CLAUDE_DIR/scripts/x"
CONFIG_DIR="$CLAUDE_DIR/config/x"
HOOKS_DIR="$CLAUDE_DIR/hooks"
LOG_DIR="$CLAUDE_DIR/logs"
SESSIONS_DIR="$CLAUDE_DIR/sessions"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  /x: Enterprise Command System${NC}"
echo -e "${BLUE}  Installation Script${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

# Check Python 3
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is required but not installed.${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
echo -e "  ${GREEN}✓${NC} Python 3 found: $PYTHON_VERSION"

# Check PyYAML
if ! python3 -c "import yaml" 2>/dev/null; then
    echo -e "${YELLOW}  Installing PyYAML...${NC}"
    pip3 install pyyaml --quiet
fi
echo -e "  ${GREEN}✓${NC} PyYAML available"

# Check jq (optional but recommended)
if command -v jq &> /dev/null; then
    echo -e "  ${GREEN}✓${NC} jq found (optional)"
else
    echo -e "  ${YELLOW}!${NC} jq not found (optional, install with: brew install jq)"
fi

echo ""
echo -e "${YELLOW}Creating directory structure...${NC}"

# Create directories
mkdir -p "$COMMANDS_DIR"
mkdir -p "$SCRIPTS_DIR"
mkdir -p "$CONFIG_DIR"
mkdir -p "$HOOKS_DIR"
mkdir -p "$LOG_DIR"
mkdir -p "$SESSIONS_DIR"

echo -e "  ${GREEN}✓${NC} Created $COMMANDS_DIR"
echo -e "  ${GREEN}✓${NC} Created $SCRIPTS_DIR"
echo -e "  ${GREEN}✓${NC} Created $CONFIG_DIR"
echo -e "  ${GREEN}✓${NC} Created $HOOKS_DIR"

echo ""
echo -e "${YELLOW}Installing components...${NC}"

# Copy config files
echo -e "  Copying configuration files..."
cp "$SOURCE_DIR/config/"*.yaml "$CONFIG_DIR/"
echo -e "  ${GREEN}✓${NC} Configuration files installed"

# Copy Python scripts
echo -e "  Copying Python scripts..."
cp "$SOURCE_DIR/scripts/"*.py "$SCRIPTS_DIR/"
echo -e "  ${GREEN}✓${NC} Python scripts installed"

# Copy command files
echo -e "  Copying command files..."
cp "$SOURCE_DIR/commands/x/"*.md "$COMMANDS_DIR/"
echo -e "  ${GREEN}✓${NC} Command files installed"

# Copy hook scripts
echo -e "  Copying hook scripts..."
cp "$SOURCE_DIR/hooks/"*.sh "$HOOKS_DIR/"
chmod +x "$HOOKS_DIR/"*.sh
echo -e "  ${GREEN}✓${NC} Hook scripts installed"

echo ""
echo -e "${YELLOW}Configuring hooks in settings.json...${NC}"

# Settings file
SETTINGS_FILE="$CLAUDE_DIR/settings.json"

# Create or update settings.json
if [ -f "$SETTINGS_FILE" ]; then
    # Backup existing settings
    cp "$SETTINGS_FILE" "$SETTINGS_FILE.backup.$(date +%Y%m%d%H%M%S)"
    echo -e "  ${GREEN}✓${NC} Backed up existing settings.json"
fi

# Create new hooks configuration using Python
python3 << 'PYTHON_SCRIPT'
import json
import os

settings_file = os.path.expanduser("~/.claude/settings.json")
hooks_dir = os.path.expanduser("~/.claude/hooks")
scripts_dir = os.path.expanduser("~/.claude/scripts/x")

# Load existing settings or create new
if os.path.exists(settings_file):
    with open(settings_file, 'r') as f:
        try:
            settings = json.load(f)
        except json.JSONDecodeError:
            settings = {}
else:
    settings = {}

# Define /x: hooks
x_hooks = {
    "UserPromptSubmit": [{
        "hooks": [{
            "type": "command",
            "command": f"bash {hooks_dir}/x-prompt-interceptor.sh",
            "timeout": 30000
        }]
    }],
    "PreToolUse": [{
        "matcher": "Write|Edit",
        "hooks": [{
            "type": "command",
            "command": f"bash {hooks_dir}/x-code-validator.sh",
            "timeout": 10000
        }]
    }],
    "PostToolUse": [{
        "matcher": "Write|Edit",
        "hooks": [{
            "type": "command",
            "command": f"bash {hooks_dir}/x-auto-format.sh",
            "timeout": 30000
        }]
    }],
    "SessionStart": [{
        "hooks": [{
            "type": "command",
            "command": f"bash {hooks_dir}/x-session-manager.sh",
            "timeout": 10000
        }]
    }],
    "SessionEnd": [{
        "hooks": [{
            "type": "command",
            "command": f"bash {hooks_dir}/x-session-manager.sh",
            "timeout": 10000
        }]
    }]
}

# Merge hooks (preserve existing hooks)
if "hooks" not in settings:
    settings["hooks"] = {}

for event, event_hooks in x_hooks.items():
    if event not in settings["hooks"]:
        settings["hooks"][event] = []

    # Check if /x: hook already exists
    existing_x_hooks = [h for h in settings["hooks"][event]
                        if any("x-" in str(hook.get("command", ""))
                               for hook in h.get("hooks", []))]

    if not existing_x_hooks:
        settings["hooks"][event].extend(event_hooks)

# Save settings
with open(settings_file, 'w') as f:
    json.dump(settings, f, indent=2)

print("  ✓ Hooks configured in settings.json")
PYTHON_SCRIPT

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  Installation Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "The /x: Enterprise Command System has been installed."
echo ""
echo -e "${BLUE}Available commands:${NC}"
echo "  /x:prompt    - General prompt engineering"
echo "  /x:dotnet    - .NET/C# development"
echo "  /x:angular   - Angular/TypeScript development"
echo "  /x:brainstorm - Creative exploration"
echo "  /x:doc       - Documentation generation"
echo "  /x:test      - Test generation"
echo "  /x:design    - System/UI design"
echo "  /x:analyze   - Code analysis"
echo "  /x:research  - Deep research"
echo ""
echo -e "${BLUE}Quick start:${NC}"
echo "  /x:angular profil karti bileseni olustur"
echo "  /x:dotnet create authentication service"
echo ""
echo -e "${YELLOW}Note: Restart Claude Code for changes to take effect.${NC}"
