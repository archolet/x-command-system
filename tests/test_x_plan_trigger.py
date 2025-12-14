"""
/x: Enterprise Command System - Plan Trigger Module Tests.

Tests for plan mode output generation and approval checking.
"""

import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_plan_trigger import (
    format_agent_details,
    format_analysis_summary,
    format_mcp_details,
    format_request_section,
    format_skills_section,
    generate_approval_check,
    generate_claude_instructions,
    generate_plan_header,
    generate_plan_output,
)


# =============================================================================
# GENERATE PLAN HEADER TESTS
# =============================================================================


class TestGeneratePlanHeader:
    """Tests for generate_plan_header function."""

    @pytest.mark.unit
    def test_includes_command(self):
        """Test that header includes the command."""
        result = generate_plan_header("dotnet", {"score": 5, "level": "medium"})
        assert "/x:dotnet" in result

    @pytest.mark.unit
    def test_includes_complexity_score(self):
        """Test that header includes complexity score."""
        result = generate_plan_header("angular", {"score": 7.5, "level": "high"})
        assert "7.5/10" in result

    @pytest.mark.unit
    def test_includes_complexity_level(self):
        """Test that header includes complexity level."""
        result = generate_plan_header("test", {"score": 3, "level": "low"})
        assert "low" in result

    @pytest.mark.unit
    def test_low_complexity_emoji(self):
        """Test green emoji for low complexity."""
        result = generate_plan_header("cmd", {"score": 2, "level": "low"})
        assert "🟢" in result

    @pytest.mark.unit
    def test_medium_complexity_emoji(self):
        """Test yellow emoji for medium complexity."""
        result = generate_plan_header("cmd", {"score": 5, "level": "medium"})
        assert "🟡" in result

    @pytest.mark.unit
    def test_high_complexity_emoji(self):
        """Test orange emoji for high complexity."""
        result = generate_plan_header("cmd", {"score": 7, "level": "high"})
        assert "🟠" in result

    @pytest.mark.unit
    def test_critical_complexity_emoji(self):
        """Test red emoji for critical complexity."""
        result = generate_plan_header("cmd", {"score": 9, "level": "critical"})
        assert "🔴" in result

    @pytest.mark.unit
    def test_unknown_level_default_emoji(self):
        """Test default emoji for unknown complexity level."""
        result = generate_plan_header("cmd", {"score": 5, "level": "unknown"})
        assert "🟡" in result  # Default to yellow

    @pytest.mark.unit
    def test_includes_timestamp(self):
        """Test that header includes timestamp."""
        result = generate_plan_header("cmd", {"score": 5, "level": "medium"})
        # Should contain date-like pattern
        assert "⏰" in result

    @pytest.mark.unit
    def test_has_box_borders(self):
        """Test that header has decorative box borders."""
        result = generate_plan_header("cmd", {"score": 5, "level": "medium"})
        assert "╔" in result
        assert "╚" in result

    @pytest.mark.unit
    def test_missing_score_defaults_to_zero(self):
        """Test handling of missing score."""
        result = generate_plan_header("cmd", {"level": "medium"})
        assert "0/10" in result

    @pytest.mark.unit
    def test_missing_level_defaults_to_medium(self):
        """Test handling of missing level."""
        result = generate_plan_header("cmd", {"score": 5})
        assert "medium" in result


# =============================================================================
# FORMAT ANALYSIS SUMMARY TESTS
# =============================================================================


class TestFormatAnalysisSummary:
    """Tests for format_analysis_summary function."""

    @pytest.mark.unit
    def test_includes_complexity_score(self):
        """Test that summary includes complexity score."""
        result = format_analysis_summary(
            {"score": 6.5, "level": "high"}, {"selected": []}
        )
        assert "6.5/10" in result

    @pytest.mark.unit
    def test_includes_complexity_level(self):
        """Test that summary includes complexity level."""
        result = format_analysis_summary({"score": 3, "level": "low"}, {"selected": []})
        assert "low" in result

    @pytest.mark.unit
    def test_includes_selected_mcps(self):
        """Test that summary includes selected MCPs."""
        result = format_analysis_summary(
            {"score": 5, "level": "medium"}, {"selected": ["sequential", "context7"]}
        )
        assert "sequential" in result
        assert "context7" in result

    @pytest.mark.unit
    def test_no_mcps_shows_none(self):
        """Test that empty MCP list shows 'none'."""
        result = format_analysis_summary(
            {"score": 5, "level": "medium"}, {"selected": []}
        )
        assert "none" in result

    @pytest.mark.unit
    def test_includes_token_budget(self):
        """Test that summary includes token budget."""
        result = format_analysis_summary(
            {"score": 5, "level": "medium", "token_budget": 16000}, {"selected": []}
        )
        assert "16,000" in result

    @pytest.mark.unit
    def test_includes_factors(self):
        """Test that summary includes factor values."""
        result = format_analysis_summary(
            {
                "score": 5,
                "level": "medium",
                "factors": {"scope": 3, "domain": 4, "patterns": 2},
            },
            {"selected": []},
        )
        assert "scope=3" in result
        assert "domain=4" in result
        assert "patterns=2" in result

    @pytest.mark.unit
    def test_missing_factors_default_to_zero(self):
        """Test handling of missing factors."""
        result = format_analysis_summary(
            {"score": 5, "level": "medium"}, {"selected": []}
        )
        assert "scope=0" in result

    @pytest.mark.unit
    def test_has_box_borders(self):
        """Test that summary has decorative borders."""
        result = format_analysis_summary(
            {"score": 5, "level": "medium"}, {"selected": []}
        )
        assert "┌" in result
        assert "└" in result


# =============================================================================
# FORMAT MCP DETAILS TESTS
# =============================================================================


class TestFormatMcpDetails:
    """Tests for format_mcp_details function."""

    @pytest.mark.unit
    def test_returns_empty_for_no_mcps(self):
        """Test that empty string is returned when no MCPs selected."""
        result = format_mcp_details({"selected": []})
        assert result == ""

    @pytest.mark.unit
    def test_includes_header(self):
        """Test that output includes section header."""
        result = format_mcp_details(
            {"selected": ["sequential"], "scores": {"sequential": 0.9}, "reasoning": {}}
        )
        assert "Selected MCPs" in result
        assert "📡" in result

    @pytest.mark.unit
    def test_includes_mcp_names(self):
        """Test that output includes MCP names."""
        result = format_mcp_details(
            {"selected": ["sequential", "context7"], "scores": {}, "reasoning": {}}
        )
        assert "sequential" in result
        assert "context7" in result

    @pytest.mark.unit
    def test_includes_scores(self):
        """Test that output includes MCP scores."""
        result = format_mcp_details(
            {
                "selected": ["sequential"],
                "scores": {"sequential": 0.85},
                "reasoning": {},
            }
        )
        assert "0.85" in result

    @pytest.mark.unit
    def test_includes_reasoning(self):
        """Test that output includes reasoning."""
        result = format_mcp_details(
            {
                "selected": ["context7"],
                "scores": {},
                "reasoning": {"context7": "Keywords: angular, docs"},
            }
        )
        assert "Keywords: angular, docs" in result

    @pytest.mark.unit
    def test_default_reasoning(self):
        """Test default reasoning when not provided."""
        result = format_mcp_details(
            {"selected": ["magic"], "scores": {}, "reasoning": {}}
        )
        assert "Auto-selected" in result

    @pytest.mark.unit
    def test_multiple_mcps_formatted(self):
        """Test formatting of multiple MCPs."""
        result = format_mcp_details(
            {
                "selected": ["sequential", "context7", "magic"],
                "scores": {"sequential": 0.9, "context7": 0.8, "magic": 0.7},
                "reasoning": {
                    "sequential": "Complex analysis",
                    "context7": "Documentation lookup",
                },
            }
        )
        assert "sequential" in result
        assert "context7" in result
        assert "magic" in result
        assert "Complex analysis" in result


# =============================================================================
# FORMAT AGENT DETAILS TESTS
# =============================================================================


class TestFormatAgentDetails:
    """Tests for format_agent_details function."""

    @pytest.mark.unit
    def test_returns_empty_for_no_primary(self):
        """Test that empty string is returned when no primary agent."""
        result = format_agent_details({})
        assert result == ""

    @pytest.mark.unit
    def test_returns_empty_for_none_primary(self):
        """Test that empty string is returned when primary is None."""
        result = format_agent_details({"primary": None})
        assert result == ""

    @pytest.mark.unit
    def test_includes_header(self):
        """Test that output includes section header."""
        result = format_agent_details({"primary": "dotnet-expert"})
        assert "Agent Assignment" in result
        assert "🤖" in result

    @pytest.mark.unit
    def test_includes_primary_agent(self):
        """Test that output includes primary agent."""
        result = format_agent_details(
            {
                "primary": "angular-expert",
                "reasoning": {"angular-expert": "Angular keywords detected"},
            }
        )
        assert "Primary: angular-expert" in result
        assert "★" in result

    @pytest.mark.unit
    def test_includes_primary_reasoning(self):
        """Test that output includes primary agent reasoning."""
        result = format_agent_details(
            {
                "primary": "dotnet-expert",
                "reasoning": {"dotnet-expert": "C# files detected"},
            }
        )
        assert "C# files detected" in result

    @pytest.mark.unit
    def test_includes_support_agents(self):
        """Test that output includes support agents."""
        result = format_agent_details(
            {
                "primary": "angular-expert",
                "support": ["frontend-architect", "test-orchestrator"],
                "reasoning": {},
            }
        )
        assert "Support" in result
        assert "frontend-architect" in result
        assert "test-orchestrator" in result

    @pytest.mark.unit
    def test_support_agent_reasoning(self):
        """Test that support agents have reasoning."""
        result = format_agent_details(
            {
                "primary": "dotnet-expert",
                "support": ["security-engineer"],
                "reasoning": {"security-engineer": "Auth patterns detected"},
            }
        )
        assert "Auth patterns detected" in result

    @pytest.mark.unit
    def test_parallel_dispatch_mode(self):
        """Test parallel dispatch mode display."""
        result = format_agent_details(
            {"primary": "angular-expert", "dispatch_mode": "parallel"}
        )
        assert "parallel" in result
        assert "⚡" in result

    @pytest.mark.unit
    def test_single_dispatch_mode(self):
        """Test single/sequential dispatch mode display."""
        result = format_agent_details(
            {"primary": "angular-expert", "dispatch_mode": "single"}
        )
        assert "single" in result
        assert "→" in result

    @pytest.mark.unit
    def test_default_dispatch_mode(self):
        """Test default dispatch mode when not specified."""
        result = format_agent_details({"primary": "angular-expert"})
        assert "single" in result  # Default


# =============================================================================
# FORMAT SKILLS SECTION TESTS
# =============================================================================


class TestFormatSkillsSection:
    """Tests for format_skills_section function."""

    @pytest.mark.unit
    def test_returns_empty_for_zero_count(self):
        """Test that empty string is returned when count is 0."""
        result = format_skills_section({"count": 0})
        assert result == ""

    @pytest.mark.unit
    def test_returns_empty_for_empty_skills(self):
        """Test handling of empty skills list."""
        result = format_skills_section({"count": 0, "skills": []})
        assert result == ""

    @pytest.mark.unit
    def test_includes_header(self):
        """Test that output includes section header."""
        result = format_skills_section(
            {"count": 1, "skills": [{"name": "test-skill", "description": "Test"}]}
        )
        assert "Available Skills" in result
        assert "🎯" in result

    @pytest.mark.unit
    def test_includes_skill_names(self):
        """Test that output includes skill names."""
        result = format_skills_section(
            {
                "count": 2,
                "skills": [
                    {"name": "code-review", "description": "Code review"},
                    {"name": "test-gen", "description": "Test generation"},
                ],
            }
        )
        assert "code-review" in result
        assert "test-gen" in result

    @pytest.mark.unit
    def test_includes_skill_descriptions(self):
        """Test that output includes skill descriptions."""
        result = format_skills_section(
            {
                "count": 1,
                "skills": [
                    {"name": "code-review", "description": "Performs code review"}
                ],
            }
        )
        assert "Performs code review" in result

    @pytest.mark.unit
    def test_truncates_long_description(self):
        """Test that long descriptions are truncated."""
        long_desc = "A" * 100
        result = format_skills_section(
            {"count": 1, "skills": [{"name": "skill", "description": long_desc}]}
        )
        # Should be truncated to 60 chars
        assert "A" * 60 in result
        assert "A" * 61 not in result

    @pytest.mark.unit
    def test_uses_first_line_of_multiline_desc(self):
        """Test that only first line of multiline description is used."""
        result = format_skills_section(
            {
                "count": 1,
                "skills": [
                    {
                        "name": "skill",
                        "description": "First line\nSecond line\nThird line",
                    }
                ],
            }
        )
        assert "First line" in result
        assert "Second line" not in result

    @pytest.mark.unit
    def test_includes_allowed_tools(self):
        """Test that output includes allowed tools."""
        result = format_skills_section(
            {
                "count": 1,
                "skills": [
                    {
                        "name": "skill",
                        "description": "Test",
                        "allowed_tools": ["Read", "Grep", "Glob"],
                    }
                ],
            }
        )
        assert "Tools:" in result
        assert "Read" in result
        assert "Grep" in result

    @pytest.mark.unit
    def test_truncates_tools_list(self):
        """Test that more than 3 tools shows ellipsis."""
        result = format_skills_section(
            {
                "count": 1,
                "skills": [
                    {
                        "name": "skill",
                        "description": "Test",
                        "allowed_tools": ["Read", "Grep", "Glob", "Edit", "Write"],
                    }
                ],
            }
        )
        assert "..." in result

    @pytest.mark.unit
    def test_max_five_skills_shown(self):
        """Test that maximum 5 skills are shown."""
        skills = [
            {"name": f"skill-{i}", "description": f"Skill {i}"} for i in range(10)
        ]
        result = format_skills_section({"count": 10, "skills": skills})
        assert "skill-0" in result
        assert "skill-4" in result
        assert "skill-5" not in result

    @pytest.mark.unit
    def test_shows_more_skills_count(self):
        """Test that 'and X more' is shown for extra skills."""
        skills = [{"name": f"skill-{i}", "description": f"Skill {i}"} for i in range(8)]
        result = format_skills_section({"count": 8, "skills": skills})
        assert "and 3 more" in result


# =============================================================================
# FORMAT REQUEST SECTION TESTS
# =============================================================================


class TestFormatRequestSection:
    """Tests for format_request_section function."""

    @pytest.mark.unit
    def test_shows_translation_when_translated(self):
        """Test that both original and English are shown when translated."""
        result = format_request_section(
            "profil kartı oluştur", "create profile card", was_translated=True
        )
        assert "Original:" in result
        assert "English:" in result
        assert "profil kartı oluştur" in result
        assert "create profile card" in result

    @pytest.mark.unit
    def test_shows_single_when_not_translated(self):
        """Test that only request is shown when not translated."""
        result = format_request_section(
            "create profile card", "create profile card", was_translated=False
        )
        # Checks for "Request" with possible markdown formatting
        assert "Request" in result
        assert "Original:" not in result
        assert "create profile card" in result

    @pytest.mark.unit
    def test_includes_request_emoji(self):
        """Test that output includes request emoji."""
        result = format_request_section("test", "test", was_translated=False)
        assert "📝" in result

    @pytest.mark.unit
    def test_same_text_not_duplicated(self):
        """Test that identical text is not duplicated even if translated flag."""
        result = format_request_section(
            "create service", "create service", was_translated=True
        )
        # Should show single form since texts are same
        assert result.count("create service") == 1


# =============================================================================
# GENERATE CLAUDE INSTRUCTIONS TESTS
# =============================================================================


class TestGenerateClaeudeInstructions:
    """Tests for generate_claude_instructions function."""

    @pytest.mark.unit
    def test_includes_analysis_instruction(self):
        """Test that output includes analysis instruction."""
        result = generate_claude_instructions("dotnet", {"level": "medium"})
        assert "plan" in result.lower()

    @pytest.mark.unit
    def test_low_complexity_instruction(self):
        """Test instruction for low complexity."""
        result = generate_claude_instructions("cmd", {"level": "low"})
        assert "brief" in result.lower()

    @pytest.mark.unit
    def test_medium_complexity_instruction(self):
        """Test instruction for medium complexity."""
        result = generate_claude_instructions("cmd", {"level": "medium"})
        assert "detailed" in result.lower()

    @pytest.mark.unit
    def test_high_complexity_instruction(self):
        """Test instruction for high complexity."""
        result = generate_claude_instructions("cmd", {"level": "high"})
        assert "deep" in result.lower() or "validation" in result.lower()

    @pytest.mark.unit
    def test_critical_complexity_instruction(self):
        """Test instruction for critical complexity."""
        result = generate_claude_instructions("cmd", {"level": "critical"})
        assert "maximum" in result.lower() or "edge case" in result.lower()

    @pytest.mark.unit
    def test_includes_approval_commands(self):
        """Test that approval commands are listed."""
        result = generate_claude_instructions("cmd", {"level": "medium"})
        assert "execute" in result
        assert "go" in result
        assert "proceed" in result

    @pytest.mark.unit
    def test_includes_cancel_commands(self):
        """Test that cancel commands are listed."""
        result = generate_claude_instructions("cmd", {"level": "medium"})
        assert "cancel" in result
        assert "abort" in result

    @pytest.mark.unit
    def test_includes_modify_command(self):
        """Test that modify command is listed."""
        result = generate_claude_instructions("cmd", {"level": "medium"})
        assert "modify" in result.lower()

    @pytest.mark.unit
    def test_parallel_dispatch_instructions(self):
        """Test parallel dispatch instructions with agents."""
        result = generate_claude_instructions(
            "angular",
            {"level": "medium"},
            {
                "primary": "angular-expert",
                "support": ["frontend-architect"],
                "dispatch_mode": "parallel",
            },
        )
        assert "parallel" in result.lower()
        assert "angular-expert" in result

    @pytest.mark.unit
    def test_single_dispatch_instructions(self):
        """Test single dispatch instructions."""
        result = generate_claude_instructions(
            "dotnet",
            {"level": "medium"},
            {"primary": "dotnet-expert", "dispatch_mode": "single"},
        )
        assert "dotnet-expert" in result

    @pytest.mark.unit
    def test_no_dispatch_without_agents(self):
        """Test no dispatch section without agents."""
        result = generate_claude_instructions("cmd", {"level": "medium"}, None)
        # Should not have agent-specific dispatch commands
        assert "go primary" not in result


# =============================================================================
# GENERATE PLAN OUTPUT TESTS
# =============================================================================


class TestGeneratePlanOutput:
    """Tests for generate_plan_output function."""

    @pytest.fixture
    def basic_inputs(self):
        """Basic input fixture."""
        return {
            "engineered": {
                "full": "Test engineered prompt",
                "guidelines": "## Test Guidelines",
                "request": "test request",
            },
            "complexity": {
                "score": 5,
                "level": "medium",
                "token_budget": 8000,
                "factors": {"scope": 2, "domain": 2, "patterns": 1},
            },
            "mcps": {
                "selected": ["sequential"],
                "scores": {"sequential": 0.9},
                "reasoning": {"sequential": "Complex task"},
            },
        }

    @pytest.mark.unit
    def test_returns_string(self, basic_inputs):
        """Test that function returns a string."""
        result = generate_plan_output(**basic_inputs)
        assert isinstance(result, str)

    @pytest.mark.unit
    def test_includes_system_reminder_tags(self, basic_inputs):
        """Test that output includes system-reminder tags."""
        result = generate_plan_output(**basic_inputs)
        assert "<system-reminder>" in result
        assert "</system-reminder>" in result

    @pytest.mark.unit
    def test_includes_header(self, basic_inputs):
        """Test that output includes plan header."""
        result = generate_plan_output(**basic_inputs, command="dotnet")
        assert "/x:dotnet" in result

    @pytest.mark.unit
    def test_includes_analysis_summary(self, basic_inputs):
        """Test that output includes analysis summary."""
        result = generate_plan_output(**basic_inputs)
        assert "5/10" in result
        assert "medium" in result

    @pytest.mark.unit
    def test_includes_mcp_details(self, basic_inputs):
        """Test that output includes MCP details."""
        result = generate_plan_output(**basic_inputs)
        assert "sequential" in result

    @pytest.mark.unit
    def test_includes_agent_details(self, basic_inputs):
        """Test that output includes agent details when provided."""
        result = generate_plan_output(
            **basic_inputs,
            agents={
                "primary": "dotnet-expert",
                "support": ["security-engineer"],
                "dispatch_mode": "parallel",
            },
        )
        assert "dotnet-expert" in result

    @pytest.mark.unit
    def test_includes_skills_section(self, basic_inputs):
        """Test that output includes skills when provided."""
        result = generate_plan_output(
            **basic_inputs,
            skills={
                "count": 1,
                "skills": [{"name": "test-skill", "description": "Test"}],
            },
        )
        assert "test-skill" in result

    @pytest.mark.unit
    def test_includes_request_section(self, basic_inputs):
        """Test that output includes request section."""
        result = generate_plan_output(
            **basic_inputs, original="test request", english="test request"
        )
        assert "Request" in result
        assert "test request" in result

    @pytest.mark.unit
    def test_includes_guidelines(self, basic_inputs):
        """Test that output includes guidelines."""
        result = generate_plan_output(**basic_inputs)
        assert "Test Guidelines" in result

    @pytest.mark.unit
    def test_includes_engineered_prompt(self, basic_inputs):
        """Test that output includes engineered prompt."""
        result = generate_plan_output(**basic_inputs)
        assert "Test engineered prompt" in result
        assert "Engineered Prompt Context" in result

    @pytest.mark.unit
    def test_includes_instructions(self, basic_inputs):
        """Test that output includes Claude instructions."""
        result = generate_plan_output(**basic_inputs)
        assert "Claude Instructions" in result
        assert "Plan Mode Active" in result

    @pytest.mark.unit
    def test_translation_shown(self, basic_inputs):
        """Test that translation is shown when was_translated is True."""
        result = generate_plan_output(
            **basic_inputs,
            original="kullanici servisi olustur",
            english="create user service",
            was_translated=True,
        )
        assert "Original:" in result
        assert "English:" in result

    @pytest.mark.unit
    def test_handles_missing_optional_args(self, basic_inputs):
        """Test that function handles missing optional arguments."""
        result = generate_plan_output(**basic_inputs)
        # Should not raise error
        assert "<system-reminder>" in result


# =============================================================================
# GENERATE APPROVAL CHECK TESTS
# =============================================================================


class TestGenerateApprovalCheck:
    """Tests for generate_approval_check function."""

    @pytest.mark.unit
    def test_execute_keyword(self):
        """Test 'execute' keyword is recognized."""
        result = generate_approval_check("execute")
        assert result["action"] == "execute"
        assert result["approved"] is True

    @pytest.mark.unit
    def test_go_keyword(self):
        """Test 'go' keyword is recognized."""
        result = generate_approval_check("go")
        assert result["action"] == "execute"
        assert result["approved"] is True

    @pytest.mark.unit
    def test_proceed_keyword(self):
        """Test 'proceed' keyword is recognized."""
        result = generate_approval_check("proceed")
        assert result["action"] == "execute"
        assert result["approved"] is True

    @pytest.mark.unit
    def test_yes_keyword(self):
        """Test 'yes' keyword is recognized."""
        result = generate_approval_check("yes")
        assert result["action"] == "execute"
        assert result["approved"] is True

    @pytest.mark.unit
    def test_turkish_approval_evet(self):
        """Test Turkish 'evet' keyword is recognized."""
        result = generate_approval_check("evet")
        assert result["action"] == "execute"
        assert result["approved"] is True

    @pytest.mark.unit
    def test_turkish_approval_tamam(self):
        """Test Turkish 'tamam' keyword is recognized."""
        result = generate_approval_check("tamam")
        assert result["action"] == "execute"
        assert result["approved"] is True

    @pytest.mark.unit
    def test_turkish_approval_basla(self):
        """Test Turkish 'basla' keyword is recognized."""
        result = generate_approval_check("başla")
        assert result["action"] == "execute"
        assert result["approved"] is True

    @pytest.mark.unit
    def test_cancel_keyword(self):
        """Test 'cancel' keyword is recognized."""
        result = generate_approval_check("cancel")
        assert result["action"] == "cancel"
        assert result["approved"] is False

    @pytest.mark.unit
    def test_abort_keyword(self):
        """Test 'abort' keyword is recognized."""
        result = generate_approval_check("abort")
        assert result["action"] == "cancel"
        assert result["approved"] is False

    @pytest.mark.unit
    def test_stop_keyword(self):
        """Test 'stop' keyword is recognized."""
        result = generate_approval_check("stop")
        assert result["action"] == "cancel"
        assert result["approved"] is False

    @pytest.mark.unit
    def test_no_keyword(self):
        """Test 'no' keyword is recognized."""
        result = generate_approval_check("no")
        assert result["action"] == "cancel"
        assert result["approved"] is False

    @pytest.mark.unit
    def test_turkish_cancel_iptal(self):
        """Test Turkish 'iptal' keyword is recognized."""
        result = generate_approval_check("iptal")
        assert result["action"] == "cancel"
        assert result["approved"] is False

    @pytest.mark.unit
    def test_turkish_cancel_hayir(self):
        """Test Turkish 'hayir' keyword is recognized."""
        result = generate_approval_check("hayır")
        assert result["action"] == "cancel"
        assert result["approved"] is False

    @pytest.mark.unit
    def test_modify_keyword(self):
        """Test 'modify' keyword is recognized."""
        result = generate_approval_check("modify add validation")
        assert result["action"] == "modify"
        assert result["approved"] is False
        assert "modification" in result
        assert "add validation" in result["modification"]

    @pytest.mark.unit
    def test_change_keyword(self):
        """Test 'change' keyword is recognized."""
        result = generate_approval_check("change the tests")
        assert result["action"] == "modify"
        assert "modification" in result

    @pytest.mark.unit
    def test_turkish_modify_degistir(self):
        """Test Turkish 'degistir' keyword is recognized."""
        result = generate_approval_check("değiştir plan")
        assert result["action"] == "modify"

    @pytest.mark.unit
    def test_unclear_input_is_clarify(self):
        """Test unclear input results in clarify action."""
        result = generate_approval_check("what about error handling?")
        assert result["action"] == "clarify"
        assert result["approved"] is False
        assert result["input"] == "what about error handling?"

    @pytest.mark.unit
    def test_case_insensitive(self):
        """Test that matching is case insensitive."""
        result = generate_approval_check("EXECUTE")
        assert result["action"] == "execute"

    @pytest.mark.unit
    def test_whitespace_handling(self):
        """Test that whitespace is handled."""
        result = generate_approval_check("  go  ")
        assert result["action"] == "execute"

    @pytest.mark.unit
    def test_keyword_with_extra_text(self):
        """Test keyword at start with extra text."""
        result = generate_approval_check("go ahead with the plan")
        assert result["action"] == "execute"

    @pytest.mark.unit
    def test_empty_string(self):
        """Test empty string handling."""
        result = generate_approval_check("")
        assert result["action"] == "clarify"

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function always returns a dict."""
        result = generate_approval_check("random text")
        assert isinstance(result, dict)
        assert "action" in result
        assert "approved" in result


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestPlanTriggerIntegration:
    """Integration tests for plan trigger module."""

    @pytest.mark.integration
    def test_full_plan_generation_workflow(self):
        """Test complete plan generation workflow."""
        engineered = {
            "full": "Create a user authentication service with JWT",
            "guidelines": "## .NET Guidelines\n- Use ASP.NET Core Identity",
            "request": "create user auth service",
        }
        complexity = {
            "score": 7.5,
            "level": "high",
            "token_budget": 16000,
            "factors": {"scope": 4, "domain": 5, "patterns": 3},
        }
        mcps = {
            "selected": ["sequential", "context7"],
            "scores": {"sequential": 0.95, "context7": 0.85},
            "reasoning": {
                "sequential": "Complex multi-step analysis",
                "context7": "ASP.NET Core documentation needed",
            },
        }
        agents = {
            "primary": "dotnet-expert",
            "support": ["security-engineer"],
            "dispatch_mode": "parallel",
            "reasoning": {
                "dotnet-expert": "C# and ASP.NET Core expertise",
                "security-engineer": "Authentication security review",
            },
        }
        skills = {
            "count": 2,
            "skills": [
                {
                    "name": "code-review",
                    "description": "Code review",
                    "allowed_tools": ["Read"],
                },
                {
                    "name": "test-gen",
                    "description": "Test gen",
                    "allowed_tools": ["Read", "Write"],
                },
            ],
        }

        result = generate_plan_output(
            engineered=engineered,
            complexity=complexity,
            mcps=mcps,
            agents=agents,
            skills=skills,
            command="dotnet",
            original="kullanici auth servisi olustur",
            english="create user auth service",
            was_translated=True,
        )

        # Verify all sections present
        assert "<system-reminder>" in result
        assert "/x:dotnet" in result
        assert "7.5/10" in result
        assert "high" in result
        assert "sequential" in result
        assert "context7" in result
        assert "dotnet-expert" in result
        assert "security-engineer" in result
        assert "code-review" in result
        assert "Original:" in result
        assert "English:" in result
        assert "Claude Instructions" in result
        assert "</system-reminder>" in result

    @pytest.mark.integration
    def test_approval_workflow_simulation(self):
        """Test approval check workflow simulation."""
        # User approves
        assert generate_approval_check("go")["approved"] is True

        # User cancels
        assert generate_approval_check("cancel")["approved"] is False

        # User requests modification
        modify_result = generate_approval_check("modify add error handling")
        assert modify_result["action"] == "modify"
        assert "error handling" in modify_result["modification"]

        # User asks question
        clarify_result = generate_approval_check("how does this affect the database?")
        assert clarify_result["action"] == "clarify"


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_empty_engineered_prompt(self):
        """Test handling of empty engineered prompt."""
        result = generate_plan_output(
            engineered={},
            complexity={"score": 5, "level": "medium"},
            mcps={"selected": []},
        )
        assert "<system-reminder>" in result

    @pytest.mark.unit
    def test_very_long_description(self):
        """Test handling of very long description in skills."""
        long_desc = "A" * 500
        result = format_skills_section(
            {"count": 1, "skills": [{"name": "test", "description": long_desc}]}
        )
        # Should be truncated
        assert len(result) < len(long_desc)

    @pytest.mark.unit
    def test_special_characters_in_request(self):
        """Test handling of special characters in request."""
        result = format_request_section(
            "<script>alert('xss')</script>",
            "<script>alert('xss')</script>",
            was_translated=False,
        )
        # Should include the text (no HTML escaping at this level)
        assert "script" in result

    @pytest.mark.unit
    def test_unicode_in_all_sections(self):
        """Test handling of unicode characters throughout."""
        result = generate_plan_output(
            engineered={
                "full": "Türkçe içerik: çğıöşü 🚀",
                "guidelines": "Özel karakterler: äöü",
            },
            complexity={"score": 5, "level": "medium"},
            mcps={"selected": []},
            original="Türkçe metin 🚀",
            english="English text",
        )
        assert "Türkçe" in result
        assert "🚀" in result

    @pytest.mark.unit
    def test_negative_complexity_score(self):
        """Test handling of negative complexity score."""
        result = generate_plan_header("cmd", {"score": -5, "level": "low"})
        assert "-5/10" in result

    @pytest.mark.unit
    def test_very_high_complexity_score(self):
        """Test handling of very high complexity score."""
        result = generate_plan_header("cmd", {"score": 100, "level": "critical"})
        assert "100/10" in result

    @pytest.mark.unit
    def test_empty_mcp_reasoning(self):
        """Test MCP details with empty reasoning dict."""
        result = format_mcp_details(
            {"selected": ["test-mcp"], "scores": {"test-mcp": 0.5}, "reasoning": {}}
        )
        assert "Auto-selected" in result

    @pytest.mark.unit
    def test_approval_with_only_spaces(self):
        """Test approval check with only spaces."""
        result = generate_approval_check("    ")
        assert result["action"] == "clarify"
