#!/usr/bin/env python3
"""
/x: Enterprise Command System - Vagueness Detection Module.

Analyzes prompts to detect vagueness and determine if clarification is needed.
Part of Phase 0 (Clarification) in the /x: pipeline.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class VaguenessResult:
    """Result of vagueness detection analysis."""

    is_vague: bool
    confidence: float  # 0.0 - 1.0
    reasons: list[str] = field(default_factory=list)
    detected_domain: str | None = None
    detected_tech_layer: str | None = None
    bypass_reason: str | None = None


def load_question_config(config_path: Path | None = None) -> dict[str, Any]:
    """
    Load question configuration from YAML file.

    Args:
        config_path: Optional path to config file. Defaults to config/x_question_config.yaml

    Returns:
        Configuration dictionary
    """
    if config_path is None:
        config_path = Path(__file__).parent.parent / "config" / "x_question_config.yaml"

    if not config_path.exists():
        return get_default_config()

    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_default_config() -> dict[str, Any]:
    """Return default configuration if file not found."""
    return {
        "vagueness_detection": {
            "min_word_count": 8,
            "min_char_count": 30,
            "vague_patterns": [
                r"^düzelt$|^fix$",
                r"^ekle$|^add$",
                r"^yap$|^do$|^make$",
            ],
            "clear_indicators": [
                r"\w+\.(cs|ts|tsx|razor|html|py|js)\b",
                r"line\s+\d+",
            ],
        },
        "bypass_rules": {
            "prefixes": ["*", "/", "#", "!"],
            "flags": ["--force", "-f", "--yq", "--no-questions"],
            "keywords": ["CLAUDE.md", ".csproj", "package.json"],
        },
        "question_categories": {
            "erp_modules": {},
            "technology": {},
            "common": {},
        },
    }


def check_bypass_rules(prompt: str, config: dict[str, Any]) -> str | None:
    """
    Check if prompt should bypass vagueness detection.

    Args:
        prompt: The user prompt to check
        config: Configuration dictionary

    Returns:
        Bypass reason if should bypass, None otherwise
    """
    bypass = config.get("bypass_rules", {})
    stripped_prompt = prompt.strip()

    # Check prefixes
    for prefix in bypass.get("prefixes", []):
        if stripped_prompt.startswith(prefix):
            return f"Prefix bypass: '{prefix}'"

    # Check flags anywhere in prompt
    for flag in bypass.get("flags", []):
        if flag in prompt:
            return f"Flag bypass: '{flag}'"

    # Check keywords (case-insensitive)
    prompt_lower = prompt.lower()
    for keyword in bypass.get("keywords", []):
        if keyword.lower() in prompt_lower:
            return f"Keyword bypass: '{keyword}'"

    return None


def check_clear_indicators(prompt: str, config: dict[str, Any]) -> bool:
    """
    Check if prompt contains clear indicators (file paths, line numbers, etc.).

    These indicate that the prompt has sufficient detail.

    Args:
        prompt: The user prompt to check
        config: Configuration dictionary

    Returns:
        True if clear indicators found, False otherwise
    """
    detection = config.get("vagueness_detection", {})
    clear_indicators = detection.get("clear_indicators", [])

    for pattern in clear_indicators:
        try:
            if re.search(pattern, prompt, re.IGNORECASE):
                return True
        except re.error:
            # Invalid regex pattern, skip it
            continue

    return False


def check_vague_patterns(
    prompt: str, config: dict[str, Any]
) -> tuple[bool, str | None]:
    """
    Check if prompt matches any vague patterns.

    Args:
        prompt: The user prompt to check
        config: Configuration dictionary

    Returns:
        Tuple of (matches_vague_pattern, matched_pattern)
    """
    detection = config.get("vagueness_detection", {})
    vague_patterns = detection.get("vague_patterns", [])

    stripped_prompt = prompt.strip()

    for pattern in vague_patterns:
        try:
            if re.match(pattern, stripped_prompt, re.IGNORECASE):
                return True, pattern
        except re.error:
            # Invalid regex pattern, skip it
            continue

    return False, None


def detect_domain(prompt: str, config: dict[str, Any]) -> str | None:
    """
    Detect ERP domain from prompt keywords.

    Args:
        prompt: The user prompt to analyze
        config: Configuration dictionary

    Returns:
        Detected domain name or None
    """
    categories = config.get("question_categories", {})
    erp_modules = categories.get("erp_modules", {})

    prompt_lower = prompt.lower()

    for domain, domain_config in erp_modules.items():
        if not isinstance(domain_config, dict):
            continue
        keywords = domain_config.get("keywords", [])
        for keyword in keywords:
            if keyword.lower() in prompt_lower:
                return domain

    return None


def detect_tech_layer(prompt: str, config: dict[str, Any]) -> str | None:
    """
    Detect technology layer from prompt keywords.

    Args:
        prompt: The user prompt to analyze
        config: Configuration dictionary

    Returns:
        Detected tech layer name or None
    """
    categories = config.get("question_categories", {})
    technology = categories.get("technology", {})

    prompt_lower = prompt.lower()

    for layer, layer_config in technology.items():
        if not isinstance(layer_config, dict):
            continue
        keywords = layer_config.get("keywords", [])
        for keyword in keywords:
            if keyword.lower() in prompt_lower:
                return layer

    return None


def detect_vagueness(
    prompt: str, config: dict[str, Any] | None = None
) -> VaguenessResult:
    """
    Detect if a prompt is vague and needs clarification.

    This is the main entry point for vagueness detection.

    Args:
        prompt: The user prompt to analyze
        config: Optional configuration dict (loads from file if None)

    Returns:
        VaguenessResult with detection details
    """
    if config is None:
        config = load_question_config()

    result = VaguenessResult(is_vague=False, confidence=0.0)

    # Empty prompt handling
    if not prompt or not prompt.strip():
        result.is_vague = True
        result.confidence = 1.0
        result.reasons.append("Boş prompt")
        return result

    # Check bypass rules first - these override everything
    bypass_reason = check_bypass_rules(prompt, config)
    if bypass_reason:
        result.bypass_reason = bypass_reason
        return result

    # Check clear indicators - these override vagueness detection
    if check_clear_indicators(prompt, config):
        result.bypass_reason = "Clear indicators detected"
        return result

    detection = config.get("vagueness_detection", {})
    vagueness_score = 0.0

    # Check word count
    words = prompt.split()
    min_words = detection.get("min_word_count", 8)
    if len(words) < min_words:
        vagueness_score += 0.3
        result.reasons.append(f"Kısa prompt ({len(words)} kelime < {min_words})")

    # Check character count
    min_chars = detection.get("min_char_count", 30)
    prompt_len = len(prompt.strip())
    if prompt_len < min_chars:
        vagueness_score += 0.2
        result.reasons.append(f"Çok kısa ({prompt_len} karakter < {min_chars})")

    # Check vague patterns
    matches_vague, matched_pattern = check_vague_patterns(prompt, config)
    if matches_vague:
        vagueness_score += 0.4
        result.reasons.append(f"Belirsiz pattern eşleşti")

    # Detect domain and tech layer for context
    result.detected_domain = detect_domain(prompt, config)
    result.detected_tech_layer = detect_tech_layer(prompt, config)

    # Set final result
    result.confidence = min(vagueness_score, 1.0)
    result.is_vague = vagueness_score >= 0.3

    return result


def get_vagueness_summary(result: VaguenessResult) -> str:
    """
    Get a human-readable summary of vagueness detection result.

    Args:
        result: VaguenessResult to summarize

    Returns:
        Summary string
    """
    if result.bypass_reason:
        return f"Bypass: {result.bypass_reason}"

    if not result.is_vague:
        return "Prompt yeterince detaylı"

    summary_parts = [f"Belirsizlik skoru: {result.confidence:.0%}"]

    if result.reasons:
        summary_parts.append("Nedenler: " + ", ".join(result.reasons))

    if result.detected_domain:
        summary_parts.append(f"Tespit edilen domain: {result.detected_domain}")

    if result.detected_tech_layer:
        summary_parts.append(f"Tespit edilen katman: {result.detected_tech_layer}")

    return " | ".join(summary_parts)
