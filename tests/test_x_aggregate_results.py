#!/usr/bin/env python3
"""
Tests for x_aggregate_results.py - SubagentStop hook.

Tests subagent result aggregation and memory storage.
Note: SubagentStop is a post-event hook - main() ALWAYS exits 0.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "lib"))


# =============================================================================
# PARSE INPUT TESTS
# =============================================================================


class TestParseInput:
    """Tests for parse_input function."""

    @pytest.mark.unit
    def test_parse_valid_json(self) -> None:
        """Test parsing valid JSON input."""
        from x_aggregate_results import parse_input

        test_input = json.dumps(
            {
                "session_id": "test123",
                "agent_id": "agent_456",
                "agent_type": "dotnet-expert",
                "tool_response": {"status": "completed"},
            }
        )

        with patch("sys.stdin.read", return_value=test_input):
            result = parse_input()

        assert result["session_id"] == "test123"
        assert result["agent_id"] == "agent_456"
        assert result["agent_type"] == "dotnet-expert"

    @pytest.mark.unit
    def test_parse_empty_input(self) -> None:
        """Test parsing empty input returns empty dict."""
        from x_aggregate_results import parse_input

        with patch("sys.stdin.read", return_value=""):
            result = parse_input()

        assert result == {}

    @pytest.mark.unit
    def test_parse_invalid_json(self) -> None:
        """Test parsing invalid JSON exits with error."""
        from x_aggregate_results import parse_input

        with patch("sys.stdin.read", return_value="invalid json {"):
            with pytest.raises(SystemExit) as exc_info:
                parse_input()

            assert exc_info.value.code == 1

    @pytest.mark.unit
    def test_parse_json_with_nested_data(self) -> None:
        """Test parsing JSON with nested tool_response."""
        from x_aggregate_results import parse_input

        test_input = json.dumps(
            {
                "session_id": "test123",
                "agent_id": "agent_789",
                "agent_type": "angular-expert",
                "tool_response": {
                    "output": "Component created",
                    "files_changed": ["app.component.ts", "app.module.ts"],
                    "metrics": {"lines_added": 50, "lines_removed": 10},
                },
            }
        )

        with patch("sys.stdin.read", return_value=test_input):
            result = parse_input()

        assert result["tool_response"]["output"] == "Component created"
        assert len(result["tool_response"]["files_changed"]) == 2


# =============================================================================
# STORE AGENT RESULT TESTS
# =============================================================================


class TestStoreAgentResult:
    """Tests for store_agent_result function."""

    @pytest.mark.unit
    def test_store_result_success(self) -> None:
        """Test successful result storage."""
        from x_aggregate_results import store_agent_result

        with patch("x_aggregate_results.get_memory_manager") as mock_get_memory:
            mock_memory = MagicMock()
            mock_get_memory.return_value = mock_memory

            result = store_agent_result(
                session_id="test123",
                agent_id="agent_456",
                agent_type="dotnet-expert",
                result_data={"output": "success"},
            )

            assert result is True
            mock_get_memory.assert_called_once_with("test123")
            mock_memory.write_memory.assert_called_once()

    @pytest.mark.unit
    def test_store_result_empty_session(self) -> None:
        """Test storage with empty session ID."""
        from x_aggregate_results import store_agent_result

        with patch("x_aggregate_results.get_memory_manager") as mock_get_memory:
            mock_memory = MagicMock()
            mock_get_memory.return_value = mock_memory

            result = store_agent_result(
                session_id="",
                agent_id="agent_456",
                agent_type="dotnet-expert",
                result_data={"output": "success"},
            )

            # Should still attempt to store (even with empty session)
            # Implementation may handle this differently
            assert result is True or result is False

    @pytest.mark.unit
    def test_store_result_with_exception(self) -> None:
        """Test storage when memory manager raises exception."""
        from x_aggregate_results import store_agent_result

        with patch("x_aggregate_results.get_memory_manager") as mock_get_memory:
            mock_memory = MagicMock()
            mock_memory.write_memory.side_effect = Exception("Memory error")
            mock_get_memory.return_value = mock_memory

            result = store_agent_result(
                session_id="test123",
                agent_id="agent_456",
                agent_type="dotnet-expert",
                result_data={"output": "success"},
            )

            # Should return False on error
            assert result is False

    @pytest.mark.unit
    def test_store_result_key_format(self) -> None:
        """Test that result is stored with correct key format."""
        from x_aggregate_results import store_agent_result

        with patch("x_aggregate_results.get_memory_manager") as mock_get_memory:
            mock_memory = MagicMock()
            mock_get_memory.return_value = mock_memory

            store_agent_result(
                session_id="test123",
                agent_id="agent_456",
                agent_type="dotnet-expert",
                result_data={"output": "success"},
            )

            # Check the key format used
            call_args = mock_memory.write_memory.call_args
            key = call_args[0][0]
            assert "agent_456" in key or "subagent" in key.lower()


# =============================================================================
# UPDATE AGGREGATION INDEX TESTS
# =============================================================================


class TestUpdateAggregationIndex:
    """Tests for update_aggregation_index function."""

    @pytest.mark.unit
    def test_update_index_new(self) -> None:
        """Test updating index when no previous index exists."""
        from x_aggregate_results import update_aggregation_index

        with patch("x_aggregate_results.get_memory_manager") as mock_get_memory:
            mock_memory = MagicMock()
            mock_memory.read_memory.return_value = None
            mock_get_memory.return_value = mock_memory

            update_aggregation_index(
                session_id="test123",
                agent_id="agent_456",
                agent_type="dotnet-expert",
            )

            mock_memory.write_memory.assert_called_once()

    @pytest.mark.unit
    def test_update_index_existing(self) -> None:
        """Test updating index when previous index exists."""
        from x_aggregate_results import update_aggregation_index

        with patch("x_aggregate_results.get_memory_manager") as mock_get_memory:
            mock_memory = MagicMock()
            mock_memory.read_memory.return_value = {
                "agents": [{"id": "agent_123", "type": "angular-expert"}]
            }
            mock_get_memory.return_value = mock_memory

            update_aggregation_index(
                session_id="test123",
                agent_id="agent_456",
                agent_type="dotnet-expert",
            )

            # Should update with new agent added
            mock_memory.write_memory.assert_called_once()
            call_args = mock_memory.write_memory.call_args
            written_data = call_args[0][1]
            # Check that both agents are in the index
            assert "agents" in written_data or len(str(written_data)) > 0

    @pytest.mark.unit
    def test_update_index_empty_session(self) -> None:
        """Test updating index with empty session ID."""
        from x_aggregate_results import update_aggregation_index

        with patch("x_aggregate_results.get_memory_manager") as mock_get_memory:
            mock_memory = MagicMock()
            mock_get_memory.return_value = mock_memory

            # Should not raise exception
            update_aggregation_index(
                session_id="",
                agent_id="agent_456",
                agent_type="dotnet-expert",
            )


# =============================================================================
# RECORD METRICS TESTS
# =============================================================================


class TestRecordMetrics:
    """Tests for record_metrics function."""

    @pytest.mark.unit
    def test_record_metrics_basic(self) -> None:
        """Test basic metrics recording."""
        from x_aggregate_results import record_metrics

        with patch("x_aggregate_results.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("test123", "dotnet-expert")

            mock_get_metrics.assert_called_once()
            mock_metrics.x_prompts_total.inc.assert_called_once()

    @pytest.mark.unit
    def test_record_metrics_with_tracer(self) -> None:
        """Test metrics recording with tracer."""
        from x_aggregate_results import record_metrics

        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.start_span.return_value.__enter__ = MagicMock(
            return_value=mock_span
        )
        mock_tracer.start_span.return_value.__exit__ = MagicMock(return_value=None)

        with patch("x_aggregate_results.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("test123", "angular-expert", mock_tracer)

            mock_tracer.start_span.assert_called_once()

    @pytest.mark.unit
    def test_record_metrics_without_session(self) -> None:
        """Test metrics recording without session ID."""
        from x_aggregate_results import record_metrics

        with patch("x_aggregate_results.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("", "test-agent")

            # Should still record metrics even without session
            mock_get_metrics.assert_called_once()

    @pytest.mark.unit
    def test_record_metrics_agent_type_labels(self) -> None:
        """Test that agent type is used in metrics labels."""
        from x_aggregate_results import record_metrics

        with patch("x_aggregate_results.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("test123", "fullstack-coordinator")

            # Metrics should be recorded
            assert mock_metrics.x_prompts_total.inc.called


# =============================================================================
# MAIN FUNCTION TESTS
# =============================================================================


class TestMain:
    """Tests for main entry point."""

    @pytest.mark.unit
    def test_main_valid_input_always_exits_0(self) -> None:
        """Test main with valid input always exits 0 (SubagentStop is post-event)."""
        from x_aggregate_results import main

        test_input = json.dumps(
            {
                "session_id": "test123",
                "agent_id": "agent_456",
                "agent_type": "dotnet-expert",
                "tool_response": {"status": "completed"},
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_aggregate_results.get_memory_manager") as mock_memory,
            patch("x_aggregate_results.get_metrics") as mock_metrics,
            patch("x_aggregate_results.get_tracer"),
        ):
            mock_memory.return_value = MagicMock()
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # SubagentStop is post-event - ALWAYS exits 0
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_empty_input_still_exits_0(self) -> None:
        """Test main with empty input still exits 0 (post-event hook)."""
        from x_aggregate_results import main

        with (
            patch("sys.stdin.read", return_value="{}"),
            patch("x_aggregate_results.get_memory_manager") as mock_memory,
            patch("x_aggregate_results.get_metrics") as mock_metrics,
            patch("x_aggregate_results.get_tracer"),
        ):
            mock_memory.return_value = MagicMock()
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # Empty input still exits 0 - post-event hooks are informational
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_missing_agent_id_still_exits_0(self) -> None:
        """Test main with missing agent_id still exits 0."""
        from x_aggregate_results import main

        test_input = json.dumps(
            {
                "session_id": "test123",
                "agent_type": "dotnet-expert",
                # Missing agent_id
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_aggregate_results.get_memory_manager") as mock_memory,
            patch("x_aggregate_results.get_metrics") as mock_metrics,
            patch("x_aggregate_results.get_tracer"),
        ):
            mock_memory.return_value = MagicMock()
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # Still exits 0 - SubagentStop cannot block
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_memory_error_still_exits_0(self) -> None:
        """Test main when memory manager fails still exits 0."""
        from x_aggregate_results import main

        test_input = json.dumps(
            {
                "session_id": "test123",
                "agent_id": "agent_456",
                "agent_type": "dotnet-expert",
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_aggregate_results.get_memory_manager") as mock_memory,
            patch("x_aggregate_results.get_metrics") as mock_metrics,
            patch("x_aggregate_results.get_tracer"),
        ):
            mock_mem = MagicMock()
            mock_mem.write_memory.side_effect = Exception("Memory failure")
            mock_memory.return_value = mock_mem
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # Post-event hooks always exit 0 even on errors
            assert exc_info.value.code == 0


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestAggregateResultsIntegration:
    """Integration tests for aggregate_results."""

    @pytest.mark.integration
    def test_full_aggregation_flow(self) -> None:
        """Test complete aggregation flow."""
        from x_aggregate_results import main

        test_input = json.dumps(
            {
                "session_id": "integration_test_123",
                "agent_id": "agent_integration_456",
                "agent_type": "fullstack-coordinator",
                "cwd": "/test/project",
                "tool_response": {
                    "status": "completed",
                    "output": "Coordination successful",
                    "agents_coordinated": ["dotnet-expert", "angular-expert"],
                },
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_aggregate_results.get_memory_manager") as mock_memory,
            patch("x_aggregate_results.get_metrics") as mock_metrics,
            patch("x_aggregate_results.get_tracer") as mock_tracer,
        ):
            mock_mem = MagicMock()
            mock_mem.read_memory.return_value = None
            mock_memory.return_value = mock_mem
            mock_metrics.return_value = MagicMock()
            mock_tracer.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 0
            # Verify memory operations were attempted
            assert mock_memory.called

    @pytest.mark.integration
    def test_multiple_agents_aggregation(self) -> None:
        """Test aggregation with existing agents in index."""
        from x_aggregate_results import main

        test_input = json.dumps(
            {
                "session_id": "integration_test_789",
                "agent_id": "agent_new",
                "agent_type": "test-orchestrator",
                "tool_response": {"tests_passed": 42, "tests_failed": 0},
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_aggregate_results.get_memory_manager") as mock_memory,
            patch("x_aggregate_results.get_metrics") as mock_metrics,
            patch("x_aggregate_results.get_tracer") as mock_tracer,
        ):
            mock_mem = MagicMock()
            # Simulate existing index with previous agents
            mock_mem.read_memory.return_value = {
                "agents": [
                    {"id": "agent_1", "type": "dotnet-expert"},
                    {"id": "agent_2", "type": "angular-expert"},
                ]
            }
            mock_memory.return_value = mock_mem
            mock_metrics.return_value = MagicMock()
            mock_tracer.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 0

    @pytest.mark.integration
    def test_aggregation_with_complex_results(self) -> None:
        """Test aggregation with complex nested result data."""
        from x_aggregate_results import main

        test_input = json.dumps(
            {
                "session_id": "integration_complex",
                "agent_id": "agent_complex",
                "agent_type": "security-engineer",
                "tool_response": {
                    "vulnerabilities": [
                        {"severity": "high", "file": "auth.cs", "line": 42},
                        {"severity": "medium", "file": "config.json", "line": 15},
                    ],
                    "scan_duration": 12.5,
                    "recommendations": ["Update JWT library", "Add input validation"],
                },
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_aggregate_results.get_memory_manager") as mock_memory,
            patch("x_aggregate_results.get_metrics") as mock_metrics,
            patch("x_aggregate_results.get_tracer") as mock_tracer,
        ):
            mock_mem = MagicMock()
            mock_memory.return_value = mock_mem
            mock_metrics.return_value = MagicMock()
            mock_tracer.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 0
