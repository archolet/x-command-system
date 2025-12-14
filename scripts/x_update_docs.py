#!/usr/bin/env python3
"""
/x: Enterprise Command System - Documentation Updater.

Stop hook - updates documentation and exports session data after completion.
This script:
- Aggregates learnings from the session
- Exports metrics to JSON format
- Updates CLAUDE.md if new patterns discovered
- Persists session summary for future reference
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
from x_session_manager import get_learning_manager, get_memory_manager


def parse_input() -> dict[str, Any]:
    """Parse JSON input from stdin."""
    try:
        return json.loads(sys.stdin.read())
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON input: {e}"}), file=sys.stderr)
        sys.exit(1)


def aggregate_learnings(session_id: str) -> dict[str, Any]:
    """
    Aggregate learnings from the current session.

    Args:
        session_id: Current session ID

    Returns:
        Dictionary containing learning statistics
    """
    try:
        learning_mgr = get_learning_manager()
        stats = learning_mgr.get_statistics()

        # If session has memory, try to extract patterns
        if session_id:
            memory = get_memory_manager(session_id)
            memories = memory.export_for_serena()

            # Extract and record patterns from session
            patterns = learning_mgr.extract_patterns(memories.get("memories", {}))

            for pattern in patterns:
                learning_mgr.record_learning(
                    domain=pattern.get("domain", "unknown"),
                    file_type=pattern.get("file_type", "unknown"),
                    pattern_name=f"{pattern.get('domain', 'unknown')}_{pattern.get('file_type', 'unknown')}_pattern",
                    recommendation=f"Consider template for {pattern.get('domain', 'unknown')} {pattern.get('file_type', 'unknown')} files",
                    context={"session_id": session_id},
                )

        return stats

    except Exception as e:
        print(f"WARNING: Failed to aggregate learnings: {e}", file=sys.stderr)
        return {"error": str(e)}


def export_metrics(session_id: str) -> dict[str, Any]:
    """
    Export metrics from the current session.

    Args:
        session_id: Current session ID

    Returns:
        Dictionary containing exported metrics
    """
    try:
        metrics = get_metrics(session_id if session_id else None)
        return metrics.export_json()
    except Exception as e:
        print(f"WARNING: Failed to export metrics: {e}", file=sys.stderr)
        return {"error": str(e)}


def save_session_summary(
    session_id: str,
    learnings: dict[str, Any],
    metrics: dict[str, Any],
) -> bool:
    """
    Save session summary to memory.

    Args:
        session_id: Current session ID
        learnings: Learning statistics
        metrics: Exported metrics

    Returns:
        True if saved successfully, False otherwise
    """
    if not session_id:
        return False

    try:
        memory = get_memory_manager(session_id)

        summary = {
            "session_id": session_id,
            "completed_at": datetime.now().isoformat(),
            "learnings": learnings,
            "metrics": metrics,
            "status": "completed",
        }

        memory.write_memory("session_summary", summary)
        return True

    except Exception as e:
        print(f"WARNING: Failed to save session summary: {e}", file=sys.stderr)
        return False


def record_completion_metrics(
    session_id: str,
    tracer: Any | None = None,
) -> None:
    """
    Record metrics for session completion.

    Args:
        session_id: Current session ID
        tracer: Optional tracer for observability
    """
    metrics = get_metrics(session_id if session_id else None)

    # Record session completion
    labels = {"event": "session_stop", "status": "completed"}
    metrics.x_prompts_total.inc(labels=labels)

    if tracer:
        with tracer.start_span("session_documentation") as span:
            span.set_attribute("session.id", session_id)
            span.set_attribute("documentation.status", "completed")


def check_claude_md_updates(
    session_id: str,
    learnings: dict[str, Any],
) -> list[str]:
    """
    Check if CLAUDE.md should be updated with new patterns.

    Args:
        session_id: Current session ID
        learnings: Learning statistics

    Returns:
        List of suggested updates
    """
    suggestions = []

    # Check for high-frequency patterns that could be documented
    total_learnings = learnings.get("total_learnings", 0)
    total_applications = learnings.get("total_applications", 0)

    if total_learnings > 0 and total_applications > 5:
        # Get domains with significant activity
        domains = learnings.get("domains", {})
        for domain, count in domains.items():
            if count >= 3:
                suggestions.append(
                    f"Consider documenting {domain} patterns (used {count} times)"
                )

        # Get file types with significant activity
        file_types = learnings.get("file_types", {})
        for file_type, count in file_types.items():
            if count >= 3 and file_type != "unknown":
                suggestions.append(
                    f"Consider adding {file_type} templates (used {count} times)"
                )

    return suggestions


def main() -> None:
    """Main entry point for documentation updater hook."""
    input_data = parse_input()

    # Extract key fields
    session_id = input_data.get("session_id", "")

    # Initialize tracer if session_id is available
    tracer = get_tracer(session_id) if session_id else None

    # Aggregate learnings from session
    learnings = aggregate_learnings(session_id)

    # Export metrics
    metrics = export_metrics(session_id)

    # Save session summary
    saved = save_session_summary(session_id, learnings, metrics)

    # Check for CLAUDE.md update suggestions
    suggestions = check_claude_md_updates(session_id, learnings)

    # Record completion metrics
    record_completion_metrics(session_id, tracer)

    # Output documentation result
    result = {
        "status": "documented",
        "session_id": session_id if session_id else "unknown",
        "learnings": {
            "total": learnings.get("total_learnings", 0),
            "applications": learnings.get("total_applications", 0),
        },
        "metrics_exported": "error" not in metrics,
        "summary_saved": saved,
    }

    if suggestions:
        result["claude_md_suggestions"] = suggestions

    print(json.dumps(result))

    # Always exit 0 (post-event hook, session already completed)
    sys.exit(0)


if __name__ == "__main__":
    main()
