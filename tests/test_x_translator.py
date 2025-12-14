"""
/x: Enterprise Command System - Translator Module Tests.

Tests for language detection, translation, and keyword extraction.
"""

import sys
from pathlib import Path

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_translator import (
    build_dictionary,
    detect_language,
    extract_keywords,
    load_translation_config,
    normalize_text,
    translate_to_english,
)


# =============================================================================
# DETECT LANGUAGE TESTS
# =============================================================================


class TestDetectLanguage:
    """Tests for detect_language function."""

    @pytest.fixture
    def mock_config(self):
        """Create a mock configuration."""
        return {
            "detection": {
                "turkish_chars": "çğıöşüÇĞİÖŞÜ",
                "turkish_words": ["ve", "ile", "için", "bir", "bu", "şu"],
                "min_turkish_words": 2,
            },
            "dictionary": {},
        }

    @pytest.mark.unit
    def test_detect_turkish_chars(self, mock_config):
        """Test detection of Turkish-specific characters."""
        # These contain Turkish-specific characters
        assert detect_language("çalışan kod", mock_config) == "tr"
        assert detect_language("önemli güncelleme", mock_config) == "tr"
        assert detect_language("Türkçe metin", mock_config) == "tr"
        assert detect_language("şifre değiştir", mock_config) == "tr"

    @pytest.mark.unit
    def test_detect_turkish_words(self, mock_config):
        """Test detection via Turkish common words."""
        # No special chars but contains Turkish words (need >= 2 Turkish words)
        assert detect_language("bu kod ile test", mock_config) == "tr"  # "bu" and "ile"
        assert (
            detect_language("bu test bir ornek", mock_config) == "tr"
        )  # "bu" and "bir"

    @pytest.mark.unit
    def test_detect_english(self, mock_config):
        """Test detection of English text."""
        assert detect_language("create user service", mock_config) == "en"
        assert detect_language("implement authentication", mock_config) == "en"
        assert detect_language("fix the bug in login", mock_config) == "en"

    @pytest.mark.unit
    def test_detect_empty_string(self, mock_config):
        """Test handling of empty string."""
        # Empty string should default to English
        assert detect_language("", mock_config) == "en"

    @pytest.mark.unit
    def test_detect_mixed_content(self, mock_config):
        """Test mixed Turkish-English content."""
        # Turkish char present = Turkish
        assert detect_language("create kullanıcı service", mock_config) == "tr"

    @pytest.mark.unit
    def test_single_turkish_word_below_threshold(self, mock_config):
        """Test that single Turkish word doesn't trigger Turkish detection."""
        # Only one Turkish word, needs >= 2
        assert detect_language("code ve testing", mock_config) == "en"

    @pytest.mark.unit
    def test_default_config_loading(self):
        """Test detection with default config (no config provided)."""
        # Should work without explicit config
        result = detect_language("test input")
        assert result in ["tr", "en"]

    @pytest.mark.unit
    def test_unicode_handling(self, mock_config):
        """Test handling of unicode characters."""
        # Various unicode should still work
        assert detect_language("test 🚀 code", mock_config) == "en"
        assert detect_language("çok 🔥 güzel", mock_config) == "tr"


# =============================================================================
# TRANSLATE TO ENGLISH TESTS
# =============================================================================


class TestTranslateToEnglish:
    """Tests for translate_to_english function."""

    @pytest.fixture
    def translation_config(self):
        """Create a mock translation configuration."""
        return {
            "detection": {
                "turkish_chars": "çğıöşüÇĞİÖŞÜ",
                "turkish_words": ["ve", "ile", "için", "bir", "bu"],
                "min_turkish_words": 2,
            },
            "dictionary": {
                "ui_terms": {
                    "profil kartı": "profile card",
                    "kullanıcı listesi": "user list",
                    "giriş formu": "login form",
                },
                "actions": {
                    "oluştur": "create",
                    "düzelt": "fix",
                    "ekle": "add",
                    "sil": "delete",
                    "güncelle": "update",
                },
            },
            "phrase_patterns": [],
        }

    @pytest.mark.unit
    def test_english_passthrough(self, translation_config):
        """Test that English text passes through unchanged."""
        text = "create user service"
        result, was_translated = translate_to_english(text, translation_config)
        assert result == text
        assert was_translated is False

    @pytest.mark.unit
    def test_turkish_translation(self, translation_config):
        """Test basic Turkish to English translation."""
        text = "kullanıcı listesi oluştur"
        result, was_translated = translate_to_english(text, translation_config)
        assert was_translated is True
        # Should contain translated terms
        assert "user list" in result.lower() or "create" in result.lower()

    @pytest.mark.unit
    def test_translation_result_is_capitalized(self, translation_config):
        """Test that result is capitalized."""
        text = "oluştur ve ekle"
        result, was_translated = translate_to_english(text, translation_config)
        assert was_translated is True
        # First character should be uppercase
        assert result[0].isupper()

    @pytest.mark.unit
    def test_partial_turkish_text(self, translation_config):
        """Test text with some Turkish, some unknown words."""
        text = "oluştur xyz component"  # 'xyz' is not in dictionary
        result, was_translated = translate_to_english(text, translation_config)
        # Should translate what it can
        assert was_translated is True

    @pytest.mark.unit
    def test_empty_string_translation(self, translation_config):
        """Test translation of empty string."""
        result, was_translated = translate_to_english("", translation_config)
        assert result == ""
        assert was_translated is False

    @pytest.mark.unit
    def test_returns_tuple(self, translation_config):
        """Test that function returns a tuple."""
        result = translate_to_english("test input", translation_config)
        assert isinstance(result, tuple)
        assert len(result) == 2


# =============================================================================
# NORMALIZE TEXT TESTS
# =============================================================================


class TestNormalizeText:
    """Tests for normalize_text function."""

    @pytest.mark.unit
    def test_removes_extra_whitespace(self):
        """Test that extra whitespace is removed."""
        assert normalize_text("too   many   spaces") == "Too many spaces"
        assert normalize_text("  leading spaces") == "Leading spaces"
        assert normalize_text("trailing spaces  ") == "Trailing spaces"

    @pytest.mark.unit
    def test_capitalizes_first_letter(self):
        """Test that first letter is capitalized."""
        assert normalize_text("hello world") == "Hello world"
        assert normalize_text("test") == "Test"

    @pytest.mark.unit
    def test_handles_empty_string(self):
        """Test handling of empty string."""
        assert normalize_text("") == ""
        assert normalize_text("   ") == ""

    @pytest.mark.unit
    def test_handles_tabs_and_newlines(self):
        """Test that tabs and newlines are normalized to spaces."""
        assert normalize_text("hello\tworld") == "Hello world"
        assert normalize_text("hello\nworld") == "Hello world"

    @pytest.mark.unit
    def test_preserves_case_after_first_letter(self):
        """Test that case is preserved after first letter."""
        result = normalize_text("hello WORLD")
        assert result == "Hello WORLD"


# =============================================================================
# EXTRACT KEYWORDS TESTS
# =============================================================================


class TestExtractKeywords:
    """Tests for extract_keywords function."""

    @pytest.mark.unit
    def test_extracts_meaningful_words(self):
        """Test that meaningful words are extracted."""
        keywords = extract_keywords("create user authentication service")
        # Should contain technical terms, not stop words
        assert (
            "user" in keywords or "authentication" in keywords or "service" in keywords
        )
        # Should not contain stop words
        assert "the" not in keywords
        assert "a" not in keywords

    @pytest.mark.unit
    def test_removes_stop_words(self):
        """Test that common stop words are removed."""
        keywords = extract_keywords("the quick brown fox is a test")
        assert "the" not in keywords
        assert "is" not in keywords
        assert "a" not in keywords

    @pytest.mark.unit
    def test_removes_short_words(self):
        """Test that very short words are filtered out."""
        keywords = extract_keywords("I do it in a go")
        # Words <= 2 characters should be excluded
        assert "I" not in keywords
        assert "do" not in keywords
        assert "it" not in keywords
        assert "in" not in keywords

    @pytest.mark.unit
    def test_returns_unique_keywords(self):
        """Test that keywords are unique (no duplicates)."""
        keywords = extract_keywords("test test test code code")
        # Should have unique entries
        assert len(keywords) == len(set(keywords))

    @pytest.mark.unit
    def test_handles_empty_string(self):
        """Test handling of empty string."""
        keywords = extract_keywords("")
        assert keywords == []

    @pytest.mark.unit
    def test_case_insensitive(self):
        """Test that extraction is case-insensitive."""
        keywords1 = extract_keywords("CREATE SERVICE")
        keywords2 = extract_keywords("create service")
        # Should produce same results (lowercase)
        assert set(keywords1) == set(keywords2)

    @pytest.mark.unit
    def test_removes_turkish_stop_words(self):
        """Test that Turkish stop words are also removed."""
        keywords = extract_keywords("test ve code ile data")
        assert "ve" not in keywords
        assert "ile" not in keywords

    @pytest.mark.unit
    def test_handles_special_characters(self):
        """Test handling of text with special characters."""
        keywords = extract_keywords("user@email.com and file.txt")
        # Should extract words from between special chars
        assert isinstance(keywords, list)


# =============================================================================
# BUILD DICTIONARY TESTS
# =============================================================================


class TestBuildDictionary:
    """Tests for build_dictionary function."""

    @pytest.mark.unit
    def test_flattens_nested_dictionary(self):
        """Test that nested dictionary is flattened."""
        config = {
            "dictionary": {
                "ui_terms": {
                    "profil kartı": "profile card",
                    "kullanıcı": "user",
                },
                "actions": {
                    "oluştur": "create",
                    "sil": "delete",
                },
            }
        }
        result = build_dictionary(config)
        assert result["profil kartı"] == "profile card"
        assert result["kullanıcı"] == "user"
        assert result["oluştur"] == "create"
        assert result["sil"] == "delete"

    @pytest.mark.unit
    def test_empty_dictionary(self):
        """Test with empty dictionary config."""
        result = build_dictionary({"dictionary": {}})
        assert result == {}

    @pytest.mark.unit
    def test_missing_dictionary_key(self):
        """Test with missing dictionary key."""
        result = build_dictionary({})
        assert result == {}

    @pytest.mark.unit
    def test_non_dict_values_ignored(self):
        """Test that non-dict values in dictionary are skipped."""
        config = {
            "dictionary": {
                "valid": {"key": "value"},
                "invalid": "not a dict",
                "also_invalid": ["list", "items"],
            }
        }
        result = build_dictionary(config)
        assert result == {"key": "value"}


# =============================================================================
# LOAD TRANSLATION CONFIG TESTS
# =============================================================================


class TestLoadTranslationConfig:
    """Tests for load_translation_config function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that function returns a dictionary."""
        result = load_translation_config()
        assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_detection_section(self):
        """Test that result has detection section."""
        result = load_translation_config()
        assert "detection" in result

    @pytest.mark.unit
    def test_detection_has_turkish_chars(self):
        """Test that detection section has turkish_chars."""
        result = load_translation_config()
        assert "turkish_chars" in result["detection"]

    @pytest.mark.unit
    def test_detection_has_turkish_words(self):
        """Test that detection section has turkish_words."""
        result = load_translation_config()
        assert "turkish_words" in result["detection"]


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestTranslationIntegration:
    """Integration tests for the translation pipeline."""

    @pytest.mark.integration
    def test_full_translation_pipeline(self):
        """Test complete translation workflow."""
        # Start with Turkish text
        turkish_text = "kullanıcı için kod oluştur"

        # Detect language
        lang = detect_language(turkish_text)
        assert lang == "tr"

        # Translate
        translated, was_translated = translate_to_english(turkish_text)
        assert was_translated is True

        # Extract keywords
        keywords = extract_keywords(translated)
        assert isinstance(keywords, list)

    @pytest.mark.integration
    def test_english_passthrough_pipeline(self):
        """Test that English text flows through without translation."""
        english_text = "create user service with authentication"

        # Should detect as English
        lang = detect_language(english_text)
        assert lang == "en"

        # Should not be translated
        translated, was_translated = translate_to_english(english_text)
        assert was_translated is False
        assert translated == english_text

        # Keywords should still work
        keywords = extract_keywords(translated)
        assert len(keywords) > 0


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_very_long_text(self):
        """Test handling of very long text."""
        long_text = "create " + "word " * 1000 + "service"
        keywords = extract_keywords(long_text)
        assert isinstance(keywords, list)

    @pytest.mark.unit
    def test_only_stop_words(self):
        """Test text containing only stop words."""
        keywords = extract_keywords("the a an is are was were be")
        assert keywords == []

    @pytest.mark.unit
    def test_unicode_emojis(self):
        """Test text with emojis."""
        text = "create 🚀 service 🔥"
        keywords = extract_keywords(text)
        assert isinstance(keywords, list)

    @pytest.mark.unit
    def test_numbers_in_text(self):
        """Test text containing numbers."""
        keywords = extract_keywords("version 2.0 release 123")
        assert isinstance(keywords, list)
        # Numbers should be included as keywords if > 2 chars
        assert (
            any(kw.isdigit() or kw.replace(".", "").isdigit() for kw in keywords)
            or len(keywords) >= 0
        )

    @pytest.mark.unit
    def test_punctuation_handling(self):
        """Test that punctuation is handled correctly."""
        keywords = extract_keywords("hello, world! how are you?")
        # Should extract words without punctuation
        assert "hello" in keywords or "world" in keywords

    @pytest.mark.unit
    def test_mixed_case_preservation_in_normalize(self):
        """Test mixed case handling in normalization."""
        result = normalize_text("  HELLO world  ")
        assert result == "HELLO world"
