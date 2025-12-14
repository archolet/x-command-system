"""
/x: Enterprise Command System - MCP Selector Module Tests.

Tests for dynamic MCP server selection based on prompt analysis.
"""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_mcp_selector import (
    build_reasoning,
    calculate_mcp_score,
    check_combination_triggers,
    check_file_patterns,
    extract_flags,
    get_default_config,
    load_mcp_config,
    select_mcps,
)


# =============================================================================
# LOAD MCP CONFIG TESTS
# =============================================================================


class TestLoadMcpConfig:
    """Tests for load_mcp_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = load_mcp_config()
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_mcp_servers(self):
        """Test that config has mcp_servers section."""
        result = load_mcp_config()
        assert "mcp_servers" in result

    @pytest.mark.unit
    def test_has_selection(self):
        """Test that config has selection section."""
        result = load_mcp_config()
        assert "selection" in result


class TestGetDefaultConfig:
    """Tests for get_default_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = get_default_config()
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_sequential_server(self):
        """Test that default config has sequential server."""
        result = get_default_config()
        assert "sequential" in result["mcp_servers"]

    @pytest.mark.unit
    def test_has_context7_server(self):
        """Test that default config has context7 server."""
        result = get_default_config()
        assert "context7" in result["mcp_servers"]

    @pytest.mark.unit
    def test_has_magic_server(self):
        """Test that default config has magic server."""
        result = get_default_config()
        assert "magic" in result["mcp_servers"]

    @pytest.mark.unit
    def test_has_playwright_server(self):
        """Test that default config has playwright server."""
        result = get_default_config()
        assert "playwright" in result["mcp_servers"]

    @pytest.mark.unit
    def test_server_has_triggers(self):
        """Test that each server has triggers."""
        result = get_default_config()
        for server_name, server_config in result["mcp_servers"].items():
            assert "triggers" in server_config, f"{server_name} missing triggers"

    @pytest.mark.unit
    def test_server_has_weight(self):
        """Test that each server has weight."""
        result = get_default_config()
        for server_name, server_config in result["mcp_servers"].items():
            assert "weight" in server_config, f"{server_name} missing weight"

    @pytest.mark.unit
    def test_selection_has_thresholds(self):
        """Test that selection section has activation threshold."""
        result = get_default_config()
        assert "activation_threshold" in result["selection"]
        assert "max_active" in result["selection"]


# =============================================================================
# CHECK FILE PATTERNS TESTS
# =============================================================================


class TestCheckFilePatterns:
    """Tests for check_file_patterns function."""

    @pytest.mark.unit
    def test_empty_cwd_returns_false(self):
        """Test that empty cwd returns False."""
        result = check_file_patterns(["*.txt"], "")
        assert result is False

    @pytest.mark.unit
    def test_none_cwd_returns_false(self):
        """Test that None cwd returns False (via empty check)."""
        # Function checks "if not cwd" which handles None
        result = check_file_patterns(["*.txt"], None)
        assert result is False

    @pytest.mark.unit
    def test_nonexistent_cwd_returns_false(self):
        """Test that non-existent directory returns False."""
        result = check_file_patterns(["*.txt"], "/nonexistent/path/12345")
        assert result is False

    @pytest.mark.unit
    def test_matching_pattern_in_temp(self, temp_file: Path):
        """Test that matching pattern returns True."""
        # temp_file is a .txt file in temp directory
        result = check_file_patterns(["*.txt"], str(temp_file.parent))
        assert result is True

    @pytest.mark.unit
    def test_non_matching_pattern(self, temp_dir: Path):
        """Test that non-matching pattern returns False."""
        result = check_file_patterns(["*.xyz123"], str(temp_dir))
        assert result is False

    @pytest.mark.unit
    def test_empty_patterns_list(self, temp_dir: Path):
        """Test that empty patterns list returns False."""
        result = check_file_patterns([], str(temp_dir))
        assert result is False


# =============================================================================
# EXTRACT FLAGS TESTS
# =============================================================================


class TestExtractFlags:
    """Tests for extract_flags function."""

    @pytest.mark.unit
    def test_single_flag(self):
        """Test extraction of single flag."""
        result = extract_flags("test prompt --think")
        assert "--think" in result

    @pytest.mark.unit
    def test_multiple_flags(self):
        """Test extraction of multiple flags."""
        result = extract_flags("analyze code --think --c7")
        assert "--think" in result
        assert "--c7" in result

    @pytest.mark.unit
    def test_flag_with_hyphen(self):
        """Test extraction of flag with hyphen."""
        result = extract_flags("analyze code --think-hard")
        assert "--think-hard" in result

    @pytest.mark.unit
    def test_no_flags(self):
        """Test prompt without flags."""
        result = extract_flags("simple prompt without flags")
        assert result == []

    @pytest.mark.unit
    def test_empty_prompt(self):
        """Test empty prompt."""
        result = extract_flags("")
        assert result == []

    @pytest.mark.unit
    def test_double_dash_only(self):
        """Test that double dash alone doesn't match."""
        result = extract_flags("test -- alone")
        assert result == []

    @pytest.mark.unit
    def test_flags_at_different_positions(self):
        """Test flags at different positions in prompt."""
        result = extract_flags("--start middle --end")
        assert "--start" in result
        assert "--end" in result
        assert len(result) == 2

    @pytest.mark.unit
    def test_ultrathink_flag(self):
        """Test extraction of --ultrathink flag."""
        result = extract_flags("complex task --ultrathink")
        assert "--ultrathink" in result


# =============================================================================
# CALCULATE MCP SCORE TESTS
# =============================================================================


class TestCalculateMcpScore:
    """Tests for calculate_mcp_score function."""

    @pytest.fixture
    def mock_mcp_config(self):
        """Create mock MCP configuration."""
        return {
            "triggers": {
                "keywords": ["analyze", "debug", "investigate"],
                "flags": ["--think", "--think-hard"],
                "complexity_threshold": 4,
            },
            "weight": 0.9,
        }

    @pytest.fixture
    def selection_weights(self):
        """Create selection weights."""
        return {
            "keyword_match": 0.3,
            "flag_explicit": 1.0,
            "complexity_threshold": 0.2,
            "file_pattern": 0.4,
        }

    @pytest.mark.unit
    def test_keyword_match_increases_score(self, mock_mcp_config, selection_weights):
        """Test that keyword match increases score."""
        score = calculate_mcp_score(
            mcp_name="sequential",
            mcp_config=mock_mcp_config,
            prompt="analyze this code",
            complexity={"score": 1},
            cwd="",
            selection_weights=selection_weights,
        )
        # "analyze" matches, weight 0.3, server weight 0.9
        assert score > 0

    @pytest.mark.unit
    def test_flag_match_high_score(self, mock_mcp_config, selection_weights):
        """Test that flag match gives high score."""
        score = calculate_mcp_score(
            mcp_name="sequential",
            mcp_config=mock_mcp_config,
            prompt="test --think",
            complexity={"score": 1},
            cwd="",
            selection_weights=selection_weights,
        )
        # flag_explicit weight is 1.0, server weight 0.9
        assert score >= 0.9

    @pytest.mark.unit
    def test_complexity_threshold_adds_score(self, mock_mcp_config, selection_weights):
        """Test that meeting complexity threshold adds score."""
        score_low = calculate_mcp_score(
            mcp_name="sequential",
            mcp_config=mock_mcp_config,
            prompt="test",
            complexity={"score": 2},  # Below threshold of 4
            cwd="",
            selection_weights=selection_weights,
        )
        score_high = calculate_mcp_score(
            mcp_name="sequential",
            mcp_config=mock_mcp_config,
            prompt="test",
            complexity={"score": 5},  # Above threshold of 4
            cwd="",
            selection_weights=selection_weights,
        )
        # High complexity should add more score
        assert score_high > score_low

    @pytest.mark.unit
    def test_no_triggers_returns_zero(self, selection_weights):
        """Test that no triggers returns zero score."""
        score = calculate_mcp_score(
            mcp_name="test",
            mcp_config={"triggers": {}, "weight": 1.0},
            prompt="random prompt",
            complexity={"score": 1},
            cwd="",
            selection_weights=selection_weights,
        )
        assert score == 0

    @pytest.mark.unit
    def test_server_weight_applied(self, selection_weights):
        """Test that server weight is applied."""
        config_high = {"triggers": {"keywords": ["test"]}, "weight": 1.0}
        config_low = {"triggers": {"keywords": ["test"]}, "weight": 0.5}

        score_high = calculate_mcp_score(
            mcp_name="test",
            mcp_config=config_high,
            prompt="test prompt",
            complexity={"score": 1},
            cwd="",
            selection_weights=selection_weights,
        )
        score_low = calculate_mcp_score(
            mcp_name="test",
            mcp_config=config_low,
            prompt="test prompt",
            complexity={"score": 1},
            cwd="",
            selection_weights=selection_weights,
        )
        assert score_high > score_low

    @pytest.mark.unit
    def test_multiple_keywords_cumulative(self, mock_mcp_config, selection_weights):
        """Test that multiple keyword matches are cumulative."""
        score_one = calculate_mcp_score(
            mcp_name="sequential",
            mcp_config=mock_mcp_config,
            prompt="analyze",
            complexity={"score": 1},
            cwd="",
            selection_weights=selection_weights,
        )
        score_two = calculate_mcp_score(
            mcp_name="sequential",
            mcp_config=mock_mcp_config,
            prompt="analyze and debug",
            complexity={"score": 1},
            cwd="",
            selection_weights=selection_weights,
        )
        assert score_two > score_one


# =============================================================================
# CHECK COMBINATION TRIGGERS TESTS
# =============================================================================


class TestCheckCombinationTriggers:
    """Tests for check_combination_triggers function."""

    @pytest.mark.unit
    def test_explicit_trigger_flag(self):
        """Test explicit trigger flag activation."""
        combination = {"trigger": "--ultrathink", "mcps": ["sequential", "context7"]}
        result = check_combination_triggers("test --ultrathink", combination, [])
        assert result is True

    @pytest.mark.unit
    def test_no_trigger_match(self):
        """Test when no trigger matches."""
        combination = {"trigger": "--ultrathink", "mcps": ["sequential"]}
        result = check_combination_triggers("simple prompt", combination, [])
        assert result is False

    @pytest.mark.unit
    def test_indicator_match(self):
        """Test indicator keyword match."""
        combination = {"indicators": ["frontend"], "mcps": ["magic"]}
        result = check_combination_triggers("build frontend feature", combination, [])
        assert result is True

    @pytest.mark.unit
    def test_and_indicator_both_present(self):
        """Test AND indicator when both parts present."""
        combination = {"indicators": ["frontend AND backend"], "mcps": ["all"]}
        result = check_combination_triggers(
            "build frontend and backend", combination, []
        )
        assert result is True

    @pytest.mark.unit
    def test_and_indicator_one_missing(self):
        """Test AND indicator when one part missing."""
        combination = {"indicators": ["frontend AND backend"], "mcps": ["all"]}
        result = check_combination_triggers("build frontend only", combination, [])
        assert result is False

    @pytest.mark.unit
    def test_empty_combination(self):
        """Test empty combination config."""
        combination = {}
        result = check_combination_triggers("any prompt", combination, [])
        assert result is False

    @pytest.mark.unit
    def test_case_insensitive_indicator(self):
        """Test that indicator matching is case-insensitive."""
        combination = {"indicators": ["frontend"], "mcps": ["magic"]}
        result = check_combination_triggers("FRONTEND development", combination, [])
        assert result is True


# =============================================================================
# SELECT MCPS TESTS
# =============================================================================


class TestSelectMcps:
    """Tests for select_mcps function."""

    @pytest.fixture
    def mock_config(self):
        """Create mock MCP configuration."""
        return {
            "mcp_servers": {
                "sequential": {
                    "triggers": {
                        "keywords": ["analyze", "debug"],
                        "flags": ["--think"],
                        "complexity_threshold": 4,
                    },
                    "weight": 0.9,
                },
                "context7": {
                    "triggers": {
                        "keywords": ["documentation", "library"],
                        "flags": ["--c7"],
                    },
                    "weight": 0.85,
                },
                "magic": {
                    "triggers": {
                        "keywords": ["component", "ui"],
                        "flags": ["--magic"],
                    },
                    "weight": 0.8,
                },
            },
            "combinations": {},
            "selection": {
                "activation_threshold": 0.3,
                "max_active": 3,
                "weights": {
                    "keyword_match": 0.3,
                    "flag_explicit": 1.0,
                    "complexity_threshold": 0.2,
                    "file_pattern": 0.4,
                },
            },
        }

    @pytest.mark.unit
    def test_returns_dict(self, mock_config):
        """Test that function returns a dictionary."""
        result = select_mcps(
            prompt="test",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_selected_key(self, mock_config):
        """Test that result has selected key."""
        result = select_mcps(
            prompt="test",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        assert "selected" in result

    @pytest.mark.unit
    def test_has_scores_key(self, mock_config):
        """Test that result has scores key."""
        result = select_mcps(
            prompt="test",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        assert "scores" in result

    @pytest.mark.unit
    def test_has_reasoning_key(self, mock_config):
        """Test that result has reasoning key."""
        result = select_mcps(
            prompt="test",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        assert "reasoning" in result

    @pytest.mark.unit
    def test_keyword_triggers_selection(self, mock_config):
        """Test that keywords trigger MCP selection."""
        # Use multiple keywords to exceed activation threshold
        # Single keyword: 0.3 * 0.9 = 0.27 (below threshold 0.3)
        # Two keywords: 2 * 0.3 * 0.9 = 0.54 (above threshold)
        result = select_mcps(
            prompt="analyze and debug this code",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        assert "sequential" in result["selected"]

    @pytest.mark.unit
    def test_flag_triggers_selection(self, mock_config):
        """Test that flag triggers MCP selection."""
        result = select_mcps(
            prompt="test code --think",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        assert "sequential" in result["selected"]

    @pytest.mark.unit
    def test_high_complexity_adds_sequential(self, mock_config):
        """Test that high complexity adds sequential."""
        result = select_mcps(
            prompt="simple prompt",
            command="dotnet",
            complexity={"score": 5},  # >= 4 threshold
            config=mock_config,
        )
        assert "sequential" in result["selected"]

    @pytest.mark.unit
    def test_max_active_limit(self, mock_config):
        """Test that max_active limit is respected."""
        # Config has max_active: 3
        result = select_mcps(
            prompt="analyze documentation component ui --think --c7 --magic",
            command="angular",
            complexity={"score": 5},
            config=mock_config,
        )
        assert len(result["selected"]) <= 3

    @pytest.mark.unit
    def test_selected_is_list(self, mock_config):
        """Test that selected is a list."""
        result = select_mcps(
            prompt="test",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        assert isinstance(result["selected"], list)

    @pytest.mark.unit
    def test_scores_are_rounded(self, mock_config):
        """Test that scores are rounded to 2 decimal places."""
        result = select_mcps(
            prompt="analyze",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        for score in result["scores"].values():
            # Check that score has at most 2 decimal places
            assert score == round(score, 2)

    @pytest.mark.unit
    def test_empty_prompt_no_selection(self, mock_config):
        """Test that empty prompt yields minimal selection."""
        result = select_mcps(
            prompt="",
            command="dotnet",
            complexity={"score": 1},
            config=mock_config,
        )
        # Should have few or no selections with empty prompt
        assert len(result["selected"]) <= 1


# =============================================================================
# BUILD REASONING TESTS
# =============================================================================


class TestBuildReasoning:
    """Tests for build_reasoning function."""

    @pytest.fixture
    def mock_mcp_config(self):
        """Create mock MCP configuration."""
        return {
            "triggers": {
                "keywords": ["analyze", "debug"],
                "flags": ["--think", "--think-hard"],
                "complexity_threshold": 4,
            },
        }

    @pytest.mark.unit
    def test_returns_string(self, mock_mcp_config):
        """Test that function returns a string."""
        result = build_reasoning(
            mcp_config=mock_mcp_config,
            prompt="analyze code",
            complexity={"score": 5},
            cwd="",
        )
        assert isinstance(result, str)

    @pytest.mark.unit
    def test_includes_matched_keywords(self, mock_mcp_config):
        """Test that matched keywords are in reasoning."""
        result = build_reasoning(
            mcp_config=mock_mcp_config,
            prompt="analyze and debug",
            complexity={"score": 1},
            cwd="",
        )
        assert "Keywords" in result
        assert "analyze" in result or "debug" in result

    @pytest.mark.unit
    def test_includes_matched_flags(self, mock_mcp_config):
        """Test that matched flags are in reasoning."""
        result = build_reasoning(
            mcp_config=mock_mcp_config,
            prompt="test --think",
            complexity={"score": 1},
            cwd="",
        )
        assert "Flags" in result
        assert "--think" in result

    @pytest.mark.unit
    def test_includes_complexity_note(self, mock_mcp_config):
        """Test that complexity threshold is in reasoning."""
        result = build_reasoning(
            mcp_config=mock_mcp_config,
            prompt="test",
            complexity={"score": 5},  # Above threshold of 4
            cwd="",
        )
        assert "Complexity" in result

    @pytest.mark.unit
    def test_default_selection_when_no_triggers(self):
        """Test default selection message when no triggers match."""
        result = build_reasoning(
            mcp_config={"triggers": {}},
            prompt="random prompt",
            complexity={"score": 1},
            cwd="",
        )
        assert result == "Default selection"

    @pytest.mark.unit
    def test_multiple_reasons_semicolon_separated(self, mock_mcp_config):
        """Test that multiple reasons are semicolon separated."""
        result = build_reasoning(
            mcp_config=mock_mcp_config,
            prompt="analyze --think",
            complexity={"score": 5},
            cwd="",
        )
        # Should have multiple reasons separated by semicolons
        assert ";" in result


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestMcpSelectionIntegration:
    """Integration tests for MCP selection pipeline."""

    @pytest.mark.integration
    def test_full_selection_pipeline(self):
        """Test complete MCP selection workflow."""
        result = select_mcps(
            prompt="analyze complex architecture with documentation --think",
            command="dotnet",
            complexity={"score": 6, "level": "high"},
        )

        # Should have selected MCPs
        assert len(result["selected"]) > 0

        # Should have scores
        assert len(result["scores"]) > 0

        # Should have reasoning for selected MCPs
        for mcp in result["selected"]:
            if mcp in result["reasoning"]:
                assert isinstance(result["reasoning"][mcp], str)

    @pytest.mark.integration
    def test_context7_for_documentation(self):
        """Test that documentation keywords trigger context7."""
        result = select_mcps(
            prompt="check the library documentation",
            command="angular",
            complexity={"score": 2},
        )
        # context7 should be selected for documentation keywords
        assert "context7" in result["selected"]

    @pytest.mark.integration
    def test_magic_for_ui(self):
        """Test that UI keywords trigger magic."""
        result = select_mcps(
            prompt="create ui component",
            command="angular",
            complexity={"score": 2},
        )
        # magic should be selected for UI keywords
        assert "magic" in result["selected"]

    @pytest.mark.integration
    def test_playwright_for_testing(self):
        """Test that test keywords trigger playwright."""
        result = select_mcps(
            prompt="run e2e browser tests",
            command="angular",
            complexity={"score": 2},
        )
        # playwright should be selected for testing keywords
        assert "playwright" in result["selected"]


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_very_long_prompt(self):
        """Test handling of very long prompt."""
        long_prompt = "analyze " + "word " * 1000
        result = select_mcps(
            prompt=long_prompt,
            command="dotnet",
            complexity={"score": 1},
        )
        assert isinstance(result, dict)
        assert "selected" in result

    @pytest.mark.unit
    def test_unicode_in_prompt(self):
        """Test handling of unicode characters."""
        result = select_mcps(
            prompt="analyze 分析 код --think",
            command="dotnet",
            complexity={"score": 5},
        )
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_special_characters_in_prompt(self):
        """Test handling of special characters."""
        result = select_mcps(
            prompt="analyze <script>alert('test')</script>",
            command="dotnet",
            complexity={"score": 1},
        )
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_empty_complexity_dict(self):
        """Test handling of empty complexity dict."""
        result = select_mcps(
            prompt="test",
            command="dotnet",
            complexity={},
        )
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_missing_score_in_complexity(self):
        """Test handling of missing score in complexity."""
        result = select_mcps(
            prompt="test",
            command="dotnet",
            complexity={"level": "low"},
        )
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_none_config_uses_default(self):
        """Test that None config uses default configuration."""
        result = select_mcps(
            prompt="analyze",
            command="dotnet",
            complexity={"score": 5},
            config=None,
        )
        # Should still work with default config
        assert isinstance(result, dict)
        assert "selected" in result

    @pytest.mark.unit
    def test_flag_like_text_in_quotes(self):
        """Test that flag-like text is still extracted."""
        result = extract_flags('search for "--think" in docs')
        # Regex will still find --think even in quotes
        assert "--think" in result

    @pytest.mark.unit
    def test_negative_complexity_score(self):
        """Test handling of negative complexity score."""
        result = select_mcps(
            prompt="test",
            command="dotnet",
            complexity={"score": -5},
        )
        assert isinstance(result, dict)
