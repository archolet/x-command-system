#!/usr/bin/env python3
"""
Tests for x_update_docs.py - Stop event hook.

Tests documentation update, learning aggregation, and metrics export.
Stop hooks are POST-EVENT and ALWAYS exit 0 (cannot block).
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
        from x_update_docs import parse_input

        test_input = json.dumps({"session_id": "test123", "cwd": "/test/path"})

        with patch("sys.stdin.read", return_value=test_input):
            result = parse_input()

        assert result["session_id"] == "test123"
        assert result["cwd"] == "/test/path"

    @pytest.mark.unit
    def test_parse_empty_session_id(self) -> None:
        """Test parsing input with empty session_id."""
        from x_update_docs import parse_input

        test_input = json.dumps({"session_id": "", "cwd": "/test"})

        with patch("sys.stdin.read", return_value=test_input):
            result = parse_input()

        assert result["session_id"] == ""

    @pytest.mark.unit
    def test_parse_invalid_json(self) -> None:
        """Test parsing invalid JSON exits with error."""
        from x_update_docs import parse_input

        with patch("sys.stdin.read", return_value="invalid json {"):
            with pytest.raises(SystemExit) as exc_info:
                parse_input()

            assert exc_info.value.code == 1


# =============================================================================
# AGGREGATE LEARNINGS TESTS
# =============================================================================


class TestAggregateLearnings:
    """Tests for aggregate_learnings function."""

    @pytest.mark.unit
    def test_aggregate_with_session(self) -> None:
        """Test aggregating learnings with valid session."""
        from x_update_docs import aggregate_learnings

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {
            "total_learnings": 5,
            "total_applications": 10,
            "domains": {"backend": 3, "frontend": 2},
        }
        mock_learning_mgr.extract_patterns.return_value = []

        mock_memory = MagicMock()
        mock_memory.export_for_serena.return_value = {"memories": {}}

        with (
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_memory_manager", return_value=mock_memory),
        ):
            result = aggregate_learnings("test123")

        assert result["total_learnings"] == 5
        assert result["total_applications"] == 10
        mock_learning_mgr.get_statistics.assert_called_once()

    @pytest.mark.unit
    def test_aggregate_without_session(self) -> None:
        """Test aggregating learnings without session ID."""
        from x_update_docs import aggregate_learnings

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {
            "total_learnings": 0,
            "total_applications": 0,
        }

        with patch(
            "x_update_docs.get_learning_manager", return_value=mock_learning_mgr
        ):
            result = aggregate_learnings("")

        assert result["total_learnings"] == 0
        mock_learning_mgr.get_statistics.assert_called_once()

    @pytest.mark.unit
    def test_aggregate_with_patterns(self) -> None:
        """Test aggregating learnings with patterns to record."""
        from x_update_docs import aggregate_learnings

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {"total_learnings": 1}
        mock_learning_mgr.extract_patterns.return_value = [
            {"domain": "backend", "file_type": "service"}
        ]

        mock_memory = MagicMock()
        mock_memory.export_for_serena.return_value = {"memories": {"files": []}}

        with (
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_memory_manager", return_value=mock_memory),
        ):
            result = aggregate_learnings("test123")

        mock_learning_mgr.record_learning.assert_called()

    @pytest.mark.unit
    def test_aggregate_handles_exception(self) -> None:
        """Test aggregating learnings handles exceptions gracefully."""
        from x_update_docs import aggregate_learnings

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.side_effect = Exception("Test error")

        with patch(
            "x_update_docs.get_learning_manager", return_value=mock_learning_mgr
        ):
            result = aggregate_learnings("test123")

        assert "error" in result


# =============================================================================
# EXPORT METRICS TESTS
# =============================================================================


class TestExportMetrics:
    """Tests for export_metrics function."""

    @pytest.mark.unit
    def test_export_with_session(self) -> None:
        """Test exporting metrics with valid session."""
        from x_update_docs import export_metrics

        mock_metrics = MagicMock()
        mock_metrics.export_json.return_value = {
            "x_prompts_total": 10,
            "x_tokens_input": 1000,
        }

        with patch("x_update_docs.get_metrics", return_value=mock_metrics):
            result = export_metrics("test123")

        assert result["x_prompts_total"] == 10
        mock_metrics.export_json.assert_called_once()

    @pytest.mark.unit
    def test_export_without_session(self) -> None:
        """Test exporting metrics without session ID."""
        from x_update_docs import export_metrics

        mock_metrics = MagicMock()
        mock_metrics.export_json.return_value = {}

        with patch("x_update_docs.get_metrics", return_value=mock_metrics):
            result = export_metrics("")

        mock_metrics.export_json.assert_called_once()

    @pytest.mark.unit
    def test_export_handles_exception(self) -> None:
        """Test exporting metrics handles exceptions gracefully."""
        from x_update_docs import export_metrics

        mock_metrics = MagicMock()
        mock_metrics.export_json.side_effect = Exception("Export failed")

        with patch("x_update_docs.get_metrics", return_value=mock_metrics):
            result = export_metrics("test123")

        assert "error" in result


# =============================================================================
# SAVE SESSION SUMMARY TESTS
# =============================================================================


class TestSaveSessionSummary:
    """Tests for save_session_summary function."""

    @pytest.mark.unit
    def test_save_with_valid_data(self) -> None:
        """Test saving session summary with valid data."""
        from x_update_docs import save_session_summary

        mock_memory = MagicMock()

        learnings = {"total_learnings": 5}
        metrics = {"x_prompts_total": 10}

        with patch("x_update_docs.get_memory_manager", return_value=mock_memory):
            result = save_session_summary("test123", learnings, metrics)

        assert result is True
        mock_memory.write_memory.assert_called_once()

    @pytest.mark.unit
    def test_save_without_session(self) -> None:
        """Test saving session summary without session ID returns False."""
        from x_update_docs import save_session_summary

        result = save_session_summary("", {}, {})

        assert result is False

    @pytest.mark.unit
    def test_save_handles_exception(self) -> None:
        """Test saving session summary handles exceptions gracefully."""
        from x_update_docs import save_session_summary

        mock_memory = MagicMock()
        mock_memory.write_memory.side_effect = Exception("Write failed")

        with patch("x_update_docs.get_memory_manager", return_value=mock_memory):
            result = save_session_summary("test123", {}, {})

        assert result is False


# =============================================================================
# RECORD COMPLETION METRICS TESTS
# =============================================================================


class TestRecordCompletionMetrics:
    """Tests for record_completion_metrics function."""

    @pytest.mark.unit
    def test_record_basic(self) -> None:
        """Test basic completion metrics recording."""
        from x_update_docs import record_completion_metrics

        mock_metrics = MagicMock()

        with patch("x_update_docs.get_metrics", return_value=mock_metrics):
            record_completion_metrics("test123")

        mock_metrics.x_prompts_total.inc.assert_called_once()

    @pytest.mark.unit
    def test_record_with_tracer(self) -> None:
        """Test completion metrics recording with tracer."""
        from x_update_docs import record_completion_metrics

        mock_metrics = MagicMock()
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.start_span.return_value.__enter__ = MagicMock(
            return_value=mock_span
        )
        mock_tracer.start_span.return_value.__exit__ = MagicMock(return_value=None)

        with patch("x_update_docs.get_metrics", return_value=mock_metrics):
            record_completion_metrics("test123", mock_tracer)

        mock_tracer.start_span.assert_called_once()
        mock_span.set_attribute.assert_called()

    @pytest.mark.unit
    def test_record_without_session(self) -> None:
        """Test completion metrics recording without session ID."""
        from x_update_docs import record_completion_metrics

        mock_metrics = MagicMock()

        with patch("x_update_docs.get_metrics", return_value=mock_metrics):
            record_completion_metrics("")

        # Should still record metrics
        mock_metrics.x_prompts_total.inc.assert_called_once()


# =============================================================================
# CHECK CLAUDE MD UPDATES TESTS
# =============================================================================


class TestCheckClaudeMdUpdates:
    """Tests for check_claude_md_updates function."""

    @pytest.mark.unit
    def test_no_suggestions_low_activity(self) -> None:
        """Test no suggestions when activity is low."""
        from x_update_docs import check_claude_md_updates

        learnings = {"total_learnings": 1, "total_applications": 2}

        result = check_claude_md_updates("test123", learnings)

        assert result == []

    @pytest.mark.unit
    def test_domain_suggestions(self) -> None:
        """Test domain-based suggestions."""
        from x_update_docs import check_claude_md_updates

        learnings = {
            "total_learnings": 5,
            "total_applications": 10,
            "domains": {"backend": 5, "frontend": 3},
        }

        result = check_claude_md_updates("test123", learnings)

        assert len(result) >= 1
        assert any("backend" in s for s in result)
        assert any("frontend" in s for s in result)

    @pytest.mark.unit
    def test_file_type_suggestions(self) -> None:
        """Test file type-based suggestions."""
        from x_update_docs import check_claude_md_updates

        learnings = {
            "total_learnings": 5,
            "total_applications": 10,
            "domains": {},
            "file_types": {"service": 5, "component": 3},
        }

        result = check_claude_md_updates("test123", learnings)

        assert len(result) >= 1
        assert any("service" in s for s in result)
        assert any("component" in s for s in result)

    @pytest.mark.unit
    def test_unknown_file_type_excluded(self) -> None:
        """Test unknown file type is excluded from suggestions."""
        from x_update_docs import check_claude_md_updates

        learnings = {
            "total_learnings": 5,
            "total_applications": 10,
            "domains": {},
            "file_types": {"unknown": 10},
        }

        result = check_claude_md_updates("test123", learnings)

        # unknown should not generate suggestions
        assert not any("unknown" in s for s in result)

    @pytest.mark.unit
    def test_empty_learnings(self) -> None:
        """Test empty learnings returns no suggestions."""
        from x_update_docs import check_claude_md_updates

        result = check_claude_md_updates("test123", {})

        assert result == []


# =============================================================================
# MAIN FUNCTION TESTS
# =============================================================================


class TestMain:
    """Tests for main entry point."""

    @pytest.mark.unit
    def test_main_with_session(self) -> None:
        """Test main with valid session always exits 0 (post-event)."""
        from x_update_docs import main

        test_input = json.dumps({"session_id": "test123", "cwd": "/test/path"})

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {"total_learnings": 0}
        mock_learning_mgr.extract_patterns.return_value = []

        mock_memory = MagicMock()
        mock_memory.export_for_serena.return_value = {"memories": {}}

        mock_metrics = MagicMock()
        mock_metrics.export_json.return_value = {}

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_memory_manager", return_value=mock_memory),
            patch("x_update_docs.get_metrics", return_value=mock_metrics),
            patch("x_update_docs.get_tracer", return_value=None),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

            # Stop hooks are post-event - always exit 0
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_without_session(self) -> None:
        """Test main without session ID still exits 0."""
        from x_update_docs import main

        test_input = json.dumps({"session_id": ""})

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {}

        mock_metrics = MagicMock()
        mock_metrics.export_json.return_value = {}

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_metrics", return_value=mock_metrics),
            patch("x_update_docs.get_tracer", return_value=None),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

            # Post-event hooks always exit 0
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_empty_input(self) -> None:
        """Test main with empty input still exits 0."""
        from x_update_docs import main

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {}

        mock_metrics = MagicMock()
        mock_metrics.export_json.return_value = {}

        with (
            patch("sys.stdin.read", return_value="{}"),
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_metrics", return_value=mock_metrics),
            patch("x_update_docs.get_tracer", return_value=None),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

            # Post-event hooks always exit 0
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_with_suggestions(self) -> None:
        """Test main generates CLAUDE.md suggestions when appropriate."""
        from x_update_docs import main

        test_input = json.dumps({"session_id": "test123"})

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {
            "total_learnings": 5,
            "total_applications": 10,
            "domains": {"backend": 5},
            "file_types": {"service": 5},
        }
        mock_learning_mgr.extract_patterns.return_value = []

        mock_memory = MagicMock()
        mock_memory.export_for_serena.return_value = {"memories": {}}

        mock_metrics = MagicMock()
        mock_metrics.export_json.return_value = {}

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_memory_manager", return_value=mock_memory),
            patch("x_update_docs.get_metrics", return_value=mock_metrics),
            patch("x_update_docs.get_tracer", return_value=None),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

            # Still exits 0 even with suggestions
            assert exc_info.value.code == 0


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestUpdateDocsIntegration:
    """Integration tests for update_docs."""

    @pytest.mark.integration
    def test_full_documentation_flow(self) -> None:
        """Test complete documentation update flow."""
        from x_update_docs import main

        test_input = json.dumps(
            {
                "session_id": "integration_test_123",
                "cwd": "/test/project",
            }
        )

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {
            "total_learnings": 3,
            "total_applications": 8,
            "domains": {"backend": 2, "frontend": 1},
            "file_types": {"service": 2, "component": 1},
        }
        mock_learning_mgr.extract_patterns.return_value = [
            {"domain": "backend", "file_type": "service"}
        ]

        mock_memory = MagicMock()
        mock_memory.export_for_serena.return_value = {
            "memories": {"files": ["Service.cs", "Component.ts"]}
        }

        mock_metrics = MagicMock()
        mock_metrics.export_json.return_value = {
            "x_prompts_total": 50,
            "x_tokens_input": 10000,
            "x_tokens_output": 5000,
        }

        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_tracer.start_span.return_value.__enter__ = MagicMock(
            return_value=mock_span
        )
        mock_tracer.start_span.return_value.__exit__ = MagicMock(return_value=None)

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_memory_manager", return_value=mock_memory),
            patch("x_update_docs.get_metrics", return_value=mock_metrics),
            patch("x_update_docs.get_tracer", return_value=mock_tracer),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

            # Post-event hook always exits 0
            assert exc_info.value.code == 0

        # Verify all components were called
        mock_learning_mgr.get_statistics.assert_called()
        mock_learning_mgr.record_learning.assert_called()
        mock_metrics.export_json.assert_called()
        mock_memory.write_memory.assert_called()

    @pytest.mark.integration
    def test_error_recovery_flow(self) -> None:
        """Test documentation flow handles errors gracefully."""
        from x_update_docs import main

        test_input = json.dumps({"session_id": "error_test_456"})

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.side_effect = Exception("Learning error")

        mock_metrics = MagicMock()
        mock_metrics.export_json.side_effect = Exception("Metrics error")

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_metrics", return_value=mock_metrics),
            patch("x_update_docs.get_tracer", return_value=None),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

            # Even with errors, post-event hooks exit 0
            assert exc_info.value.code == 0

    @pytest.mark.integration
    def test_minimal_session_flow(self) -> None:
        """Test documentation flow with minimal session data."""
        from x_update_docs import main

        test_input = json.dumps({"session_id": "minimal_test"})

        mock_learning_mgr = MagicMock()
        mock_learning_mgr.get_statistics.return_value = {
            "total_learnings": 0,
            "total_applications": 0,
        }
        mock_learning_mgr.extract_patterns.return_value = []

        mock_memory = MagicMock()
        mock_memory.export_for_serena.return_value = {"memories": {}}

        mock_metrics = MagicMock()
        mock_metrics.export_json.return_value = {}

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_update_docs.get_learning_manager", return_value=mock_learning_mgr),
            patch("x_update_docs.get_memory_manager", return_value=mock_memory),
            patch("x_update_docs.get_metrics", return_value=mock_metrics),
            patch("x_update_docs.get_tracer", return_value=None),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 0
