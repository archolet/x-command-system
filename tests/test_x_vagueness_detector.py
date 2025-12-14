"""
/x: Enterprise Command System - Vagueness Detector Tests.

Tests for vagueness detection, bypass rules, and domain/tech layer detection.
"""

import sys
from pathlib import Path

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_vagueness_detector import (
    VaguenessResult,
    check_bypass_rules,
    check_clear_indicators,
    check_vague_patterns,
    detect_domain,
    detect_tech_layer,
    detect_vagueness,
    get_default_config,
    get_vagueness_summary,
    load_question_config,
)


# =============================================================================
# LOAD QUESTION CONFIG TESTS
# =============================================================================


class TestLoadQuestionConfig:
    """Tests for load_question_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = load_question_config()
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_vagueness_detection_section(self):
        """Test that result has vagueness_detection section."""
        result = load_question_config()
        assert "vagueness_detection" in result

    @pytest.mark.unit
    def test_has_bypass_rules_section(self):
        """Test that result has bypass_rules section."""
        result = load_question_config()
        assert "bypass_rules" in result

    @pytest.mark.unit
    def test_has_question_categories_section(self):
        """Test that result has question_categories section."""
        result = load_question_config()
        assert "question_categories" in result

    @pytest.mark.unit
    def test_has_min_word_count(self):
        """Test that vagueness_detection has min_word_count."""
        result = load_question_config()
        assert "min_word_count" in result["vagueness_detection"]

    @pytest.mark.unit
    def test_has_min_char_count(self):
        """Test that vagueness_detection has min_char_count."""
        result = load_question_config()
        assert "min_char_count" in result["vagueness_detection"]


class TestGetDefaultConfig:
    """Tests for get_default_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = get_default_config()
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_required_sections(self):
        """Test that default config has all required sections."""
        result = get_default_config()
        assert "vagueness_detection" in result
        assert "bypass_rules" in result
        assert "question_categories" in result

    @pytest.mark.unit
    def test_has_default_thresholds(self):
        """Test that default config has default thresholds."""
        result = get_default_config()
        assert result["vagueness_detection"]["min_word_count"] == 8
        assert result["vagueness_detection"]["min_char_count"] == 30


# =============================================================================
# CHECK BYPASS RULES TESTS
# =============================================================================


class TestCheckBypassRules:
    """Tests for check_bypass_rules function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration."""
        return {
            "bypass_rules": {
                "prefixes": ["*", "/", "#", "!"],
                "flags": ["--force", "-f", "--yq", "--no-questions"],
                "keywords": ["CLAUDE.md", ".csproj", "package.json"],
            }
        }

    @pytest.mark.unit
    def test_bypass_with_asterisk_prefix(self, mock_config):
        """Test bypass with * prefix."""
        result = check_bypass_rules("* fix bug", mock_config)
        assert result is not None
        assert "Prefix bypass" in result

    @pytest.mark.unit
    def test_bypass_with_slash_prefix(self, mock_config):
        """Test bypass with / prefix."""
        result = check_bypass_rules("/help", mock_config)
        assert result is not None
        assert "Prefix bypass" in result

    @pytest.mark.unit
    def test_bypass_with_hash_prefix(self, mock_config):
        """Test bypass with # prefix."""
        result = check_bypass_rules("# comment", mock_config)
        assert result is not None
        assert "Prefix bypass" in result

    @pytest.mark.unit
    def test_bypass_with_force_flag(self, mock_config):
        """Test bypass with --force flag."""
        result = check_bypass_rules("fix bug --force", mock_config)
        assert result is not None
        assert "Flag bypass" in result

    @pytest.mark.unit
    def test_bypass_with_f_flag(self, mock_config):
        """Test bypass with -f flag."""
        result = check_bypass_rules("fix bug -f", mock_config)
        assert result is not None
        assert "Flag bypass" in result

    @pytest.mark.unit
    def test_bypass_with_yq_flag(self, mock_config):
        """Test bypass with --yq flag."""
        result = check_bypass_rules("create service --yq", mock_config)
        assert result is not None
        assert "Flag bypass" in result

    @pytest.mark.unit
    def test_bypass_with_keyword_claude_md(self, mock_config):
        """Test bypass with CLAUDE.md keyword."""
        result = check_bypass_rules("update CLAUDE.md file", mock_config)
        assert result is not None
        assert "Keyword bypass" in result

    @pytest.mark.unit
    def test_bypass_with_keyword_csproj(self, mock_config):
        """Test bypass with .csproj keyword."""
        result = check_bypass_rules("modify project.csproj", mock_config)
        assert result is not None
        assert "Keyword bypass" in result

    @pytest.mark.unit
    def test_no_bypass_normal_prompt(self, mock_config):
        """Test no bypass for normal prompt."""
        result = check_bypass_rules("fix the authentication bug", mock_config)
        assert result is None

    @pytest.mark.unit
    def test_keyword_case_insensitive(self, mock_config):
        """Test that keyword matching is case-insensitive."""
        result = check_bypass_rules("update claude.md file", mock_config)
        assert result is not None

    @pytest.mark.unit
    def test_empty_config(self):
        """Test with empty bypass rules."""
        result = check_bypass_rules("fix bug", {"bypass_rules": {}})
        assert result is None

    @pytest.mark.unit
    def test_missing_bypass_rules(self):
        """Test with missing bypass_rules section."""
        result = check_bypass_rules("fix bug", {})
        assert result is None


# =============================================================================
# CHECK CLEAR INDICATORS TESTS
# =============================================================================


class TestCheckClearIndicators:
    """Tests for check_clear_indicators function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration."""
        return {
            "vagueness_detection": {
                "clear_indicators": [
                    r"\w+\.(cs|ts|tsx|razor|html|py|js)\b",
                    r"line\s+\d+",
                    r"satır\s+\d+",
                    r"error:\s+.{20,}",
                    r"at\s+\w+\.\w+\(",
                    r"https?://\S+",
                ]
            }
        }

    @pytest.mark.unit
    def test_detects_cs_file_extension(self, mock_config):
        """Test detection of .cs file extension."""
        result = check_clear_indicators("fix auth.cs line 45", mock_config)
        assert result is True

    @pytest.mark.unit
    def test_detects_ts_file_extension(self, mock_config):
        """Test detection of .ts file extension."""
        result = check_clear_indicators("update user.service.ts", mock_config)
        assert result is True

    @pytest.mark.unit
    def test_detects_tsx_file_extension(self, mock_config):
        """Test detection of .tsx file extension."""
        result = check_clear_indicators("fix App.tsx component", mock_config)
        assert result is True

    @pytest.mark.unit
    def test_detects_razor_file_extension(self, mock_config):
        """Test detection of .razor file extension."""
        result = check_clear_indicators("update Counter.razor", mock_config)
        assert result is True

    @pytest.mark.unit
    def test_detects_line_number_english(self, mock_config):
        """Test detection of line number (English)."""
        result = check_clear_indicators("fix error on line 123", mock_config)
        assert result is True

    @pytest.mark.unit
    def test_detects_line_number_turkish(self, mock_config):
        """Test detection of line number (Turkish)."""
        result = check_clear_indicators("satır 45'teki hatayı düzelt", mock_config)
        assert result is True

    @pytest.mark.unit
    def test_detects_url(self, mock_config):
        """Test detection of URL."""
        result = check_clear_indicators(
            "implement based on https://example.com/docs", mock_config
        )
        assert result is True

    @pytest.mark.unit
    def test_detects_stack_trace(self, mock_config):
        """Test detection of stack trace pattern."""
        result = check_clear_indicators(
            "error at UserService.GetUser( in the code", mock_config
        )
        assert result is True

    @pytest.mark.unit
    def test_detects_detailed_error(self, mock_config):
        """Test detection of detailed error message."""
        result = check_clear_indicators(
            "error: Cannot read property 'userId' of undefined at line 45",
            mock_config,
        )
        assert result is True

    @pytest.mark.unit
    def test_no_clear_indicators(self, mock_config):
        """Test prompt without clear indicators."""
        result = check_clear_indicators("fix the bug", mock_config)
        assert result is False

    @pytest.mark.unit
    def test_empty_indicators_list(self):
        """Test with empty clear_indicators list."""
        config = {"vagueness_detection": {"clear_indicators": []}}
        result = check_clear_indicators("auth.cs line 45", config)
        assert result is False

    @pytest.mark.unit
    def test_invalid_regex_handled(self):
        """Test that invalid regex patterns are handled gracefully."""
        config = {
            "vagueness_detection": {"clear_indicators": ["[invalid(regex", r"\w+\.cs"]}
        }
        # Should not raise, should still find .cs pattern
        result = check_clear_indicators("file.cs", config)
        assert result is True


# =============================================================================
# CHECK VAGUE PATTERNS TESTS
# =============================================================================


class TestCheckVaguePatterns:
    """Tests for check_vague_patterns function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration."""
        return {
            "vagueness_detection": {
                "vague_patterns": [
                    r"^düzelt$|^fix$",
                    r"^ekle$|^add$",
                    r"^yap$|^do$|^make$",
                    r"^implement\s+\w+$",
                    r"^fix\s+(the\s+)?bug$",
                ]
            }
        }

    @pytest.mark.unit
    def test_detects_single_word_fix(self, mock_config):
        """Test detection of single word 'fix'."""
        matches, pattern = check_vague_patterns("fix", mock_config)
        assert matches is True

    @pytest.mark.unit
    def test_detects_single_word_duzelt(self, mock_config):
        """Test detection of single word 'düzelt'."""
        matches, pattern = check_vague_patterns("düzelt", mock_config)
        assert matches is True

    @pytest.mark.unit
    def test_detects_single_word_add(self, mock_config):
        """Test detection of single word 'add'."""
        matches, pattern = check_vague_patterns("add", mock_config)
        assert matches is True

    @pytest.mark.unit
    def test_detects_single_word_ekle(self, mock_config):
        """Test detection of single word 'ekle'."""
        matches, pattern = check_vague_patterns("ekle", mock_config)
        assert matches is True

    @pytest.mark.unit
    def test_detects_fix_bug(self, mock_config):
        """Test detection of 'fix bug'."""
        matches, pattern = check_vague_patterns("fix bug", mock_config)
        assert matches is True

    @pytest.mark.unit
    def test_detects_fix_the_bug(self, mock_config):
        """Test detection of 'fix the bug'."""
        matches, pattern = check_vague_patterns("fix the bug", mock_config)
        assert matches is True

    @pytest.mark.unit
    def test_detects_implement_feature(self, mock_config):
        """Test detection of 'implement feature'."""
        matches, pattern = check_vague_patterns("implement feature", mock_config)
        assert matches is True

    @pytest.mark.unit
    def test_no_match_detailed_prompt(self, mock_config):
        """Test no match for detailed prompt."""
        matches, pattern = check_vague_patterns(
            "fix the authentication bug in UserService.cs line 45", mock_config
        )
        assert matches is False

    @pytest.mark.unit
    def test_case_insensitive(self, mock_config):
        """Test that matching is case-insensitive."""
        matches, pattern = check_vague_patterns("FIX", mock_config)
        assert matches is True


# =============================================================================
# DETECT DOMAIN TESTS
# =============================================================================


class TestDetectDomain:
    """Tests for detect_domain function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration with ERP domains."""
        return {
            "question_categories": {
                "erp_modules": {
                    "fatura": {"keywords": ["fatura", "invoice", "gib", "e-fatura"]},
                    "uye": {"keywords": ["üye", "member", "vekalet", "ortaklık"]},
                    "stok": {"keywords": ["stok", "inventory", "depo", "lokasyon"]},
                    "muhasebe": {
                        "keywords": ["muhasebe", "accounting", "fis", "hesap"]
                    },
                }
            }
        }

    @pytest.mark.unit
    def test_detects_fatura_domain(self, mock_config):
        """Test detection of fatura domain."""
        result = detect_domain("fatura listesi oluştur", mock_config)
        assert result == "fatura"

    @pytest.mark.unit
    def test_detects_invoice_domain(self, mock_config):
        """Test detection via 'invoice' keyword."""
        result = detect_domain("create invoice report", mock_config)
        assert result == "fatura"

    @pytest.mark.unit
    def test_detects_uye_domain(self, mock_config):
        """Test detection of üye domain."""
        result = detect_domain("üye kaydı ekle", mock_config)
        assert result == "uye"

    @pytest.mark.unit
    def test_detects_stok_domain(self, mock_config):
        """Test detection of stok domain."""
        result = detect_domain("stok sayımı yap", mock_config)
        assert result == "stok"

    @pytest.mark.unit
    def test_detects_muhasebe_domain(self, mock_config):
        """Test detection of muhasebe domain."""
        result = detect_domain("muhasebe fişi oluştur", mock_config)
        assert result == "muhasebe"

    @pytest.mark.unit
    def test_no_domain_detected(self, mock_config):
        """Test no domain detection for generic prompt."""
        result = detect_domain("create user service", mock_config)
        assert result is None

    @pytest.mark.unit
    def test_case_insensitive(self, mock_config):
        """Test that detection is case-insensitive."""
        result = detect_domain("FATURA ekle", mock_config)
        assert result == "fatura"


# =============================================================================
# DETECT TECH LAYER TESTS
# =============================================================================


class TestDetectTechLayer:
    """Tests for detect_tech_layer function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration with tech layers."""
        return {
            "question_categories": {
                "technology": {
                    "frontend": {
                        "keywords": ["component", "ui", "angular", "tailwind", "form"]
                    },
                    "backend": {
                        "keywords": ["service", "controller", "api", "endpoint"]
                    },
                    "database": {"keywords": ["migration", "entity", "table", "index"]},
                }
            }
        }

    @pytest.mark.unit
    def test_detects_frontend_layer(self, mock_config):
        """Test detection of frontend layer."""
        result = detect_tech_layer("create angular component", mock_config)
        assert result == "frontend"

    @pytest.mark.unit
    def test_detects_backend_layer(self, mock_config):
        """Test detection of backend layer."""
        result = detect_tech_layer("add new api endpoint", mock_config)
        assert result == "backend"

    @pytest.mark.unit
    def test_detects_database_layer(self, mock_config):
        """Test detection of database layer."""
        result = detect_tech_layer("create migration for users table", mock_config)
        assert result == "database"

    @pytest.mark.unit
    def test_no_layer_detected(self, mock_config):
        """Test no layer detection for generic prompt."""
        result = detect_tech_layer("fix the bug", mock_config)
        assert result is None

    @pytest.mark.unit
    def test_detects_service_keyword(self, mock_config):
        """Test detection via 'service' keyword."""
        result = detect_tech_layer("create user service", mock_config)
        assert result == "backend"


# =============================================================================
# DETECT VAGUENESS TESTS (Main Function)
# =============================================================================


class TestDetectVagueness:
    """Tests for detect_vagueness main function."""

    @pytest.fixture
    def mock_config(self):
        """Create a comprehensive mock configuration."""
        return {
            "vagueness_detection": {
                "min_word_count": 8,
                "min_char_count": 30,
                "vague_patterns": [
                    r"^düzelt$|^fix$",
                    r"^ekle$|^add$",
                ],
                "clear_indicators": [
                    r"\w+\.(cs|ts|tsx)\b",
                    r"line\s+\d+",
                ],
            },
            "bypass_rules": {
                "prefixes": ["*", "/"],
                "flags": ["--force", "-f"],
                "keywords": ["CLAUDE.md"],
            },
            "question_categories": {
                "erp_modules": {
                    "fatura": {"keywords": ["fatura", "invoice"]},
                },
                "technology": {
                    "frontend": {"keywords": ["component", "angular"]},
                    "backend": {"keywords": ["service", "api"]},
                },
            },
        }

    @pytest.mark.unit
    def test_empty_prompt_is_vague(self, mock_config):
        """Test that empty prompt is detected as vague."""
        result = detect_vagueness("", mock_config)
        assert result.is_vague is True
        assert result.confidence == 1.0

    @pytest.mark.unit
    def test_whitespace_only_is_vague(self, mock_config):
        """Test that whitespace-only prompt is vague."""
        result = detect_vagueness("   ", mock_config)
        assert result.is_vague is True

    @pytest.mark.unit
    def test_short_prompt_is_vague(self, mock_config):
        """Test that short prompt is detected as vague."""
        result = detect_vagueness("fix bug", mock_config)
        assert result.is_vague is True
        assert "Kısa prompt" in str(result.reasons)

    @pytest.mark.unit
    def test_vague_pattern_detected(self, mock_config):
        """Test that vague pattern is detected."""
        result = detect_vagueness("fix", mock_config)
        assert result.is_vague is True

    @pytest.mark.unit
    def test_bypass_with_asterisk(self, mock_config):
        """Test bypass with * prefix."""
        result = detect_vagueness("* fix bug", mock_config)
        assert result.is_vague is False
        assert result.bypass_reason is not None
        assert "Prefix bypass" in result.bypass_reason

    @pytest.mark.unit
    def test_bypass_with_force_flag(self, mock_config):
        """Test bypass with --force flag."""
        result = detect_vagueness("fix bug --force", mock_config)
        assert result.is_vague is False
        assert result.bypass_reason is not None

    @pytest.mark.unit
    def test_bypass_with_keyword(self, mock_config):
        """Test bypass with keyword."""
        result = detect_vagueness("update CLAUDE.md", mock_config)
        assert result.is_vague is False
        assert result.bypass_reason is not None

    @pytest.mark.unit
    def test_clear_indicator_overrides_vagueness(self, mock_config):
        """Test that clear indicators override vagueness detection."""
        result = detect_vagueness("fix auth.cs", mock_config)
        assert result.is_vague is False
        assert result.bypass_reason == "Clear indicators detected"

    @pytest.mark.unit
    def test_detailed_prompt_not_vague(self, mock_config):
        """Test that detailed prompt is not vague."""
        result = detect_vagueness(
            "Fix the authentication bug in UserService.cs on line 45 where the JWT token expires",
            mock_config,
        )
        assert result.is_vague is False

    @pytest.mark.unit
    def test_domain_detected(self, mock_config):
        """Test that domain is detected."""
        result = detect_vagueness("fatura ekle", mock_config)
        assert result.detected_domain == "fatura"

    @pytest.mark.unit
    def test_tech_layer_detected(self, mock_config):
        """Test that tech layer is detected."""
        result = detect_vagueness("create angular component", mock_config)
        assert result.detected_tech_layer == "frontend"

    @pytest.mark.unit
    def test_confidence_calculation(self, mock_config):
        """Test that confidence is calculated correctly."""
        result = detect_vagueness("fix", mock_config)
        # Should have high confidence due to short + vague pattern
        assert result.confidence > 0.5

    @pytest.mark.unit
    def test_with_default_config(self):
        """Test detection with default config (no config provided)."""
        result = detect_vagueness("fix")
        assert result.is_vague is True


# =============================================================================
# VAGUENESS RESULT TESTS
# =============================================================================


class TestVaguenessResult:
    """Tests for VaguenessResult dataclass."""

    @pytest.mark.unit
    def test_default_values(self):
        """Test default values of VaguenessResult."""
        result = VaguenessResult(is_vague=False, confidence=0.0)
        assert result.is_vague is False
        assert result.confidence == 0.0
        assert result.reasons == []
        assert result.detected_domain is None
        assert result.detected_tech_layer is None
        assert result.bypass_reason is None

    @pytest.mark.unit
    def test_with_all_fields(self):
        """Test VaguenessResult with all fields populated."""
        result = VaguenessResult(
            is_vague=True,
            confidence=0.8,
            reasons=["Short prompt", "Vague pattern"],
            detected_domain="fatura",
            detected_tech_layer="backend",
            bypass_reason=None,
        )
        assert result.is_vague is True
        assert result.confidence == 0.8
        assert len(result.reasons) == 2
        assert result.detected_domain == "fatura"
        assert result.detected_tech_layer == "backend"


# =============================================================================
# GET VAGUENESS SUMMARY TESTS
# =============================================================================


class TestGetVaguenessSummary:
    """Tests for get_vagueness_summary function."""

    @pytest.mark.unit
    def test_bypass_summary(self):
        """Test summary when bypassed."""
        result = VaguenessResult(
            is_vague=False, confidence=0.0, bypass_reason="Prefix bypass: '*'"
        )
        summary = get_vagueness_summary(result)
        assert "Bypass:" in summary

    @pytest.mark.unit
    def test_not_vague_summary(self):
        """Test summary when not vague."""
        result = VaguenessResult(is_vague=False, confidence=0.0)
        summary = get_vagueness_summary(result)
        assert "yeterince detaylı" in summary

    @pytest.mark.unit
    def test_vague_summary_with_reasons(self):
        """Test summary when vague with reasons."""
        result = VaguenessResult(
            is_vague=True, confidence=0.7, reasons=["Kısa prompt", "Belirsiz pattern"]
        )
        summary = get_vagueness_summary(result)
        assert "70%" in summary
        assert "Kısa prompt" in summary

    @pytest.mark.unit
    def test_vague_summary_with_domain(self):
        """Test summary with detected domain."""
        result = VaguenessResult(
            is_vague=True, confidence=0.5, detected_domain="fatura"
        )
        summary = get_vagueness_summary(result)
        assert "fatura" in summary

    @pytest.mark.unit
    def test_vague_summary_with_tech_layer(self):
        """Test summary with detected tech layer."""
        result = VaguenessResult(
            is_vague=True, confidence=0.5, detected_tech_layer="frontend"
        )
        summary = get_vagueness_summary(result)
        assert "frontend" in summary


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_unicode_handling(self):
        """Test handling of unicode characters."""
        result = detect_vagueness("üye kaydı oluştur ve bilgileri güncelle")
        assert isinstance(result, VaguenessResult)

    @pytest.mark.unit
    def test_emoji_in_prompt(self):
        """Test handling of emojis in prompt."""
        result = detect_vagueness("fix bug 🐛 in auth service 🔐")
        assert isinstance(result, VaguenessResult)

    @pytest.mark.unit
    def test_very_long_prompt(self):
        """Test handling of very long prompt."""
        long_prompt = "fix " + "word " * 500 + "in the service"
        result = detect_vagueness(long_prompt)
        assert isinstance(result, VaguenessResult)
        # Long prompt should not be vague due to word count
        assert result.is_vague is False or result.bypass_reason is not None

    @pytest.mark.unit
    def test_special_characters(self):
        """Test handling of special characters."""
        result = detect_vagueness("fix bug in auth.service.ts:45 @decorator")
        assert isinstance(result, VaguenessResult)

    @pytest.mark.unit
    def test_multiline_prompt(self):
        """Test handling of multiline prompt."""
        multiline = """Fix the following issues:
        1. Authentication bug
        2. Session timeout
        3. Token refresh"""
        result = detect_vagueness(multiline)
        assert isinstance(result, VaguenessResult)

    @pytest.mark.unit
    def test_none_config_uses_default(self):
        """Test that None config uses default configuration."""
        result = detect_vagueness("fix bug", None)
        assert isinstance(result, VaguenessResult)

    @pytest.mark.unit
    def test_empty_config_sections(self):
        """Test with empty configuration sections."""
        config = {
            "vagueness_detection": {},
            "bypass_rules": {},
            "question_categories": {},
        }
        result = detect_vagueness("fix bug", config)
        assert isinstance(result, VaguenessResult)
