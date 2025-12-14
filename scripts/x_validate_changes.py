#!/usr/bin/env python3
"""
/x: Enterprise Command System - Code Validation.

PostToolUse hook for Write|Edit - validates code changes after execution.
This script:
- Validates file path safety
- Checks for sensitive file modifications
- Records file change metrics
- Emits warnings for potential issues
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Add lib to path for imports
sys.path.insert(0, str(Path(__file__).parent / "lib"))

from x_metrics import get_metrics
from x_observability import get_tracer
from x_security import SENSITIVE_FILENAMES, is_safe_path, validate_path


def parse_input() -> dict[str, Any]:
    """Parse JSON input from stdin."""
    try:
        return json.loads(sys.stdin.read())
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON input: {e}"}), file=sys.stderr)
        sys.exit(1)


def check_file_safety(file_path: str) -> tuple[bool, list[str]]:
    """
    Check if the modified file is safe.

    Args:
        file_path: Path to the file that was modified

    Returns:
        Tuple of (is_safe, warning_messages)
    """
    warnings = []

    if not file_path:
        return True, []

    # Validate path safety
    if not is_safe_path(file_path):
        warnings.append(f"Potentially unsafe path modified: {file_path}")

    # Check for sensitive files
    filename = Path(file_path).name
    if filename in SENSITIVE_FILENAMES:
        warnings.append(f"Sensitive file modified: {filename}")

    # Check for protected patterns
    protected_patterns = [
        ".env",
        ".git/",
        "credentials",
        "secrets",
        ".pem",
        ".key",
        "id_rsa",
    ]

    path_lower = file_path.lower()
    for pattern in protected_patterns:
        if pattern in path_lower:
            warnings.append(f"Protected pattern detected in path: {pattern}")

    return len(warnings) == 0, warnings


def detect_file_type(file_path: str) -> str:
    """
    Detect the type of file based on extension.

    Args:
        file_path: Path to the file

    Returns:
        File type classification
    """
    if not file_path:
        return "unknown"

    ext = Path(file_path).suffix.lower()

    type_mapping = {
        ".cs": "csharp",
        ".csproj": "project",
        ".sln": "solution",
        ".ts": "typescript",
        ".tsx": "typescript_react",
        ".js": "javascript",
        ".jsx": "javascript_react",
        ".py": "python",
        ".json": "json",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".md": "markdown",
        ".html": "html",
        ".css": "css",
        ".scss": "scss",
        ".razor": "razor",
        ".xml": "xml",
    }

    return type_mapping.get(ext, "unknown")


def record_metrics(
    session_id: str,
    file_path: str,
    file_type: str,
    had_warnings: bool,
) -> None:
    """
    Record metrics for file validation.

    Args:
        session_id: Current session ID
        file_path: Path to the validated file
        file_type: Detected file type
        had_warnings: Whether validation produced warnings
    """
    metrics = get_metrics(session_id if session_id else None)

    # Record file change
    labels = {"file_type": file_type, "had_warnings": str(had_warnings)}
    metrics.x_prompts_total.inc(labels=labels)


def main() -> None:
    """Main entry point for code validation hook."""
    input_data = parse_input()

    # Extract key fields
    session_id = input_data.get("session_id", "")
    tool_input = input_data.get("tool_input", {})
    file_path = tool_input.get("file_path", "")
    tool_response = input_data.get("tool_response", {})

    # Initialize tracer
    tracer = get_tracer(session_id) if session_id else None

    # Start validation span
    if tracer:
        with tracer.start_span("code_validation") as span:
            span.set_attribute("file.path", file_path)

            # Check file safety
            is_safe, warnings = check_file_safety(file_path)

            # Detect file type
            file_type = detect_file_type(file_path)
            span.set_attribute("file.type", file_type)

            # Record warnings
            for warning in warnings:
                span.add_event("validation_warning", {"message": warning})
                print(f"WARNING: {warning}", file=sys.stderr)

            span.set_attribute("validation.passed", is_safe)
    else:
        # Check without tracing
        is_safe, warnings = check_file_safety(file_path)
        file_type = detect_file_type(file_path)

        for warning in warnings:
            print(f"WARNING: {warning}", file=sys.stderr)

    # Record metrics
    record_metrics(session_id, file_path, file_type, len(warnings) > 0)

    # Output validation result
    result = {
        "status": "validated",
        "file_path": file_path,
        "file_type": file_type,
        "is_safe": is_safe,
        "warning_count": len(warnings),
    }

    if warnings:
        result["warnings"] = warnings

    print(json.dumps(result))

    # Always exit 0 (post-tool hook, changes already made)
    # Warnings are informational only
    sys.exit(0)


if __name__ == "__main__":
    main()
