"""
/x: Enterprise Command System - Complexity Analyzer Tests.

Tests for multi-factor complexity scoring.
"""

import sys
from pathlib import Path

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_complexity_analyzer import (
    analyze_complexity,
    analyze_domain,
    analyze_keywords,
    analyze_patterns,
    analyze_scope,
    determine_level,
    get_default_config,
    load_complexity_config,
)


# =============================================================================
# GET DEFAULT CONFIG TESTS
# =============================================================================


class TestGetDefaultConfig:
    """Tests for get_default_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        config = get_default_config()
        assert isinstance(config, dict)

    @pytest.mark.unit
    def test_has_factors(self):
        """Test that config has factors section."""
        config = get_default_config()
        assert "factors" in config

    @pytest.mark.unit
    def test_has_weights(self):
        """Test that config has weights section."""
        config = get_default_config()
        assert "weights" in config

    @pytest.mark.unit
    def test_has_thresholds(self):
        """Test that config has thresholds section."""
        config = get_default_config()
        assert "thresholds" in config

    @pytest.mark.unit
    def test_weights_sum_to_one(self):
        """Test that weights sum to approximately 1.0."""
        config = get_default_config()
        weights = config["weights"]
        total = sum(weights.values())
        assert 0.99 <= total <= 1.01  # Allow small floating point errors

    @pytest.mark.unit
    def test_scope_factors_exist(self):
        """Test that scope factors are defined."""
        config = get_default_config()
        scope = config["factors"]["scope"]
        expected_keys = [
            "single_file",
            "single_directory",
            "multiple_directories",
            "full_project",
            "multi_project",
        ]
        for key in expected_keys:
            assert key in scope

    @pytest.mark.unit
    def test_domain_factors_exist(self):
        """Test that domain factors are defined."""
        config = get_default_config()
        domain = config["factors"]["domain"]
        expected_keys = [
            "ui_only",
            "backend_only",
            "database",
            "fullstack",
            "infrastructure",
        ]
        for key in expected_keys:
            assert key in domain


# =============================================================================
# LOAD COMPLEXITY CONFIG TESTS
# =============================================================================


class TestLoadComplexityConfig:
    """Tests for load_complexity_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        config = load_complexity_config()
        assert isinstance(config, dict)

    @pytest.mark.unit
    def test_has_required_sections(self):
        """Test that config has all required sections."""
        config = load_complexity_config()
        assert "factors" in config
        assert "weights" in config
        assert "thresholds" in config


# =============================================================================
# ANALYZE SCOPE TESTS
# =============================================================================


class TestAnalyzeScope:
    """Tests for analyze_scope function."""

    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        return {
            "factors": {
                "scope": {
                    "single_file": 1,
                    "single_directory": 2,
                    "multiple_directories": 4,
                    "full_project": 6,
                    "multi_project": 8,
                    "patterns": {
                        "single_file": ["file", "function"],
                        "full_project": ["project", "entire"],
                    },
                }
            }
        }

    @pytest.mark.unit
    def test_default_returns_single_directory(self, mock_config):
        """Test that default scope is single_directory."""
        score = analyze_scope("create something", "", mock_config)
        assert score == 2

    @pytest.mark.unit
    def test_project_keyword_returns_full_project(self, mock_config):
        """Test that project keyword triggers full_project scope."""
        score = analyze_scope(
            "analyze the entire project structure", "/tmp", mock_config
        )
        assert score == 6

    @pytest.mark.unit
    def test_turkish_project_keyword(self, mock_config):
        """Test that Turkish 'proje' keyword works."""
        score = analyze_scope("tum projeyi analiz et", "/tmp", mock_config)
        assert score == 6

    @pytest.mark.unit
    def test_folder_keyword_returns_multiple_directories(self, mock_config):
        """Test that folder keyword triggers multiple_directories."""
        score = analyze_scope("change all folder structures", "/tmp", mock_config)
        assert score == 4

    @pytest.mark.unit
    def test_turkish_folder_keyword(self, mock_config):
        """Test that Turkish 'klasör' keyword works."""
        # Note: Requires Turkish ö character and valid cwd
        score = analyze_scope("tüm klasör yapısını düzenle", "/tmp", mock_config)
        assert score == 4

    @pytest.mark.unit
    def test_case_insensitive(self, mock_config):
        """Test that scope analysis is case insensitive."""
        score1 = analyze_scope("PROJECT analysis", "/tmp", mock_config)
        score2 = analyze_scope("project analysis", "/tmp", mock_config)
        assert score1 == score2


# =============================================================================
# ANALYZE DOMAIN TESTS
# =============================================================================


class TestAnalyzeDomain:
    """Tests for analyze_domain function."""

    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        return {
            "factors": {
                "domain": {
                    "ui_only": 2,
                    "backend_only": 3,
                    "database": 4,
                    "fullstack": 5,
                    "infrastructure": 6,
                    "security": 5,
                    "command_map": {"angular": "ui_only", "dotnet": "backend_only"},
                }
            }
        }

    @pytest.mark.unit
    def test_command_map_angular(self, mock_config):
        """Test that angular command maps to ui_only."""
        score = analyze_domain("create component", "angular", mock_config)
        assert score == 2

    @pytest.mark.unit
    def test_command_map_dotnet(self, mock_config):
        """Test that dotnet command maps to backend_only."""
        score = analyze_domain("create service", "dotnet", mock_config)
        assert score == 3

    @pytest.mark.unit
    def test_ui_keywords(self, mock_config):
        """Test UI-related keywords."""
        score = analyze_domain("create component with styling", "", mock_config)
        assert score == 2

    @pytest.mark.unit
    def test_backend_keywords(self, mock_config):
        """Test backend-related keywords."""
        score = analyze_domain("create api endpoint", "", mock_config)
        assert score == 3

    @pytest.mark.unit
    def test_database_keywords(self, mock_config):
        """Test database-related keywords."""
        score = analyze_domain("create database migration", "", mock_config)
        assert score == 4

    @pytest.mark.unit
    def test_infrastructure_keywords(self, mock_config):
        """Test infrastructure-related keywords."""
        score = analyze_domain("setup docker deployment", "", mock_config)
        assert score == 6

    @pytest.mark.unit
    def test_security_keywords(self, mock_config):
        """Test security-related keywords."""
        score = analyze_domain("implement authentication with jwt", "", mock_config)
        assert score == 5

    @pytest.mark.unit
    def test_default_score(self, mock_config):
        """Test that unknown prompt returns default score."""
        score = analyze_domain("do something undefined", "", mock_config)
        assert score == 3  # Default middle ground


# =============================================================================
# ANALYZE PATTERNS TESTS
# =============================================================================


class TestAnalyzePatterns:
    """Tests for analyze_patterns function."""

    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        return {
            "factors": {
                "patterns": {
                    "crud": 2,
                    "authentication": 5,
                    "authorization": 4,
                    "caching": 4,
                    "real_time": 5,
                    "file_upload": 3,
                    "payment": 6,
                }
            },
            "normalization": {"pattern_cap": 6},
        }

    @pytest.mark.unit
    def test_crud_pattern(self, mock_config):
        """Test CRUD pattern detection."""
        score, patterns = analyze_patterns("create crud operations", mock_config)
        assert "crud" in patterns
        assert score >= 2

    @pytest.mark.unit
    def test_authentication_pattern(self, mock_config):
        """Test authentication pattern detection."""
        score, patterns = analyze_patterns("implement authentication", mock_config)
        assert "authentication" in patterns
        assert score >= 5

    @pytest.mark.unit
    def test_underscore_to_space(self, mock_config):
        """Test that underscore patterns match space versions."""
        score, patterns = analyze_patterns("add file upload feature", mock_config)
        assert "file_upload" in patterns

    @pytest.mark.unit
    def test_multiple_patterns(self, mock_config):
        """Test multiple patterns are detected."""
        score, patterns = analyze_patterns(
            "authentication with caching and file upload", mock_config
        )
        assert len(patterns) >= 2

    @pytest.mark.unit
    def test_pattern_cap(self, mock_config):
        """Test that pattern score is capped."""
        # This prompt has many patterns - score should be capped
        score, patterns = analyze_patterns(
            "authentication authorization caching payment file upload crud", mock_config
        )
        assert score <= 6  # pattern_cap

    @pytest.mark.unit
    def test_no_patterns(self, mock_config):
        """Test prompt with no patterns."""
        score, patterns = analyze_patterns("simple hello world", mock_config)
        assert score == 0
        assert patterns == []

    @pytest.mark.unit
    def test_returns_tuple(self, mock_config):
        """Test that function returns a tuple."""
        result = analyze_patterns("test prompt", mock_config)
        assert isinstance(result, tuple)
        assert len(result) == 2


# =============================================================================
# ANALYZE KEYWORDS TESTS
# =============================================================================


class TestAnalyzeKeywords:
    """Tests for analyze_keywords function."""

    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        return {
            "factors": {
                "keywords": {
                    "simple": -1,
                    "basic": -1,
                    "complex": 2,
                    "advanced": 2,
                    "enterprise": 3,
                    "refactor": 2,
                    "migrate": 3,
                }
            },
            "normalization": {"keyword_cap": 3},
        }

    @pytest.mark.unit
    def test_simple_reduces_score(self, mock_config):
        """Test that 'simple' keyword reduces score."""
        modifier, keywords = analyze_keywords("simple task", mock_config)
        assert modifier < 0
        assert "simple" in keywords

    @pytest.mark.unit
    def test_complex_increases_score(self, mock_config):
        """Test that 'complex' keyword increases score."""
        modifier, keywords = analyze_keywords("complex implementation", mock_config)
        assert modifier > 0
        assert "complex" in keywords

    @pytest.mark.unit
    def test_enterprise_increases_score(self, mock_config):
        """Test that 'enterprise' keyword increases score."""
        modifier, keywords = analyze_keywords("enterprise solution", mock_config)
        assert modifier >= 3
        assert "enterprise" in keywords

    @pytest.mark.unit
    def test_migrate_increases_score(self, mock_config):
        """Test that 'migrate' keyword increases score."""
        modifier, keywords = analyze_keywords("migrate database", mock_config)
        assert modifier >= 3
        assert "migrate" in keywords

    @pytest.mark.unit
    def test_keyword_cap_positive(self, mock_config):
        """Test that positive modifier is capped."""
        modifier, keywords = analyze_keywords(
            "complex advanced enterprise migrate refactor", mock_config
        )
        assert modifier <= 3  # keyword_cap

    @pytest.mark.unit
    def test_keyword_cap_negative(self, mock_config):
        """Test that negative modifier is capped."""
        modifier, keywords = analyze_keywords(
            "simple basic simple basic simple basic", mock_config
        )
        assert modifier >= -3  # -keyword_cap

    @pytest.mark.unit
    def test_no_keywords(self, mock_config):
        """Test prompt with no keywords."""
        modifier, keywords = analyze_keywords("regular task", mock_config)
        assert modifier == 0
        assert keywords == []

    @pytest.mark.unit
    def test_returns_tuple(self, mock_config):
        """Test that function returns a tuple."""
        result = analyze_keywords("test prompt", mock_config)
        assert isinstance(result, tuple)
        assert len(result) == 2


# =============================================================================
# DETERMINE LEVEL TESTS
# =============================================================================


class TestDetermineLevel:
    """Tests for determine_level function."""

    @pytest.fixture
    def mock_config(self):
        """Create mock configuration."""
        return {"thresholds": {"low": 3, "medium": 5, "high": 7, "critical": 9}}

    @pytest.mark.unit
    def test_low_level(self, mock_config):
        """Test that score < 3 returns 'low'."""
        assert determine_level(1, mock_config) == "low"
        assert determine_level(2.5, mock_config) == "low"

    @pytest.mark.unit
    def test_medium_level(self, mock_config):
        """Test that 3 <= score < 5 returns 'medium'."""
        assert determine_level(3, mock_config) == "medium"
        assert determine_level(4, mock_config) == "medium"
        assert determine_level(4.9, mock_config) == "medium"

    @pytest.mark.unit
    def test_high_level(self, mock_config):
        """Test that 5 <= score < 7 returns 'high'."""
        assert determine_level(5, mock_config) == "high"
        assert determine_level(6, mock_config) == "high"
        assert determine_level(6.9, mock_config) == "high"

    @pytest.mark.unit
    def test_critical_level(self, mock_config):
        """Test that score >= 7 returns 'critical'."""
        assert determine_level(7, mock_config) == "critical"
        assert determine_level(9, mock_config) == "critical"
        assert determine_level(10, mock_config) == "critical"


# =============================================================================
# ANALYZE COMPLEXITY TESTS
# =============================================================================


class TestAnalyzeComplexity:
    """Tests for analyze_complexity main function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = analyze_complexity("test prompt", "test")
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_score(self):
        """Test that result has score field."""
        result = analyze_complexity("test prompt", "test")
        assert "score" in result
        assert isinstance(result["score"], (int, float))

    @pytest.mark.unit
    def test_has_level(self):
        """Test that result has level field."""
        result = analyze_complexity("test prompt", "test")
        assert "level" in result
        assert result["level"] in ["low", "medium", "high", "critical"]

    @pytest.mark.unit
    def test_has_factors(self):
        """Test that result has factors breakdown."""
        result = analyze_complexity("test prompt", "test")
        assert "factors" in result
        factors = result["factors"]
        assert "scope" in factors
        assert "domain" in factors
        assert "patterns" in factors
        assert "keywords" in factors

    @pytest.mark.unit
    def test_has_matched(self):
        """Test that result has matched patterns/keywords."""
        result = analyze_complexity("test prompt", "test")
        assert "matched" in result
        assert "patterns" in result["matched"]
        assert "keywords" in result["matched"]

    @pytest.mark.unit
    def test_score_in_range(self):
        """Test that score is within 1-10 range."""
        result = analyze_complexity("test prompt", "test")
        assert 1 <= result["score"] <= 10

    @pytest.mark.unit
    def test_simple_prompt_low_score(self):
        """Test that simple prompt gets low score."""
        result = analyze_complexity("simple task", "test")
        assert result["score"] <= 5
        assert result["level"] in ["low", "medium"]

    @pytest.mark.unit
    def test_complex_prompt_high_score(self):
        """Test that complex prompt gets higher score."""
        result = analyze_complexity(
            "complex enterprise authentication with database migration for full project",
            "dotnet",
        )
        assert result["score"] >= 4

    @pytest.mark.unit
    def test_with_custom_config(self):
        """Test with custom configuration."""
        custom_config = {
            "factors": {
                "scope": {"single_file": 1, "single_directory": 2},
                "domain": {"ui_only": 2, "backend_only": 3},
                "patterns": {"test_pattern": 5},
                "keywords": {"custom": 2},
            },
            "weights": {
                "scope": 0.25,
                "domain": 0.25,
                "patterns": 0.25,
                "keywords": 0.25,
            },
            "thresholds": {"low": 3, "medium": 5, "high": 7, "critical": 9},
            "normalization": {
                "min_score": 1,
                "max_score": 10,
                "pattern_cap": 6,
                "keyword_cap": 3,
            },
        }
        result = analyze_complexity("test prompt", "test", config=custom_config)
        assert isinstance(result, dict)
        assert "score" in result

    @pytest.mark.unit
    def test_empty_prompt(self):
        """Test with empty prompt."""
        result = analyze_complexity("", "test")
        assert isinstance(result, dict)
        assert "score" in result


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestComplexityIntegration:
    """Integration tests for complexity analysis."""

    @pytest.mark.integration
    def test_angular_component_task(self):
        """Test typical Angular component creation task."""
        result = analyze_complexity(
            "create a user profile component with form validation", "angular"
        )
        # Simple UI task should be low complexity
        assert result["level"] in ["low", "medium"]
        assert result["score"] >= 1  # Minimum score is 1

    @pytest.mark.integration
    def test_dotnet_api_task(self):
        """Test typical .NET API creation task."""
        result = analyze_complexity(
            "create REST API endpoint for user management with authentication", "dotnet"
        )
        # API with authentication should be medium-ish complexity
        assert result["level"] in ["low", "medium"]
        # Should detect authentication pattern
        assert "authentication" in result["matched"]["patterns"]

    @pytest.mark.integration
    def test_database_migration_task(self):
        """Test database migration task."""
        result = analyze_complexity(
            "migrate database schema and update all entity relationships", "dotnet"
        )
        # Should detect migrate keyword
        assert "migrate" in result["matched"]["keywords"]
        # Database migration is moderate complexity
        assert result["score"] >= 1

    @pytest.mark.integration
    def test_enterprise_fullstack_task(self):
        """Test complex enterprise full-stack task."""
        result = analyze_complexity(
            "enterprise payment integration with authentication and caching "
            "for full project infrastructure deployment",
            "fullstack",
        )
        # This should be high complexity
        assert result["score"] >= 5

    @pytest.mark.integration
    def test_simple_fix_task(self):
        """Test simple fix task."""
        result = analyze_complexity("simple fix for button color", "angular")
        assert result["level"] == "low"
        assert result["score"] <= 3


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_very_long_prompt(self):
        """Test handling of very long prompt."""
        long_prompt = "authentication " * 500
        result = analyze_complexity(long_prompt, "test")
        assert isinstance(result, dict)
        assert result["score"] <= 10  # Should still be capped

    @pytest.mark.unit
    def test_special_characters(self):
        """Test handling of special characters."""
        result = analyze_complexity("create @#$%^& component!!!", "test")
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_unicode_characters(self):
        """Test handling of unicode characters."""
        result = analyze_complexity("create component with emoji 🚀", "test")
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_mixed_case(self):
        """Test that analysis is case insensitive."""
        result1 = analyze_complexity("AUTHENTICATION", "test")
        result2 = analyze_complexity("authentication", "test")
        assert result1["matched"]["patterns"] == result2["matched"]["patterns"]

    @pytest.mark.unit
    def test_whitespace_handling(self):
        """Test handling of extra whitespace."""
        result = analyze_complexity("  simple   task  ", "test")
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_none_cwd(self):
        """Test with None/empty cwd."""
        result = analyze_complexity("test prompt", "test", cwd="")
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_raw_score(self):
        """Test that result includes raw_score."""
        result = analyze_complexity("test prompt", "test")
        assert "raw_score" in result
        assert isinstance(result["raw_score"], (int, float))
