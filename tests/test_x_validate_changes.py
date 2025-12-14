#!/usr/bin/env python3
"""
Tests for x_validate_changes.py - PostToolUse Write|Edit hook.

Tests file safety validation and change tracking.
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
        from x_validate_changes import parse_input

        test_input = json.dumps(
            {
                "session_id": "test123",
                "tool_input": {"file_path": "/test/file.cs"},
                "tool_response": {"success": True},
            }
        )

        with patch("sys.stdin.read", return_value=test_input):
            result = parse_input()

        assert result["session_id"] == "test123"
        assert result["tool_input"]["file_path"] == "/test/file.cs"

    @pytest.mark.unit
    def test_parse_empty_input(self) -> None:
        """Test parsing empty input exits with error code 1."""
        from x_validate_changes import parse_input

        with patch("sys.stdin.read", return_value=""):
            with pytest.raises(SystemExit) as exc_info:
                parse_input()

            assert exc_info.value.code == 1

    @pytest.mark.unit
    def test_parse_invalid_json(self) -> None:
        """Test parsing invalid JSON exits with error."""
        from x_validate_changes import parse_input

        with patch("sys.stdin.read", return_value="invalid json {"):
            with pytest.raises(SystemExit) as exc_info:
                parse_input()

            assert exc_info.value.code == 1


# =============================================================================
# CHECK FILE SAFETY TESTS
# =============================================================================


class TestCheckFileSafety:
    """Tests for check_file_safety function."""

    @pytest.mark.unit
    def test_safe_file(self) -> None:
        """Test safe file passes validation."""
        from x_validate_changes import check_file_safety

        is_safe, warnings = check_file_safety("/Users/test/project/src/app.ts")

        assert is_safe is True
        assert warnings == []

    @pytest.mark.unit
    def test_env_file_warning(self) -> None:
        """Test .env file triggers warning."""
        from x_validate_changes import check_file_safety

        is_safe, warnings = check_file_safety("/Users/test/project/.env")

        assert is_safe is False
        assert len(warnings) > 0
        assert any(".env" in w for w in warnings)

    @pytest.mark.unit
    def test_credentials_file_warning(self, sensitive_filenames: list) -> None:
        """Test sensitive filenames trigger warnings."""
        from x_validate_changes import check_file_safety

        for filename in sensitive_filenames[:5]:  # Test first 5
            is_safe, warnings = check_file_safety(f"/test/path/{filename}")

            # Sensitive files should not be safe
            assert is_safe is False or len(warnings) > 0

    @pytest.mark.unit
    def test_git_directory_warning(self) -> None:
        """Test .git directory triggers warning."""
        from x_validate_changes import check_file_safety

        is_safe, warnings = check_file_safety("/Users/test/project/.git/config")

        assert is_safe is False
        assert any(".git" in w for w in warnings)

    @pytest.mark.unit
    def test_lock_file_warning(self) -> None:
        """Test lock files trigger warning."""
        from x_validate_changes import check_file_safety

        lock_files = ["package-lock.json", "yarn.lock", "pnpm-lock.yaml"]

        for lock_file in lock_files:
            is_safe, warnings = check_file_safety(f"/test/path/{lock_file}")
            assert len(warnings) > 0

    @pytest.mark.unit
    def test_empty_path(self) -> None:
        """Test empty path is handled."""
        from x_validate_changes import check_file_safety

        is_safe, warnings = check_file_safety("")

        # Empty path should be safe (no warnings)
        assert is_safe is True


# =============================================================================
# DETECT FILE TYPE TESTS
# =============================================================================


class TestDetectFileType:
    """Tests for detect_file_type function."""

    @pytest.mark.unit
    def test_csharp_file(self) -> None:
        """Test C# file detection."""
        from x_validate_changes import detect_file_type

        result = detect_file_type("/test/path/Service.cs")

        assert result == "csharp"

    @pytest.mark.unit
    def test_typescript_file(self) -> None:
        """Test TypeScript file detection."""
        from x_validate_changes import detect_file_type

        result = detect_file_type("/test/path/component.ts")

        assert result == "typescript"

    @pytest.mark.unit
    def test_angular_component(self) -> None:
        """Test Angular component file detection."""
        from x_validate_changes import detect_file_type

        result = detect_file_type("/test/path/app.component.ts")

        # Should be typescript or angular
        assert result in ["typescript", "angular"]

    @pytest.mark.unit
    def test_razor_file(self) -> None:
        """Test Razor file detection."""
        from x_validate_changes import detect_file_type

        result = detect_file_type("/test/path/Index.razor")

        assert result == "razor"

    @pytest.mark.unit
    def test_json_file(self) -> None:
        """Test JSON file detection."""
        from x_validate_changes import detect_file_type

        result = detect_file_type("/test/path/config.json")

        assert result == "json"

    @pytest.mark.unit
    def test_unknown_file(self) -> None:
        """Test unknown file type."""
        from x_validate_changes import detect_file_type

        result = detect_file_type("/test/path/file.xyz")

        assert result == "unknown"


# =============================================================================
# RECORD METRICS TESTS
# =============================================================================


class TestRecordMetrics:
    """Tests for record_metrics function."""

    @pytest.mark.unit
    def test_record_metrics_basic(self) -> None:
        """Test basic metrics recording."""
        from x_validate_changes import record_metrics

        with patch("x_validate_changes.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("test123", "/test/file.cs", "csharp", True)

            mock_get_metrics.assert_called_once()
            mock_metrics.x_prompts_total.inc.assert_called_once()

    @pytest.mark.unit
    def test_record_metrics_unsafe_file(self) -> None:
        """Test metrics recording for unsafe file."""
        from x_validate_changes import record_metrics

        with patch("x_validate_changes.get_metrics") as mock_get_metrics:
            mock_metrics = MagicMock()
            mock_get_metrics.return_value = mock_metrics

            record_metrics("test123", "/test/.env", "config", False)

            # Should still record metrics
            mock_get_metrics.assert_called_once()


# =============================================================================
# MAIN FUNCTION TESTS
# =============================================================================


class TestMain:
    """Tests for main entry point."""

    @pytest.mark.unit
    def test_main_safe_file(self) -> None:
        """Test main with safe file always exits 0 (PostToolUse)."""
        from x_validate_changes import main

        test_input = json.dumps(
            {
                "session_id": "test123",
                "tool_input": {"file_path": "/test/project/src/app.ts"},
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_validate_changes.get_metrics") as mock_metrics,
            patch("x_validate_changes.get_tracer"),
        ):
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # PostToolUse always exits 0 (informational only)
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_unsafe_file_still_exits_0(self) -> None:
        """Test main with unsafe file still exits 0 (PostToolUse cannot block)."""
        from x_validate_changes import main

        test_input = json.dumps(
            {
                "session_id": "test123",
                "tool_input": {"file_path": "/test/project/.env"},
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_validate_changes.get_metrics") as mock_metrics,
            patch("x_validate_changes.get_tracer"),
        ):
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # PostToolUse hooks are informational - always exit 0
            assert exc_info.value.code == 0

    @pytest.mark.unit
    def test_main_empty_input(self) -> None:
        """Test main with empty input exits 0."""
        from x_validate_changes import main

        with (
            patch("sys.stdin.read", return_value="{}"),
            patch("x_validate_changes.get_metrics") as mock_metrics,
            patch("x_validate_changes.get_tracer"),
        ):
            mock_metrics.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # Empty input still exits 0
            assert exc_info.value.code == 0


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestValidateChangesIntegration:
    """Integration tests for validate_changes."""

    @pytest.mark.integration
    def test_full_safe_flow(self) -> None:
        """Test complete flow with safe file."""
        from x_validate_changes import main

        test_input = json.dumps(
            {
                "session_id": "integration_test_123",
                "cwd": "/test/project",
                "tool_input": {
                    "file_path": "/test/project/src/services/UserService.cs"
                },
                "tool_response": {"success": True},
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_validate_changes.get_metrics") as mock_metrics,
            patch("x_validate_changes.get_tracer") as mock_tracer,
        ):
            mock_metrics.return_value = MagicMock()
            mock_tracer.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 0

    @pytest.mark.integration
    def test_full_warning_flow(self) -> None:
        """Test complete flow with warning file (still exits 0)."""
        from x_validate_changes import main

        test_input = json.dumps(
            {
                "session_id": "integration_test_456",
                "tool_input": {"file_path": "/test/project/credentials.json"},
            }
        )

        with (
            patch("sys.stdin.read", return_value=test_input),
            patch("x_validate_changes.get_metrics") as mock_metrics,
            patch("x_validate_changes.get_tracer") as mock_tracer,
        ):
            mock_metrics.return_value = MagicMock()
            mock_tracer.return_value = MagicMock()

            with pytest.raises(SystemExit) as exc_info:
                main()

            # PostToolUse cannot block - always 0
            assert exc_info.value.code == 0
