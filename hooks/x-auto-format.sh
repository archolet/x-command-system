#!/bin/bash
# Hook: PostToolUse
# Matcher: Write|Edit
# Purpose: Auto-format files after changes using appropriate formatter

# Don't fail on formatter errors
set +e

# Read JSON input from stdin
INPUT=$(cat)

# Extract file path from tool_input
FILE_PATH=$(echo "$INPUT" | python3 -c "
import sys, json
data = json.load(sys.stdin)
tool_input = data.get('tool_input', {})
print(tool_input.get('file_path', tool_input.get('path', '')))
" 2>/dev/null || echo "")

# If no file path, skip
if [ -z "$FILE_PATH" ]; then
    exit 0
fi

# Check if file exists
if [ ! -f "$FILE_PATH" ]; then
    exit 0
fi

# Get file extension
EXTENSION="${FILE_PATH##*.}"

# Format based on extension
case "$EXTENSION" in
    # TypeScript/JavaScript/JSON - use prettier
    ts|tsx|js|jsx|json|mjs|cjs)
        if command -v prettier &> /dev/null; then
            prettier --write "$FILE_PATH" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "Formatted $FILE_PATH with prettier"
            fi
        fi
        ;;

    # C# - use dotnet format
    cs)
        if command -v dotnet &> /dev/null; then
            # Find the project/solution directory
            DIR=$(dirname "$FILE_PATH")
            while [ "$DIR" != "/" ]; do
                if ls "$DIR"/*.csproj 1> /dev/null 2>&1 || ls "$DIR"/*.sln 1> /dev/null 2>&1; then
                    dotnet format "$DIR" --include "$FILE_PATH" 2>/dev/null
                    if [ $? -eq 0 ]; then
                        echo "Formatted $FILE_PATH with dotnet format"
                    fi
                    break
                fi
                DIR=$(dirname "$DIR")
            done
        fi
        ;;

    # Go - use gofmt
    go)
        if command -v gofmt &> /dev/null; then
            gofmt -w "$FILE_PATH" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "Formatted $FILE_PATH with gofmt"
            fi
        fi
        ;;

    # Python - use black or ruff
    py)
        if command -v ruff &> /dev/null; then
            ruff format "$FILE_PATH" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "Formatted $FILE_PATH with ruff"
            fi
        elif command -v black &> /dev/null; then
            black "$FILE_PATH" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "Formatted $FILE_PATH with black"
            fi
        fi
        ;;

    # Rust - use rustfmt
    rs)
        if command -v rustfmt &> /dev/null; then
            rustfmt "$FILE_PATH" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "Formatted $FILE_PATH with rustfmt"
            fi
        fi
        ;;

    # HTML/CSS/SCSS - use prettier
    html|htm|css|scss|sass|less)
        if command -v prettier &> /dev/null; then
            prettier --write "$FILE_PATH" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "Formatted $FILE_PATH with prettier"
            fi
        fi
        ;;

    # YAML - use prettier with yaml parser
    yaml|yml)
        if command -v prettier &> /dev/null; then
            prettier --write --parser yaml "$FILE_PATH" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "Formatted $FILE_PATH with prettier"
            fi
        fi
        ;;

    # Markdown - use prettier
    md|mdx)
        if command -v prettier &> /dev/null; then
            prettier --write --parser markdown "$FILE_PATH" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "Formatted $FILE_PATH with prettier"
            fi
        fi
        ;;

    # XML/XAML - skip for now (can add xmllint later)
    xml|xaml|csproj|props|targets)
        # No standard formatter, skip
        ;;
esac

# Always exit 0 - formatting is optional enhancement
exit 0
