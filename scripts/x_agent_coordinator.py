#!/usr/bin/env python3
"""
/x: Enterprise Command System - Agent Coordinator.

PreToolUse hook for Task tool - validates and coordinates agent dispatch.
This script intercepts Task tool calls to:
- Validate session IDs
- Record agent invocation metrics
- Log coordination events
- Optionally block invalid requests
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
from x_security import validate_session_id


def parse_input() -> dict[str, Any]:
    """Parse JSON input from stdin."""
    try:
        return json.loads(sys.stdin.read())
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON input: {e}"}), file=sys.stderr)
        sys.exit(1)


def validate_request(input_data: dict[str, Any]) -> tuple[bool, str | None]:
    """
    Validate the Task tool request.

    Args:
        input_data: The parsed input data from stdin

    Returns:
        Tuple of (is_valid, error_message)
    """
    session_id = input_data.get("session_id", "")

    # Validate session ID if provided
    if session_id and not validate_session_id(session_id):
        return False, f"Invalid session_id format: {session_id}"

    tool_input = input_data.get("tool_input", {})
    subagent_type = tool_input.get("subagent_type", "")

    # Validate subagent_type is provided
    if not subagent_type:
        return False, "Missing subagent_type in tool_input"

    return True, None


def record_metrics(
    session_id: str,
    subagent_type: str,
    tracer: Any | None = None,
) -> None:
    """
    Record metrics for agent invocation.

    Args:
        session_id: Current session ID
        subagent_type: Type of agent being invoked
        tracer: Optional tracer for observability
    """
    metrics = get_metrics(session_id if session_id else None)
    metrics.record_agent_invocation(subagent_type, 0)

    if tracer:
        with tracer.start_span("agent_coordination") as span:
            span.set_attribute("agent.type", subagent_type)
            span.set_attribute("session.id", session_id)


def main() -> None:
    """Main entry point for agent coordinator hook."""
    input_data = parse_input()

    # Extract key fields
    session_id = input_data.get("session_id", "")
    tool_input = input_data.get("tool_input", {})
    subagent_type = tool_input.get("subagent_type", "")

    # Validate request
    is_valid, error_msg = validate_request(input_data)
    if not is_valid:
        print(json.dumps({"error": error_msg}), file=sys.stderr)
        sys.exit(2)  # Exit 2 = block operation

    # Initialize tracer if session_id is available
    tracer = get_tracer(session_id) if session_id else None

    # Record metrics
    record_metrics(session_id, subagent_type, tracer)

    # Log coordination event
    coordination_info = {
        "status": "coordinated",
        "subagent_type": subagent_type,
        "session_id": session_id if session_id else "unknown",
    }

    # Output coordination info (for logging/debugging)
    print(json.dumps(coordination_info))

    # Exit 0 = allow operation to proceed
    sys.exit(0)


if __name__ == "__main__":
    main()
