#!/usr/bin/env python3
"""
/x: Enterprise Command System - Turkish to English Translation Module
Handles language detection and technical term translation.
"""

import re
from pathlib import Path
from typing import Optional, Tuple
import yaml


def load_translation_config() -> dict:
    """Load translation configuration from YAML file."""
    # Try multiple locations
    locations = [
        Path(__file__).parent.parent / "config" / "translation.yaml",  # Development
        Path.home() / ".claude" / "config" / "x" / "translation.yaml",  # Production
    ]

    for config_path in locations:
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)

    # Return minimal default if no config found
    return {
        "detection": {
            "turkish_chars": "çğıöşüÇĞİÖŞÜ",
            "turkish_words": ["ve", "ile", "için", "bir", "bu"],
            "min_turkish_words": 2,
        },
        "dictionary": {},
    }


def detect_language(text: str, config: Optional[dict] = None) -> str:
    """
    Detect if text is Turkish or English.

    Args:
        text: Input text to analyze
        config: Optional translation config

    Returns:
        "tr" for Turkish, "en" for English
    """
    if config is None:
        config = load_translation_config()

    detection = config.get("detection", {})

    # Check for Turkish-specific characters
    turkish_chars = set(detection.get("turkish_chars", "çğıöşüÇĞİÖŞÜ"))
    if any(c in turkish_chars for c in text):
        return "tr"

    # Check for Turkish words
    turkish_words = set(detection.get("turkish_words", []))
    words = text.lower().split()
    turkish_count = sum(1 for w in words if w in turkish_words)

    min_words = detection.get("min_turkish_words", 2)
    return "tr" if turkish_count >= min_words else "en"


def build_dictionary(config: dict) -> dict:
    """Build a flat dictionary from nested config."""
    flat_dict = {}
    dictionary = config.get("dictionary", {})

    for category, terms in dictionary.items():
        if isinstance(terms, dict):
            flat_dict.update(terms)

    return flat_dict


def translate_to_english(
    prompt: str, config: Optional[dict] = None
) -> Tuple[str, bool]:
    """
    Translate Turkish prompt to English.

    Args:
        prompt: Input prompt (Turkish or English)
        config: Optional translation config

    Returns:
        Tuple of (translated_text, was_translated)
    """
    if config is None:
        config = load_translation_config()

    # Check if already English
    if detect_language(prompt, config) == "en":
        return prompt, False

    # Build flat dictionary
    dictionary = build_dictionary(config)

    # Sort by length (longest first) to avoid partial replacements
    sorted_terms = sorted(dictionary.keys(), key=len, reverse=True)

    result = prompt.lower()

    # Replace known technical terms
    for turkish_term in sorted_terms:
        english_term = dictionary[turkish_term]
        # Use word boundaries to avoid partial matches
        pattern = r"\b" + re.escape(turkish_term) + r"\b"
        result = re.sub(pattern, english_term, result, flags=re.IGNORECASE)

    # Apply phrase patterns if available
    phrase_patterns = config.get("phrase_patterns", [])
    for pattern_config in phrase_patterns:
        pattern = pattern_config.get("pattern", "")
        replacement = pattern_config.get("replacement", "")
        if pattern and replacement:
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)

    # Clean up and normalize
    result = normalize_text(result)

    return result, True


def normalize_text(text: str) -> str:
    """Normalize translated text for consistency."""
    # Remove extra whitespace
    text = re.sub(r"\s+", " ", text).strip()

    # Capitalize first letter
    if text:
        text = text[0].upper() + text[1:]

    return text


def extract_keywords(text: str) -> list:
    """Extract important keywords from text for analysis."""
    # Remove common words
    stop_words = {
        "a",
        "an",
        "the",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "have",
        "has",
        "had",
        "do",
        "does",
        "did",
        "will",
        "would",
        "could",
        "should",
        "may",
        "might",
        "must",
        "shall",
        "can",
        "need",
        "dare",
        "ought",
        "used",
        "to",
        "of",
        "in",
        "for",
        "on",
        "with",
        "at",
        "by",
        "from",
        "as",
        "into",
        "through",
        "during",
        "before",
        "after",
        "above",
        "below",
        "between",
        "under",
        "again",
        "further",
        "then",
        "once",
        "here",
        "there",
        "when",
        "where",
        "why",
        "how",
        "all",
        "each",
        "few",
        "more",
        "most",
        "other",
        "some",
        "such",
        "no",
        "nor",
        "not",
        "only",
        "own",
        "same",
        "so",
        "than",
        "too",
        "very",
        "just",
        "and",
        "but",
        "if",
        "or",
        "because",
        "this",
        "that",
        "these",
        "those",
        "i",
        "me",
        "my",
        "myself",
        "ve",
        "ile",
        "için",
        "bir",
        "bu",
        "şu",
        "olan",
        "gibi",
    }

    words = re.findall(r"\b\w+\b", text.lower())
    keywords = [w for w in words if w not in stop_words and len(w) > 2]

    return list(set(keywords))


# CLI interface for testing
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        test_prompt = " ".join(sys.argv[1:])
    else:
        test_prompt = "profil kartı oluştur ve kullanıcı listesi ekle"

    print(f"Input: {test_prompt}")
    print(f"Language: {detect_language(test_prompt)}")

    translated, was_translated = translate_to_english(test_prompt)
    print(f"Output: {translated}")
    print(f"Was translated: {was_translated}")
    print(f"Keywords: {extract_keywords(translated)}")
