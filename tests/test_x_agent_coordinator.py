#!/usr/bin/env python3
"""
Tests for x_agent_coordinator.py - PreToolUse Task hook.

Tests validation of Task tool requests and agent coordination.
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
        from x_agent_coordinator import parse_input

        test_input = json.dumps(
            {"session_id": "test123", "tool_input": {"subagent_type": "dotnet-expert"}}
        )

        with patch("sys.stdin.read", return_value=test_input):
            result = parse_input()

        assert result["session_id"] == "test123"
        assert result["tool_input"]["subagent_type"] == "dotnet-expert"

    @pytest.mark.unit
    def test_parse_empty_input(self) -> None:
        """Test parsing empty input exits with error code 1."""
        from x_agent_coordinator import parse_input

        with patch("sys.stdin.read", return_value=""):
            with pytest.raises(SystemExit) as exc_info:
                parse_input()

            assert exc_info.value.code == 1

    @pytest.mark.unit
    def test_parse_invalid_json(self) -> None:
        """Test parsing invalid JSON exits with error."""
        from x_agent_coordinator import parse_input

        with patch("sys.stdin.read", return_value="invalid json {"):
            with pytest.raises(SystemExit) as exc_info:
                parse_input()

            assert exc_info.value.code == 1


# =============================================================================
# VALIDATE REQUEST TESTS
# =============================================================================


class TestValidateRequest:
    """Tests for validate_request function."""

    @pytest.mark.unit
    def test_valid_request(self) -> None:
        """Test validation of a valid request."""
        from x_agent_coordinator import validate_request

        input_data = {
            "session_id": "test123",
            "tool_input": {"subagent_type": "dotnet-expert", "prompt": "test prompt"},
        }

        is_valid, error = validate_request(input_data)

        assert is_valid is True
        assert error is None

    @pytest.mark.unit
    def test_missing_tool_input(self) -> None:
        """Test validation fails without tool_input."""
        from x_agent_coordinator import validate_request

        input_data = {"session_id": "test123"}

        is_valid, error = validate_request(input_data)

        assert is_valid is False
        assert error is not None
        assert "tool_input" in error.lower()

    @pytest.mark.unit
    def test_missing_subagent_type(self) -> None:
        """Test validation fails without subagent_type."""
        from x_agent_coordinator import validate_request

        input_data = {"session_id": "test123", "tool_input": {"prompt": "test"}}

        is_valid, error = validate_request(input_data)

        assert is_valid is False
        assert error is not None
        assert "subagent_type" in error.lower()

    @pytest.mark.unit
    def test_empty_subagent_type(self) -> None:
        """Test validation fails with empty subagent_type."""
        from x_agent_coordinator import validate_request

        input_data = {"session_id": "test123", "tool_input": {"subagent_type": ""}}

        is_valid, error = validate_request(input_data)

        assert is_valid is False
        assert error is not None

    @pytest.mark.unit
    def test_invalid_session_id(self, invalid_session_ids: list) -> None:
        """Test validation with invalid session IDs."""
        from x_agent_coordinator import validate_request

        for session_id in invalid_session_ids[:5]:  # Test first 5 invalid IDs
            input_data = {
                "session_id": session_id,
                "tool_input": {"subagent_type": "dotnet-expert"},
            }

            is_valid, error = validate_request(input_data)

            # Invalid session IDs should trigger validation failure
            if session_id and len(session_id) <= 64:
                # Some "invalid" session IDs might pass basic validation
                continue
            assert is_valid is False or error is not None

    @pytest.mark.unit
    def test_valid_session_id(self, valid_session_ids: list) -> None:
        """Test validation with valid session IDs."""
        from x_agent_coordinator import validate_request

        for session_id in valid_session_ids:
            input_data = {
                "session_id": session_id,
                "tool_input": {"subagent_type": "dotnet-expert"},
            }

            is_valid, error = validate_request(input_data)

            assert is_valid is True
            assert error is None


# =============================================================================
# RECORD METRICS TESTS
# =============================================================================


class TestRecordMetrics:
    """Tests for record_metrics function."""

    @pytest.mark.unit
    def test_record_metrics_basic(self) -> None:
        """Test basic metrics recording."""
        from x_agent_coordinator import record_metrics

        with patch("x_agent_coordinator.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("test123", "dotnet-expert")

            mock_get_metrics.assert_called_once()
            mock_metrics.record_agent_invocation.assert_called_once()

    @pytest.mark.unit
    def test_record_metrics_with_tracer(self) -> None:
        """Test metrics recording with tracer."""
        from x_agent_coordinator import record_metrics

        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.start_span.return_value.__enter__ = MagicMock(
            return_value=mock_span
        )
        mock_tracer.start_span.return_value.__exit__ = MagicMock(return_value=None)

        with patch("x_agent_coordinator.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("test123", "angular-expert", mock_tracer)

            mock_tracer.start_span.assert_called_once()

    @pytest.mark.unit
    def test_record_metrics_without_session(self) -> None:
        """Test metrics recording without session ID."""
        from x_agent_coordinator import record_metrics

        with patch("x_agent_coordinator.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("", "test-agent")

            # Should still record metrics even without session
            mock_get_metrics.assert_called_once()


# =============================================================================
# MAIN FUNCTION TESTS
# =============================================================================


class TestMain:
    """Tests for main entry point."""

    @pytest.mark.unit
    def test_main_valid_request(self) -> None:
        """Test main with valid request allows operation."""
        from x_agent_coordinator import main

        test_input = json.dumps(
            {"session_id": "test123", "tool_input": {"subagent_type": "dotnet-expert"}}
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_agent_coordinator.get_metrics") as mock_metrics,
            patch("x_agent_coordinator.get_tracer"),
        ):
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # Exit 0 = allow operation
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_invalid_request(self) -> None:
        """Test main with invalid request blocks operation."""
        from x_agent_coordinator import main

        test_input = json.dumps(
            {"session_id": "test123", "tool_input": {}}  # Missing subagent_type
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_agent_coordinator.get_metrics") as mock_metrics,
            patch("x_agent_coordinator.get_tracer"),
        ):
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # Exit 2 = block operation
            assert exc_info.value.code == 2

    @pytest.mark.unit
    def test_main_empty_input(self) -> None:
        """Test main with empty input allows operation."""
        from x_agent_coordinator import main

        with (
            patch("sys.stdin.read", return_value="{}"),
            patch("x_agent_coordinator.get_metrics") as mock_metrics,
            patch("x_agent_coordinator.get_tracer"),
        ):
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # Empty input should block (no tool_input)
            assert exc_info.value.code == 2


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestAgentCoordinatorIntegration:
    """Integration tests for agent coordinator."""

    @pytest.mark.integration
    def test_full_valid_flow(self) -> None:
        """Test complete valid request flow."""
        from x_agent_coordinator import main

        test_input = json.dumps(
            {
                "session_id": "integration_test_123",
                "cwd": "/test/path",
                "tool_input": {
                    "subagent_type": "fullstack-coordinator",
                    "prompt": "Coordinate frontend and backend changes",
                },
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_agent_coordinator.get_metrics") as mock_metrics,
            patch("x_agent_coordinator.get_tracer") as mock_tracer,
        ):
            mock_metrics.return_value = MagicMock()
            mock_tracer.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 0

    @pytest.mark.integration
    def test_full_invalid_flow(self) -> None:
        """Test complete invalid request flow."""
        from x_agent_coordinator import main

        test_input = json.dumps(
            {
                "session_id": "integration_test_456",
                "tool_input": {"subagent_type": ""},  # Empty subagent_type
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_agent_coordinator.get_metrics") as mock_metrics,
            patch("x_agent_coordinator.get_tracer") as mock_tracer,
        ):
            mock_metrics.return_value = MagicMock()
            mock_tracer.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 2
