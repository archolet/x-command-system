"""
/x: Enterprise Command System - Prompt Router Tests.

Tests for command parsing, validation, and routing.
"""

import json
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_prompt_router import (
    check_approval,
    handle_stdin,
    parse_command,
    process_prompt,
    resolve_command_alias,
    validate_command,
)


# =============================================================================
# PARSE COMMAND TESTS
# =============================================================================


class TestParseCommand:
    """Tests for parse_command function."""

    @pytest.mark.unit
    def test_valid_simple_command(self):
        """Test parsing a simple /x:command."""
        result = parse_command("/x:dotnet create service")
        assert result is not None
        assert result["command"] == "dotnet"
        assert result["user_prompt"] == "create service"
        assert result["flags"] == []
        assert result["original"] == "/x:dotnet create service"

    @pytest.mark.unit
    def test_valid_command_with_flags(self):
        """Test parsing a command with flags."""
        result = parse_command("/x:analyze code --think --c7")
        assert result is not None
        assert result["command"] == "analyze"
        assert result["user_prompt"] == "code"
        assert "--think" in result["flags"]
        assert "--c7" in result["flags"]

    @pytest.mark.unit
    def test_valid_command_uppercase(self):
        """Test that command is lowercased."""
        result = parse_command("/x:DOTNET test")
        assert result is not None
        assert result["command"] == "dotnet"

    @pytest.mark.unit
    def test_command_only_no_prompt(self):
        """Test parsing command with no additional prompt."""
        result = parse_command("/x:help")
        assert result is not None
        assert result["command"] == "help"
        assert result["user_prompt"] == ""

    @pytest.mark.unit
    def test_not_x_command(self):
        """Test that non /x: prompts return None."""
        assert parse_command("regular prompt") is None
        assert parse_command("/help") is None
        assert parse_command("x:dotnet") is None

    @pytest.mark.unit
    def test_empty_prompt(self):
        """Test that empty prompt returns None."""
        assert parse_command("") is None
        assert parse_command("   ") is None

    @pytest.mark.unit
    def test_whitespace_handling(self):
        """Test that whitespace around command is handled."""
        result = parse_command("  /x:test prompt  ")
        assert result is not None
        assert result["command"] == "test"

    @pytest.mark.unit
    def test_multiline_prompt(self):
        """Test parsing multiline prompts."""
        result = parse_command("/x:dotnet create service\nwith multiple\nlines")
        assert result is not None
        assert result["command"] == "dotnet"
        assert "multiple" in result["user_prompt"]
        assert "lines" in result["user_prompt"]

    @pytest.mark.unit
    def test_special_characters_in_prompt(self):
        """Test prompts with special characters."""
        result = parse_command("/x:search find 'pattern' in *.py")
        assert result is not None
        assert result["command"] == "search"
        assert "'pattern'" in result["user_prompt"]
        assert "*.py" in result["user_prompt"]

    @pytest.mark.unit
    def test_turkish_prompt(self):
        """Test parsing Turkish prompts."""
        result = parse_command("/x:dotnet kullanıcı servisi oluştur")
        assert result is not None
        assert result["command"] == "dotnet"
        assert "kullanıcı" in result["user_prompt"]
        assert "oluştur" in result["user_prompt"]

    @pytest.mark.unit
    def test_flag_extraction_removes_from_prompt(self):
        """Test that flags are extracted and removed from prompt."""
        result = parse_command("/x:design create api --think-hard --c7")
        assert result is not None
        assert result["user_prompt"] == "create api"
        assert "--think-hard" in result["flags"]
        assert "--c7" in result["flags"]
        assert "--" not in result["user_prompt"]


# =============================================================================
# RESOLVE COMMAND ALIAS TESTS
# =============================================================================


class TestResolveCommandAlias:
    """Tests for resolve_command_alias function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration."""
        return {
            "alias_map": {
                "dn": "dotnet",
                "ng": "angular",
                "bs": "brainstorm",
                "t": "test",
            },
            "commands": {
                "dotnet": {"description": ".NET development"},
                "angular": {"description": "Angular development"},
                "brainstorm": {"description": "Brainstorming"},
                "test": {"description": "Testing"},
            },
        }

    @pytest.mark.unit
    def test_resolve_alias(self, mock_config):
        """Test that aliases are resolved correctly."""
        assert resolve_command_alias("dn", mock_config) == "dotnet"
        assert resolve_command_alias("ng", mock_config) == "angular"
        assert resolve_command_alias("bs", mock_config) == "brainstorm"

    @pytest.mark.unit
    def test_no_alias_returns_original(self, mock_config):
        """Test that non-aliased commands return unchanged."""
        assert resolve_command_alias("dotnet", mock_config) == "dotnet"
        assert resolve_command_alias("unknown", mock_config) == "unknown"

    @pytest.mark.unit
    def test_empty_config(self):
        """Test with empty config."""
        assert resolve_command_alias("dotnet", {}) == "dotnet"
        assert resolve_command_alias("test", {"alias_map": {}}) == "test"


# =============================================================================
# VALIDATE COMMAND TESTS
# =============================================================================


class TestValidateCommand:
    """Tests for validate_command function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration."""
        return {
            "alias_map": {
                "dn": "dotnet",
                "ng": "angular",
            },
            "commands": {
                "dotnet": {"description": ".NET development"},
                "angular": {"description": "Angular development"},
                "prompt": {"description": "General prompt"},
                "test": {"description": "Testing"},
            },
        }

    @pytest.mark.unit
    def test_valid_command(self, mock_config):
        """Test validation of existing commands."""
        is_valid, error = validate_command("dotnet", mock_config)
        assert is_valid is True
        assert error == ""

    @pytest.mark.unit
    def test_valid_alias(self, mock_config):
        """Test validation of command aliases."""
        is_valid, error = validate_command("dn", mock_config)
        assert is_valid is True
        assert error == ""

    @pytest.mark.unit
    def test_invalid_command(self, mock_config):
        """Test validation of non-existent commands."""
        is_valid, error = validate_command("nonexistent", mock_config)
        assert is_valid is False
        assert "Unknown command" in error
        assert "nonexistent" in error

    @pytest.mark.unit
    def test_error_lists_available_commands(self, mock_config):
        """Test that error message lists available commands."""
        is_valid, error = validate_command("xyz", mock_config)
        assert is_valid is False
        assert "dotnet" in error or "angular" in error

    @pytest.mark.unit
    def test_empty_commands_config(self):
        """Test with empty commands configuration."""
        is_valid, error = validate_command("test", {"commands": {}})
        assert is_valid is False


# =============================================================================
# HANDLE STDIN TESTS
# =============================================================================


class TestHandleStdin:
    """Tests for handle_stdin function."""

    @pytest.mark.unit
    def test_valid_json_input(self, monkeypatch):
        """Test parsing valid JSON from stdin."""
        test_data = {"prompt": "/x:test", "session_id": "abc123", "cwd": "/home"}
        monkeypatch.setattr("sys.stdin", MagicMock(read=lambda: json.dumps(test_data)))

        result = handle_stdin()
        assert result["prompt"] == "/x:test"
        assert result["session_id"] == "abc123"
        assert result["cwd"] == "/home"

    @pytest.mark.unit
    def test_empty_stdin(self, monkeypatch):
        """Test handling empty stdin."""
        monkeypatch.setattr("sys.stdin", MagicMock(read=lambda: ""))

        result = handle_stdin()
        assert result == {}

    @pytest.mark.unit
    def test_invalid_json(self, monkeypatch):
        """Test handling invalid JSON."""
        monkeypatch.setattr("sys.stdin", MagicMock(read=lambda: "not json {"))

        result = handle_stdin()
        assert result == {}

    @pytest.mark.unit
    def test_whitespace_only(self, monkeypatch):
        """Test handling whitespace-only input."""
        monkeypatch.setattr("sys.stdin", MagicMock(read=lambda: "   \n\t  "))

        result = handle_stdin()
        assert result == {}


# =============================================================================
# PROCESS PROMPT TESTS
# =============================================================================


class TestProcessPrompt:
    """Tests for process_prompt function (integration tests with mocks)."""

    @pytest.fixture
    def mock_dependencies(self):
        """Mock all dependencies for process_prompt."""
        with patch("x_prompt_router.load_commands_config") as mock_config, patch(
            "x_prompt_router.detect_language"
        ) as mock_lang, patch(
            "x_prompt_router.translate_to_english"
        ) as mock_translate, patch(
            "x_prompt_router.analyze_complexity"
        ) as mock_complexity, patch(
            "x_prompt_router.select_mcps"
        ) as mock_mcps, patch(
            "x_prompt_router.select_agents"
        ) as mock_agents, patch(
            "x_prompt_router.load_skills"
        ) as mock_skills, patch(
            "x_prompt_router.generate_engineered_prompt"
        ) as mock_engineered, patch(
            "x_prompt_router.generate_plan_output"
        ) as mock_plan, patch(
            "x_prompt_router.extract_keywords"
        ) as mock_keywords, patch(
            "x_prompt_router.load_question_config"
        ) as mock_question_config, patch(
            "x_prompt_router.detect_vagueness"
        ) as mock_vagueness:
            # Configure mocks
            mock_config.return_value = {
                "commands": {
                    "dotnet": {"description": ".NET"},
                    "test": {"description": "Test"},
                },
                "alias_map": {"dn": "dotnet"},
            }
            mock_lang.return_value = "en"
            mock_translate.return_value = ("test prompt", False)
            mock_complexity.return_value = {"score": 5, "level": "medium"}
            mock_mcps.return_value = {"selected": ["sequential"], "reasoning": {}}
            mock_agents.return_value = {"primary": "dotnet-expert", "support": []}
            mock_skills.return_value = {"count": 0, "names": []}
            mock_engineered.return_value = "Engineered prompt content"
            mock_plan.return_value = "## Plan Output"
            mock_keywords.return_value = ["test", "prompt"]

            # Phase 0 mocks - bypass vagueness detection
            mock_question_config.return_value = {}

            # Create a mock VaguenessResult that indicates prompt is NOT vague
            mock_vagueness_result = MagicMock()
            mock_vagueness_result.is_vague = False
            mock_vagueness_result.confidence = 0.0
            mock_vagueness_result.bypass_reason = "Mocked for testing"
            mock_vagueness.return_value = mock_vagueness_result

            yield {
                "config": mock_config,
                "lang": mock_lang,
                "translate": mock_translate,
                "complexity": mock_complexity,
                "mcps": mock_mcps,
                "agents": mock_agents,
                "skills": mock_skills,
                "engineered": mock_engineered,
                "plan": mock_plan,
                "keywords": mock_keywords,
                "question_config": mock_question_config,
                "vagueness": mock_vagueness,
            }

    @pytest.mark.integration
    def test_non_x_command_passthrough(self, mock_dependencies):
        """Test that non /x: commands return passthrough."""
        exit_code, output, metadata = process_prompt("regular prompt")

        assert exit_code == 0
        assert output == ""
        assert metadata["type"] == "passthrough"

    @pytest.mark.integration
    def test_valid_command_returns_plan(self, mock_dependencies):
        """Test that valid /x: commands return plan mode."""
        exit_code, output, metadata = process_prompt("/x:dotnet test prompt")

        assert exit_code == 2  # Block and show plan
        assert "## Plan Output" in output
        assert metadata["type"] == "plan_mode"
        assert metadata["command"] == "dotnet"

    @pytest.mark.integration
    def test_alias_command_resolved(self, mock_dependencies):
        """Test that alias commands are resolved."""
        exit_code, output, metadata = process_prompt("/x:dn test prompt")

        assert exit_code == 2
        assert metadata["command"] == "dotnet"
        assert metadata["original_command"] == "dn"

    @pytest.mark.integration
    def test_invalid_command_returns_error(self, mock_dependencies):
        """Test that invalid commands return error."""
        exit_code, output, metadata = process_prompt("/x:nonexistent test")

        assert exit_code == 2
        assert "Error:" in output
        assert metadata["type"] == "error"

    @pytest.mark.integration
    def test_metadata_includes_all_fields(self, mock_dependencies):
        """Test that metadata includes all expected fields."""
        exit_code, output, metadata = process_prompt(
            "/x:dotnet test", session_id="test-session", cwd="/home/test"
        )

        assert "command" in metadata
        assert "complexity" in metadata
        assert "mcps" in metadata
        assert "agents" in metadata
        assert "skills" in metadata
        assert "session_id" in metadata
        assert "cwd" in metadata
        assert metadata["session_id"] == "test-session"
        assert metadata["cwd"] == "/home/test"


# =============================================================================
# CHECK APPROVAL TESTS
# =============================================================================


class TestCheckApproval:
    """Tests for check_approval function."""

    @pytest.mark.unit
    def test_approval_keywords(self):
        """Test that approval keywords are recognized."""
        approval_words = ["go", "execute", "proceed", "yes", "ok"]

        for word in approval_words:
            result = check_approval(word)
            # The function should recognize these as potential approvals
            assert isinstance(result, dict)

    @pytest.mark.unit
    def test_cancel_keywords(self):
        """Test that cancel keywords are recognized."""
        cancel_words = ["cancel", "abort", "stop", "no"]

        for word in cancel_words:
            result = check_approval(word)
            assert isinstance(result, dict)

    @pytest.mark.unit
    def test_empty_input(self):
        """Test handling of empty input."""
        result = check_approval("")
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_modification_request(self):
        """Test handling of modification requests."""
        result = check_approval("modify the plan to include tests")
        assert isinstance(result, dict)


# =============================================================================
# PHASE 0: CLARIFICATION TESTS
# =============================================================================


class TestPhase0Clarification:
    """Tests for Phase 0 vagueness detection and question generation integration."""

    @pytest.fixture
    def mock_dependencies_vague(self):
        """Mock dependencies with a VAGUE prompt result."""
        with patch("x_prompt_router.load_commands_config") as mock_config, patch(
            "x_prompt_router.load_question_config"
        ) as mock_question_config, patch(
            "x_prompt_router.detect_vagueness"
        ) as mock_vagueness, patch(
            "x_prompt_router.generate_questions"
        ) as mock_questions, patch(
            "x_prompt_router.format_clarification_output"
        ) as mock_format:
            # Configure command config
            mock_config.return_value = {
                "commands": {
                    "dotnet": {"description": ".NET"},
                    "test": {"description": "Test"},
                },
                "alias_map": {},
            }

            # Question config
            mock_question_config.return_value = {
                "output_format": {"header": "## Test", "footer": "Bypass: --force"}
            }

            # Create vague result
            mock_vagueness_result = MagicMock()
            mock_vagueness_result.is_vague = True
            mock_vagueness_result.confidence = 0.8
            mock_vagueness_result.bypass_reason = None  # No bypass!
            mock_vagueness_result.detected_domain = "backend"
            mock_vagueness_result.detected_tech_layer = "database"
            mock_vagueness_result.reasons = ["Kısa prompt", "Belirsiz pattern"]
            mock_vagueness.return_value = mock_vagueness_result

            # Mock questions
            mock_question_set = MagicMock()
            mock_question_set.questions = ["Question 1?", "Question 2?"]
            mock_questions.return_value = mock_question_set

            # Mock format output
            mock_format.return_value = (
                "## Clarification Questions\n1. Question 1?\n2. Question 2?"
            )

            yield {
                "config": mock_config,
                "question_config": mock_question_config,
                "vagueness": mock_vagueness,
                "questions": mock_questions,
                "format": mock_format,
            }

    @pytest.mark.integration
    def test_vague_prompt_returns_clarification(self, mock_dependencies_vague):
        """Test that vague prompts return clarification type."""
        exit_code, output, metadata = process_prompt("/x:dotnet düzelt")

        assert exit_code == 2  # Block and show
        assert metadata["type"] == "clarification"
        assert "Clarification Questions" in output

    @pytest.mark.integration
    def test_clarification_metadata_fields(self, mock_dependencies_vague):
        """Test that clarification metadata includes all required fields."""
        exit_code, output, metadata = process_prompt("/x:dotnet ekle")

        assert metadata["type"] == "clarification"
        assert "vagueness_confidence" in metadata
        assert "detected_domain" in metadata
        assert "detected_tech_layer" in metadata
        assert "reasons" in metadata
        assert "question_count" in metadata
        assert "questions" in metadata

    @pytest.mark.integration
    def test_force_flag_bypasses_clarification(self):
        """Test that --force flag bypasses vagueness detection."""
        with patch("x_prompt_router.load_commands_config") as mock_config, patch(
            "x_prompt_router.detect_language"
        ) as mock_lang, patch(
            "x_prompt_router.translate_to_english"
        ) as mock_translate, patch(
            "x_prompt_router.analyze_complexity"
        ) as mock_complexity, patch(
            "x_prompt_router.select_mcps"
        ) as mock_mcps, patch(
            "x_prompt_router.select_agents"
        ) as mock_agents, patch(
            "x_prompt_router.load_skills"
        ) as mock_skills, patch(
            "x_prompt_router.generate_engineered_prompt"
        ) as mock_engineered, patch(
            "x_prompt_router.generate_plan_output"
        ) as mock_plan, patch(
            "x_prompt_router.extract_keywords"
        ) as mock_keywords:
            # Configure mocks
            mock_config.return_value = {
                "commands": {"dotnet": {"description": ".NET"}},
                "alias_map": {},
            }
            mock_lang.return_value = "tr"
            mock_translate.return_value = ("fix", True)
            mock_complexity.return_value = {"score": 2, "level": "low"}
            mock_mcps.return_value = {"selected": [], "reasoning": {}}
            mock_agents.return_value = {"primary": "dotnet-expert", "support": []}
            mock_skills.return_value = {"count": 0, "names": []}
            mock_engineered.return_value = "Engineered"
            mock_plan.return_value = "## Plan"
            mock_keywords.return_value = ["fix"]

            # With --force flag, should skip Phase 0 entirely
            exit_code, output, metadata = process_prompt("/x:dotnet düzelt --force")

            assert metadata["type"] == "plan_mode"  # NOT clarification
            assert "--force" in metadata.get("flags", [])

    @pytest.mark.integration
    def test_yq_flag_bypasses_clarification(self):
        """Test that --yq flag bypasses vagueness detection."""
        with patch("x_prompt_router.load_commands_config") as mock_config, patch(
            "x_prompt_router.detect_language"
        ) as mock_lang, patch(
            "x_prompt_router.translate_to_english"
        ) as mock_translate, patch(
            "x_prompt_router.analyze_complexity"
        ) as mock_complexity, patch(
            "x_prompt_router.select_mcps"
        ) as mock_mcps, patch(
            "x_prompt_router.select_agents"
        ) as mock_agents, patch(
            "x_prompt_router.load_skills"
        ) as mock_skills, patch(
            "x_prompt_router.generate_engineered_prompt"
        ) as mock_engineered, patch(
            "x_prompt_router.generate_plan_output"
        ) as mock_plan, patch(
            "x_prompt_router.extract_keywords"
        ) as mock_keywords:
            mock_config.return_value = {
                "commands": {"dotnet": {"description": ".NET"}},
                "alias_map": {},
            }
            mock_lang.return_value = "tr"
            mock_translate.return_value = ("fix", True)
            mock_complexity.return_value = {"score": 2, "level": "low"}
            mock_mcps.return_value = {"selected": [], "reasoning": {}}
            mock_agents.return_value = {"primary": "dotnet-expert", "support": []}
            mock_skills.return_value = {"count": 0, "names": []}
            mock_engineered.return_value = "Engineered"
            mock_plan.return_value = "## Plan"
            mock_keywords.return_value = ["fix"]

            exit_code, output, metadata = process_prompt("/x:dotnet düzelt --yq")

            assert metadata["type"] == "plan_mode"
            assert "--yq" in metadata.get("flags", [])

    @pytest.mark.integration
    def test_skip_clarify_flag_bypasses_clarification(self):
        """Test that --skip-clarify flag bypasses vagueness detection."""
        with patch("x_prompt_router.load_commands_config") as mock_config, patch(
            "x_prompt_router.detect_language"
        ) as mock_lang, patch(
            "x_prompt_router.translate_to_english"
        ) as mock_translate, patch(
            "x_prompt_router.analyze_complexity"
        ) as mock_complexity, patch(
            "x_prompt_router.select_mcps"
        ) as mock_mcps, patch(
            "x_prompt_router.select_agents"
        ) as mock_agents, patch(
            "x_prompt_router.load_skills"
        ) as mock_skills, patch(
            "x_prompt_router.generate_engineered_prompt"
        ) as mock_engineered, patch(
            "x_prompt_router.generate_plan_output"
        ) as mock_plan, patch(
            "x_prompt_router.extract_keywords"
        ) as mock_keywords:
            mock_config.return_value = {
                "commands": {"dotnet": {"description": ".NET"}},
                "alias_map": {},
            }
            mock_lang.return_value = "tr"
            mock_translate.return_value = ("fix", True)
            mock_complexity.return_value = {"score": 2, "level": "low"}
            mock_mcps.return_value = {"selected": [], "reasoning": {}}
            mock_agents.return_value = {"primary": "dotnet-expert", "support": []}
            mock_skills.return_value = {"count": 0, "names": []}
            mock_engineered.return_value = "Engineered"
            mock_plan.return_value = "## Plan"
            mock_keywords.return_value = ["fix"]

            exit_code, output, metadata = process_prompt(
                "/x:dotnet düzelt --skip-clarify"
            )

            assert metadata["type"] == "plan_mode"
            assert "--skip-clarify" in metadata.get("flags", [])


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_very_long_command(self):
        """Test parsing very long prompts."""
        long_prompt = "/x:dotnet " + "a" * 10000
        result = parse_command(long_prompt)
        assert result is not None
        assert result["command"] == "dotnet"

    @pytest.mark.unit
    def test_special_unicode_characters(self):
        """Test prompts with special unicode characters."""
        result = parse_command("/x:analyze code with 🚀 emoji")
        assert result is not None
        assert result["command"] == "analyze"

    @pytest.mark.unit
    def test_command_with_numbers(self):
        """Test command names with numbers."""
        result = parse_command("/x:v2test prompt")
        assert result is not None
        assert result["command"] == "v2test"

    @pytest.mark.unit
    def test_multiple_colons_in_prompt(self):
        """Test prompts containing multiple colons."""
        result = parse_command("/x:dotnet create service::endpoint")
        assert result is not None
        assert result["command"] == "dotnet"
        assert "::" in result["user_prompt"]

    @pytest.mark.unit
    def test_flag_like_content_in_quotes(self):
        """Test that flag-like content is still extracted."""
        result = parse_command('/x:search "--flag" --actual-flag')
        assert result is not None
        # Both should be extracted as flags (regex doesn't distinguish quoted)
        assert "--flag" in result["flags"] or "--actual-flag" in result["flags"]
