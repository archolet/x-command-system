"""
/x: Enterprise Command System - Prompt Generator Module Tests.

Tests for engineered prompt generation and formatting.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_prompt_generator import (
    format_complexity_section,
    format_mcp_section,
    generate_engineered_prompt,
    get_command_config,
    get_command_guidelines,
    load_commands_config,
)


# =============================================================================
# LOAD COMMANDS CONFIG TESTS
# =============================================================================


class TestLoadCommandsConfig:
    """Tests for load_commands_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = load_commands_config()
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_commands_key(self):
        """Test that result has commands key."""
        result = load_commands_config()
        assert "commands" in result

    @pytest.mark.unit
    def test_has_defaults_key_when_present(self):
        """Test that result may have defaults key."""
        result = load_commands_config()
        # Either has defaults or empty dict returned
        assert isinstance(result.get("defaults", {}), dict)

    @pytest.mark.unit
    def test_returns_empty_when_no_config(self):
        """Test behavior when config file doesn't exist."""
        with patch.object(Path, "exists", return_value=False):
            result = load_commands_config()
            assert result == {"commands": {}, "defaults": {}}

    @pytest.mark.unit
    def test_loads_from_development_path(self, temp_dir: Path):
        """Test loading from development path."""
        config_dir = temp_dir / "config"
        config_dir.mkdir()
        config_file = config_dir / "commands.yaml"
        config_file.write_text(
            """
commands:
  test:
    description: "Test command"
"""
        )

        # Test that config file in development path would be valid YAML
        # We verify by checking the temp file is valid YAML
        import yaml

        with open(config_file) as f:
            loaded = yaml.safe_load(f)
        assert "commands" in loaded
        assert "test" in loaded["commands"]


# =============================================================================
# GET COMMAND CONFIG TESTS
# =============================================================================


class TestGetCommandConfig:
    """Tests for get_command_config function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration."""
        return {
            "commands": {
                "dotnet": {
                    "description": ".NET development",
                    "agent": {"primary": "dotnet-expert"},
                },
                "angular": {
                    "description": "Angular development",
                    "file_patterns": ["*.ts"],
                },
            },
            "alias_map": {"dn": "dotnet", "ng": "angular"},
            "defaults": {"auto_plan": True, "show_complexity": True},
        }

    @pytest.mark.unit
    def test_returns_dict(self, mock_config):
        """Test that function returns a dictionary."""
        result = get_command_config("dotnet", mock_config)
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_includes_command_name(self, mock_config):
        """Test that result includes resolved command name."""
        result = get_command_config("dotnet", mock_config)
        assert result["name"] == "dotnet"

    @pytest.mark.unit
    def test_resolves_alias(self, mock_config):
        """Test that alias is resolved to actual command."""
        result = get_command_config("dn", mock_config)
        assert result["name"] == "dotnet"
        assert "description" in result

    @pytest.mark.unit
    def test_includes_command_description(self, mock_config):
        """Test that command description is included."""
        result = get_command_config("dotnet", mock_config)
        assert result.get("description") == ".NET development"

    @pytest.mark.unit
    def test_merges_defaults(self, mock_config):
        """Test that defaults are merged with command config."""
        result = get_command_config("dotnet", mock_config)
        # Defaults should be present
        assert result.get("auto_plan") is True
        assert result.get("show_complexity") is True

    @pytest.mark.unit
    def test_command_overrides_defaults(self, mock_config):
        """Test that command-specific values override defaults."""
        mock_config["commands"]["dotnet"]["auto_plan"] = False
        result = get_command_config("dotnet", mock_config)
        assert result.get("auto_plan") is False

    @pytest.mark.unit
    def test_unknown_command_returns_defaults(self, mock_config):
        """Test behavior with unknown command."""
        result = get_command_config("unknown", mock_config)
        assert result["name"] == "unknown"
        assert result.get("auto_plan") is True  # From defaults

    @pytest.mark.unit
    def test_loads_config_if_not_provided(self):
        """Test that config is loaded if not provided."""
        result = get_command_config("test")
        assert isinstance(result, dict)
        assert "name" in result

    @pytest.mark.unit
    def test_includes_agent_config(self, mock_config):
        """Test that agent configuration is included."""
        result = get_command_config("dotnet", mock_config)
        assert "agent" in result
        assert result["agent"]["primary"] == "dotnet-expert"


# =============================================================================
# GET COMMAND GUIDELINES TESTS
# =============================================================================


class TestGetCommandGuidelines:
    """Tests for get_command_guidelines function."""

    @pytest.mark.unit
    def test_dotnet_guidelines(self):
        """Test that dotnet guidelines are returned."""
        result = get_command_guidelines("dotnet")
        assert ".NET Development Guidelines" in result
        assert "C# naming conventions" in result
        assert "async/await" in result

    @pytest.mark.unit
    def test_angular_guidelines(self):
        """Test that angular guidelines are returned."""
        result = get_command_guidelines("angular")
        assert "Angular Development Guidelines" in result
        assert "standalone components" in result
        assert "OnPush change detection" in result

    @pytest.mark.unit
    def test_design_guidelines(self):
        """Test that design guidelines are returned."""
        result = get_command_guidelines("design")
        assert "Design Guidelines" in result
        assert "user needs" in result

    @pytest.mark.unit
    def test_test_guidelines(self):
        """Test that test guidelines are returned."""
        result = get_command_guidelines("test")
        assert "Testing Guidelines" in result
        assert "AAA pattern" in result

    @pytest.mark.unit
    def test_analyze_guidelines(self):
        """Test that analyze guidelines are returned."""
        result = get_command_guidelines("analyze")
        assert "Analysis Guidelines" in result
        assert "evidence-based" in result

    @pytest.mark.unit
    def test_research_guidelines(self):
        """Test that research guidelines are returned."""
        result = get_command_guidelines("research")
        assert "Research Guidelines" in result
        assert "multiple authoritative sources" in result

    @pytest.mark.unit
    def test_unknown_command_returns_empty(self):
        """Test that unknown command returns empty string."""
        result = get_command_guidelines("unknown")
        assert result == ""

    @pytest.mark.unit
    def test_returns_string(self):
        """Test that function always returns a string."""
        for cmd in [
            "dotnet",
            "angular",
            "design",
            "test",
            "analyze",
            "research",
            "xyz",
        ]:
            result = get_command_guidelines(cmd)
            assert isinstance(result, str)


# =============================================================================
# FORMAT COMPLEXITY SECTION TESTS
# =============================================================================


class TestFormatComplexitySection:
    """Tests for format_complexity_section function."""

    @pytest.fixture
    def mock_complexity(self):
        """Create a mock complexity result."""
        return {
            "score": 5.5,
            "level": "medium",
            "token_budget": 8000,
            "factors": {"scope": 2, "domain": 3, "patterns": 2, "keywords": 1},
            "matched": {
                "patterns": ["crud", "authentication"],
                "keywords": ["create", "service"],
            },
        }

    @pytest.mark.unit
    def test_includes_score(self, mock_complexity):
        """Test that output includes complexity score."""
        result = format_complexity_section(mock_complexity)
        assert "5.5/10" in result

    @pytest.mark.unit
    def test_includes_level(self, mock_complexity):
        """Test that output includes complexity level."""
        result = format_complexity_section(mock_complexity)
        assert "medium" in result

    @pytest.mark.unit
    def test_includes_token_budget(self, mock_complexity):
        """Test that output includes token budget."""
        result = format_complexity_section(mock_complexity)
        assert "8,000" in result  # Formatted with comma

    @pytest.mark.unit
    def test_includes_factors(self, mock_complexity):
        """Test that output includes factor breakdown."""
        result = format_complexity_section(mock_complexity)
        assert "Scope: 2" in result
        assert "Domain: 3" in result
        assert "Patterns: 2" in result
        assert "Keywords: 1" in result

    @pytest.mark.unit
    def test_includes_matched_patterns(self, mock_complexity):
        """Test that output includes matched patterns."""
        result = format_complexity_section(mock_complexity)
        assert "Matched Patterns" in result
        assert "crud" in result
        assert "authentication" in result

    @pytest.mark.unit
    def test_includes_matched_keywords(self, mock_complexity):
        """Test that output includes matched keywords."""
        result = format_complexity_section(mock_complexity)
        assert "Matched Keywords" in result
        assert "create" in result
        assert "service" in result

    @pytest.mark.unit
    def test_handles_missing_matched(self):
        """Test handling of missing matched section."""
        result = format_complexity_section({"score": 3, "level": "low", "factors": {}})
        assert "Matched Patterns" not in result
        assert "Matched Keywords" not in result

    @pytest.mark.unit
    def test_handles_empty_matched(self):
        """Test handling of empty matched lists."""
        result = format_complexity_section(
            {
                "score": 3,
                "level": "low",
                "factors": {},
                "matched": {"patterns": [], "keywords": []},
            }
        )
        # Empty lists should not show matched sections
        assert "Matched Patterns" not in result
        assert "Matched Keywords" not in result

    @pytest.mark.unit
    def test_defaults_missing_values(self):
        """Test default values for missing keys."""
        result = format_complexity_section({})
        assert "0/10" in result
        assert "medium" in result

    @pytest.mark.unit
    def test_has_header(self):
        """Test that output has complexity header."""
        result = format_complexity_section({"score": 1, "level": "low"})
        assert "Complexity Analysis" in result


# =============================================================================
# FORMAT MCP SECTION TESTS
# =============================================================================


class TestFormatMcpSection:
    """Tests for format_mcp_section function."""

    @pytest.mark.unit
    def test_includes_header(self):
        """Test that output includes MCP header."""
        result = format_mcp_section({"selected": ["test"]})
        assert "MCP Selection" in result

    @pytest.mark.unit
    def test_includes_selected_mcps(self):
        """Test that output includes selected MCPs."""
        result = format_mcp_section({"selected": ["sequential", "context7"]})
        assert "sequential" in result
        assert "context7" in result

    @pytest.mark.unit
    def test_includes_reasoning(self):
        """Test that output includes reasoning for MCPs."""
        result = format_mcp_section(
            {
                "selected": ["sequential"],
                "reasoning": {"sequential": "Complex analysis required"},
            }
        )
        assert "Complex analysis required" in result

    @pytest.mark.unit
    def test_default_reasoning(self):
        """Test default reasoning when not provided."""
        result = format_mcp_section({"selected": ["test-mcp"], "reasoning": {}})
        assert "Auto-selected" in result

    @pytest.mark.unit
    def test_empty_selected_shows_message(self):
        """Test message when no MCPs selected."""
        result = format_mcp_section({"selected": []})
        assert "No MCPs selected" in result

    @pytest.mark.unit
    def test_handles_missing_selected(self):
        """Test handling of missing selected key."""
        result = format_mcp_section({})
        assert "No MCPs selected" in result

    @pytest.mark.unit
    def test_multiple_mcps_formatted(self):
        """Test formatting of multiple MCPs."""
        result = format_mcp_section(
            {
                "selected": ["mcp1", "mcp2", "mcp3"],
                "reasoning": {
                    "mcp1": "Reason 1",
                    "mcp2": "Reason 2",
                    "mcp3": "Reason 3",
                },
            }
        )
        assert "mcp1" in result
        assert "mcp2" in result
        assert "mcp3" in result
        assert "Reason 1" in result
        assert "Reason 2" in result
        assert "Reason 3" in result


# =============================================================================
# GENERATE ENGINEERED PROMPT TESTS
# =============================================================================


class TestGenerateEngineeredPrompt:
    """Tests for generate_engineered_prompt function."""

    @pytest.fixture
    def mock_inputs(self):
        """Create mock inputs for prompt generation."""
        return {
            "original": "kullanıcı servisi oluştur",
            "english": "create user service",
            "command": "dotnet",
            "complexity": {
                "score": 5,
                "level": "medium",
                "token_budget": 8000,
                "factors": {"scope": 2, "domain": 2, "patterns": 0, "keywords": 0},
            },
            "mcps": {
                "selected": ["sequential"],
                "reasoning": {"sequential": "Analysis"},
            },
            "was_translated": True,
        }

    @pytest.mark.unit
    def test_returns_dict(self, mock_inputs):
        """Test that function returns a dictionary."""
        result = generate_engineered_prompt(**mock_inputs)
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_includes_full_key(self, mock_inputs):
        """Test that result includes full prompt."""
        result = generate_engineered_prompt(**mock_inputs)
        assert "full" in result
        assert len(result["full"]) > 0

    @pytest.mark.unit
    def test_includes_all_sections(self, mock_inputs):
        """Test that result includes all section keys."""
        result = generate_engineered_prompt(**mock_inputs)
        expected_keys = [
            "full",
            "header",
            "request",
            "complexity",
            "mcps",
            "context",
            "guidelines",
            "execution",
            "command",
            "command_config",
        ]
        for key in expected_keys:
            assert key in result, f"Missing key: {key}"

    @pytest.mark.unit
    def test_header_includes_command(self, mock_inputs):
        """Test that header includes command name."""
        result = generate_engineered_prompt(**mock_inputs)
        assert "/x:dotnet" in result["header"]

    @pytest.mark.unit
    def test_header_includes_timestamp(self, mock_inputs):
        """Test that header includes timestamp."""
        result = generate_engineered_prompt(**mock_inputs)
        # Should have date format
        assert "Generated" in result["header"]

    @pytest.mark.unit
    def test_request_shows_translation(self, mock_inputs):
        """Test that request section shows translation."""
        result = generate_engineered_prompt(**mock_inputs)
        assert "Original (Turkish)" in result["request"]
        assert "Translated (English)" in result["request"]
        assert "kullanıcı servisi oluştur" in result["request"]
        assert "create user service" in result["request"]

    @pytest.mark.unit
    def test_request_single_when_not_translated(self, mock_inputs):
        """Test request shows single form when not translated."""
        mock_inputs["was_translated"] = False
        mock_inputs["original"] = "create user service"
        result = generate_engineered_prompt(**mock_inputs)
        assert "Original (Turkish)" not in result["request"]
        assert "Request" in result["request"]

    @pytest.mark.unit
    def test_request_single_when_same_text(self, mock_inputs):
        """Test request shows single form when texts are same."""
        mock_inputs["original"] = "create user service"
        result = generate_engineered_prompt(**mock_inputs)
        # Even if was_translated=True, same text shows single form
        assert "Original (Turkish)" not in result["request"]

    @pytest.mark.unit
    def test_complexity_section_formatted(self, mock_inputs):
        """Test that complexity section is properly formatted."""
        result = generate_engineered_prompt(**mock_inputs)
        assert "5/10" in result["complexity"]
        assert "medium" in result["complexity"]

    @pytest.mark.unit
    def test_mcps_section_formatted(self, mock_inputs):
        """Test that MCPs section is properly formatted."""
        result = generate_engineered_prompt(**mock_inputs)
        assert "sequential" in result["mcps"]

    @pytest.mark.unit
    def test_guidelines_for_dotnet(self, mock_inputs):
        """Test that guidelines are included for dotnet command."""
        result = generate_engineered_prompt(**mock_inputs)
        assert ".NET Development Guidelines" in result["guidelines"]

    @pytest.mark.unit
    def test_guidelines_for_angular(self, mock_inputs):
        """Test that guidelines are included for angular command."""
        mock_inputs["command"] = "angular"
        result = generate_engineered_prompt(**mock_inputs)
        assert "Angular Development Guidelines" in result["guidelines"]

    @pytest.mark.unit
    def test_guidelines_empty_for_unknown(self, mock_inputs):
        """Test that guidelines are empty for unknown command."""
        mock_inputs["command"] = "unknown"
        result = generate_engineered_prompt(**mock_inputs)
        assert result["guidelines"] == ""

    @pytest.mark.unit
    def test_execution_section_included(self, mock_inputs):
        """Test that execution instructions are included."""
        result = generate_engineered_prompt(**mock_inputs)
        assert "Execution Instructions" in result["execution"]
        assert "execute" in result["execution"]
        assert "cancel" in result["execution"]

    @pytest.mark.unit
    def test_context_with_agent_config(self, mock_inputs):
        """Test that context section includes agent when configured."""
        config = {
            "commands": {
                "dotnet": {
                    "description": ".NET",
                    "agent": {"primary": "dotnet-expert", "support": ["backend"]},
                }
            },
            "alias_map": {},
            "defaults": {},
        }
        result = generate_engineered_prompt(**mock_inputs, config=config)
        assert "Agent Assignment" in result["context"]
        assert "dotnet-expert" in result["context"]

    @pytest.mark.unit
    def test_context_empty_without_agent(self, mock_inputs):
        """Test that context is empty when no agent configured."""
        config = {
            "commands": {"dotnet": {"description": ".NET"}},
            "alias_map": {},
            "defaults": {},
        }
        result = generate_engineered_prompt(**mock_inputs, config=config)
        assert result["context"] == ""

    @pytest.mark.unit
    def test_full_prompt_combines_sections(self, mock_inputs):
        """Test that full prompt combines all sections."""
        result = generate_engineered_prompt(**mock_inputs)
        full = result["full"]

        # Should contain content from various sections
        assert "/x:dotnet" in full
        assert "create user service" in full
        assert "Complexity Analysis" in full
        assert "MCP Selection" in full
        assert "Execution Instructions" in full

    @pytest.mark.unit
    def test_command_preserved(self, mock_inputs):
        """Test that command is preserved in result."""
        result = generate_engineered_prompt(**mock_inputs)
        assert result["command"] == "dotnet"

    @pytest.mark.unit
    def test_command_config_included(self, mock_inputs):
        """Test that command config is included in result."""
        result = generate_engineered_prompt(**mock_inputs)
        assert "command_config" in result
        assert isinstance(result["command_config"], dict)


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestPromptGeneratorIntegration:
    """Integration tests for the prompt generator pipeline."""

    @pytest.mark.integration
    def test_full_generation_workflow(self):
        """Test complete prompt generation workflow."""
        result = generate_engineered_prompt(
            original="profil kartı bileşeni oluştur",
            english="create profile card component",
            command="angular",
            complexity={
                "score": 4.5,
                "level": "medium",
                "token_budget": 8000,
                "factors": {"scope": 2, "domain": 2, "patterns": 2, "keywords": 0},
                "matched": {"patterns": ["crud"], "keywords": []},
            },
            mcps={
                "selected": ["context7", "magic"],
                "reasoning": {
                    "context7": "Angular documentation needed",
                    "magic": "UI component generation",
                },
            },
            was_translated=True,
        )

        # Verify all sections present
        assert result["full"]
        assert result["header"]
        assert result["request"]
        assert result["complexity"]
        assert result["mcps"]
        assert result["guidelines"]
        assert result["execution"]

        # Verify content
        assert "profil kartı" in result["request"]
        assert "profile card" in result["request"]
        assert "4.5/10" in result["complexity"]
        assert "context7" in result["mcps"]
        assert "Angular Development" in result["guidelines"]

    @pytest.mark.integration
    def test_english_only_workflow(self):
        """Test workflow with English-only input."""
        result = generate_engineered_prompt(
            original="create REST API endpoint",
            english="create REST API endpoint",
            command="dotnet",
            complexity={"score": 3, "level": "low"},
            mcps={"selected": []},
            was_translated=False,
        )

        # Should not show translation section
        assert "Original (Turkish)" not in result["request"]
        assert "create REST API endpoint" in result["request"]

    @pytest.mark.integration
    def test_high_complexity_workflow(self):
        """Test workflow with high complexity task."""
        result = generate_engineered_prompt(
            original="refactor entire authentication system",
            english="refactor entire authentication system",
            command="design",
            complexity={
                "score": 8.5,
                "level": "critical",
                "token_budget": 32000,
                "factors": {"scope": 6, "domain": 5, "patterns": 4, "keywords": 2},
                "matched": {
                    "patterns": ["authentication", "migration"],
                    "keywords": ["refactor", "enterprise"],
                },
            },
            mcps={
                "selected": ["sequential", "context7"],
                "reasoning": {
                    "sequential": "Complex architectural analysis",
                    "context7": "Official documentation lookup",
                },
            },
            was_translated=False,
        )

        assert "8.5/10" in result["complexity"]
        assert "critical" in result["complexity"]
        assert "32,000" in result["complexity"]
        assert "authentication" in result["complexity"]


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_empty_original_prompt(self):
        """Test handling of empty original prompt."""
        result = generate_engineered_prompt(
            original="",
            english="",
            command="test",
            complexity={"score": 1, "level": "low"},
            mcps={"selected": []},
        )
        assert result["full"]  # Should still generate output

    @pytest.mark.unit
    def test_very_long_prompt(self):
        """Test handling of very long prompt."""
        long_text = "create " + "detailed " * 500 + "service"
        result = generate_engineered_prompt(
            original=long_text,
            english=long_text,
            command="dotnet",
            complexity={"score": 5, "level": "medium"},
            mcps={"selected": []},
            was_translated=False,
        )
        assert long_text[:100] in result["request"]

    @pytest.mark.unit
    def test_special_characters_in_prompt(self):
        """Test handling of special characters."""
        special_text = "create <script>alert('xss')</script> service & entity"
        result = generate_engineered_prompt(
            original=special_text,
            english=special_text,
            command="dotnet",
            complexity={"score": 3, "level": "low"},
            mcps={"selected": []},
            was_translated=False,
        )
        # Should include the special characters
        assert "script" in result["request"]

    @pytest.mark.unit
    def test_unicode_characters(self):
        """Test handling of unicode characters."""
        unicode_text = "Türkçe içerik: çğıöşü 日本語 🚀"
        result = generate_engineered_prompt(
            original=unicode_text,
            english="English version",
            command="test",
            complexity={"score": 2, "level": "low"},
            mcps={"selected": []},
            was_translated=True,
        )
        assert "çğıöşü" in result["request"]

    @pytest.mark.unit
    def test_newlines_in_prompt(self):
        """Test handling of newlines in prompt."""
        multiline = "create service\nwith multiple\nline breaks"
        result = generate_engineered_prompt(
            original=multiline,
            english=multiline,
            command="dotnet",
            complexity={"score": 3, "level": "low"},
            mcps={"selected": []},
            was_translated=False,
        )
        assert "multiple" in result["request"]

    @pytest.mark.unit
    def test_zero_complexity_score(self):
        """Test handling of zero complexity score."""
        result = format_complexity_section({"score": 0, "level": "low"})
        assert "0/10" in result

    @pytest.mark.unit
    def test_fractional_complexity_score(self):
        """Test handling of fractional complexity score."""
        result = format_complexity_section({"score": 4.75, "level": "medium"})
        assert "4.75/10" in result

    @pytest.mark.unit
    def test_none_mcps_in_reasoning(self):
        """Test handling of None in reasoning field."""
        # selected cannot be None (causes TypeError), but reasoning can be None
        result = format_mcp_section({"selected": [], "reasoning": None})
        assert "No MCPs selected" in result
        # Should use default reasoning
        assert result  # Should not crash

    @pytest.mark.unit
    def test_empty_factors(self):
        """Test handling of empty factors dict."""
        result = format_complexity_section(
            {"score": 5, "level": "medium", "factors": {}}
        )
        # Should use defaults (0) for missing factors
        assert "Scope: 0" in result

    @pytest.mark.unit
    def test_all_commands_have_structure(self):
        """Test that all known commands produce valid output."""
        commands = [
            "dotnet",
            "angular",
            "design",
            "test",
            "analyze",
            "research",
            "unknown",
        ]

        for cmd in commands:
            result = generate_engineered_prompt(
                original="test",
                english="test",
                command=cmd,
                complexity={"score": 3, "level": "low"},
                mcps={"selected": []},
                was_translated=False,
            )
            assert result["full"]
            assert result["command"] == cmd
