"""
/x: Enterprise Command System - Context Manager Tests.

Tests for token counting, context budget, and rehydration.
"""

import pytest

from lib.x_context_manager import (
    ContextBudget,
    ContextRehydrator,
    RehydrationLevel,
    TokenCount,
    count_tokens,
    estimate_tokens,
    get_context_rehydrator,
    reset_context_rehydrator,
)


# =============================================================================
# CONTEXT BUDGET TESTS
# =============================================================================


class TestContextBudget:
    """Tests for ContextBudget dataclass."""

    @pytest.mark.unit
    def test_default_values(self):
        """Test default budget values."""
        budget = ContextBudget()
        assert budget.total_limit == 100000
        assert budget.used == 0
        assert budget.reserved_for_output == 4000

    @pytest.mark.unit
    def test_custom_values(self):
        """Test custom budget values."""
        budget = ContextBudget(total_limit=50000, used=10000, reserved_for_output=2000)
        assert budget.total_limit == 50000
        assert budget.used == 10000
        assert budget.reserved_for_output == 2000

    @pytest.mark.unit
    def test_available_calculation(self):
        """Test available tokens calculation."""
        budget = ContextBudget(total_limit=100000, used=50000, reserved_for_output=4000)
        assert budget.available == 46000  # 100000 - 50000 - 4000

    @pytest.mark.unit
    def test_available_never_negative(self):
        """Test that available never goes negative."""
        budget = ContextBudget(total_limit=100000, used=99000, reserved_for_output=4000)
        assert budget.available >= 0

    @pytest.mark.unit
    def test_utilization_calculation(self):
        """Test utilization percentage calculation."""
        budget = ContextBudget(total_limit=100000, used=50000)
        assert budget.utilization == 0.5

    @pytest.mark.unit
    def test_utilization_zero_limit(self):
        """Test utilization with zero limit."""
        budget = ContextBudget(total_limit=0, used=0)
        assert budget.utilization == 0.0

    @pytest.mark.unit
    def test_is_warning_threshold(self):
        """Test warning threshold (>75%)."""
        budget_ok = ContextBudget(total_limit=100000, used=70000)
        budget_warn = ContextBudget(total_limit=100000, used=80000)

        assert not budget_ok.is_warning
        assert budget_warn.is_warning

    @pytest.mark.unit
    def test_is_critical_threshold(self):
        """Test critical threshold (>85%)."""
        budget_warn = ContextBudget(total_limit=100000, used=80000)
        budget_crit = ContextBudget(total_limit=100000, used=90000)

        assert not budget_warn.is_critical
        assert budget_crit.is_critical

    @pytest.mark.unit
    def test_consume_success(self):
        """Test successful token consumption."""
        budget = ContextBudget(total_limit=100000, used=0)
        result = budget.consume(10000)

        assert result is True
        assert budget.used == 10000

    @pytest.mark.unit
    def test_consume_exceeds_budget(self):
        """Test consumption exceeding budget."""
        budget = ContextBudget(total_limit=100000, used=95000, reserved_for_output=4000)
        result = budget.consume(5000)  # Would exceed

        assert result is False
        assert budget.used == 95000  # Unchanged

    @pytest.mark.unit
    def test_to_dict(self):
        """Test dictionary serialization."""
        budget = ContextBudget(total_limit=100000, used=50000)
        result = budget.to_dict()

        assert result["total_limit"] == 100000
        assert result["used"] == 50000
        assert "available" in result
        assert "utilization" in result
        assert "is_warning" in result
        assert "is_critical" in result


# =============================================================================
# TOKEN COUNT TESTS
# =============================================================================


class TestTokenCount:
    """Tests for TokenCount dataclass."""

    @pytest.mark.unit
    def test_creation(self):
        """Test TokenCount creation."""
        tc = TokenCount(count=100, text_length=400, encoding_name="cl100k_base")

        assert tc.count == 100
        assert tc.text_length == 400
        assert tc.encoding_name == "cl100k_base"
        assert tc.timestamp > 0

    @pytest.mark.unit
    def test_ratio_calculation(self):
        """Test character to token ratio."""
        tc = TokenCount(count=100, text_length=400, encoding_name="cl100k_base")
        assert tc.ratio == 4.0  # 400/100

    @pytest.mark.unit
    def test_ratio_zero_count(self):
        """Test ratio with zero token count."""
        tc = TokenCount(count=0, text_length=0, encoding_name="cl100k_base")
        assert tc.ratio == 0.0

    @pytest.mark.unit
    def test_to_dict(self):
        """Test dictionary serialization."""
        tc = TokenCount(count=100, text_length=400, encoding_name="cl100k_base")
        result = tc.to_dict()

        assert result["count"] == 100
        assert result["text_length"] == 400
        assert result["encoding_name"] == "cl100k_base"
        assert "ratio" in result
        assert "timestamp" in result


# =============================================================================
# REHYDRATION LEVEL TESTS
# =============================================================================


class TestRehydrationLevel:
    """Tests for RehydrationLevel enum."""

    @pytest.mark.unit
    def test_enum_values(self):
        """Test enum value assignments."""
        assert RehydrationLevel.ESSENTIAL.value == "essential"
        assert RehydrationLevel.STANDARD.value == "standard"
        assert RehydrationLevel.COMPREHENSIVE.value == "comprehensive"

    @pytest.mark.unit
    def test_enum_members(self):
        """Test all enum members exist."""
        members = list(RehydrationLevel)
        assert len(members) == 3
        assert RehydrationLevel.ESSENTIAL in members
        assert RehydrationLevel.STANDARD in members
        assert RehydrationLevel.COMPREHENSIVE in members


# =============================================================================
# CONTEXT REHYDRATOR TESTS
# =============================================================================


class TestContextRehydrator:
    """Tests for ContextRehydrator class."""

    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        """Reset singleton before each test."""
        reset_context_rehydrator()
        yield
        reset_context_rehydrator()

    @pytest.mark.unit
    def test_initialization(self):
        """Test rehydrator initialization."""
        rehydrator = ContextRehydrator()
        assert rehydrator.encoding_name == "cl100k_base"
        assert rehydrator._encoding is None  # Lazy loaded

    @pytest.mark.unit
    def test_custom_encoding(self):
        """Test custom encoding name."""
        rehydrator = ContextRehydrator(encoding_name="p50k_base")
        assert rehydrator.encoding_name == "p50k_base"

    @pytest.mark.unit
    def test_count_tokens_empty(self):
        """Test token counting with empty string."""
        rehydrator = ContextRehydrator()
        result = rehydrator.count_tokens("")

        assert result.count == 0
        assert result.text_length == 0

    @pytest.mark.unit
    def test_count_tokens_simple(self):
        """Test token counting with simple text."""
        rehydrator = ContextRehydrator()
        result = rehydrator.count_tokens("Hello, world!")

        assert result.count > 0
        assert result.text_length == 13

    @pytest.mark.unit
    def test_count_tokens_code(self, code_sample: str):
        """Test token counting with code."""
        rehydrator = ContextRehydrator()
        result = rehydrator.count_tokens(code_sample)

        assert result.count > 0
        assert result.text_length == len(code_sample)

    @pytest.mark.unit
    def test_estimate_tokens_empty(self):
        """Test token estimation with empty string."""
        rehydrator = ContextRehydrator()
        result = rehydrator.estimate_tokens("")
        assert result == 0

    @pytest.mark.unit
    def test_estimate_tokens_approximation(self):
        """Test token estimation approximation."""
        rehydrator = ContextRehydrator()
        text = "a" * 300  # 300 characters
        result = rehydrator.estimate_tokens(text)

        # Estimate is ~chars/3, so should be around 100
        assert 90 <= result <= 110

    @pytest.mark.unit
    def test_suggest_level_low_usage(self):
        """Test level suggestion with low usage."""
        rehydrator = ContextRehydrator()
        budget = ContextBudget(total_limit=100000, used=0)
        level = rehydrator.suggest_level(budget)

        assert level == RehydrationLevel.COMPREHENSIVE

    @pytest.mark.unit
    def test_suggest_level_medium_usage(self):
        """Test level suggestion with medium usage."""
        rehydrator = ContextRehydrator()
        budget = ContextBudget(total_limit=100000, used=93000)  # ~3000 available
        level = rehydrator.suggest_level(budget)

        assert level == RehydrationLevel.STANDARD

    @pytest.mark.unit
    def test_suggest_level_high_usage(self):
        """Test level suggestion with high usage."""
        rehydrator = ContextRehydrator()
        budget = ContextBudget(total_limit=100000, used=96500)  # ~1500 available
        level = rehydrator.suggest_level(budget)

        assert level == RehydrationLevel.ESSENTIAL

    @pytest.mark.unit
    def test_select_context_empty(self):
        """Test context selection with empty input."""
        rehydrator = ContextRehydrator()
        budget = ContextBudget(total_limit=100000, used=0)

        result = rehydrator.select_context({}, budget)
        assert result == {}

    @pytest.mark.unit
    def test_select_context_priority(self, sample_context: dict):
        """Test context selection respects priority."""
        rehydrator = ContextRehydrator()
        budget = ContextBudget(total_limit=100000, used=0)

        result = rehydrator.select_context(
            sample_context, budget, level=RehydrationLevel.ESSENTIAL
        )

        # Essential level should include top 3 priorities
        assert "current_task" in result or "active_phase" in result

    @pytest.mark.unit
    def test_select_context_budget_limit(self):
        """Test context selection respects budget."""
        rehydrator = ContextRehydrator()
        # Very limited budget
        budget = ContextBudget(total_limit=100, used=0, reserved_for_output=50)

        large_context = {
            "item1": "x" * 1000,  # Would exceed budget
            "item2": "y" * 1000,
        }

        result = rehydrator.select_context(large_context, budget)
        # Should be limited due to budget
        total_chars = sum(len(v) for v in result.values())
        assert total_chars < 1000  # Much less than input

    @pytest.mark.unit
    def test_truncate_to_tokens_short_text(self):
        """Test truncation with short text."""
        rehydrator = ContextRehydrator()
        text = "Hello, world!"
        result = rehydrator.truncate_to_tokens(text, max_tokens=100)

        assert result == text  # No truncation needed

    @pytest.mark.unit
    def test_truncate_to_tokens_long_text(self, large_text: str):
        """Test truncation with long text."""
        rehydrator = ContextRehydrator()
        result = rehydrator.truncate_to_tokens(large_text, max_tokens=50)

        # Should be truncated and have suffix
        assert len(result) < len(large_text)
        assert "[truncated]" in result

    @pytest.mark.unit
    def test_truncate_to_tokens_zero_max(self):
        """Test truncation with zero max tokens."""
        rehydrator = ContextRehydrator()
        result = rehydrator.truncate_to_tokens("Hello", max_tokens=0)
        assert result == ""

    @pytest.mark.unit
    def test_truncate_to_tokens_empty(self):
        """Test truncation with empty text."""
        rehydrator = ContextRehydrator()
        result = rehydrator.truncate_to_tokens("", max_tokens=100)
        assert result == ""

    @pytest.mark.unit
    def test_analyze_context(self, sample_context: dict):
        """Test context analysis."""
        rehydrator = ContextRehydrator()
        result = rehydrator.analyze_context(sample_context)

        # Should have analysis for each item
        for key in sample_context:
            assert key in result
            assert "tokens" in result[key]
            assert "characters" in result[key]
            assert "priority" in result[key]

        # Should have summary
        assert "_summary" in result
        assert "total_tokens" in result["_summary"]
        assert "item_count" in result["_summary"]


# =============================================================================
# SINGLETON TESTS
# =============================================================================


class TestSingleton:
    """Tests for singleton pattern."""

    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        """Reset singleton before each test."""
        reset_context_rehydrator()
        yield
        reset_context_rehydrator()

    @pytest.mark.unit
    def test_get_context_rehydrator_singleton(self):
        """Test that get_context_rehydrator returns singleton."""
        r1 = get_context_rehydrator()
        r2 = get_context_rehydrator()

        assert r1 is r2

    @pytest.mark.unit
    def test_reset_context_rehydrator(self):
        """Test that reset creates new instance."""
        r1 = get_context_rehydrator()
        reset_context_rehydrator()
        r2 = get_context_rehydrator()

        assert r1 is not r2


# =============================================================================
# CONVENIENCE FUNCTION TESTS
# =============================================================================


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        """Reset singleton before each test."""
        reset_context_rehydrator()
        yield
        reset_context_rehydrator()

    @pytest.mark.unit
    def test_count_tokens_function(self):
        """Test count_tokens convenience function."""
        result = count_tokens("Hello, world!")
        assert isinstance(result, int)
        assert result > 0

    @pytest.mark.unit
    def test_count_tokens_empty(self):
        """Test count_tokens with empty string."""
        result = count_tokens("")
        assert result == 0

    @pytest.mark.unit
    def test_estimate_tokens_function(self):
        """Test estimate_tokens convenience function."""
        result = estimate_tokens("Hello, world!")
        assert isinstance(result, int)
        assert result > 0

    @pytest.mark.unit
    def test_estimate_tokens_empty(self):
        """Test estimate_tokens with empty string."""
        result = estimate_tokens("")
        assert result == 0


# =============================================================================
# EDGE CASES AND ERROR HANDLING
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        """Reset singleton before each test."""
        reset_context_rehydrator()
        yield
        reset_context_rehydrator()

    @pytest.mark.unit
    def test_unicode_text(self):
        """Test handling of unicode text."""
        rehydrator = ContextRehydrator()
        unicode_text = "Hello 世界 مرحبا 🌍"
        result = rehydrator.count_tokens(unicode_text)

        assert result.count > 0
        assert result.text_length == len(unicode_text)

    @pytest.mark.unit
    def test_very_long_text(self):
        """Test handling of very long text."""
        rehydrator = ContextRehydrator()
        long_text = "word " * 10000
        result = rehydrator.count_tokens(long_text)

        assert result.count > 0
        assert result.text_length == len(long_text)

    @pytest.mark.unit
    def test_special_characters(self):
        """Test handling of special characters."""
        rehydrator = ContextRehydrator()
        special = "!@#$%^&*()[]{}|\\:;\"'<>,.?/~`"
        result = rehydrator.count_tokens(special)

        assert result.count > 0

    @pytest.mark.unit
    def test_whitespace_only(self):
        """Test handling of whitespace-only text."""
        rehydrator = ContextRehydrator()
        whitespace = "   \t\n\r   "
        result = rehydrator.count_tokens(whitespace)

        # Should have some tokens for whitespace
        assert result.text_length == len(whitespace)

    @pytest.mark.unit
    def test_custom_priorities(self, sample_context: dict):
        """Test context selection with custom priorities."""
        rehydrator = ContextRehydrator()
        budget = ContextBudget(total_limit=100000, used=0)

        # Override priorities to make archived_context highest priority
        custom_priorities = {"archived_context": 1}

        result = rehydrator.select_context(
            sample_context,
            budget,
            level=RehydrationLevel.ESSENTIAL,
            custom_priorities=custom_priorities,
        )

        # Archived context should now be included due to high priority
        assert "archived_context" in result
