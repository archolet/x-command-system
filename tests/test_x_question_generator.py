#!/usr/bin/env python3
"""
Tests for x_question_generator.py module.

Tests question generation based on vagueness detection results.
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_question_generator import (
    QuestionSet,
    generate_questions,
    get_domain_questions,
    get_tech_layer_questions,
    get_command_questions,
    get_common_questions,
    format_clarification_output,
)
from x_vagueness_detector import VaguenessResult


# =============================================================================
# TEST: QuestionSet Dataclass
# =============================================================================


class TestQuestionSet:
    """Tests for QuestionSet dataclass."""

    def test_empty_question_set(self):
        """Test empty QuestionSet creation."""
        qs = QuestionSet()
        assert qs.questions == []
        assert qs.header == ""
        assert qs.footer == ""
        assert qs.bypass_instruction == ""

    def test_question_set_with_values(self):
        """Test QuestionSet with provided values."""
        questions = ["Soru 1?", "Soru 2?"]
        qs = QuestionSet(
            questions=questions,
            header="## Sorular",
            footer="Bypass için: --force",
            bypass_instruction="--force ekle",
        )
        assert qs.questions == questions
        assert qs.header == "## Sorular"
        assert qs.footer == "Bypass için: --force"
        assert qs.bypass_instruction == "--force ekle"

    def test_format_output_empty(self):
        """Test format_output with no questions."""
        qs = QuestionSet()
        assert qs.format_output() == ""

    def test_format_output_with_questions(self):
        """Test format_output with questions."""
        qs = QuestionSet(
            questions=["Soru 1?", "Soru 2?", "Soru 3?"],
            header="## Test Header",
            footer="Test Footer",
        )
        output = qs.format_output()

        assert "## Test Header" in output
        assert "1. Soru 1?" in output
        assert "2. Soru 2?" in output
        assert "3. Soru 3?" in output
        assert "Test Footer" in output

    def test_format_output_numbering(self):
        """Test that questions are numbered correctly."""
        qs = QuestionSet(
            questions=["A?", "B?", "C?", "D?", "E?"],
            header="Header",
            footer="Footer",
        )
        output = qs.format_output()

        assert "1. A?" in output
        assert "2. B?" in output
        assert "3. C?" in output
        assert "4. D?" in output
        assert "5. E?" in output

    def test_to_dict(self):
        """Test to_dict serialization."""
        qs = QuestionSet(
            questions=["Q1?", "Q2?"],
            header="Header",
            footer="Footer",
            bypass_instruction="--force",
        )
        result = qs.to_dict()

        assert result["questions"] == ["Q1?", "Q2?"]
        assert result["header"] == "Header"
        assert result["footer"] == "Footer"
        assert result["bypass_instruction"] == "--force"
        assert result["count"] == 2

    def test_to_dict_empty(self):
        """Test to_dict with empty QuestionSet."""
        qs = QuestionSet()
        result = qs.to_dict()

        assert result["questions"] == []
        assert result["count"] == 0


# =============================================================================
# TEST: generate_questions
# =============================================================================


class TestGenerateQuestions:
    """Tests for generate_questions function."""

    @pytest.fixture
    def sample_config(self):
        """Sample configuration for testing."""
        return {
            "question_categories": {
                "erp_modules": {
                    "fatura": {
                        "keywords": ["fatura", "invoice"],
                        "questions": [
                            "Fatura türü?",
                            "Hangi kooperatif?",
                        ],
                    },
                    "stok": {
                        "keywords": ["stok", "inventory"],
                        "questions": [
                            "Stok işlemi türü?",
                            "Hangi lokasyon?",
                        ],
                    },
                },
                "technology": {
                    "frontend": {
                        "keywords": ["component", "ui"],
                        "questions": [
                            "Component türü?",
                            "State management gerekli mi?",
                        ],
                    },
                    "backend": {
                        "keywords": ["service", "api"],
                        "questions": [
                            "Hangi pattern?",
                            "Validation nerede?",
                        ],
                    },
                },
                "common": {
                    "scope": {
                        "question": "İşlemin kapsamı?",
                        "weight": 0.8,
                    },
                    "testing": {
                        "question": "Test yazılsın mı?",
                        "weight": 0.7,
                    },
                },
            },
            "output_format": {
                "header": "## 🤔 Sorular:",
                "footer": "Bypass için: --force",
                "max_questions": 6,
            },
        }

    def test_generate_questions_with_domain(self, sample_config):
        """Test question generation with detected domain."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.7,
            detected_domain="fatura",
        )

        result = generate_questions(vagueness_result, config=sample_config)

        assert isinstance(result, QuestionSet)
        assert "Fatura türü?" in result.questions
        assert "Hangi kooperatif?" in result.questions

    def test_generate_questions_with_tech_layer(self, sample_config):
        """Test question generation with detected tech layer."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.6,
            detected_tech_layer="frontend",
        )

        result = generate_questions(vagueness_result, config=sample_config)

        assert isinstance(result, QuestionSet)
        assert "Component türü?" in result.questions
        assert "State management gerekli mi?" in result.questions

    def test_generate_questions_with_command(self, sample_config):
        """Test question generation with command."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.5,
        )

        result = generate_questions(
            vagueness_result, command="dotnet", config=sample_config
        )

        assert isinstance(result, QuestionSet)
        # Should include default command questions for dotnet
        assert any(
            "proje" in q.lower() or "solution" in q.lower() for q in result.questions
        )

    def test_generate_questions_max_limit(self, sample_config):
        """Test that questions are limited to max_questions."""
        # Set up vagueness result with both domain and tech layer
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.9,
            detected_domain="fatura",
            detected_tech_layer="frontend",
        )

        result = generate_questions(
            vagueness_result, command="dotnet", config=sample_config
        )

        # Should not exceed max_questions (6)
        assert len(result.questions) <= 6

    def test_generate_questions_no_duplicates(self, sample_config):
        """Test that duplicate questions are filtered."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.8,
            detected_domain="fatura",
            detected_tech_layer="backend",
        )

        result = generate_questions(vagueness_result, config=sample_config)

        # Check no duplicates
        assert len(result.questions) == len(set(result.questions))

    def test_generate_questions_header_footer(self, sample_config):
        """Test that header and footer are set from config."""
        vagueness_result = VaguenessResult(is_vague=True, confidence=0.5)

        result = generate_questions(vagueness_result, config=sample_config)

        assert result.header == "## 🤔 Sorular:"
        assert result.footer == "Bypass için: --force"

    def test_generate_questions_loads_config_if_none(self):
        """Test that config is loaded if not provided."""
        vagueness_result = VaguenessResult(is_vague=True, confidence=0.5)

        # Should not raise even without config
        result = generate_questions(vagueness_result)

        assert isinstance(result, QuestionSet)

    def test_generate_questions_common_questions_added(self, sample_config):
        """Test that common questions are added when room available."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.5,
            # No domain or tech layer, so common questions should fill
        )

        result = generate_questions(vagueness_result, config=sample_config)

        # Common questions should be included
        common_questions = ["İşlemin kapsamı?", "Test yazılsın mı?"]
        assert any(q in result.questions for q in common_questions)


# =============================================================================
# TEST: get_domain_questions
# =============================================================================


class TestGetDomainQuestions:
    """Tests for get_domain_questions function."""

    @pytest.fixture
    def config_with_domains(self):
        """Config with ERP domains."""
        return {
            "question_categories": {
                "erp_modules": {
                    "fatura": {
                        "keywords": ["fatura"],
                        "questions": ["Fatura türü?", "GİB entegrasyonu?"],
                    },
                    "uye": {
                        "keywords": ["üye"],
                        "questions": ["Üye işlemi türü?"],
                    },
                }
            }
        }

    def test_get_domain_questions_existing_domain(self, config_with_domains):
        """Test getting questions for existing domain."""
        result = get_domain_questions("fatura", config_with_domains)

        assert result == ["Fatura türü?", "GİB entegrasyonu?"]

    def test_get_domain_questions_nonexistent_domain(self, config_with_domains):
        """Test getting questions for nonexistent domain."""
        result = get_domain_questions("nonexistent", config_with_domains)

        assert result == []

    def test_get_domain_questions_empty_config(self):
        """Test with empty config."""
        result = get_domain_questions("fatura", {})

        assert result == []

    def test_get_domain_questions_no_questions_key(self):
        """Test when domain exists but has no questions key."""
        config = {
            "question_categories": {
                "erp_modules": {
                    "fatura": {
                        "keywords": ["fatura"],
                        # No "questions" key
                    }
                }
            }
        }
        result = get_domain_questions("fatura", config)

        assert result == []

    def test_get_domain_questions_invalid_domain_config(self):
        """Test when domain config is not a dict."""
        config = {
            "question_categories": {"erp_modules": {"fatura": "invalid"}}  # Not a dict
        }
        result = get_domain_questions("fatura", config)

        assert result == []


# =============================================================================
# TEST: get_tech_layer_questions
# =============================================================================


class TestGetTechLayerQuestions:
    """Tests for get_tech_layer_questions function."""

    @pytest.fixture
    def config_with_tech(self):
        """Config with technology layers."""
        return {
            "question_categories": {
                "technology": {
                    "frontend": {
                        "keywords": ["component"],
                        "questions": ["Component türü?", "Routing gerekli mi?"],
                    },
                    "backend": {
                        "keywords": ["service"],
                        "questions": ["Hangi pattern?"],
                    },
                    "database": {
                        "keywords": ["migration"],
                        "questions": ["Migration stratejisi?"],
                    },
                }
            }
        }

    def test_get_tech_layer_questions_existing_layer(self, config_with_tech):
        """Test getting questions for existing tech layer."""
        result = get_tech_layer_questions("frontend", config_with_tech)

        assert result == ["Component türü?", "Routing gerekli mi?"]

    def test_get_tech_layer_questions_backend(self, config_with_tech):
        """Test getting questions for backend layer."""
        result = get_tech_layer_questions("backend", config_with_tech)

        assert result == ["Hangi pattern?"]

    def test_get_tech_layer_questions_nonexistent(self, config_with_tech):
        """Test getting questions for nonexistent layer."""
        result = get_tech_layer_questions("devops", config_with_tech)

        assert result == []

    def test_get_tech_layer_questions_empty_config(self):
        """Test with empty config."""
        result = get_tech_layer_questions("frontend", {})

        assert result == []

    def test_get_tech_layer_questions_invalid_layer_config(self):
        """Test when layer config is not a dict."""
        config = {"question_categories": {"technology": {"frontend": "invalid"}}}
        result = get_tech_layer_questions("frontend", config)

        assert result == []


# =============================================================================
# TEST: get_command_questions
# =============================================================================


class TestGetCommandQuestions:
    """Tests for get_command_questions function."""

    def test_get_command_questions_dotnet(self):
        """Test getting questions for dotnet command."""
        result = get_command_questions("dotnet", {})

        # Should use default fallback
        assert "Hangi proje/solution?" in result
        assert "Dependency injection gerekli mi?" in result

    def test_get_command_questions_angular(self):
        """Test getting questions for angular command."""
        result = get_command_questions("angular", {})

        assert "Hangi module'e eklenecek?" in result
        assert "Routing gerekli mi?" in result

    def test_get_command_questions_test(self):
        """Test getting questions for test command."""
        result = get_command_questions("test", {})

        assert "Test türü? (Unit/Integration/E2E)" in result
        assert "Hangi framework?" in result

    def test_get_command_questions_design(self):
        """Test getting questions for design command."""
        result = get_command_questions("design", {})

        assert "Scope? (Component/Feature/System)" in result

    def test_get_command_questions_analyze(self):
        """Test getting questions for analyze command."""
        result = get_command_questions("analyze", {})

        assert any("Analiz" in q for q in result)

    def test_get_command_questions_research(self):
        """Test getting questions for research command."""
        result = get_command_questions("research", {})

        assert any("Araştırma" in q for q in result)

    def test_get_command_questions_unknown(self):
        """Test getting questions for unknown command."""
        result = get_command_questions("unknown_command", {})

        assert result == []

    def test_get_command_questions_from_config(self):
        """Test getting questions from config."""
        config = {
            "command_questions": {
                "custom": ["Custom question 1?", "Custom question 2?"]
            }
        }
        result = get_command_questions("custom", config)

        assert result == ["Custom question 1?", "Custom question 2?"]

    def test_get_command_questions_config_not_list(self):
        """Test when config value is not a list."""
        config = {"command_questions": {"custom": "not a list"}}
        result = get_command_questions("custom", config)

        # Should fall back to default (which returns empty for unknown)
        assert result == []


# =============================================================================
# TEST: get_common_questions
# =============================================================================


class TestGetCommonQuestions:
    """Tests for get_common_questions function."""

    @pytest.fixture
    def config_with_common(self):
        """Config with common questions."""
        return {
            "question_categories": {
                "common": {
                    "scope": {
                        "question": "Scope sorusu?",
                        "weight": 0.9,
                    },
                    "testing": {
                        "question": "Test sorusu?",
                        "weight": 0.7,
                    },
                    "documentation": {
                        "question": "Dokümantasyon sorusu?",
                        "weight": 0.5,
                    },
                }
            }
        }

    def test_get_common_questions_returns_questions(self, config_with_common):
        """Test that common questions are returned."""
        result = get_common_questions(config_with_common)

        assert "Scope sorusu?" in result
        assert "Test sorusu?" in result
        assert "Dokümantasyon sorusu?" in result

    def test_get_common_questions_sorted_by_weight(self, config_with_common):
        """Test that questions are sorted by weight descending."""
        result = get_common_questions(config_with_common)

        # Highest weight first
        assert result[0] == "Scope sorusu?"  # weight 0.9
        assert result[1] == "Test sorusu?"  # weight 0.7
        assert result[2] == "Dokümantasyon sorusu?"  # weight 0.5

    def test_get_common_questions_empty_config(self):
        """Test with empty config."""
        result = get_common_questions({})

        assert result == []

    def test_get_common_questions_no_question_key(self):
        """Test when common item has no question key."""
        config = {
            "question_categories": {
                "common": {
                    "item": {
                        "weight": 0.5,
                        # No "question" key
                    }
                }
            }
        }
        result = get_common_questions(config)

        assert result == []

    def test_get_common_questions_invalid_item_config(self):
        """Test when common item is not a dict."""
        config = {"question_categories": {"common": {"item": "invalid"}}}
        result = get_common_questions(config)

        assert result == []

    def test_get_common_questions_default_weight(self):
        """Test that default weight 0.5 is used."""
        config = {
            "question_categories": {
                "common": {
                    "high_weight": {
                        "question": "High?",
                        "weight": 0.9,
                    },
                    "no_weight": {
                        "question": "No weight?",
                        # No weight key, should default to 0.5
                    },
                }
            }
        }
        result = get_common_questions(config)

        # High weight should come first
        assert result[0] == "High?"


# =============================================================================
# TEST: format_clarification_output
# =============================================================================


class TestFormatClarificationOutput:
    """Tests for format_clarification_output function."""

    def test_format_output_basic(self):
        """Test basic output formatting."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.7,
        )
        question_set = QuestionSet(
            questions=["Soru 1?", "Soru 2?"],
            header="## 🤔 Sorular",
            footer="Bypass: --force",
        )

        output = format_clarification_output(vagueness_result, question_set)

        assert "## 🤔 Sorular" in output
        assert "1. Soru 1?" in output
        assert "2. Soru 2?" in output
        assert "Bypass: --force" in output

    def test_format_output_with_command(self):
        """Test output with command."""
        vagueness_result = VaguenessResult(is_vague=True, confidence=0.5)
        question_set = QuestionSet(
            questions=["Q?"],
            header="Header",
            footer="Footer",
        )

        output = format_clarification_output(
            vagueness_result, question_set, command="dotnet"
        )

        assert "**Komut**: /x:dotnet" in output

    def test_format_output_with_domain(self):
        """Test output with detected domain."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.6,
            detected_domain="fatura",
        )
        question_set = QuestionSet(
            questions=["Q?"],
            header="Header",
            footer="Footer",
        )

        output = format_clarification_output(vagueness_result, question_set)

        assert "**Tespit edilen domain**: fatura" in output

    def test_format_output_with_tech_layer(self):
        """Test output with detected tech layer."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.6,
            detected_tech_layer="frontend",
        )
        question_set = QuestionSet(
            questions=["Q?"],
            header="Header",
            footer="Footer",
        )

        output = format_clarification_output(vagueness_result, question_set)

        assert "**Tespit edilen katman**: frontend" in output

    def test_format_output_with_reasons(self):
        """Test output with vagueness reasons."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.8,
            reasons=["Kısa prompt", "Belirsiz pattern"],
        )
        question_set = QuestionSet(
            questions=["Q?"],
            header="Header",
            footer="Footer",
        )

        output = format_clarification_output(vagueness_result, question_set)

        assert "**Belirsizlik nedenleri**:" in output
        assert "Kısa prompt" in output
        assert "Belirsiz pattern" in output

    def test_format_output_no_questions(self):
        """Test output when no questions generated."""
        vagueness_result = VaguenessResult(is_vague=True, confidence=0.5)
        question_set = QuestionSet(
            questions=[],
            header="Header",
            footer="Footer",
        )

        output = format_clarification_output(vagueness_result, question_set)

        assert "_Soru üretilemedi" in output

    def test_format_output_all_fields(self):
        """Test output with all fields populated."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.9,
            reasons=["Reason 1", "Reason 2"],
            detected_domain="stok",
            detected_tech_layer="backend",
        )
        question_set = QuestionSet(
            questions=["Soru 1?", "Soru 2?", "Soru 3?"],
            header="## Test Header",
            footer="Test Footer",
        )

        output = format_clarification_output(
            vagueness_result, question_set, command="analyze"
        )

        # Check all sections present
        assert "## Test Header" in output
        assert "**Komut**: /x:analyze" in output
        assert "**Tespit edilen domain**: stok" in output
        assert "**Tespit edilen katman**: backend" in output
        assert "**Belirsizlik nedenleri**: Reason 1, Reason 2" in output
        assert "**Sorular:**" in output
        assert "1. Soru 1?" in output
        assert "2. Soru 2?" in output
        assert "3. Soru 3?" in output
        assert "Test Footer" in output

    def test_format_output_contains_separator(self):
        """Test that output contains separator before footer."""
        vagueness_result = VaguenessResult(is_vague=True, confidence=0.5)
        question_set = QuestionSet(
            questions=["Q?"],
            header="Header",
            footer="Footer",
        )

        output = format_clarification_output(vagueness_result, question_set)

        assert "---" in output


# =============================================================================
# TEST: Integration Tests
# =============================================================================


class TestIntegration:
    """Integration tests for question generator."""

    def test_full_flow_with_domain_detection(self):
        """Test full question generation flow with domain."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.7,
            reasons=["Kısa prompt (3 kelime < 8)"],
            detected_domain="fatura",
        )

        result = generate_questions(vagueness_result, command="dotnet")
        output = format_clarification_output(vagueness_result, result, command="dotnet")

        # Verify structure
        assert isinstance(result, QuestionSet)
        assert len(result.questions) > 0
        assert len(result.questions) <= 6

        # Verify output contains key elements
        assert "/x:dotnet" in output
        assert "fatura" in output
        assert "Kısa prompt" in output

    def test_full_flow_minimal_vagueness(self):
        """Test flow with minimal vagueness result."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.3,
        )

        result = generate_questions(vagueness_result)
        output = format_clarification_output(vagueness_result, result)

        assert isinstance(result, QuestionSet)
        assert isinstance(output, str)

    def test_question_priority_order(self):
        """Test that questions follow priority order."""
        config = {
            "question_categories": {
                "erp_modules": {
                    "fatura": {
                        "keywords": ["fatura"],
                        "questions": ["Domain Q1?", "Domain Q2?"],
                    }
                },
                "technology": {
                    "frontend": {
                        "keywords": ["ui"],
                        "questions": ["Tech Q1?", "Tech Q2?"],
                    }
                },
                "common": {
                    "scope": {
                        "question": "Common Q?",
                        "weight": 0.5,
                    }
                },
            },
            "output_format": {
                "header": "Header",
                "footer": "Footer",
                "max_questions": 4,
            },
        }

        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.8,
            detected_domain="fatura",
            detected_tech_layer="frontend",
        )

        result = generate_questions(vagueness_result, command="dotnet", config=config)

        # Domain questions should come first
        assert result.questions[0] == "Domain Q1?"
        assert result.questions[1] == "Domain Q2?"

    def test_serialization_roundtrip(self):
        """Test that QuestionSet can be serialized and used."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.6,
            detected_domain="stok",
        )

        result = generate_questions(vagueness_result)
        dict_form = result.to_dict()

        # Verify dict is JSON-serializable (basic check)
        import json

        json_str = json.dumps(dict_form)
        parsed = json.loads(json_str)

        assert parsed["count"] == len(result.questions)
        assert parsed["questions"] == result.questions


# =============================================================================
# TEST: Edge Cases
# =============================================================================


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_none_values_in_vagueness_result(self):
        """Test with None values in vagueness result."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.5,
            detected_domain=None,
            detected_tech_layer=None,
        )

        result = generate_questions(vagueness_result)
        output = format_clarification_output(vagueness_result, result)

        assert isinstance(result, QuestionSet)
        # Should not contain "None" as text
        assert "None" not in output or "None" in output.split(":")[-1]

    def test_empty_reasons_list(self):
        """Test with empty reasons list."""
        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.5,
            reasons=[],
        )

        result = generate_questions(vagueness_result)
        output = format_clarification_output(vagueness_result, result)

        # Should not have reasons section
        assert "**Belirsizlik nedenleri**" not in output

    def test_unicode_in_questions(self):
        """Test handling of Unicode characters."""
        config = {
            "question_categories": {
                "erp_modules": {
                    "test": {
                        "keywords": ["test"],
                        "questions": ["Türkçe soru? ğüşıöç", "日本語?"],
                    }
                },
                "technology": {},
                "common": {},
            },
            "output_format": {
                "header": "## 🤔 Sorular",
                "footer": "Footer",
                "max_questions": 6,
            },
        }

        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.5,
            detected_domain="test",
        )

        result = generate_questions(vagueness_result, config=config)
        output = format_clarification_output(vagueness_result, result)

        assert "ğüşıöç" in output
        assert "日本語" in output

    def test_very_long_question(self):
        """Test handling of very long questions."""
        long_question = "Bu çok uzun bir soru mu?" * 50
        config = {
            "question_categories": {
                "erp_modules": {
                    "test": {
                        "keywords": ["test"],
                        "questions": [long_question],
                    }
                },
                "technology": {},
                "common": {},
            },
            "output_format": {
                "header": "Header",
                "footer": "Footer",
                "max_questions": 6,
            },
        }

        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.5,
            detected_domain="test",
        )

        result = generate_questions(vagueness_result, config=config)

        assert long_question in result.questions

    def test_special_characters_in_command(self):
        """Test handling of special characters in command."""
        vagueness_result = VaguenessResult(is_vague=True, confidence=0.5)
        question_set = QuestionSet(
            questions=["Q?"],
            header="Header",
            footer="Footer",
        )

        # Test with various special characters
        for cmd in ["test-cmd", "test_cmd", "test.cmd"]:
            output = format_clarification_output(
                vagueness_result, question_set, command=cmd
            )
            assert f"/x:{cmd}" in output

    def test_max_questions_zero(self):
        """Test when max_questions is set to 0."""
        config = {
            "question_categories": {
                "erp_modules": {
                    "test": {
                        "keywords": ["test"],
                        "questions": ["Q1?", "Q2?"],
                    }
                },
                "technology": {},
                "common": {},
            },
            "output_format": {
                "header": "Header",
                "footer": "Footer",
                "max_questions": 0,
            },
        }

        vagueness_result = VaguenessResult(
            is_vague=True,
            confidence=0.5,
            detected_domain="test",
        )

        result = generate_questions(vagueness_result, config=config)

        # Should return empty questions list
        assert result.questions == []

    def test_config_missing_output_format(self):
        """Test when output_format section is missing."""
        config = {
            "question_categories": {
                "erp_modules": {},
                "technology": {},
                "common": {},
            },
            # No output_format
        }

        vagueness_result = VaguenessResult(is_vague=True, confidence=0.5)

        result = generate_questions(vagueness_result, config=config)

        # Should use defaults
        assert isinstance(result, QuestionSet)
        assert result.header  # Should have default header
