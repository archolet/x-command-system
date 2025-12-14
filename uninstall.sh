#!/bin/bash
# /x: Enterprise Command System - Uninstallation Script
# Removes the /x: command system from ~/.claude/

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Target directories
CLAUDE_DIR="$HOME/.claude"
COMMANDS_DIR="$CLAUDE_DIR/commands/x"
SCRIPTS_DIR="$CLAUDE_DIR/scripts/x"
CONFIG_DIR="$CLAUDE_DIR/config/x"
HOOKS_DIR="$CLAUDE_DIR/hooks"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  /x: Enterprise Command System${NC}"
echo -e "${BLUE}  Uninstallation Script${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Confirm uninstallation
echo -e "${YELLOW}This will remove the /x: Enterprise Command System.${NC}"
echo -e "The following will be deleted:"
echo "  - $COMMANDS_DIR"
echo "  - $SCRIPTS_DIR"
echo "  - $CONFIG_DIR"
echo "  - $HOOKS_DIR/x-*.sh"
echo ""
read -p "Are you sure you want to continue? (y/N) " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Uninstallation cancelled.${NC}"
    exit 0
fi

echo ""
echo -e "${YELLOW}Removing components...${NC}"

# Remove command files
if [ -d "$COMMANDS_DIR" ]; then
    rm -rf "$COMMANDS_DIR"
    echo -e "  ${GREEN}✓${NC} Removed command files"
fi

# Remove Python scripts
if [ -d "$SCRIPTS_DIR" ]; then
    rm -rf "$SCRIPTS_DIR"
    echo -e "  ${GREEN}✓${NC} Removed Python scripts"
fi

# Remove config files
if [ -d "$CONFIG_DIR" ]; then
    rm -rf "$CONFIG_DIR"
    echo -e "  ${GREEN}✓${NC} Removed configuration files"
fi

# Remove hook scripts (only x-* files)
if [ -d "$HOOKS_DIR" ]; then
    rm -f "$HOOKS_DIR/x-"*.sh
    echo -e "  ${GREEN}✓${NC} Removed hook scripts"
fi

echo ""
echo -e "${YELLOW}Cleaning up settings.json...${NC}"

# Remove hooks from settings.json
SETTINGS_FILE="$CLAUDE_DIR/settings.json"

if [ -f "$SETTINGS_FILE" ]; then
    python3 << 'PYTHON_SCRIPT'
import json
import os

settings_file = os.path.expanduser("~/.claude/settings.json")

if not os.path.exists(settings_file):
    exit(0)

with open(settings_file, 'r') as f:
    try:
        settings = json.load(f)
    except json.JSONDecodeError:
        exit(0)

if "hooks" not in settings:
    exit(0)

# Remove /x: hooks from each event
modified = False
for event in list(settings["hooks"].keys()):
    original_count = len(settings["hooks"][event])
    settings["hooks"][event] = [
        h for h in settings["hooks"][event]
        if not any("x-" in str(hook.get("command", ""))
                   for hook in h.get("hooks", []))
    ]
    if len(settings["hooks"][event]) != original_count:
        modified = True

    # Remove empty event arrays
    if not settings["hooks"][event]:
        del settings["hooks"][event]

# Remove empty hooks object
if not settings["hooks"]:
    del settings["hooks"]

if modified:
    with open(settings_file, 'w') as f:
        json.dump(settings, f, indent=2)
    print("  ✓ Cleaned up settings.json")
else:
    print("  ✓ No hooks to remove from settings.json")
PYTHON_SCRIPT
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  Uninstallation Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "The /x: Enterprise Command System has been removed."
echo ""
echo -e "${YELLOW}Note:${NC}"
echo "  - Log files in ~/.claude/logs/ were preserved"
echo "  - Session files in ~/.claude/sessions/ were preserved"
echo "  - settings.json backup files were preserved"
echo ""
echo -e "${BLUE}To reinstall, run:${NC}"
echo "  ./install.sh"
