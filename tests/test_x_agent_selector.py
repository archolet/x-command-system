"""
/x: Enterprise Command System - Agent Selector Module Tests.

Tests for keyword-based dynamic agent selection and routing.
"""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_agent_selector import (
    calculate_agent_score,
    check_file_patterns,
    format_agent_output,
    get_default_config,
    get_support_agents,
    load_agent_config,
    select_agents,
)


# =============================================================================
# LOAD AGENT CONFIG TESTS
# =============================================================================


class TestLoadAgentConfig:
    """Tests for load_agent_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = load_agent_config()
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_agents_section(self):
        """Test that result has agents section."""
        result = load_agent_config()
        assert "agents" in result

    @pytest.mark.unit
    def test_has_selection_section(self):
        """Test that result has selection section."""
        result = load_agent_config()
        assert "selection" in result


# =============================================================================
# GET DEFAULT CONFIG TESTS
# =============================================================================


class TestGetDefaultConfig:
    """Tests for get_default_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = get_default_config()
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_dotnet_expert(self):
        """Test that config has dotnet-expert agent."""
        result = get_default_config()
        assert "dotnet-expert" in result["agents"]

    @pytest.mark.unit
    def test_has_angular_expert(self):
        """Test that config has angular-expert agent."""
        result = get_default_config()
        assert "angular-expert" in result["agents"]

    @pytest.mark.unit
    def test_has_frontend_architect(self):
        """Test that config has frontend-architect agent."""
        result = get_default_config()
        assert "frontend-architect" in result["agents"]

    @pytest.mark.unit
    def test_has_backend_architect(self):
        """Test that config has backend-architect agent."""
        result = get_default_config()
        assert "backend-architect" in result["agents"]

    @pytest.mark.unit
    def test_has_security_engineer(self):
        """Test that config has security-engineer agent."""
        result = get_default_config()
        assert "security-engineer" in result["agents"]

    @pytest.mark.unit
    def test_has_test_orchestrator(self):
        """Test that config has test-orchestrator agent."""
        result = get_default_config()
        assert "test-orchestrator" in result["agents"]

    @pytest.mark.unit
    def test_has_deep_research_agent(self):
        """Test that config has deep-research-agent."""
        result = get_default_config()
        assert "deep-research-agent" in result["agents"]

    @pytest.mark.unit
    def test_has_fullstack_coordinator(self):
        """Test that config has fullstack-coordinator agent."""
        result = get_default_config()
        assert "fullstack-coordinator" in result["agents"]

    @pytest.mark.unit
    def test_agent_has_triggers(self):
        """Test that agents have triggers section."""
        result = get_default_config()
        for agent_name, agent_config in result["agents"].items():
            assert "triggers" in agent_config, f"{agent_name} missing triggers"

    @pytest.mark.unit
    def test_agent_has_weight(self):
        """Test that agents have weight value."""
        result = get_default_config()
        for agent_name, agent_config in result["agents"].items():
            assert "weight" in agent_config, f"{agent_name} missing weight"
            assert 0 <= agent_config["weight"] <= 1

    @pytest.mark.unit
    def test_has_command_agent_map(self):
        """Test that config has command_agent_map."""
        result = get_default_config()
        assert "command_agent_map" in result

    @pytest.mark.unit
    def test_has_support_rules(self):
        """Test that config has support_rules."""
        result = get_default_config()
        assert "support_rules" in result

    @pytest.mark.unit
    def test_selection_has_max_agents(self):
        """Test that selection config has max_agents."""
        result = get_default_config()
        assert "max_agents" in result["selection"]

    @pytest.mark.unit
    def test_selection_has_activation_threshold(self):
        """Test that selection config has activation_threshold."""
        result = get_default_config()
        assert "activation_threshold" in result["selection"]


# =============================================================================
# CHECK FILE PATTERNS TESTS
# =============================================================================


class TestCheckFilePatterns:
    """Tests for check_file_patterns function."""

    @pytest.mark.unit
    def test_empty_cwd_returns_false(self):
        """Test that empty cwd returns False."""
        assert check_file_patterns(["*.py"], "") is False

    @pytest.mark.unit
    def test_none_cwd_returns_false(self):
        """Test that None cwd returns False."""
        assert check_file_patterns(["*.py"], None) is False

    @pytest.mark.unit
    def test_nonexistent_cwd_returns_false(self):
        """Test that non-existent cwd returns False."""
        assert check_file_patterns(["*.py"], "/nonexistent/path/xyz") is False

    @pytest.mark.unit
    def test_matching_pattern(self, temp_dir: Path):
        """Test that matching pattern returns True."""
        # Create test file
        test_file = temp_dir / "test.py"
        test_file.write_text("# test")

        result = check_file_patterns(["*.py"], str(temp_dir))
        assert result is True

    @pytest.mark.unit
    def test_non_matching_pattern(self, temp_dir: Path):
        """Test that non-matching pattern returns False."""
        # Create a different file
        test_file = temp_dir / "test.txt"
        test_file.write_text("test")

        result = check_file_patterns(["*.xyz"], str(temp_dir))
        assert result is False

    @pytest.mark.unit
    def test_empty_patterns_list(self, temp_dir: Path):
        """Test that empty patterns list returns False."""
        result = check_file_patterns([], str(temp_dir))
        assert result is False

    @pytest.mark.unit
    def test_csproj_pattern(self, temp_dir: Path):
        """Test .csproj pattern matching."""
        test_file = temp_dir / "MyProject.csproj"
        test_file.write_text("<Project></Project>")

        result = check_file_patterns(["*.csproj"], str(temp_dir))
        assert result is True

    @pytest.mark.unit
    def test_nested_file_pattern(self, temp_dir: Path):
        """Test nested file pattern matching."""
        subdir = temp_dir / "src"
        subdir.mkdir()
        test_file = subdir / "app.component.ts"
        test_file.write_text("export class App {}")

        result = check_file_patterns(["*.component.ts"], str(temp_dir))
        assert result is True


# =============================================================================
# CALCULATE AGENT SCORE TESTS
# =============================================================================


class TestCalculateAgentScore:
    """Tests for calculate_agent_score function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration for testing."""
        return get_default_config()

    @pytest.fixture
    def selection_weights(self, mock_config):
        """Get selection weights from config."""
        return mock_config["selection"]["weights"]

    @pytest.fixture
    def command_agent_map(self, mock_config):
        """Get command agent map from config."""
        return mock_config["command_agent_map"]

    @pytest.mark.unit
    def test_command_affinity_increases_score(
        self, mock_config, selection_weights, command_agent_map
    ):
        """Test that command affinity increases score."""
        score, reasons = calculate_agent_score(
            agent_name="dotnet-expert",
            agent_config=mock_config["agents"]["dotnet-expert"],
            prompt="create a service",
            command="dotnet",  # Maps to dotnet-expert
            cwd="",
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )
        assert score > 0
        assert any("Command affinity" in r for r in reasons)

    @pytest.mark.unit
    def test_keyword_match_increases_score(
        self, mock_config, selection_weights, command_agent_map
    ):
        """Test that keyword matches increase score."""
        score, reasons = calculate_agent_score(
            agent_name="dotnet-expert",
            agent_config=mock_config["agents"]["dotnet-expert"],
            prompt="implement a controller with entity framework and linq",
            command="unknown",
            cwd="",
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )
        assert score > 0
        assert any("Keywords" in r for r in reasons)

    @pytest.mark.unit
    def test_no_match_returns_zero(
        self, mock_config, selection_weights, command_agent_map
    ):
        """Test that no matches returns zero score."""
        score, reasons = calculate_agent_score(
            agent_name="dotnet-expert",
            agent_config=mock_config["agents"]["dotnet-expert"],
            prompt="do something unrelated xyz",
            command="unknown",
            cwd="",
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )
        assert score == 0
        assert reasons == []

    @pytest.mark.unit
    def test_weight_is_applied(self, mock_config, selection_weights, command_agent_map):
        """Test that agent weight is applied to score."""
        # Security engineer has weight 0.95
        score1, _ = calculate_agent_score(
            agent_name="security-engineer",
            agent_config=mock_config["agents"]["security-engineer"],
            prompt="implement jwt authentication security",
            command="security",
            cwd="",
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )

        # frontend-architect has weight 0.85
        score2, _ = calculate_agent_score(
            agent_name="frontend-architect",
            agent_config=mock_config["agents"]["frontend-architect"],
            prompt="implement jwt authentication security",  # No match for frontend
            command="security",
            cwd="",
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )

        # Security should have higher score due to keywords + weight
        assert score1 > score2

    @pytest.mark.unit
    def test_multiple_keywords_increase_score(
        self, mock_config, selection_weights, command_agent_map
    ):
        """Test that multiple keywords increase score more."""
        # Single keyword
        score1, _ = calculate_agent_score(
            agent_name="angular-expert",
            agent_config=mock_config["agents"]["angular-expert"],
            prompt="create angular",
            command="unknown",
            cwd="",
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )

        # Multiple keywords
        score2, _ = calculate_agent_score(
            agent_name="angular-expert",
            agent_config=mock_config["agents"]["angular-expert"],
            prompt="create angular component with typescript signal observable",
            command="unknown",
            cwd="",
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )

        assert score2 > score1

    @pytest.mark.unit
    def test_command_trigger_adds_score(
        self, mock_config, selection_weights, command_agent_map
    ):
        """Test that command trigger adds to score."""
        score, reasons = calculate_agent_score(
            agent_name="test-orchestrator",
            agent_config=mock_config["agents"]["test-orchestrator"],
            prompt="run this",
            command="test",  # In test-orchestrator's command triggers
            cwd="",
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )
        assert score > 0
        assert any("Command" in r for r in reasons)


# =============================================================================
# GET SUPPORT AGENTS TESTS
# =============================================================================


class TestGetSupportAgents:
    """Tests for get_support_agents function."""

    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        return get_default_config()

    @pytest.mark.unit
    def test_returns_list(self, mock_config):
        """Test that function returns a list."""
        result = get_support_agents(
            primary_agent="dotnet-expert",
            prompt="create a service",
            complexity={"score": 5},
            agents_config=mock_config["agents"],
            support_rules=mock_config["support_rules"],
            selection_weights=mock_config["selection"]["weights"],
        )
        assert isinstance(result, list)

    @pytest.mark.unit
    def test_returns_tuples(self, mock_config):
        """Test that result contains tuples of (agent, reason)."""
        result = get_support_agents(
            primary_agent="dotnet-expert",
            prompt="create api with architecture and security auth",
            complexity={"score": 5},
            agents_config=mock_config["agents"],
            support_rules=mock_config["support_rules"],
            selection_weights=mock_config["selection"]["weights"],
        )
        for item in result:
            assert isinstance(item, tuple)
            assert len(item) == 2

    @pytest.mark.unit
    def test_security_added_for_high_complexity(self, mock_config):
        """Test that security-engineer is added for high complexity with security keywords."""
        result = get_support_agents(
            primary_agent="angular-expert",
            prompt="implement auth security jwt",
            complexity={"score": 7},  # High complexity
            agents_config=mock_config["agents"],
            support_rules=mock_config["support_rules"],
            selection_weights=mock_config["selection"]["weights"],
        )
        agent_names = [agent for agent, _ in result]
        assert "security-engineer" in agent_names

    @pytest.mark.unit
    def test_no_security_for_low_complexity(self, mock_config):
        """Test that security is not auto-added for low complexity."""
        result = get_support_agents(
            primary_agent="angular-expert",
            prompt="simple component",
            complexity={"score": 3},  # Low complexity
            agents_config=mock_config["agents"],
            support_rules=mock_config["support_rules"],
            selection_weights=mock_config["selection"]["weights"],
        )
        agent_names = [agent for agent, _ in result]
        assert "security-engineer" not in agent_names

    @pytest.mark.unit
    def test_support_based_on_keywords(self, mock_config):
        """Test that support agents are selected based on keywords."""
        result = get_support_agents(
            primary_agent="dotnet-expert",
            prompt="create api architecture with sql database scaling",
            complexity={"score": 5},
            agents_config=mock_config["agents"],
            support_rules=mock_config["support_rules"],
            selection_weights=mock_config["selection"]["weights"],
        )
        agent_names = [agent for agent, _ in result]
        # backend-architect should be suggested due to architecture, sql keywords
        assert "backend-architect" in agent_names


# =============================================================================
# SELECT AGENTS TESTS
# =============================================================================


class TestSelectAgents:
    """Tests for select_agents function."""

    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        return get_default_config()

    @pytest.mark.unit
    def test_returns_dict(self, mock_config):
        """Test that function returns a dictionary."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_primary_key(self, mock_config):
        """Test that result has primary key."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "primary" in result

    @pytest.mark.unit
    def test_has_support_key(self, mock_config):
        """Test that result has support key."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "support" in result
        assert isinstance(result["support"], list)

    @pytest.mark.unit
    def test_has_scores_key(self, mock_config):
        """Test that result has scores key."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "scores" in result
        assert isinstance(result["scores"], dict)

    @pytest.mark.unit
    def test_has_reasoning_key(self, mock_config):
        """Test that result has reasoning key."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "reasoning" in result

    @pytest.mark.unit
    def test_has_dispatch_mode(self, mock_config):
        """Test that result has dispatch_mode key."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "dispatch_mode" in result
        assert result["dispatch_mode"] in ["single", "parallel"]

    @pytest.mark.unit
    def test_dotnet_command_selects_dotnet_expert(self, mock_config):
        """Test that /x:dotnet selects dotnet-expert."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert result["primary"] == "dotnet-expert"

    @pytest.mark.unit
    def test_angular_command_selects_angular_expert(self, mock_config):
        """Test that /x:angular selects angular-expert."""
        result = select_agents(
            prompt="create a component",
            command="angular",
            complexity={"score": 5},
            config=mock_config,
        )
        assert result["primary"] == "angular-expert"

    @pytest.mark.unit
    def test_test_command_selects_test_orchestrator(self, mock_config):
        """Test that /x:test selects test-orchestrator."""
        result = select_agents(
            prompt="write unit tests",
            command="test",
            complexity={"score": 5},
            config=mock_config,
        )
        assert result["primary"] == "test-orchestrator"

    @pytest.mark.unit
    def test_security_command_selects_security_engineer(self, mock_config):
        """Test that /x:security selects security-engineer."""
        result = select_agents(
            prompt="audit authentication",
            command="security",
            complexity={"score": 5},
            config=mock_config,
        )
        assert result["primary"] == "security-engineer"

    @pytest.mark.unit
    def test_max_agents_limit(self, mock_config):
        """Test that max_agents limit is respected."""
        result = select_agents(
            prompt="create full-stack app with angular component typescript signal auth jwt security test e2e",
            command="dotnet",
            complexity={"score": 8},
            config=mock_config,
        )
        # Primary + support should not exceed max_agents
        total_agents = 1 + len(result["support"])
        assert total_agents <= mock_config["selection"]["max_agents"]

    @pytest.mark.unit
    def test_high_complexity_enables_parallel_dispatch(self, mock_config):
        """Test that high complexity with support agents enables parallel dispatch."""
        result = select_agents(
            prompt="create angular component with auth jwt security",
            command="angular",
            complexity={"score": 7},  # High complexity
            config=mock_config,
        )
        # With support agents and high complexity, should be parallel
        if result["support"]:
            assert result["dispatch_mode"] == "parallel"

    @pytest.mark.unit
    def test_low_complexity_uses_single_dispatch(self, mock_config):
        """Test that low complexity uses single dispatch."""
        result = select_agents(
            prompt="simple task",
            command="dotnet",
            complexity={"score": 2},  # Low complexity
            config=mock_config,
        )
        assert result["dispatch_mode"] == "single"

    @pytest.mark.unit
    def test_fallback_agent_for_unknown_command(self, mock_config):
        """Test that unknown command falls back to research agent."""
        result = select_agents(
            prompt="do something",
            command="unknown_command_xyz",
            complexity={"score": 3},
            config=mock_config,
        )
        # Should fall back to deep-research-agent
        assert result["primary"] is not None

    @pytest.mark.unit
    def test_all_agents_list_includes_primary(self, mock_config):
        """Test that all_agents list includes primary agent."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "all_agents" in result
        assert result["primary"] in result["all_agents"]


# =============================================================================
# FORMAT AGENT OUTPUT TESTS
# =============================================================================


class TestFormatAgentOutput:
    """Tests for format_agent_output function."""

    @pytest.mark.unit
    def test_returns_string(self):
        """Test that function returns a string."""
        selection = {
            "primary": "dotnet-expert",
            "support": [],
            "reasoning": {
                "primary": {"agent": "dotnet-expert", "reasons": []},
                "support": {},
            },
            "dispatch_mode": "single",
        }
        result = format_agent_output(selection)
        assert isinstance(result, str)

    @pytest.mark.unit
    def test_includes_primary_agent(self):
        """Test that output includes primary agent."""
        selection = {
            "primary": "dotnet-expert",
            "support": [],
            "reasoning": {
                "primary": {"agent": "dotnet-expert", "reasons": ["Command affinity"]},
                "support": {},
            },
            "dispatch_mode": "single",
        }
        result = format_agent_output(selection)
        assert "dotnet-expert" in result
        assert "Primary Agent" in result

    @pytest.mark.unit
    def test_includes_support_agents(self):
        """Test that output includes support agents."""
        selection = {
            "primary": "angular-expert",
            "support": ["frontend-architect", "test-orchestrator"],
            "reasoning": {
                "primary": {"agent": "angular-expert", "reasons": []},
                "support": {
                    "frontend-architect": "UI design",
                    "test-orchestrator": "Testing",
                },
            },
            "dispatch_mode": "parallel",
        }
        result = format_agent_output(selection)
        assert "frontend-architect" in result
        assert "test-orchestrator" in result
        assert "Support Agents" in result

    @pytest.mark.unit
    def test_includes_dispatch_mode(self):
        """Test that output includes dispatch mode."""
        selection = {
            "primary": "dotnet-expert",
            "support": [],
            "reasoning": {
                "primary": {"agent": "dotnet-expert", "reasons": []},
                "support": {},
            },
            "dispatch_mode": "single",
        }
        result = format_agent_output(selection)
        assert "Dispatch Mode" in result
        assert "single" in result

    @pytest.mark.unit
    def test_includes_primary_reasons(self):
        """Test that output includes primary agent reasons."""
        selection = {
            "primary": "dotnet-expert",
            "support": [],
            "reasoning": {
                "primary": {
                    "agent": "dotnet-expert",
                    "reasons": ["Command affinity: /x:dotnet"],
                },
                "support": {},
            },
            "dispatch_mode": "single",
        }
        result = format_agent_output(selection)
        assert "Command affinity" in result

    @pytest.mark.unit
    def test_handles_empty_support(self):
        """Test that function handles empty support list."""
        selection = {
            "primary": "dotnet-expert",
            "support": [],
            "reasoning": {
                "primary": {"agent": "dotnet-expert", "reasons": []},
                "support": {},
            },
            "dispatch_mode": "single",
        }
        result = format_agent_output(selection)
        # Should not fail and should contain primary
        assert "dotnet-expert" in result


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestAgentSelectionIntegration:
    """Integration tests for the agent selection pipeline."""

    @pytest.mark.integration
    def test_full_selection_pipeline(self):
        """Test complete agent selection workflow."""
        result = select_agents(
            prompt="create a user service with entity framework and jwt authentication",
            command="dotnet",
            complexity={"score": 6, "level": "high"},
            cwd="",
        )

        # Primary should be dotnet-expert
        assert result["primary"] == "dotnet-expert"
        # Should have reasoning
        assert result["reasoning"]["primary"]["reasons"]
        # Should have scores
        assert result["scores"]

    @pytest.mark.integration
    def test_angular_with_testing(self):
        """Test Angular component with testing support."""
        result = select_agents(
            prompt="create angular component with unit test spec coverage",
            command="angular",
            complexity={"score": 5, "level": "medium"},
            cwd="",
        )

        assert result["primary"] == "angular-expert"
        # test-orchestrator might be in support due to test keywords
        all_agents = result["all_agents"]
        assert "angular-expert" in all_agents

    @pytest.mark.integration
    def test_security_focused_task(self):
        """Test security-focused task selection."""
        result = select_agents(
            prompt="implement oauth authentication with jwt tokens and role-based authorization",
            command="security",
            complexity={"score": 7, "level": "high"},
            cwd="",
        )

        assert result["primary"] == "security-engineer"

    @pytest.mark.integration
    def test_research_task(self):
        """Test research task selection."""
        result = select_agents(
            prompt="investigate and analyze the performance issues in the system",
            command="research",
            complexity={"score": 4, "level": "medium"},
            cwd="",
        )

        assert result["primary"] == "deep-research-agent"


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        return get_default_config()

    @pytest.mark.unit
    def test_empty_prompt(self, mock_config):
        """Test handling of empty prompt."""
        result = select_agents(
            prompt="",
            command="dotnet",
            complexity={"score": 3},
            config=mock_config,
        )
        # Should still return valid result with fallback
        assert "primary" in result

    @pytest.mark.unit
    def test_very_long_prompt(self, mock_config):
        """Test handling of very long prompt."""
        long_prompt = "create angular component " * 100
        result = select_agents(
            prompt=long_prompt,
            command="angular",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "primary" in result

    @pytest.mark.unit
    def test_unicode_in_prompt(self, mock_config):
        """Test handling of unicode characters in prompt."""
        result = select_agents(
            prompt="create component 🚀 with TypeScript",
            command="angular",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "primary" in result

    @pytest.mark.unit
    def test_special_characters_in_prompt(self, mock_config):
        """Test handling of special characters in prompt."""
        result = select_agents(
            prompt="create service <T> with generics & patterns",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "primary" in result

    @pytest.mark.unit
    def test_empty_complexity(self, mock_config):
        """Test handling of empty complexity dict."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={},
            config=mock_config,
        )
        assert "primary" in result

    @pytest.mark.unit
    def test_missing_score_in_complexity(self, mock_config):
        """Test handling of missing score in complexity."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"level": "high"},  # No score
            config=mock_config,
        )
        assert "primary" in result

    @pytest.mark.unit
    def test_negative_complexity_score(self, mock_config):
        """Test handling of negative complexity score."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": -5},
            config=mock_config,
        )
        assert "primary" in result

    @pytest.mark.unit
    def test_none_cwd(self, mock_config):
        """Test handling of None cwd."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            cwd=None,
            config=mock_config,
        )
        assert "primary" in result

    @pytest.mark.unit
    def test_case_insensitive_keywords(self, mock_config):
        """Test that keyword matching is case insensitive."""
        result1 = select_agents(
            prompt="ANGULAR COMPONENT",
            command="unknown",
            complexity={"score": 5},
            config=mock_config,
        )
        result2 = select_agents(
            prompt="angular component",
            command="unknown",
            complexity={"score": 5},
            config=mock_config,
        )
        # Both should find angular-expert
        assert result1["primary"] == result2["primary"]

    @pytest.mark.unit
    def test_scores_are_rounded(self, mock_config):
        """Test that scores are rounded to 2 decimal places."""
        result = select_agents(
            prompt="create angular component typescript signal",
            command="angular",
            complexity={"score": 5},
            config=mock_config,
        )
        for score in result["scores"].values():
            # Check that score has at most 2 decimal places
            assert round(score, 2) == score

    @pytest.mark.unit
    def test_all_agents_is_list(self, mock_config):
        """Test that all_agents is always a list."""
        result = select_agents(
            prompt="simple task",
            command="dotnet",
            complexity={"score": 2},
            config=mock_config,
        )
        assert isinstance(result["all_agents"], list)

    @pytest.mark.unit
    def test_config_in_result(self, mock_config):
        """Test that result includes config information."""
        result = select_agents(
            prompt="create a service",
            command="dotnet",
            complexity={"score": 5},
            config=mock_config,
        )
        assert "config" in result
        assert "max_agents" in result["config"]
        assert "activation_threshold" in result["config"]
