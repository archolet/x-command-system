#!/usr/bin/env python3
"""
/x: Enterprise Command System - Result Aggregator.

SubagentStop hook - aggregates and stores subagent outputs.
This script:
- Captures subagent completion events
- Stores results in session memory
- Records agent execution metrics
- Enables result coordination across agents
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# Add lib to path for imports
sys.path.insert(0, str(Path(__file__).parent / "lib"))

from x_metrics import get_metrics
from x_observability import get_tracer
from x_session_manager import get_memory_manager


def parse_input() -> dict[str, Any]:
    """Parse JSON input from stdin."""
    try:
        return json.loads(sys.stdin.read())
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON input: {e}"}), file=sys.stderr)
        sys.exit(1)


def store_agent_result(
    session_id: str,
    agent_id: str,
    agent_type: str,
    result_data: dict[str, Any],
) -> bool:
    """
    Store agent result in session memory.

    Args:
        session_id: Current session ID
        agent_id: Unique agent invocation ID
        agent_type: Type of subagent (e.g., dotnet-expert, angular-expert)
        result_data: Result data from the agent

    Returns:
        True if stored successfully, False otherwise
    """
    if not session_id:
        return False

    try:
        memory = get_memory_manager(session_id)

        # Create structured result entry
        result_entry = {
            "agent_id": agent_id,
            "agent_type": agent_type,
            "timestamp": datetime.now().isoformat(),
            "status": "completed",
            "result": result_data,
        }

        # Store under subagent-specific key
        memory_key = f"subagent_{agent_id}"
        memory.write_memory(memory_key, result_entry)

        return True
    except Exception as e:
        print(f"WARNING: Failed to store result: {e}", file=sys.stderr)
        return False


def update_aggregation_index(
    session_id: str,
    agent_id: str,
    agent_type: str,
) -> None:
    """
    Update the aggregation index for tracking all completed agents.

    Args:
        session_id: Current session ID
        agent_id: Unique agent invocation ID
        agent_type: Type of subagent
    """
    if not session_id:
        return

    try:
        memory = get_memory_manager(session_id)

        # Read existing index or create new
        index_key = "subagent_index"
        existing_index = memory.read_memory(index_key)

        if existing_index is None:
            index = {"agents": [], "count": 0}
        else:
            index = existing_index

        # Add this agent to the index
        index["agents"].append(
            {
                "agent_id": agent_id,
                "agent_type": agent_type,
                "completed_at": datetime.now().isoformat(),
            }
        )
        index["count"] = len(index["agents"])

        # Update index in memory
        memory.write_memory(index_key, index)

    except Exception as e:
        print(f"WARNING: Failed to update aggregation index: {e}", file=sys.stderr)


def record_metrics(
    session_id: str,
    agent_type: str,
    tracer: Any | None = None,
) -> None:
    """
    Record metrics for agent completion.

    Args:
        session_id: Current session ID
        agent_type: Type of subagent
        tracer: Optional tracer for observability
    """
    metrics = get_metrics(session_id if session_id else None)

    # Record agent completion
    labels = {"agent_type": agent_type, "status": "completed"}
    metrics.x_prompts_total.inc(labels=labels)

    if tracer:
        with tracer.start_span("subagent_aggregation") as span:
            span.set_attribute("agent.type", agent_type)
            span.set_attribute("aggregation.status", "completed")


def main() -> None:
    """Main entry point for result aggregator hook."""
    input_data = parse_input()

    # Extract key fields
    session_id = input_data.get("session_id", "")
    agent_id = input_data.get("agent_id", "")
    agent_type = input_data.get("agent_type", "")
    result_data = input_data.get("result", {})

    # Initialize tracer if session_id is available
    tracer = get_tracer(session_id) if session_id else None

    # Store result in memory
    stored = store_agent_result(session_id, agent_id, agent_type, result_data)

    # Update aggregation index
    if stored:
        update_aggregation_index(session_id, agent_id, agent_type)

    # Record metrics
    record_metrics(session_id, agent_type, tracer)

    # Output aggregation result
    aggregation_result = {
        "status": "aggregated",
        "agent_id": agent_id,
        "agent_type": agent_type,
        "stored": stored,
        "session_id": session_id if session_id else "unknown",
    }

    print(json.dumps(aggregation_result))

    # Always exit 0 (post-event hook, agent already completed)
    sys.exit(0)


if __name__ == "__main__":
    main()
